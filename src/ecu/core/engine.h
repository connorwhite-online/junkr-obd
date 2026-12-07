// The engine controller: everything the STM32 runs, minus the HAL.
//
//   on_ne()/on_tdc()     from the input-capture ISRs (MAX9926 outputs)
//   on_stock_spv_open()  from the stock ECU's SPV command edge (end of injection)
//   update()             from the 1 kHz control loop
//   spv_plan()           read by the NE ISR at tooth 0 to arm the SPV timer
//
// Who drives the valves is decided by Handover (handover.h): set_mode(Takeover)
// only *requests* it. Commands::take_time / take_fuel are the relay commands.
//
// The HAL layer (src/ecu/stm32) maps Commands onto pins; this file never
// touches hardware, so the host tests run the same code.
#pragma once
#include <math.h>
#include <stdint.h>
#include "calib.h"
#include "exhaust.h"
#include "fuel.h"
#include "handover.h"
#include "safety.h"
#include "shadow.h"
#include "timing.h"
#include "trans.h"
#include "trigger.h"

namespace ecu {

enum class Mode : uint8_t { Shadow, Takeover };

struct Sensors {
    float pedal = 0, va_v = 0.8f;     // accelerator %, raw volts
    bool idl = true;                  // idle switch closed
    float map_kpa = 100, map_v = 1.5f;
    float ect_c = 80, ect_v = 1.0f;
    float vbatt = 13.8f;
    float speed_kmh = 0;
    Range range = Range::P;
    bool od_switch_on = true, brake = false, starter = false;
    bool supervisor_ok = true;
    bool arm_switch = false;          // dash RUN switch closed
    float aux_v[2] = {0, 0};          // AUX_AN1/2 (EGT amp, wideband), harness volts
    float stock_tcv_duty = 0;         // the stock ECU's TCV command, measured (rev B)
    bool valve_fault = false;         // HAL: harness SPV disagrees with our command (rev B)
    bool loop_overrun = false;        // HAL: the control loop ran late
};

struct Commands {
    SpvPlan spv{};
    float tcv_duty = 0;
    bool svr_on = false;
    bool s1 = false, s2 = false, sl = false;
    bool takeover = false;            // any takeover relay on (take_time || take_fuel)
    bool take_time = false;           // rev B K2 (TCV) / TAKE_TIME
    bool take_fuel = false;           // rev B K1 (SPV) / TAKE_FUEL
    bool arm_req = false;             // to the ARM AND gate (rev A)
    float q = 0;
    uint32_t dtc = 0;
    uint32_t handback = 0;            // hand-back reasons raised on this loop (0 most loops)
};

// DTCs that change what we would inject or when: any of them blocks taking
// over, and a new one while we drive hands back. EGT/wideband faults only
// derate (exhaust.h), so they are not here.
constexpr uint32_t DTC_HANDBACK = DTC_NE | DTC_TIMING | DTC_PEDAL | DTC_OVERSPEED | DTC_ECT | DTC_MAP | DTC_VBATT;

class Engine {
public:
    explicit Engine(Calibration &c)
        : cal_(c), fuel_(c), timing_(c), trans_(c), safety_(c), learn_(c), exh_(c), ho_(c) {}

    // Takeover is a request; Handover decides. Shadow withdraws it at once.
    void set_mode(Mode m) { request_ = m == Mode::Takeover; }
    Mode mode() const { return ho_.taking() ? Mode::Takeover : Mode::Shadow; }
    bool requested() const { return request_; }
    // No stock ECU on the harness (bench, engine stand): nothing to agree with.
    void set_standalone(bool s) { standalone_ = s; }

    void on_ne(uint32_t t_us) {
        ne_.tooth(t_us);
        if (!ne_.synced() && ho_.taking()) {
            // Sync lost mid-segment: give the valves back now, not at the next loop.
            ho_.force(HB_SYNC);
            hand_back_now(HB_SYNC);
            return;
        }
        // A soft hand-back waits for our injection to finish, so the relay
        // moves between injections and no fuel pulse is lost or cut short.
        if (release_pending_ && ne_.synced() &&
            (!plan_.inject || ne_.tooth_index() > plan_.open_tooth || ne_.tooth_index() == 0)) {
            release_relays();
        }
        if (ne_.synced() && ne_.tooth_index() == 0) {
            stock_.on_segment();
            if (ne_.rpm_valid()) {
                float rpm = ne_.rpm(), seg_s = 30.0f / rpm;
                if (last_rpm_ > 0) rpm_rate_ += 0.35f * ((rpm - last_rpm_) / seg_s - rpm_rate_);
                last_rpm_ = rpm;
            }
            // Plan this segment from the latest Q. The plan is only acted on
            // when fuel is allowed and ARM is up; otherwise the SPV stays open.
            plan_ = (fuel_ok_ && ne_.rpm_valid()) ? plan_spv(cal_, cmd_.q, ne_.rpm(), ne_.pitch_us())
                                                   : SpvPlan{};
            seg_planned_ = true;
        }
    }
    void on_tdc(uint32_t t_us) { tdc_.edge(t_us, ne_); }
    // The stock ECU's SPV command released (its end of injection) at t_us.
    // The edge is the command; the valve opens one response time later, the
    // same lead our own plan applies, so both compare as valve angles.
    void on_stock_spv_open(uint32_t t_us, float stock_tcv_duty, const Sensors &s) {
        if (!ne_.rpm_valid() || !ne_.pitch_us()) return;
        float cmd = ne_.angle_at(t_us);
        if (cmd < 0 || cmd > NE_SEG_DEG) return;
        float a = cmd + cal_.spv_open_delay_us / (float)ne_.pitch_us() * NE_PITCH_DEG;
        stock_.on_open(clampf(cal_.spill.at(a, ne_.rpm()), 0, 100), t_us);
        stock_.set_tcv_duty(stock_tcv_duty);
        // Take the SPV right after a stock injection ends: K1 has a whole
        // segment to travel before anyone needs the valve again.
        if (take_pending_) { take_pending_ = false; fuel_pin_ = true; cmd_.take_fuel = true; }
        // Learn only while the stock ECU is really driving the engine.
        if (ho_.taking()) return;
        float our = plan_spv(cal_, fuel_.q(), ne_.rpm(), ne_.pitch_us()).open_deg;
        learn_.observe(ne_.rpm(), pedal(s), a, stock_tcv_duty, tdc_.advance_deg(cal_.tdc_cal_offset), our);
    }

    const Commands &update(uint32_t now_us, const Sensors &s, float dt) {
        float rpm = ne_.rpm_valid() ? ne_.rpm() : ne_.rpm_inst();
        bool stalled = ne_.stalled(now_us);
        // Cranking until the engine first passes crank-exit rpm; back to cranking only after a stall.
        if (stalled || rpm < 150) running_ = false;
        if (rpm > cal_.rpm_crank_exit) running_ = true;
        bool cranking = !running_;
        run_s_ = running_ ? run_s_ + dt : 0;
        SafetyInputs si{rpm, ne_.synced(), stalled, ne_.sync_losses(), s.pedal, s.va_v, s.idl,
                        s.ect_v, s.map_v, s.vbatt, s.supervisor_ok, timing_.timing_fault()};
        SafetyOutputs so = safety_.update(si, dt);
        float ect = so.ect_fault ? 80.0f : s.ect_c;      // limp defaults
        float map = so.map_fault ? 100.0f : s.map_kpa;   // no boost credit
        // Exhaust sensors first: their limits shape this loop's fuel. "Fueling"
        // means our SPV plan is what the engine gets (takeover relays in).
        ExhaustInputs ei{{s.aux_v[0], s.aux_v[1]}, rpm, map, running_ && !stalled, run_s_,
                         cmd_.takeover && fuel_ok_, fuel_.smoke_held(), dt};
        exh_.update(ei);
        if (exh_.dtc_egt()) exh_dtc_ |= DTC_EGT;
        if (exh_.dtc_wb()) exh_dtc_ |= DTC_WIDEBAND;
        FuelInputs fi{rpm, pedal(s), map, ect, cranking, so.pedal_fault, exh_.smoke_scale(map, rpm),
                      exh_.limit_scale(), rpm_rate_};
        cmd_.q = fuel_.update(fi, dt);
        fuel_ok_ = so.fuel_allowed;
        // TDC must keep arriving: one edge per segment, so three missing segments
        // (or 100 ms) means the sensor or its comparator is gone.
        uint32_t seg_us = ne_.rpm_valid() ? (uint32_t)(30.0e6f / ne_.rpm()) : 100000;
        bool tdc_ok = tdc_.valid() && !stalled && tdc_.fresh(now_us, seg_us * 3 > 100000 ? seg_us * 3 : 100000);
        TimingInputs ti{rpm, cmd_.q, ect, cranking || stalled, tdc_ok,
                        tdc_.advance_deg(cal_.tdc_cal_offset)};
        cmd_.tcv_duty = stalled ? cal_.tcv_fixed_duty : timing_.update(ti, dt);
        TransInputs tri{s.range, s.speed_kmh, pedal(s), s.od_switch_on, s.brake, ect < 40, false};
        TransOutputs to = trans_.update(tri);
        cmd_.s1 = to.s1; cmd_.s2 = to.s2; cmd_.sl = to.sl;
        cmd_.svr_on = so.svr_on;

        // ---- Who drives the valves (rev B hand-over).
        if (s.stock_tcv_duty > 0) stock_.set_tcv_duty(s.stock_tcv_duty);
        bool idle = s.idl || s.pedal < 1;
        bool steady_idle = idle && running_ && run_s_ > 3 && fabsf(rpm_rate_) < 100 && rpm < 1100;
        if (!ho_.taking() && !standalone_) stock_.learn_idle(rpm, steady_idle, dt);
        fuel_.set_idle_override(standalone_ ? 0 : stock_.idle_rpm());
        uint32_t live = (so.pedal_fault ? (uint32_t)DTC_PEDAL : 0u) | (so.ect_fault ? (uint32_t)DTC_ECT : 0u) |
                        (so.map_fault ? (uint32_t)DTC_MAP : 0u) | (timing_.timing_fault() ? (uint32_t)DTC_TIMING : 0u);
        if (!ho_.taking()) dtc_at_take_ = so.dtc;
        HoInputs hi;
        hi.request = request_;
        hi.standalone = standalone_;
        hi.run_switch = s.arm_switch;
        hi.safe_ok = s.supervisor_ok;
        hi.starter = s.starter;
        hi.synced = ne_.synced();
        hi.stalled = stalled;
        hi.rpm = rpm;
        hi.rpm_rate = rpm_rate_;
        hi.idle = idle;
        hi.run_s = run_s_;
        hi.dtc = (live | (so.dtc & ~dtc_at_take_)) & DTC_HANDBACK;
        hi.agrees = learn_.agrees(cal_agree_segments);
        hi.stock_live = stock_live_ = stock_.live(now_us, rpm);
        hi.q_ours = cmd_.q;
        hi.q_stock = stock_.q();
        hi.adv_valid = tdc_ok && !timing_.open_loop();
        hi.adv_err = timing_.error();
        hi.vbatt = s.vbatt;
        hi.valve_fault = s.valve_fault;
        hi.loop_overrun = s.loop_overrun;
        hi.dt = dt;
        HoOutputs ho = ho_.update(hi);
        // Bumpless: start from what the stock ECU was doing. Standalone there
        // is no stock ECU, and our loops were already driving.
        if (ho.seed_time && !standalone_ && stock_.tcv_duty() > 0) timing_.seed(stock_.tcv_duty());
        if (ho.seed_fuel && !standalone_) fuel_.seed(stock_.q());
        if (ho_.request_cleared()) { request_ = false; ho_.ack_request_cleared(); }
        fuel_.set_hold(!standalone_ && !ho_.taking());
        // Relay timing. Taking the SPV waits for the end of a stock injection;
        // giving it back waits for the end of ours, unless the reason is urgent.
        if (ho.take_fuel && !fuel_pin_) {
            if (!take_pending_) { take_pending_ = true; take_t0_ = now_us; }
            if (standalone_ || now_us - take_t0_ > 100000) { take_pending_ = false; fuel_pin_ = true; }
        }
        if (!ho.take_fuel) take_pending_ = false;
        if (!ho.take_fuel && fuel_pin_) {
            if (ho.reason & HB_URGENT) release_relays();
            else if (!release_pending_) { release_pending_ = true; release_t0_ = now_us; }
            else if (now_us - release_t0_ > 60000) release_relays();
        }
        if (ho.take_fuel) release_pending_ = false;
        cmd_.take_fuel = fuel_pin_;
        cmd_.take_time = ho.take_time || fuel_pin_;   // timing stays ours while fuel does
        cmd_.takeover = cmd_.take_time || cmd_.take_fuel;
        cmd_.arm_req = cmd_.takeover;
        cmd_.handback = ho.reason | isr_handback_;
        isr_handback_ = 0;
        cmd_.spv = plan_;
        cmd_.dtc = so.dtc | exh_dtc_;
        return cmd_;
    }

    // Segments of agreement with the stock ECU needed before takeover.
    uint32_t cal_agree_segments = 20000;

    const SpvPlan &spv_plan() const { return plan_; }
    const NeDecoder &ne() const { return ne_; }
    const TdcPhase &tdc() const { return tdc_; }
    const TimingController &timing() const { return timing_; }
    const FuelController &fuel() const { return fuel_; }
    const ShadowLearner &learner() const { return learn_; }
    const A343F &trans() const { return trans_; }
    const Exhaust &exhaust() const { return exh_; }
    Exhaust &exhaust() { return exh_; }
    const Commands &commands() const { return cmd_; }
    const Handover &handover() const { return ho_; }
    const StockWatch &stock() const { return stock_; }
    float rpm_rate() const { return rpm_rate_; }
    bool stock_live() const { return stock_live_; }

private:
    void release_relays() {
        fuel_pin_ = release_pending_ = false;
        cmd_.take_fuel = false;
        if (!ho_.taking()) cmd_.take_time = cmd_.takeover = cmd_.arm_req = false;
    }
    void hand_back_now(uint32_t r) {
        fuel_pin_ = release_pending_ = take_pending_ = false;
        cmd_.take_fuel = cmd_.take_time = cmd_.takeover = cmd_.arm_req = false;
        isr_handback_ |= r;
        request_ = false;
        plan_ = SpvPlan{};
    }
    static float pedal(const Sensors &s) { return s.pedal; }
    Calibration &cal_;
    NeDecoder ne_;
    TdcPhase tdc_;
    FuelController fuel_;
    TimingController timing_;
    A343F trans_;
    Safety safety_;
    ShadowLearner learn_;
    Exhaust exh_;
    Handover ho_;
    StockWatch stock_;
    uint32_t exh_dtc_ = 0, dtc_at_take_ = 0, isr_handback_ = 0;
    float run_s_ = 0, rpm_rate_ = 0, last_rpm_ = 0;
    Commands cmd_;
    SpvPlan plan_{};
    bool request_ = false, standalone_ = false, stock_live_ = false;
    bool fuel_pin_ = false, take_pending_ = false, release_pending_ = false;
    uint32_t take_t0_ = 0, release_t0_ = 0;
    bool fuel_ok_ = false, seg_planned_ = false, running_ = false;
};

}  // namespace ecu
