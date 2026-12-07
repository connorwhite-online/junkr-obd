// Rev B hand-over: when this board may drive the spill valve (SPV) and the
// timing valve (TCV), and when it must give them back to the stock ECU.
//
// The stock ECU stays in the truck, powered and reading every sensor. Two
// relays pick who drives the two valves; relay off is always the stock ECU.
// So the safe answer to every doubt is "give them back", never "cut fuel".
//
//   Shadow      the stock ECU drives; we plan, compare and learn
//   TakingTime  we drive the TCV only (lowest risk), stock still fuels
//   Driving     we drive both
//   Locked      an automatic hand-back happened: stock drives until the engine stops
//
// Taking over happens only at a steady, healthy operating point, and is
// bumpless: our timing loop starts from the stock ECU's measured TCV duty and
// our idle governor from the stock ECU's live fuel quantity, so the engine
// cannot feel the change. Handing back is instant (the relays drop) and
// happens on any of the reasons below. Pure logic: no hardware, host tested.
#pragma once
#include <math.h>
#include <stdint.h>
#include "calib.h"

namespace ecu {

enum Handback : uint32_t {
    HB_NONE = 0,
    HB_USER = 1u << 0,        // the app asked for shadow mode
    HB_RUN_SWITCH = 1u << 1,  // dash RUN switch opened (the relays already dropped in hardware)
    HB_STARTER = 1u << 2,     // starter engaged
    HB_SUPERVISOR = 1u << 3,  // the ATtiny withdrew SAFE_OK
    HB_SYNC = 1u << 4,        // NE sync lost or no teeth
    HB_LOW_RPM = 1u << 5,     // rpm below the floor, or falling towards it
    HB_OVERSPEED = 1u << 6,   // above the ceiling: our limiter did not hold
    HB_DTC = 1u << 7,         // a sensor we fuel from went bad
    HB_VALVE = 1u << 8,       // harness SPV disagrees with our command (open, short, relay)
    HB_TIMING = 1u << 9,      // advance error too large for too long, or no TDC
    HB_DIVERGE = 1u << 10,    // our Q strayed too far from what the stock ECU asks for right now
    HB_LOOP = 1u << 11,       // control loop overran
    HB_VBATT = 1u << 12,      // supply too low for our drivers
    HB_NO_BUMPLESS = 1u << 13,  // timing taken but fuel never matched in time (not a fault)
};
// Reasons that drop the relays at once. The rest wait (at most one segment)
// for our injection to end, so the switch happens between fuel pulses.
constexpr uint32_t HB_URGENT = HB_RUN_SWITCH | HB_STARTER | HB_SUPERVISOR | HB_SYNC | HB_OVERSPEED | HB_VALVE | HB_LOOP;
// Reasons that are an explicit person or harness action: no latch.
constexpr uint32_t HB_UNLATCHED = HB_USER | HB_RUN_SWITCH | HB_STARTER | HB_NO_BUMPLESS;

enum class HoState : uint8_t { Shadow, TakingTime, Driving, Locked };

struct HoInputs {
    bool request = false;       // takeover requested (app), cleared by any hand-back
    bool standalone = false;    // no stock ECU on the harness (bench / engine stand)
    bool run_switch = false, safe_ok = false, starter = false;
    bool synced = false, stalled = true;
    float rpm = 0, rpm_rate = 0;   // rpm/s, filtered
    bool idle = false;          // pedal released
    float run_s = 0;            // seconds since the engine started
    uint32_t dtc = 0;           // fuel-relevant DTC bits only
    bool agrees = false;        // shadow learner has agreed long enough
    bool stock_live = false;    // the stock ECU's SPV commands are being seen
    float q_ours = 0, q_stock = 0;
    bool adv_valid = false;
    float adv_err = 0;
    float vbatt = 14;
    bool valve_fault = false;   // from the HAL's harness feedback
    bool loop_overrun = false;
    float dt = 0.001f;
};

struct HoOutputs {
    bool take_time = false, take_fuel = false;
    bool seed_time = false;     // one-shot: start our TCV loop from the stock duty
    bool seed_fuel = false;     // one-shot: start our idle governor from the stock Q
    uint32_t reason = HB_NONE;  // set on the loop that handed back
};

class Handover {
public:
    explicit Handover(const Calibration &c) : c_(c) {}

    HoOutputs update(const HoInputs &in) {
        HoOutputs o{};
        in_ = in;
        float dt = in.dt;
        // Steadiness tracker for the take-over gate.
        if (fabsf(in.rpm - steady_ref_) > c_.ho_take_steady_rpm || !in.synced) { steady_ref_ = in.rpm; steady_s_ = 0; }
        else steady_s_ += dt;

        if (state_ == HoState::TakingTime || state_ == HoState::Driving) {
            uint32_t r = check(in, dt);
            if (r) { give_back(r); o.reason = r; }
        }
        switch (state_) {
            case HoState::Shadow:
                if (in.request && ready(in)) {
                    state_ = HoState::TakingTime;
                    t_state_ = 0;
                    o.seed_time = true;
                }
                break;
            case HoState::TakingTime:
                t_state_ += dt;
                if (t_state_ > c_.ho_time_settle_s && in.adv_valid && fabsf(in.adv_err) < c_.ho_time_err_deg) {
                    state_ = HoState::Driving;
                    t_state_ = 0;
                    o.seed_fuel = true;   // the engine seeds, then checks the bump on the next loop
                } else if (t_state_ > c_.ho_take_timeout_s) {
                    give_back(HB_NO_BUMPLESS);
                    o.reason = HB_NO_BUMPLESS;
                }
                break;
            case HoState::Driving:
                t_state_ += dt;
                break;
            case HoState::Locked:
                if (in.stalled && in.rpm < 1) state_ = HoState::Shadow;   // engine stopped: a new drive
                break;
        }
        o.take_time = state_ == HoState::TakingTime || state_ == HoState::Driving;
        o.take_fuel = state_ == HoState::Driving;
        return o;
    }

    // Immediate hand-back from an ISR (sync lost mid-segment).
    void force(uint32_t reason) {
        if (state_ == HoState::TakingTime || state_ == HoState::Driving) give_back(reason);
    }

    HoState state() const { return state_; }
    bool taking() const { return state_ == HoState::TakingTime || state_ == HoState::Driving; }
    uint32_t last_reason() const { return last_reason_; }
    uint32_t all_reasons() const { return all_reasons_; }
    int handbacks() const { return handbacks_; }
    bool request_cleared() const { return request_cleared_; }
    void ack_request_cleared() { request_cleared_ = false; }
    // Why the gate is shut right now (0 = would take over).
    uint32_t not_ready_bits() const { return not_ready_; }

    enum NotReady : uint32_t {
        NR_REQUEST = 1u << 0, NR_RUN = 1u << 1, NR_SAFE = 1u << 2, NR_STARTER = 1u << 3, NR_SYNC = 1u << 4,
        NR_RPM = 1u << 5, NR_STEADY = 1u << 6, NR_WARM = 1u << 7, NR_AGREE = 1u << 8, NR_STOCK = 1u << 9,
        NR_DTC = 1u << 10, NR_VBATT = 1u << 11, NR_VALVE = 1u << 12, NR_LIMIT = 1u << 13, NR_STATE = 1u << 14,
    };

private:
    bool ready(const HoInputs &in) {
        uint32_t n = 0;
        if (!in.request) n |= NR_REQUEST;
        if (!in.run_switch) n |= NR_RUN;
        if (!in.safe_ok) n |= NR_SAFE;
        if (in.starter) n |= NR_STARTER;
        if (!in.synced || in.stalled) n |= NR_SYNC;
        if (in.rpm < c_.ho_take_rpm_min || in.rpm > c_.ho_take_rpm_max) n |= NR_RPM;
        if (steady_s_ < c_.ho_take_steady_s) n |= NR_STEADY;
        if (in.run_s < c_.ho_take_min_run_s) n |= NR_WARM;
        if (!in.standalone && !in.agrees) n |= NR_AGREE;
        if (!in.standalone && !in.stock_live) n |= NR_STOCK;
        if (in.dtc) n |= NR_DTC;
        if (in.vbatt < c_.ho_vbatt_min + 0.5f) n |= NR_VBATT;
        if (in.valve_fault) n |= NR_VALVE;
        if (handbacks_ >= c_.ho_max_handbacks) n |= NR_LIMIT;
        not_ready_ = n;
        return n == 0;
    }

    uint32_t check(const HoInputs &in, float dt) {
        uint32_t r = 0;
        if (!in.request) r |= HB_USER;
        if (!in.run_switch) r |= HB_RUN_SWITCH;
        if (in.starter) r |= HB_STARTER;
        if (!in.safe_ok) r |= HB_SUPERVISOR;
        if (!in.synced || in.stalled) r |= HB_SYNC;
        float trend = in.rpm_rate < 0 ? in.rpm_rate * c_.ho_predict_s : 0;
        if (in.rpm < c_.ho_rpm_floor || in.rpm + trend < c_.ho_rpm_floor) r |= HB_LOW_RPM;
        if (in.rpm > c_.ho_rpm_ceiling) r |= HB_OVERSPEED;
        if (in.dtc) r |= HB_DTC;
        if (in.valve_fault) r |= HB_VALVE;
        if (in.loop_overrun) r |= HB_LOOP;
        if (in.vbatt < c_.ho_vbatt_min) r |= HB_VBATT;
        // Timing: closed loop must be tracking.
        bool adv_bad = !in.adv_valid || fabsf(in.adv_err) > c_.ho_adv_err_max;
        adv_bad_s_ = adv_bad ? adv_bad_s_ + dt : 0;
        if (adv_bad_s_ > c_.ho_adv_err_s) r |= HB_TIMING;
        // Fuel: stay near what the stock ECU would inject right now. At idle the
        // band is tight, so the stock idle governor never drifts far from ours
        // and a hand-back stays smooth.
        if (state_ == HoState::Driving && !in.standalone && in.stock_live && t_state_ > 0.05f) {
            float d = in.q_ours - in.q_stock;
            float lim = in.idle ? c_.ho_div_q_idle : fmaxf(c_.ho_div_q_abs, c_.ho_div_q_rel * in.q_stock);
            div_s_ = fabsf(d) > lim ? div_s_ + dt : 0;
            if (div_s_ > c_.ho_div_s) r |= HB_DIVERGE;
            // The moment fuel changed hands it must have been bumpless.
            if (t_state_ < 0.1f && fabsf(d) > c_.ho_take_q_bump) r |= HB_NO_BUMPLESS;
        } else {
            div_s_ = 0;
        }
        return r;
    }

    void give_back(uint32_t r) {
        last_reason_ = r;
        all_reasons_ |= r;
        request_cleared_ = true;
        adv_bad_s_ = div_s_ = 0;
        t_state_ = 0;
        if (r & ~HB_UNLATCHED) {
            handbacks_++;
            state_ = HoState::Locked;
        } else {
            state_ = HoState::Shadow;
        }
    }

    const Calibration &c_;
    HoInputs in_;
    HoState state_ = HoState::Shadow;
    float t_state_ = 0, steady_ref_ = 0, steady_s_ = 0, adv_bad_s_ = 0, div_s_ = 0;
    uint32_t last_reason_ = 0, all_reasons_ = 0, not_ready_ = NR_STATE;
    int handbacks_ = 0;
    bool request_cleared_ = false;
};

}  // namespace ecu
