// Rev B hand-over, end to end on the host: pio test -e native -f test_ecu_revb
//
// The hard rule: the engine must never stall while driving. Every fault has
// to give SPV and TCV back to the stock ECU, and the stock ECU has to catch
// the engine. These tests drive the whole chain (plant, stock ECU, our
// STM32 logic, ATtiny supervisor, relays, drivers) and inject the faults.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <unity.h>

#include "sim/rig_b.h"

using namespace ecu;

void setUp() {}
void tearDown() {}

// Below this the 1KZ-TE is about to stall; a hand-back must never get near it.
static constexpr float STALL_RPM = 450;

static SimParams truck(float load_nm = 8) {
    SimParams p;
    p.load_nm = load_nm;   // torque converter drag in D at idle
    return p;
}

// Warm idle on the stock ECU long enough to learn and agree, then ask for takeover.
static RigB *driving_at_idle(SimParams p = truck()) {
    RigB *r = new RigB(p);
    r->start_engine();
    r->run(14);                     // stock idle learned (10 s), agreement built
    r->ours.set_mode(Mode::Takeover);
    r->run(4);
    return r;
}

// Steady light load: pedal held, an engine-dyno style load.
static RigB *driving_at_cruise(SimParams p = truck()) {
    RigB *r = new RigB(p);
    r->start_engine();
    r->run(4);
    r->s.pedal = 22; r->s.idl = false; r->s.va_v = 1.5f;
    r->sim.params().load_per_krpm = 45;   // road load: the engine settles at a steady rpm
    r->run(12);
    r->ours.set_mode(Mode::Takeover);
    r->run(4);
    return r;
}

static void report(const char *name, const RigB &r) {
    printf("  %-26s back %+6.1f ms  min %4.0f rpm  reasons %05lx  tiny %02x\n", name,
           r.t_back >= 0 ? (r.t_back - r.t_driving) * 1000 : -1.0, r.min_rpm, (unsigned long)r.handback_reasons,
           r.tiny_trips);
}

// ---------------------------------------------------------------- takeover

void test_shadow_learns_stock_idle_and_agrees() {
    RigB r(truck());
    r.start_engine();
    r.run(14);
    TEST_ASSERT_TRUE(r.both_stock());
    TEST_ASSERT_FLOAT_WITHIN(30, r.stock_cal.idle_rpm_warm, r.ours.stock().idle_rpm());
    TEST_ASSERT_TRUE(r.ours.learner().agrees(r.ours.cal_agree_segments));
    TEST_ASSERT_TRUE(r.ours.stock_live());
    TEST_ASSERT_FLOAT_WITHIN(1.5f, r.ours.commands().q, r.ours.stock().q());
}

void test_takeover_is_bumpless_at_idle() {
    RigB r(truck());
    r.start_engine();
    r.run(14);
    float before = r.sim.rpm();
    r.reset_minmax();
    r.ours.set_mode(Mode::Takeover);
    r.run(6);
    TEST_ASSERT_TRUE(r.both_ours());
    TEST_ASSERT_TRUE(r.ours.handover().state() == HoState::Driving);
    // Nobody in the cab should feel it.
    TEST_ASSERT_TRUE(r.min_rpm > before - 40);
    TEST_ASSERT_TRUE(r.max_rpm < before + 40);
    TEST_ASSERT_FLOAT_WITHIN(25, r.stock_cal.idle_rpm_warm, r.sim.rpm());
    TEST_ASSERT_EQUAL_UINT32(0, r.handback_reasons);
    TEST_ASSERT_EQUAL_UINT8(0, r.tiny_trips);
}

void test_takeover_waits_for_agreement() {
    RigB r(truck());
    for (auto &row : r.our_cal.q_driver.z)
        for (auto &z : row) z *= 1.6f;    // our map is far off the stock one
    r.our_cal.idle_q_trim_max = 2;        // so the governor can't hide it
    r.start_engine();
    r.ours.set_mode(Mode::Takeover);
    r.run(20);
    TEST_ASSERT_TRUE(r.both_stock());
    TEST_ASSERT_TRUE(r.ours.handover().not_ready_bits() & Handover::NR_AGREE);
}

void test_takeover_waits_for_run_switch_and_steady() {
    RigB r(truck());
    r.run_switch = false;
    r.start_engine();
    r.run(14);
    r.ours.set_mode(Mode::Takeover);
    r.run(3);
    TEST_ASSERT_TRUE(r.both_stock());
    TEST_ASSERT_TRUE(r.ours.handover().not_ready_bits() & Handover::NR_RUN);
    r.run_switch = true;
    r.run(4);
    TEST_ASSERT_TRUE(r.both_ours());
}

// Cruise, a bit more pedal, then lift off and coast to idle (the torque
// converter unloads the engine). Compared against the stock ECU alone doing
// the same: ours must be at least as good.
static float lift_off(RigB &r) {
    r.reset_minmax();
    r.s.pedal = 30; r.s.va_v = 1.8f;
    r.run(3);
    r.s.pedal = 0; r.s.idl = true; r.s.va_v = 0.8f;
    r.sim.params().load_per_krpm = 0;   // foot off: the converter slips, the road no longer drags the engine
    r.sim.params().load_nm = 8;
    r.run(6);
    return r.min_rpm;
}

void test_takeover_and_drive_at_cruise() {
    RigB *c = driving_at_cruise();
    c->ours.set_mode(Mode::Shadow);
    c->run(0.1f);
    TEST_ASSERT_TRUE(c->both_stock());
    float stock_min = lift_off(*c);
    delete c;

    RigB *r = driving_at_cruise();
    TEST_ASSERT_TRUE(r->both_ours());
    TEST_ASSERT_TRUE(r->sim.rpm() > 1000);
    float our_min = lift_off(*r);
    printf("  cruise lift-off: min %.0f rpm (stock alone %.0f), end %.0f rpm, %s, reasons %lx\n", our_min, stock_min,
           r->sim.rpm(), r->both_ours() ? "ours" : "stock", (unsigned long)r->handback_reasons);
    TEST_ASSERT_TRUE(our_min > STALL_RPM);
    TEST_ASSERT_TRUE(our_min > stock_min - 30);
    TEST_ASSERT_FLOAT_WITHIN(40, r->stock_cal.idle_rpm_warm, r->sim.rpm());
    TEST_ASSERT_TRUE(r->both_ours());   // a normal lift-off is not a reason to hand back
    delete r;
}

void test_long_takeover_hands_back_smoothly() {
    // A minute on our ECU at idle, then give it back: the stock ECU's own
    // governor has been running blind all that time and must not lurch.
    RigB *r = driving_at_idle();
    TEST_ASSERT_TRUE(r->both_ours());
    r->run(60);
    TEST_ASSERT_TRUE(r->both_ours());
    float rpm = r->sim.rpm();
    r->reset_minmax();
    r->run_switch = false;
    r->run(3);
    TEST_ASSERT_TRUE(r->both_stock());
    TEST_ASSERT_TRUE(r->min_rpm > rpm - 60);
    TEST_ASSERT_TRUE(r->max_rpm < rpm + 60);
    delete r;
}

void test_our_idle_target_follows_stock() {
    // Someone sets our idle to 850. While we drive we still idle where the
    // stock ECU idles, so its governor stays centred for a hand-back.
    RigB r(truck());
    r.our_cal.idle_rpm_warm = 850;
    r.start_engine();
    r.run(20);
    r.ours.set_mode(Mode::Takeover);
    r.run(8);
    printf("  idle follow: wait %lx state %d\n", (unsigned long)r.ours.handover().not_ready_bits(), (int)r.ours.handover().state());
    TEST_ASSERT_TRUE(r.both_ours());
    TEST_ASSERT_FLOAT_WITHIN(30, r.stock_cal.idle_rpm_warm, r.sim.rpm());
}

// ---------------------------------------------------------------- faults
// Each one: drive at the operating point, break something, and require
// (1) both valves back on the stock ECU quickly, (2) the engine never near a
// stall, (3) it still running on the stock ECU afterwards.

typedef void (*Breaker)(RigB &);
struct Fault {
    const char *name;
    Breaker brk;
    float max_back_ms;   // hand-back must complete within this
    bool idle_may_hold;  // at idle our governor hides it and the engine is fine: staying is allowed
};

static void f_hang_off(RigB &r) { r.f.stm32_hang = true; }
static void f_hang_on(RigB &r) {
    // Hang with the SPV command stuck on: wait for an injection to start.
    for (int i = 0; i < 200 && !r.sim.injecting(); i++) r.run(0.001f);
    r.f.stm32_hang = true;
}
static void f_ne_lost(RigB &r) { r.f.ne_lost = true; }
static void f_ne_noise(RigB &r) { r.f.ne_noise = true; }
static void f_tdc_lost(RigB &r) { r.f.tdc_lost = true; }
static void f_spv_open(RigB &r) { r.f.spv_driver_open = true; }
static void f_spv_short(RigB &r) { r.f.spv_driver_short = true; }
static void f_tcv_open(RigB &r) { r.f.tcv_driver_open = true; }
static void f_run_off(RigB &r) { r.run_switch = false; }
static void f_user(RigB &r) { r.ours.set_mode(Mode::Shadow); }
static void f_map_dead(RigB &r) { r.s.map_v = 0; }
static void f_pedal_bad(RigB &r) { r.s.va_v = 4.95f; }
static void f_lean_map(RigB &r) {
    for (auto &row : r.our_cal.q_driver.z) for (auto &z : row) z *= 0.5f;
    for (auto &row : r.our_cal.spill.z) for (auto &z : row) z *= 1.5f;   // and our spill model reads high
}
static void f_rich_map(RigB &r) {
    for (auto &row : r.our_cal.spill.z) for (auto &z : row) z *= 0.6f;   // we think we inject less than we do
}
static void f_starter(RigB &r) { r.s.starter = true; }
static void f_brownout(RigB &r) { r.s.vbatt = 8.8f; }
static void f_load_hit(RigB &r) { r.sim.params().load_nm += 20; }   // A/C compressor + power steering at full lock

static const Fault FAULTS[] = {
    {"STM32 hang, SPV off", f_hang_off, 60},
    {"STM32 hang, SPV stuck on", f_hang_on, 60},
    {"NE comparator dead", f_ne_lost, 60},
    {"NE noise", f_ne_noise, 20},
    {"TDC comparator dead", f_tdc_lost, 800},
    {"SPV driver open", f_spv_open, 60},      // seen at our next injection (one segment at idle is 43 ms)
    {"SPV driver shorted", f_spv_short, 60},
    {"TCV driver open", f_tcv_open, 40},
    {"RUN switch off", f_run_off, 10},
    {"app: back to shadow", f_user, 10},
    {"MAP sensor dead", f_map_dead, 10},
    {"pedal sensor out of range", f_pedal_bad, 10},
    {"our map 50% lean", f_lean_map, 1500},
    {"our spill model 40% off", f_rich_map, 1500, true},
    {"starter pressed", f_starter, 10},
    {"battery 8.8 V", f_brownout, 10},
};
static const int NFAULTS = sizeof FAULTS / sizeof FAULTS[0];

static void check_fault(RigB *r, const Fault &fl, bool at_idle) {
    char msg[96];
    snprintf(msg, sizeof msg, "%s (%s)", fl.name, at_idle ? "idle" : "cruise");
    TEST_ASSERT_TRUE_MESSAGE(r->both_ours(), msg);
    r->reset_minmax();
    fl.brk(*r);
    double t0 = r->t_s;
    r->t_driving = t0;   // measure the hand-back from the fault
    r->t_back = r->both_stock() ? t0 : -1;
    r->run(4);
    if (fl.brk == f_starter) r->s.starter = false;
    r->run(2);
    report(msg, *r);
    TEST_ASSERT_TRUE_MESSAGE(r->min_rpm > STALL_RPM, msg);
    if (at_idle && fl.idle_may_hold && r->both_ours()) {
        TEST_ASSERT_FLOAT_WITHIN_MESSAGE(40, r->stock_cal.idle_rpm_warm, r->sim.rpm(), msg);
        return;
    }
    TEST_ASSERT_TRUE_MESSAGE(r->both_stock(), msg);
    TEST_ASSERT_TRUE_MESSAGE(r->t_back >= 0, msg);
    TEST_ASSERT_TRUE_MESSAGE((r->t_back - t0) * 1000 <= fl.max_back_ms, msg);
    TEST_ASSERT_TRUE_MESSAGE(r->min_rpm > STALL_RPM, msg);
    TEST_ASSERT_TRUE_MESSAGE(r->sim.rpm() > 600, msg);   // still running, on the stock ECU
}

void test_every_fault_hands_back_at_idle() {
    for (int i = 0; i < NFAULTS; i++) {
        RigB *r = driving_at_idle();
        check_fault(r, FAULTS[i], true);
        delete r;
    }
}

void test_every_fault_hands_back_at_cruise() {
    for (int i = 0; i < NFAULTS; i++) {
        RigB *r = driving_at_cruise();
        check_fault(r, FAULTS[i], false);
        delete r;
    }
}

void test_load_hit_at_idle_never_stalls() {
    // Not a fault, but the classic stall: a sudden load at idle. Our governor
    // may hold it, or hand back; either way it must not stall. First the
    // control: the stock ECU on its own holds this load.
    RigB c(truck());
    c.start_engine();
    c.run(5);
    c.reset_minmax();
    f_load_hit(c);
    c.run(5);
    printf("  load hit, stock ECU alone: min %.0f rpm\n", c.min_rpm);
    TEST_ASSERT_TRUE(c.min_rpm > STALL_RPM);
    RigB *r = driving_at_idle();
    r->reset_minmax();
    f_load_hit(*r);
    r->run(5);
    printf("  load hit at idle: min %.0f rpm, %s\n", r->min_rpm, r->both_ours() ? "still ours" : "handed back");
    TEST_ASSERT_TRUE(r->min_rpm > STALL_RPM);
    TEST_ASSERT_TRUE(r->sim.rpm() > 600);
    delete r;
}

void test_handbacks_latch_until_engine_stops() {
    RigB *r = driving_at_idle();
    r->f.spv_driver_open = true;
    r->run(1);
    TEST_ASSERT_TRUE(r->both_stock());
    r->f.spv_driver_open = false;      // fault clears by itself...
    r->ours.set_mode(Mode::Takeover);  // ...and the app asks again
    r->run(8);
    TEST_ASSERT_TRUE(r->both_stock()); // still the stock ECU for the rest of this drive
    TEST_ASSERT_TRUE(r->ours.handover().state() == HoState::Locked);
    delete r;
}

void test_run_switch_handback_can_retake() {
    RigB *r = driving_at_idle();
    r->run_switch = false;
    r->run(1);
    TEST_ASSERT_TRUE(r->both_stock());
    r->run_switch = true;
    r->ours.set_mode(Mode::Takeover);
    r->run(5);
    TEST_ASSERT_TRUE(r->both_ours());
    delete r;
}

// Random faults at random moments and operating points.
void test_fuzz_faults() {
    srand(1234);
    int worst_i = -1;
    float worst = 1e9f;
    for (int n = 0; n < 24; n++) {
        bool idle = rand() & 1;
        RigB *r = idle ? driving_at_idle() : driving_at_cruise();
        r->run(0.001f * (rand() % 400));
        const Fault &fl = FAULTS[rand() % NFAULTS];
        if (!r->both_ours()) { delete r; continue; }
        r->reset_minmax();
        fl.brk(*r);
        r->run(4);
        r->s.starter = false;
        r->run(2);
        if (r->min_rpm < worst) { worst = r->min_rpm; worst_i = n; }
        char msg[96];
        snprintf(msg, sizeof msg, "fuzz %d: %s (%s)", n, fl.name, idle ? "idle" : "cruise");
        if (!(idle && fl.idle_may_hold)) TEST_ASSERT_TRUE_MESSAGE(r->both_stock(), msg);
        TEST_ASSERT_TRUE_MESSAGE(r->min_rpm > STALL_RPM, msg);
        delete r;
    }
    printf("  fuzz: lowest rpm %.0f (run %d)\n", worst, worst_i);
}

// ---------------------------------------------------------------- supervisor alone

static void tk(safety::SupervisorB &s, int ms, safety::TickInB in, int ne_every_ms = 0, bool hb = true) {
    for (int i = 0; i < ms; i++) {
        if (hb && i % 2 == 0) s.hb_edge();
        if (ne_every_ms && i % ne_every_ms == 0) { s.ne_edge(); s.ne_edge(); }
        s.tick(in);
    }
}

void test_supervisor_b_arms_and_inhibits() {
    safety::SupervisorB s;
    safety::TickInB in{true, false, false};
    TEST_ASSERT_FALSE(s.safe_ok());
    TEST_ASSERT_TRUE(s.drv_inh());
    tk(s, 600, in);
    TEST_ASSERT_TRUE(s.safe_ok());
    TEST_ASSERT_FALSE(s.drv_inh());
    in.run = false;
    tk(s, 1, in);
    TEST_ASSERT_TRUE(s.drv_inh());   // RUN off: our drivers blocked too
}

void test_supervisor_b_stall_check_only_when_owning() {
    safety::SupervisorB s;
    safety::TickInB in{true, false, false};
    // 26 NE teeth per crank turn: 2 teeth every 6 ms = 770 rpm, every 12 ms = 385 rpm.
    tk(s, 600, in, 6);
    tk(s, 300, in, 12);         // 385 rpm while the stock ECU drives: not ours to judge
    TEST_ASSERT_TRUE(s.safe_ok());
    tk(s, 200, in, 6);          // back up to 770 rpm
    in.take_fuel = true;
    tk(s, 200, in, 6);          // 770 rpm, we own it
    TEST_ASSERT_TRUE(s.safe_ok());
    TEST_ASSERT_TRUE(s.owns());
    tk(s, 300, in, 12);         // falling to 385 rpm on our fuel
    TEST_ASSERT_FALSE(s.safe_ok());
    TEST_ASSERT_TRUE(s.trip() & safety::TB_STALL);
    TEST_ASSERT_TRUE(s.drv_inh());
}

void test_supervisor_b_starve_and_open() {
    safety::SupervisorB s;
    safety::TickInB in{true, true, false};
    tk(s, 600, in, 3);
    TEST_ASSERT_TRUE(s.owns());
    for (int k = 0; k < 8; k++) {   // the stock ECU injects, we send nothing
        s.stock_spv(true); tk(s, 2, in, 0); s.stock_spv(false); tk(s, 8, in, 0);
        s.ne_edge();
    }
    TEST_ASSERT_TRUE(s.trip() & safety::TB_STARVE);

    safety::SupervisorB t;
    tk(t, 600, in, 3);
    t.our_spv(true);
    tk(t, 5, in, 3);                // commanded on, harness never energized
    TEST_ASSERT_TRUE(t.trip() & safety::TB_SPV_OPEN);
}

void test_supervisor_b_latches_until_stopped() {
    safety::SupervisorB s;
    safety::TickInB in{true, true, false};
    tk(s, 600, in, 3);
    tk(s, 60, in, 3, false);        // heartbeat stops
    TEST_ASSERT_FALSE(s.safe_ok());
    tk(s, 2000, in, 3);             // STM32 back, engine still turning
    TEST_ASSERT_FALSE(s.safe_ok());
    in.take_fuel = false;           // the STM32 never asks for the relays with the engine stopped
    tk(s, 1600, in, 0);             // engine stopped
    TEST_ASSERT_TRUE(s.safe_ok());
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_supervisor_b_arms_and_inhibits);
    RUN_TEST(test_supervisor_b_stall_check_only_when_owning);
    RUN_TEST(test_supervisor_b_starve_and_open);
    RUN_TEST(test_supervisor_b_latches_until_stopped);
    RUN_TEST(test_shadow_learns_stock_idle_and_agrees);
    RUN_TEST(test_takeover_is_bumpless_at_idle);
    RUN_TEST(test_takeover_waits_for_agreement);
    RUN_TEST(test_takeover_waits_for_run_switch_and_steady);
    RUN_TEST(test_takeover_and_drive_at_cruise);
    RUN_TEST(test_long_takeover_hands_back_smoothly);
    RUN_TEST(test_our_idle_target_follows_stock);
    RUN_TEST(test_every_fault_hands_back_at_idle);
    RUN_TEST(test_every_fault_hands_back_at_cruise);
    RUN_TEST(test_load_hit_at_idle_never_stalls);
    RUN_TEST(test_handbacks_latch_until_engine_stops);
    RUN_TEST(test_run_switch_handback_can_retake);
    RUN_TEST(test_fuzz_faults);
    return UNITY_END();
}
