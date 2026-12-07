// Rev B in software: the whole hand-over chain on the host, so the rule
// "the engine never stalls while driving" is tested, not hoped for.
//
//   plant        Sim (crank, pump, timer piston), one shared NE/TDC signal
//   stock ECU    a second ecu::Engine with its own calibration ("Toyota's
//                maps"), always running, always fed every edge, exactly like
//                the real one stays powered on its tails
//   our STM32    ecu::Engine with the rev B hand-over, 1 kHz loop, heartbeat
//   ATtiny       safety::SupervisorB, fed the same edges and levels as its pins
//   relays K1/K2 coil = RUN & TAKE_x & SAFE_OK, with pull-in and release
//                times; mid-travel neither side drives the valve
//   drivers      our SPV/TCV drivers, DRV_INH, and injectable faults
//
// The rig computes the HAL's harness feedback (valve_fault) the way the
// STM32 does it from SPV_H_DIG. Host only.
#pragma once
#include <math.h>
#include <stdint.h>
#include "core/engine.h"
#include "core/sim.h"
#include "ecu_safety/supervisor_b.h"

namespace ecu {

struct RigFaults {
    bool stm32_hang = false;        // loop and ISRs stop; every output pin freezes as it is
    bool spv_driver_open = false;   // our SPV driver never energizes the valve
    bool spv_driver_short = false;  // our SPV FET shorted: the valve is energized whenever K1 connects us
    bool tcv_driver_open = false;   // our TCV driver dead
    bool ne_lost = false;           // our NE comparator output dead (STM32 and ATtiny both lose it)
    bool tdc_lost = false;          // our TDC comparator output dead
    bool ne_noise = false;          // extra edges on our NE line (one per ms)
    bool k1_coil_open = false;      // K1 never pulls in
};

// One relay: armature position 0 (NC) .. 1 (NO), with a dead time and a travel time.
struct Relay {
    float x = 0, dead = 0;
    bool coil = false;
    // G2RL-2 class: ~7 ms to make, ~3 ms to break with the 24 V zener clamp. [VERIFY on the bench]
    static constexpr float PULL_DEAD = 0.002f, PULL_TRAVEL = 0.006f, REL_DEAD = 0.0005f, REL_TRAVEL = 0.003f;
    void step(bool c, float dt) {
        if (c != coil) { coil = c; dead = c ? PULL_DEAD : REL_DEAD; }
        if (dead > 0) { dead -= dt; return; }
        if (coil) x = fminf(1, x + dt / PULL_TRAVEL);
        else x = fmaxf(0, x - dt / REL_TRAVEL);
    }
    enum Pos { NC, FLIGHT, NO };
    Pos pos() const { return x < 0.2f ? NC : x > 0.8f ? NO : FLIGHT; }
};

enum class Owner : uint8_t { Stock, None, Ours };

class RigB : public Sim::Sink {
public:
    Calibration our_cal, stock_cal;
    Engine ours{our_cal}, stock{stock_cal};
    Sim sim;
    safety::SupervisorB tiny;
    Sensors s;                 // what both ECUs read from the harness
    RigFaults f;
    Relay k1, k2;
    bool run_switch = true;
    float dt_us = 25;

    // Outcome tracking.
    float min_rpm = 1e9f, max_rpm = 0;
    double t_s = 0;
    double t_driving = -1;     // first time we had both relays
    double t_back = -1;        // first time both relays were back on NC after driving
    uint32_t handback_reasons = 0;
    uint8_t tiny_trips = 0;

    explicit RigB(SimParams p = SimParams()) : sim(stock_cal, p) {
        stock.set_standalone(true);   // the stock ECU has no stock ECU of its own
        ours.cal_agree_segments = 300; // a test drive, not 20 000 segments
    }

    // ------------------------------------------------------------- Sink
    void ne(uint32_t t) override {
        stock.on_ne(t);
        if (!f.ne_lost) our_ne(t);
        if (stock.ne().synced() && stock.ne().tooth_index() == 0) stock_seg_ = stock.spv_plan();
    }
    void tdc(uint32_t t) override {
        stock.on_tdc(t);
        if (!f.tdc_lost && !f.stm32_hang) ours.on_tdc(t);
    }
    SpvPlan plan() override {
        // Tooth 0 of the plant: the valve does whatever its current owner says.
        switch (spv_owner_) {
            case Owner::Stock: return stock.spv_plan();
            case Owner::None: return SpvPlan{};
            case Owner::Ours:
                if (f.spv_driver_short) return full_plan();
                if (f.spv_driver_open || tiny.drv_inh()) return SpvPlan{};
                return our_seg_;
        }
        return SpvPlan{};
    }

    // ------------------------------------------------------------- run
    void run(float sec) {
        int ms = (int)lroundf(sec * 1000);
        int sub = (int)lroundf(1000 / dt_us);
        for (int i = 0; i < ms; i++) {
            for (int k = 0; k < sub; k++) micro_step();
            tick_1ms();
        }
    }
    void start_engine() {
        s.starter = true; run(1.5f);
        s.starter = false; run(2.0f);
    }
    Owner spv_owner() const { return spv_owner_; }
    Owner tcv_owner() const { return tcv_owner_; }
    bool both_stock() const { return spv_owner_ == Owner::Stock && tcv_owner_ == Owner::Stock; }
    bool both_ours() const { return spv_owner_ == Owner::Ours && tcv_owner_ == Owner::Ours; }
    void reset_minmax() { min_rpm = 1e9f; max_rpm = 0; }
    bool take_fuel_pin() const { return take_fuel_; }
    bool take_time_pin() const { return take_time_; }

private:
    static SpvPlan full_plan() {
        SpvPlan p{};
        p.inject = true; p.close_deg = 5; p.open_deg = 80; p.open_tooth = 7; p.open_delay_us = 0;
        return p;
    }
    void our_ne(uint32_t t) {
        if (f.stm32_hang) { tiny.ne_edge(); return; }
        ours.on_ne(t);
        tiny.ne_edge();
        sync_take_pins();   // the HAL's NE ISR writes the TAKE pins when the engine changes them
        if (ours.ne().synced() && ours.ne().tooth_index() == 0) our_seg_ = ours.spv_plan();
    }

    // Our SPV command level at plant angle a (what TIM5 would output).
    static bool cmd_level(const SpvPlan &p, float a, uint32_t pitch_us, float delay_us) {
        if (!p.inject) return false;
        float lead = pitch_us ? delay_us / (float)pitch_us * NE_PITCH_DEG : 0;
        return a >= p.close_deg && a < p.open_deg - lead;
    }

    void micro_step() {
        float dt = dt_us * 1e-6f;
        // Relays and who owns each valve.
        k1.step(run_switch && take_fuel_ && tiny.safe_ok() && !f.k1_coil_open, dt);
        k2.step(run_switch && take_time_ && tiny.safe_ok(), dt);
        Owner so = owner(k1), to = owner(k2);
        if (so != spv_owner_ && sim.injecting()) sim.cut_injection();
        bool inh = tiny.drv_inh();
        if (so == Owner::Ours && inh && !inh_ && sim.injecting() && !f.spv_driver_short) sim.cut_injection();
        inh_ = inh;
        spv_owner_ = so;
        tcv_owner_ = to;
        sim.tcv_duty = to == Owner::Stock ? stock.commands().tcv_duty
                     : (to == Owner::Ours && !inh && !f.tcv_driver_open) ? our_tcv_ : 0;
        sim.starter = s.starter;
        sim.step(*this, dt_us);
        t_s += dt_us * 1e-6;
        if (f.ne_noise && !f.stm32_hang && ((uint32_t)(t_s * 1e6) % 1000) < (uint32_t)dt_us)
            ours.on_ne(sim.now_us()), tiny.ne_edge(), sync_take_pins();

        // Valve command levels and the harness.
        float a = sim.seg_angle();
        bool our_cmd = f.stm32_hang ? frozen_cmd_
                                    : cmd_level(our_seg_, a, ours.ne().pitch_us(), our_cal.spv_open_delay_us);
        bool stock_cmd = cmd_level(stock_seg_, a, stock.ne().pitch_us(), stock_cal.spv_open_delay_us);
        bool harness = so == Owner::Ours ? ((our_cmd && !inh && !f.spv_driver_open) || f.spv_driver_short)
                     : so == Owner::Stock ? stock_cmd : false;
        if (our_cmd != our_cmd_) tiny.our_spv(our_cmd);
        if (stock_cmd != stock_cmd_) tiny.stock_spv(stock_cmd);
        // The stock ECU's end-of-injection edge (SPV_S_DIG rising) reaches our capture.
        if (stock_cmd_ && !stock_cmd && !f.stm32_hang) {
            ours.on_stock_spv_open(sim.now_us(), stock.commands().tcv_duty, s);
            sync_take_pins();
        }
        // HAL harness feedback, as the STM32 does it from SPV_H_DIG while it owns K1.
        if (so == Owner::Ours && take_fuel_ms_ > 30) {
            if (our_cmd && harness) saw_on_ = true;
            if (our_cmd_ && !our_cmd) { miss_ = saw_on_ ? 0 : miss_ + 1; saw_on_ = false; }
            short_us_ = (!our_cmd && harness) ? short_us_ + dt_us : 0;
        } else {
            miss_ = 0; short_us_ = 0; saw_on_ = false;
        }
        // TCV harness: while we own K2 and command duty, TCV_H_DIG must keep switching.
        bool tcv_switching = to == Owner::Ours && !inh && !f.tcv_driver_open;
        if (to == Owner::Ours && take_time_ms_ > 30 && our_tcv_ > 2 && !tcv_switching) tcv_quiet_us_ += dt_us;
        else tcv_quiet_us_ = 0;
        our_cmd_ = our_cmd;
        if (!f.stm32_hang) frozen_cmd_ = our_cmd;
        stock_cmd_ = stock_cmd;
        harness_ = harness;
        float rpm = sim.rpm();
        if (rpm < min_rpm) min_rpm = rpm;
        if (rpm > max_rpm) max_rpm = rpm;
    }

    void tick_1ms() {
        tiny.tick({run_switch, take_fuel_, harness_});
        tiny_trips |= tiny.last_trip();
        // The stock ECU: same harness inputs, its own supervisor never trips.
        Sensors ss = s;
        ss.supervisor_ok = true;
        ss.arm_switch = false;
        stock.update(sim.now_us(), ss, 0.001f);
        if (!f.stm32_hang) {
            s.supervisor_ok = tiny.safe_ok();
            s.arm_switch = run_switch;
            s.stock_tcv_duty = stock.commands().tcv_duty;
            s.valve_fault = miss_ >= 2 || short_us_ > 2000 || tcv_quiet_us_ > 20000;
            const Commands &c = ours.update(sim.now_us(), s, 0.001f);
            take_fuel_ = c.take_fuel;
            take_time_ = c.take_time;
            our_tcv_ = c.tcv_duty;
            handback_reasons |= c.handback;
            tiny.hb_edge();
        }
        take_fuel_ms_ = take_fuel_ ? take_fuel_ms_ + 1 : 0;
        take_time_ms_ = take_time_ ? take_time_ms_ + 1 : 0;
        if (both_ours() && t_driving < 0) t_driving = t_s;
        if (t_driving >= 0 && t_back < 0 && both_stock()) t_back = t_s;
    }
    void sync_take_pins() {
        const Commands &c = ours.commands();
        take_fuel_ = c.take_fuel;
        take_time_ = c.take_time;
    }
    static Owner owner(const Relay &r) {
        return r.pos() == Relay::NC ? Owner::Stock : r.pos() == Relay::NO ? Owner::Ours : Owner::None;
    }

    SpvPlan our_seg_{}, stock_seg_{};
    Owner spv_owner_ = Owner::Stock, tcv_owner_ = Owner::Stock;
    bool take_fuel_ = false, take_time_ = false, inh_ = true;
    bool our_cmd_ = false, stock_cmd_ = false, harness_ = false, frozen_cmd_ = false, saw_on_ = false;
    float our_tcv_ = 0, short_us_ = 0, tcv_quiet_us_ = 0;
    int miss_ = 0, take_fuel_ms_ = 0, take_time_ms_ = 0;
};

}  // namespace ecu
