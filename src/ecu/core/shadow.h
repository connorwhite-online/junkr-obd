// Shadow mode: the stock ECU drives the engine, and this board watches.
//
// The stock SPV and TCV outputs reach us through the tails (S_SPV, S_TCV,
// via the LM2903 edge comparators). For every segment we record where the
// stock ECU opened the SPV (NE angle), what TCV duty it ran and the advance
// we measured, binned by rpm and pedal. That gives two things:
//  1. a stock-equivalent base map, learned by observation, so takeover
//     starts from "exactly what Toyota did" instead of a guess;
//  2. a live comparison of our own plan against the stock one, which has to
//     agree for a long run before takeover is unlocked.
#pragma once
#include <math.h>
#include <stdint.h>
#include "calib.h"

namespace ecu {

class ShadowLearner {
public:
    static constexpr int NX = 6, NY = 6;   // same axes as Calibration::q_driver

    explicit ShadowLearner(const Calibration &c) : c_(c) {}

    // One stock injection observed: SPV opened at `stock_open_deg`.
    void observe(float rpm, float pedal, float stock_open_deg, float stock_tcv_duty, float measured_adv,
                 float our_open_deg) {
        int i = nearest(c_.q_driver.x, NX, pedal), j = nearest(c_.q_driver.y, NY, rpm);
        Cell &k = cell_[j][i];
        k.n++;
        float w = k.n < 50 ? 1.0f / k.n : 0.02f;   // mean, then slow EWMA
        k.open_deg += w * (stock_open_deg - k.open_deg);
        k.tcv += w * (stock_tcv_duty - k.tcv);
        k.adv += w * (measured_adv - k.adv);
        float d = our_open_deg - stock_open_deg;
        k.err += w * (d - k.err);
        n_total_++;
        if (fabsf(d) < tol_deg_) agree_run_++; else agree_run_ = 0;
    }

    // Takeover is offered only after this many consecutive agreeing segments.
    bool agrees(uint32_t needed = 20000) const { return agree_run_ >= needed; }
    uint32_t agree_run() const { return agree_run_; }
    uint32_t samples(int j, int i) const { return cell_[j][i].n; }
    float stock_open_deg(int j, int i) const { return cell_[j][i].open_deg; }
    float stock_adv(int j, int i) const { return cell_[j][i].adv; }

    // Write the learned map into a calibration: Q for each (pedal, rpm) cell
    // is what our spill model says the stock spill angle delivers. Cells with
    // too few samples keep their old value. Returns the cells written.
    int export_to(Calibration &out, uint32_t min_samples = 30) const {
        int written = 0;
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                const Cell &k = cell_[j][i];
                if (k.n < min_samples) continue;
                out.q_driver.z[j][i] = c_.spill.at(k.open_deg, c_.q_driver.y[j]);
                written++;
            }
        return written;
    }

private:
    struct Cell { uint32_t n = 0; float open_deg = 0, tcv = 0, adv = 0, err = 0; };
    static int nearest(const float *ax, int n, float v) {
        int best = 0;
        for (int i = 1; i < n; i++)
            if (fabsf(ax[i] - v) < fabsf(ax[best] - v)) best = i;
        return best;
    }
    const Calibration &c_;
    Cell cell_[NY][NX];
    uint32_t n_total_ = 0, agree_run_ = 0;
    float tol_deg_ = 1.5f;
};

// The stock ECU's live command, in shadow mode and while we drive (rev B
// keeps its outputs on a 2k2 pull-up, so its SPV and TCV edges stay visible).
// Gives the fuel quantity it is asking for right now (through our own spill
// model, so it compares like for like with our Q), whether it is alive, and
// the idle speed it holds.
class StockWatch {
public:
    // The stock SPV command released (end of injection) at valve angle `deg`.
    void on_open(float q, uint32_t t_us) {
        q_ = q;
        last_us_ = t_us;
        seen_ = true;
        seen_seg_ = true;
        n_++;
    }
    // Tooth 0 of every segment: no stock injection in the last one means it
    // is cutting fuel (overrun) or dead; either way it asks for zero.
    void on_segment() {
        if (!seen_seg_) q_ = 0;
        seen_seg_ = false;
    }
    void set_tcv_duty(float d) { tcv_ = d; }
    // Alive: an injection seen recently, or high rpm where overrun cut is normal.
    bool live(uint32_t now_us, float rpm) const {
        return seen_ && ((now_us - last_us_) < 300000 || rpm > 1500);
    }
    // Stock idle speed, learned while it drives a warm, steady idle.
    void learn_idle(float rpm, bool idle_steady, float dt) {
        if (!idle_steady) return;
        idle_s_ += dt;
        if (idle_s_ < 3) return;
        idle_rpm_ = idle_rpm_ > 0 ? idle_rpm_ + 0.002f * (rpm - idle_rpm_) : rpm;
    }
    float q() const { return q_; }
    float tcv_duty() const { return tcv_; }
    float idle_rpm() const { return idle_s_ >= 10 ? idle_rpm_ : 0; }
    uint32_t count() const { return n_; }

private:
    float q_ = 0, tcv_ = 0, idle_rpm_ = 0, idle_s_ = 0;
    uint32_t last_us_ = 0, n_ = 0;
    bool seen_ = false, seen_seg_ = false;
};

}  // namespace ecu
