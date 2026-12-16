// JUNKR Key start logic on the host: pio test -e native -f test_fob
//
// A small truck model (latching IG relays behind the hardware gate, glow
// timer, starter, engine, key switch) runs the real StartLogic. The hard
// rule is checked everywhere: the engine never stops while the truck moves,
// unless the driver held START/STOP for 3 seconds.
#include <stdlib.h>
#include <unity.h>

#include "fob/start_logic.h"

using namespace fob;

void setUp() {}
void tearDown() {}

static constexpr uint32_t DT = 10;  // ms per tick

static Config push() { Config c; c.push_start = true; return c; }

struct Truck {
    // Physical state.
    bool ig_latched = false;  // the bistable relays
    bool key_on = false, key_st = false, key_in = false;
    bool running = false;
    float speed = 0;
    bool in_park = true, brake = false, hood = false, fob_inside = false, button = false;
    uint32_t glow_ms = 0;          // how long IG has been on
    uint32_t glow_needed = 6000;   // cold morning
    uint32_t crank_ms = 0, crank_needed = 1500;
    bool will_start = true;
    int crank_events = 0;
    bool was_st = false;
    bool cranked_running = false;
    bool park_brake = true;
    // Engine immobiliser: fuel only after the transponder computer has seen a chip
    // (the key's, or the box's spare through the bypass loop) since IG came on.
    bool immo_fitted = true, immo_ok = false;
    bool bypass_with_key = false, bypass_in_run = false;
    // Bookkeeping for the hard rule.
    uint32_t held_ms = 0;
    bool stopped_on_the_move = false;
    bool reset_blocked_by_gate = false;

    StartLogic logic;
    HwGate gate;
    Outputs out;

    explicit Truck(Config c = push()) : logic(c) { logic.boot(inputs(Cmd::NONE)); }

    bool ig() const { return ig_latched || key_on; }
    bool glow_lamp() const { return ig() && glow_ms < glow_needed; }

    Inputs inputs(Cmd cmd) const {
        Inputs in;
        in.engine_running = running;
        in.speed_kmh = speed;
        in.in_park = in_park;
        in.park_brake = park_brake;
        in.brake = brake;
        in.hood_open = hood;
        in.glow_lamp = glow_lamp();
        in.key_in = key_in;
        in.fob_inside = fob_inside;
        in.button = button;
        in.cmd = cmd;
        return in;
    }

    void step(Cmd cmd = Cmd::NONE) {
        out = logic.tick(inputs(cmd), DT);
        held_ms = button ? held_ms + DT : 0;
        bool allow = gate.allow_reset(speed, button, DT);
        if (out.ig) ig_latched = true;
        else if (ig_latched) {
            if (allow) ig_latched = false;
            else reset_blocked_by_gate = true;
        }
        glow_ms = ig() ? glow_ms + DT : 0;
        if (!ig()) immo_ok = false;
        else if (key_in || out.imm_bypass) immo_ok = true;
        if (out.imm_bypass && key_in) bypass_with_key = true;
        if (out.imm_bypass && logic.state() == State::RUN) bypass_in_run = true;
        bool st = out.st || (key_st && !out.key_st_block);
        if (st && !was_st) crank_events++;
        was_st = st;
        if (st && running) cranked_running = true;
        if (st && ig() && !running) {
            crank_ms += DT;
            if (will_start && crank_ms >= crank_needed && (immo_ok || !immo_fitted)) running = true;
        } else if (!st) crank_ms = 0;
        bool was_running = running;
        if (!ig()) running = false;
        if (was_running && !running && speed > 0.5f && held_ms < 3000) stopped_on_the_move = true;
    }

    void run(uint32_t ms, Cmd first = Cmd::NONE) {
        step(first);
        for (uint32_t t = DT; t < ms; t += DT) step();
    }
};

// ---- remote start ----------------------------------------------------------

static void test_remote_start_waits_for_glow_then_cranks() {
    Truck t;
    t.step(Cmd::REMOTE_START);
    TEST_ASSERT_EQUAL(State::PREHEAT, t.logic.state());
    t.run(5000);
    TEST_ASSERT_EQUAL_MESSAGE(0, t.crank_events, "cranked with the glow lamp still on");
    t.run(4000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_EQUAL(State::REMOTE_RUN, t.logic.state());
    TEST_ASSERT_EQUAL(1, t.crank_events);
    TEST_ASSERT_FALSE(t.out.acc);  // blower/radio stay off while nobody is inside
}

static void test_remote_start_refused() {
    Truck a; a.hood = true; a.run(20000, Cmd::REMOTE_START);
    TEST_ASSERT_FALSE(a.running); TEST_ASSERT_FALSE(a.ig_latched);
    Truck b; b.in_park = false; b.run(20000, Cmd::REMOTE_START);
    TEST_ASSERT_FALSE(b.running); TEST_ASSERT_FALSE(b.ig_latched);
    Truck c; c.brake = true; c.run(20000, Cmd::REMOTE_START);
    TEST_ASSERT_FALSE(c.running); TEST_ASSERT_FALSE(c.ig_latched);
}

static void test_remote_start_gives_up_after_three_tries() {
    Truck t; t.will_start = false;
    t.run(120000, Cmd::REMOTE_START);
    TEST_ASSERT_EQUAL(3, t.crank_events);
    TEST_ASSERT_EQUAL(State::OFF, t.logic.state());
    TEST_ASSERT_FALSE(t.ig_latched);
    TEST_ASSERT_TRUE(t.out.fault);
}

static void test_hood_opened_mid_crank_stops_everything() {
    Truck t; t.crank_needed = 3000;
    t.run(7000, Cmd::REMOTE_START);   // into the crank
    TEST_ASSERT_EQUAL(State::CRANK, t.logic.state());
    t.hood = true; t.run(200);
    TEST_ASSERT_FALSE(t.out.st); TEST_ASSERT_FALSE(t.ig_latched);
}

static void test_remote_run_times_out() {
    Truck t; t.run(10000, Cmd::REMOTE_START);
    TEST_ASSERT_TRUE(t.running);
    t.run(15u * 60u * 1000u);
    TEST_ASSERT_FALSE(t.running);
    TEST_ASSERT_EQUAL(State::OFF, t.logic.state());
}

static void test_brake_without_fob_kills_remote_run() {
    Truck t; t.run(10000, Cmd::REMOTE_START);
    t.brake = true; t.run(100);   // someone broke in and is trying to drive off
    TEST_ASSERT_FALSE(t.running);
}

static void test_remote_stop() {
    Truck t; t.run(10000, Cmd::REMOTE_START);
    t.run(100, Cmd::REMOTE_STOP);
    TEST_ASSERT_FALSE(t.running);
}

// ---- getting in and driving ------------------------------------------------

static void test_take_over_with_fob_then_drive_without_it() {
    Truck t; t.run(10000, Cmd::REMOTE_START);
    t.fob_inside = true; t.brake = true; t.run(200);
    TEST_ASSERT_EQUAL(State::RUN, t.logic.state());
    t.in_park = false; t.brake = false; t.speed = 60;
    t.fob_inside = false;      // fob battery dies, or it fell out the window
    t.run(60000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_TRUE(t.out.warn_no_fob);
    TEST_ASSERT_FALSE(t.stopped_on_the_move);
}

static void test_take_over_with_key_then_key_out_stops() {
    Truck t; t.run(10000, Cmd::REMOTE_START);
    t.key_in = true; t.key_on = true; t.brake = true; t.run(200);
    TEST_ASSERT_EQUAL(State::RUN, t.logic.state());
    t.in_park = false; t.brake = false; t.speed = 50; t.run(30000);
    t.speed = 0; t.in_park = true; t.run(3000);
    t.key_on = false; t.run(500);
    TEST_ASSERT_TRUE(t.running);   // latch still holds until the key comes out
    t.key_in = false; t.run(500);
    TEST_ASSERT_FALSE(t.running);
}

static void test_push_to_start() {
    Truck t; t.fob_inside = true; t.brake = true;
    t.button = true; t.step(); t.button = false;
    t.run(10000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_EQUAL(State::RUN, t.logic.state());
    TEST_ASSERT_TRUE(t.out.acc);
}

static void test_push_to_start_needs_fob_and_brake() {
    Truck a; a.brake = true; a.button = true; a.step(); a.button = false; a.run(10000);
    TEST_ASSERT_FALSE(a.running); TEST_ASSERT_FALSE(a.ig_latched);
    Truck b; b.fob_inside = true;   // no brake: ACC, IG ON, OFF
    b.button = true; b.step(); b.button = false; b.step();
    TEST_ASSERT_EQUAL(State::ACC, b.logic.state());
    b.button = true; b.step(); b.button = false; b.step();
    TEST_ASSERT_EQUAL(State::IG_ON, b.logic.state()); TEST_ASSERT_TRUE(b.ig_latched);
    b.button = true; b.step(); b.button = false; b.run(2500);
    TEST_ASSERT_EQUAL(State::OFF, b.logic.state()); TEST_ASSERT_FALSE(b.ig_latched);
    TEST_ASSERT_FALSE(b.running);
}

static void test_releasing_brake_during_preheat_cancels_crank() {
    Truck t; t.fob_inside = true; t.brake = true;
    t.button = true; t.step(); t.button = false;
    t.run(2000); t.brake = false; t.run(10000);
    TEST_ASSERT_EQUAL(0, t.crank_events);
    TEST_ASSERT_EQUAL(State::IG_ON, t.logic.state());
}

static Truck *driving() {
    Truck *t = new Truck(); t->fob_inside = true; t->brake = true;
    t->button = true; t->step(); t->button = false; t->run(10000);
    t->brake = false; t->in_park = false; t->speed = 80; t->run(1000);
    return t;
}

static void test_stop_button_ignored_on_the_move() {
    Truck *t = driving();
    for (int i = 0; i < 20; i++) { t->button = true; t->run(500); t->button = false; t->run(500); }
    TEST_ASSERT_TRUE(t->running);
    TEST_ASSERT_FALSE(t->stopped_on_the_move);
    delete t;
}

static void test_emergency_hold_stops_on_the_move() {
    Truck *t = driving();
    t->button = true; t->run(3100); t->button = false; t->run(100);
    TEST_ASSERT_FALSE(t->running);
    TEST_ASSERT_FALSE(t->stopped_on_the_move);   // it was the deliberate 3 s hold
    delete t;
}

static void test_stop_button_when_stopped() {
    Truck *t = driving();
    t->speed = 0; t->brake = true; t->run(3000);
    t->button = true; t->step(); t->button = false; t->run(100);
    TEST_ASSERT_FALSE(t->running);
    delete t;
}

static void test_box_reset_while_driving_keeps_engine() {
    Truck *t = driving();
    t->logic = StartLogic(push());           // watchdog reset / brown-out
    t->logic.boot(t->inputs(Cmd::NONE));
    t->fob_inside = false; t->run(60000);
    TEST_ASSERT_TRUE(t->running);
    TEST_ASSERT_EQUAL(State::RUN, t->logic.state());
    delete t;
}

static void test_stall_at_standstill_keeps_ignition() {
    Truck *t = driving();
    t->speed = 0; t->run(3000);
    t->running = false; t->run(100);      // stalled at the lights
    TEST_ASSERT_EQUAL(State::IG_ON, t->logic.state());
    TEST_ASSERT_TRUE(t->ig_latched);      // gauges, steering, brake lights stay alive
    t->in_park = true; t->brake = true; t->button = true; t->step(); t->button = false; t->run(10000);
    TEST_ASSERT_TRUE(t->running);
    delete t;
}

// ---- stock key + immobiliser ----------------------------------------------

static void test_key_cannot_crank_without_fob() {
    Truck t; t.key_in = true; t.key_on = true; t.run(8000);
    t.key_st = true; t.run(3000);
    TEST_ASSERT_FALSE(t.running);
}

static void test_key_cranks_with_fob_and_stays_stock() {
    Truck t; t.fob_inside = true; t.key_in = true; t.key_on = true; t.run(8000);
    t.key_st = true; t.run(3000); t.key_st = false; t.run(1000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_FALSE(t.ig_latched);     // our relays stayed out of it
    t.key_on = false; t.run(100);
    TEST_ASSERT_FALSE(t.running);        // key off = engine off, as stock
}

// Remote start only (Connor's choice): the key is the handover.
static void test_key_only_handover() {
    Truck a{Config()}; a.run(10000, Cmd::REMOTE_START);
    TEST_ASSERT_TRUE(a.running);
    a.fob_inside = true; a.brake = true; a.run(200);   // fob but no key: column still locked
    TEST_ASSERT_FALSE(a.running);
    Truck b{Config()}; b.run(10000, Cmd::REMOTE_START);
    b.key_in = true; b.run(1000); b.key_on = true; b.run(1000);   // key in, turned to ON: still running
    TEST_ASSERT_TRUE(b.running);
    TEST_ASSERT_EQUAL(State::REMOTE_RUN, b.logic.state());
    b.brake = true; b.run(200);
    TEST_ASSERT_EQUAL(State::RUN, b.logic.state());
    b.in_park = false; b.brake = false; b.speed = 40; b.run(20000);
    TEST_ASSERT_TRUE(b.running);
    Truck c{Config()}; c.run(10000, Cmd::REMOTE_START);
    c.in_park = false; c.run(200);                        // shifted without key or brake
    TEST_ASSERT_FALSE(c.running);
}

// ---- dangers ------------------------------------------------------------------

static void test_starter_never_hits_a_running_engine() {
    Truck a{Config()}; a.run(10000, Cmd::REMOTE_START);
    TEST_ASSERT_TRUE(a.running);
    for (int i = 0; i < 5; i++) a.run(2000, Cmd::REMOTE_START);   // impatient re-presses
    a.fob_inside = true;                                            // immobiliser happy
    a.key_in = true; a.key_on = true; a.run(500);
    a.key_st = true; a.run(1000); a.key_st = false;                 // key twisted to START too
    TEST_ASSERT_FALSE(a.cranked_running);
    TEST_ASSERT_EQUAL(1, a.crank_events);
    // Engine catches a moment after a crank timed out, during the rest.
    Truck b{Config()}; b.will_start = false;
    b.step(Cmd::REMOTE_START);
    while (b.logic.state() != State::REST) b.step();
    b.running = true;                                               // it fired on its own
    b.run(20000);
    TEST_ASSERT_FALSE(b.cranked_running);
    TEST_ASSERT_EQUAL(State::REMOTE_RUN, b.logic.state());
}

static void test_no_remote_start_without_hand_brake() {
    Truck t{Config()}; t.park_brake = false; t.run(20000, Cmd::REMOTE_START);
    TEST_ASSERT_FALSE(t.running); TEST_ASSERT_FALSE(t.ig_latched);
}

static void test_box_reset_during_remote_run_still_times_out() {
    Truck t{Config()}; t.run(10000, Cmd::REMOTE_START);
    t.run(60000);
    t.logic = StartLogic(); t.logic.boot(t.inputs(Cmd::NONE));
    TEST_ASSERT_EQUAL(State::REMOTE_RUN, t.logic.state());
    t.run(15u * 60u * 1000u + 1000);
    TEST_ASSERT_FALSE(t.running);
}

static void test_push_start_off_by_default() {
    Truck t{Config()}; t.fob_inside = true; t.brake = true;
    t.button = true; t.step(); t.button = false; t.run(10000);
    TEST_ASSERT_FALSE(t.running); TEST_ASSERT_FALSE(t.ig_latched);
    t.brake = false; t.run(100, Cmd::REMOTE_START); t.run(10000);
    TEST_ASSERT_TRUE(t.running);   // remote start still works
}

static void test_immobiliser_off_is_pure_stock() {
    Config c = push(); c.immobiliser = false;
    Truck t(c); t.key_in = true; t.key_on = true; t.run(8000);
    t.key_st = true; t.run(3000);
    TEST_ASSERT_TRUE(t.running);
}

// ---- engine immobiliser -------------------------------------------------------

static void test_imm_bypass_only_while_starting() {
    Truck t{Config()};
    t.step(Cmd::REMOTE_START);
    TEST_ASSERT_TRUE(t.out.imm_bypass);                    // preheat: IG on, spare chip there
    t.run(10000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_EQUAL(State::REMOTE_RUN, t.logic.state());
    t.run(6000);
    TEST_ASSERT_FALSE_MESSAGE(t.out.imm_bypass, "spare chip still in the loop after the start");
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_FALSE(t.bypass_with_key);
}

static void test_imm_bypass_off_when_the_key_goes_in() {
    Truck t{Config()}; t.run(8000, Cmd::REMOTE_START);
    t.key_in = true; t.step();
    TEST_ASSERT_FALSE(t.out.imm_bypass);
    t.key_on = true; t.brake = true; t.run(500);
    TEST_ASSERT_EQUAL(State::RUN, t.logic.state());
    t.run(10000);
    TEST_ASSERT_TRUE(t.running);
    TEST_ASSERT_FALSE(t.bypass_in_run);
}

static void test_no_start_without_bypass_when_immobilised() {
    Config c; c.imm_bypass = false;
    Truck t(c); t.run(60000, Cmd::REMOTE_START);
    TEST_ASSERT_FALSE(t.running);                         // what the bypass is for
    TEST_ASSERT_TRUE(t.out.fault);
}

// ---- locks -------------------------------------------------------------------

static void test_lock_pulse_once() {
    Truck t;
    int on = 0;
    t.step(Cmd::LOCK); if (t.out.lock_pulse) on++;
    for (int i = 0; i < 200; i++) { t.step(i < 5 ? Cmd::LOCK : Cmd::NONE); if (t.out.lock_pulse) on++; }
    TEST_ASSERT_INT_WITHIN(2, 400 / DT, on);
    TEST_ASSERT_FALSE(t.out.unlock_pulse);
}

// ---- fuzz: the hard rule -----------------------------------------------------

static void test_fuzz_never_stalls_on_the_move() {
    srand(1234);
    for (int run = 0; run < 300; run++) {
        Truck *t = driving();
        for (int s = 0; s < 4000; s++) {
            int r = rand() % 100;
            if (r < 4) t->fob_inside = !t->fob_inside;
            else if (r < 7) t->brake = !t->brake;
            else if (r < 9) t->key_in = !t->key_in;
            else if (r < 11) t->hood = !t->hood;          // flapping hood switch
            else if (r < 13) t->button = rand() % 4 == 0;  // short presses only
            else if (r < 14) t->speed = (float)(1 + rand() % 120);
            Cmd c = Cmd::NONE;
            int k = rand() % 200;
            if (k == 0) c = Cmd::REMOTE_STOP; else if (k == 1) c = Cmd::REMOTE_START;
            else if (k == 2) c = Cmd::LOCK; else if (k == 3) c = Cmd::UNLOCK;
            if (t->held_ms > 2000) t->button = false;      // never a deliberate 3 s hold
            if (rand() % 500 == 0) { t->logic = StartLogic(push()); t->logic.boot(t->inputs(Cmd::NONE)); }
            t->step(c);
            TEST_ASSERT_FALSE_MESSAGE(!t->out.ig && t->speed > 0.5f, "firmware asked for IG off on the move");
            TEST_ASSERT_TRUE_MESSAGE(t->running, "engine stopped on the move");
            TEST_ASSERT_FALSE_MESSAGE(t->cranked_running, "starter engaged on a running engine");
            TEST_ASSERT_FALSE_MESSAGE(t->out.imm_bypass && (t->key_in || t->speed > 0.5f), "immobiliser bypassed while driving");
        }
        TEST_ASSERT_FALSE(t->reset_blocked_by_gate);
        delete t;
    }
}

int main() {
    UNITY_BEGIN();
    RUN_TEST(test_remote_start_waits_for_glow_then_cranks);
    RUN_TEST(test_remote_start_refused);
    RUN_TEST(test_remote_start_gives_up_after_three_tries);
    RUN_TEST(test_hood_opened_mid_crank_stops_everything);
    RUN_TEST(test_remote_run_times_out);
    RUN_TEST(test_brake_without_fob_kills_remote_run);
    RUN_TEST(test_remote_stop);
    RUN_TEST(test_take_over_with_fob_then_drive_without_it);
    RUN_TEST(test_take_over_with_key_then_key_out_stops);
    RUN_TEST(test_push_to_start);
    RUN_TEST(test_push_to_start_needs_fob_and_brake);
    RUN_TEST(test_releasing_brake_during_preheat_cancels_crank);
    RUN_TEST(test_stop_button_ignored_on_the_move);
    RUN_TEST(test_emergency_hold_stops_on_the_move);
    RUN_TEST(test_stop_button_when_stopped);
    RUN_TEST(test_box_reset_while_driving_keeps_engine);
    RUN_TEST(test_stall_at_standstill_keeps_ignition);
    RUN_TEST(test_key_cannot_crank_without_fob);
    RUN_TEST(test_key_cranks_with_fob_and_stays_stock);
    RUN_TEST(test_key_only_handover);
    RUN_TEST(test_starter_never_hits_a_running_engine);
    RUN_TEST(test_no_remote_start_without_hand_brake);
    RUN_TEST(test_box_reset_during_remote_run_still_times_out);
    RUN_TEST(test_push_start_off_by_default);
    RUN_TEST(test_immobiliser_off_is_pure_stock);
    RUN_TEST(test_imm_bypass_only_while_starting);
    RUN_TEST(test_imm_bypass_off_when_the_key_goes_in);
    RUN_TEST(test_no_start_without_bypass_when_immobilised);
    RUN_TEST(test_lock_pulse_once);
    RUN_TEST(test_fuzz_never_stalls_on_the_move);
    return UNITY_END();
}
