// ATtiny1616 safety supervisor for the rev B (relay-backed) board. Logic
// only, host tested in test/test_ecu_revb; main_b.cpp feeds it pins.
//
// Rev B keeps the stock ECU in the truck. The supervisor owns two lines:
//   SAFE_OK  in series with both relay coils. Low = relays drop = the stock
//            ECU drives SPV and TCV again within about 3 ms.
//   DRV_INH  our two gate drivers' inhibit. High = our SPV/TCV drivers off,
//            so nothing we command reaches the valve while the relay contacts
//            are still moving.
// So every trip here is a hand-back, never a fuel cut. The engine keeps
// running on the stock ECU.
//
// While we own the valves (RUN switch closed, TAKE_FUEL high, SAFE_OK high)
// it trips when:
//   HEARTBEAT   the STM32's control loop stops toggling HB for 50 ms (always)
//   STALL       its own NE count says rpm is below 500, or no NE tooth for
//               40 ms: our fuel is not holding the engine up
//   OVERSPEED   rpm above 5000 (our limiter did not hold)
//   SPV_STUCK   our SPV command stays on longer than any real injection
//   SPV_OPEN    we command the valve on but the harness says it is not
//               energized (open coil, broken driver, relay not closed)
//   SPV_SHORT   the harness valve is energized with our command off
//   STARVE      the stock ECU keeps injecting while we send nothing
// A trip latches until the engine has stopped and the STM32 heartbeats again.
#pragma once
#include <stdint.h>

namespace safety {

enum TripB : uint8_t {
    TB_NONE = 0,
    TB_HEARTBEAT = 1,
    TB_STALL = 2,
    TB_OVERSPEED = 4,
    TB_SPV_STUCK = 8,
    TB_SPV_OPEN = 16,
    TB_SPV_SHORT = 32,
    TB_STARVE = 64,
};

struct ConfigB {
    uint16_t hb_timeout_ms = 50;
    uint16_t stall_rpm = 500;        // below the STM32's own 560 floor: it acts first
    uint16_t ne_timeout_ms = 40;     // the 4-pitch gap at 500 rpm is ~15 ms
    uint16_t overspeed_rpm = 5000;   // above the STM32's 4900 cut and 4950 hand-back
    uint8_t spv_max_teeth = 8;       // 90 deg CA: never closed that long
    uint16_t spv_max_on_ms = 30;     // we never drive while cranking, so this can be tight
    uint16_t own_settle_ms = 25;     // relay pull-in and bounce before valve checks count
    uint16_t open_ms = 3;            // commanded on, harness not energized for this long
    uint16_t short_ms = 3;           // harness energized, command off, for this long
    uint8_t starve_count = 6;        // stock injections in a row with none from us
};

struct TickInB {
    bool run = false;          // RUN switch (VRUN through its divider)
    bool take_fuel = false;    // STM32's TAKE_FUEL line
    bool harness_on = false;   // SPV_H_DIG low: the valve coil is energized (whoever drives it)
};

class SupervisorB {
public:
    explicit SupervisorB(ConfigB c = ConfigB()) : c_(c) {}

    // ---- Edges, from the pin-change ISR.
    void ne_edge() {
        ne_bucket_++;
        ne_age_ms_ = 0;
        ne_seen_ = true;
        if (our_spv_ && spv_teeth_ < 255) spv_teeth_++;
    }
    void hb_edge() { hb_age_ms_ = 0; hb_seen_ = true; }
    // Our SPV command (SPV_CMD, before the gate driver).
    void our_spv(bool on) {
        if (on && !our_spv_) { spv_teeth_ = 0; spv_ms_ = 0; ours_since_stock_ = true; }
        our_spv_ = on;
    }
    // The stock ECU's SPV command (SPV_S_DIG low = it energizes the valve).
    void stock_spv(bool on) {
        if (on && !stock_spv_) {
            if (owns_ && !ours_since_stock_) { if (starve_ < 255) starve_++; }
            else starve_ = 0;
            ours_since_stock_ = false;
        }
        stock_spv_ = on;
    }

    // ---- 1 kHz tick. Returns SAFE_OK.
    bool tick(const TickInB &in) {
        if (hb_age_ms_ < 0xFFFF) hb_age_ms_++;
        if (ne_age_ms_ < 0xFFFF) ne_age_ms_++;
        // rpm over a sliding 100 ms window, 10 ms buckets.
        if (++bucket_ms_ >= 10) {
            bucket_ms_ = 0;
            win_sum_ += ne_bucket_ - win_[win_i_];
            win_[win_i_] = ne_bucket_;
            win_i_ = (uint8_t)((win_i_ + 1) % 10);
            ne_bucket_ = 0;
            // 52 teeth per 2 rev: rpm = teeth/0.1 s * 60 / 26
            rpm_ = (uint16_t)((uint32_t)win_sum_ * 600 / 26);
            if (win_fill_ < 10) win_fill_++;
        }
        if (ne_age_ms_ > 200) { rpm_ = 0; }

        // Do we own the valves? Our coil drive is RUN & TAKE_FUEL & SAFE_OK.
        bool coil = in.run && in.take_fuel && safe_ok();
        own_ms_ = coil ? (own_ms_ < 0xFFFF ? own_ms_ + 1 : own_ms_) : 0;
        owns_ = own_ms_ > c_.own_settle_ms;
        if (!coil) starve_ = 0;

        if (our_spv_ && spv_ms_ < 0xFFFF) spv_ms_++;

        uint8_t t = 0;
        if (!hb_seen_ || hb_age_ms_ > c_.hb_timeout_ms) t |= TB_HEARTBEAT;
        if (owns_) {
            if ((win_fill_ >= 10 && rpm_ < c_.stall_rpm) || ne_age_ms_ > c_.ne_timeout_ms) t |= TB_STALL;
            if (rpm_ > c_.overspeed_rpm) t |= TB_OVERSPEED;
            if (our_spv_ && (spv_teeth_ > c_.spv_max_teeth || spv_ms_ > c_.spv_max_on_ms)) t |= TB_SPV_STUCK;
            open_ms_ = (our_spv_ && !in.harness_on) ? open_ms_ + 1 : 0;
            if (open_ms_ > c_.open_ms) t |= TB_SPV_OPEN;
            short_ms_ = (!our_spv_ && in.harness_on) ? short_ms_ + 1 : 0;
            if (short_ms_ > c_.short_ms) t |= TB_SPV_SHORT;
            if (starve_ >= c_.starve_count) t |= TB_STARVE;
        } else {
            open_ms_ = short_ms_ = 0;
        }
        // The heartbeat trip before the STM32 first runs is not latched: it is
        // just "not ready". Everything else latches.
        if (t & ~TB_HEARTBEAT) latched_ |= t;
        if ((t & TB_HEARTBEAT) && hb_seen_ && armed_once_) latched_ |= TB_HEARTBEAT;
        live_ = t;
        // Clear: engine stopped and the STM32 alive for 500 ms.
        bool alive = hb_seen_ && hb_age_ms_ <= c_.hb_timeout_ms;
        if (latched_ && rpm_ == 0 && ne_age_ms_ > 500 && alive) {
            if (++clear_ms_ > 500) { latched_ = TB_NONE; clear_ms_ = 0; }
        } else {
            clear_ms_ = 0;
        }
        // Arm after 500 ms of healthy heartbeat.
        healthy_ms_ = alive ? (healthy_ms_ < 0xFFFF ? healthy_ms_ + 1 : healthy_ms_) : 0;
        bool ok = latched_ == TB_NONE && !(t & TB_HEARTBEAT) && healthy_ms_ > 500;
        if (ok) armed_once_ = true;
        if (latched_) last_trip_ = latched_;
        safe_ok_ = ok;
        drv_inh_ = !(ok && in.run);
        return ok;
    }

    bool safe_ok() const { return safe_ok_; }
    bool drv_inh() const { return drv_inh_; }
    uint8_t trip() const { return latched_ | live_; }
    uint8_t last_trip() const { return last_trip_; }
    uint16_t rpm() const { return rpm_; }
    bool owns() const { return owns_; }

private:
    ConfigB c_;
    uint16_t hb_age_ms_ = 0xFFFF, ne_age_ms_ = 0xFFFF, rpm_ = 0, spv_ms_ = 0, own_ms_ = 0;
    uint16_t open_ms_ = 0, short_ms_ = 0, clear_ms_ = 0, healthy_ms_ = 0, win_sum_ = 0;
    uint8_t win_[10] = {0}, win_i_ = 0, win_fill_ = 0, bucket_ms_ = 0, ne_bucket_ = 0;
    uint8_t spv_teeth_ = 0, starve_ = 0;
    uint8_t latched_ = TB_NONE, live_ = TB_NONE, last_trip_ = 0;
    bool hb_seen_ = false, ne_seen_ = false, our_spv_ = false, stock_spv_ = false;
    bool ours_since_stock_ = false, owns_ = false, safe_ok_ = false, drv_inh_ = true, armed_once_ = false;
};

}  // namespace safety
