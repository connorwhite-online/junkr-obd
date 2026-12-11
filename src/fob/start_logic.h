// JUNKR Key: remote start + push-to-start logic for the 1KZ-TE (KZJ95, A/T).
//
// Pure C++, no hardware: the start box firmware feeds it debounced inputs
// every tick and copies the outputs to the drivers. The host tests in
// test/test_fob drive it through a truck model and inject faults.
//
// The hard rule (same as the ECU work): the engine must never stall while
// driving. So:
//   * IG1/IG2 sit on bistable (latching) relays. A reset, a brown-out or a
//     crashed MCU leaves them where they are. Only a deliberate RESET pulse
//     turns the ignition off.
//   * This logic never asks for IG off while the truck is moving, except the
//     3 second emergency hold on the START/STOP button (the same rule OEM
//     push-start cars use).
//   * A hardware gate on the board (speed pulses + 3 s button RC) blocks the
//     RESET pulse as well, so a firmware bug cannot kill the engine on the
//     move either. The truck model in the tests has the same gate.
//   * Losing the fob, a flat fob battery or a radio fault while driving only
//     raises a warning.
//   * The stock key keeps working: our relays sit in parallel with the key
//     switch contacts. The only thing in series with the key is the ST cut
//     relay, which is normally closed (box dead = key cranks as stock).
//   * Engine immobiliser (EWD269F RHD p. 389, 1KZ-TE, optional): with no key in
//     the cylinder the transponder computer won't enable the ECU. The box keeps
//     a spare (cloned) chip in a loop around the key cylinder's coil and closes
//     that loop only while it is starting the engine and for a few seconds
//     after; never with a key in the cylinder, never once a driver has it.
#pragma once
#include <stdint.h>

namespace fob {

enum class Cmd : uint8_t { NONE, LOCK, UNLOCK, REMOTE_START, REMOTE_STOP };

enum class State : uint8_t {
    OFF,         // everything off
    ACC,         // accessory on (button, no brake)
    IG_ON,       // ignition on, engine not running
    PREHEAT,     // ignition on, waiting for the glow lamp to go out
    CRANK,       // starter engaged
    REST,        // between crank attempts (starter cool-down)
    REMOTE_RUN,  // engine running, nobody inside (remote start)
    RUN,         // engine running, driver in charge
};

// Debounced inputs, sampled once per tick.
struct Inputs {
    bool engine_running = false;  // alternator L (CHG) high OR tach (E8-18 TAC) > 400 rpm:
                                  // either one alone is enough, so one dead signal can't
                                  // make the box crank a running engine
    bool park_brake = true;       // parking brake on (brake warning switch)
    float speed_kmh = 0;          // SP1 pulses
    bool in_park = true;          // NSW: P or N
    bool brake = false;           // STP
    bool hood_open = false;       // added hood pin switch
    bool glow_lamp = false;       // G-IND: glow indicator lit
    bool key_in = false;          // unlock warning switch: key in the cylinder
    bool fob_inside = false;      // authenticated fob, UWB range < 1.5 m, fresh
    bool button = false;          // cabin START/STOP button held
    Cmd cmd = Cmd::NONE;          // authenticated fob command (one tick)
};

struct Outputs {
    bool acc = false;
    bool ig = false;            // wanted state of the IG1/IG2 latching relays
    bool st = false;            // crank (parallel to key ST2)
    bool key_st_block = false;  // ST cut relay energised: key cannot crank
    bool lock_pulse = false;    // ground the integration relay LOCK input
    bool unlock_pulse = false;  // ground the integration relay UNLOCK input
    bool warn_no_fob = false;   // chime/LED: driving without a fob in the cab
    bool fault = false;         // remote start gave up (LED on fob/box)
    bool imm_bypass = false;    // close the spare-chip loop at the key cylinder (K6)
};

struct Config {
    uint32_t preheat_min_ms = 1000;    // let the timer light the lamp first
    uint32_t preheat_max_ms = 15000;   // lamp stuck on: crank anyway
    uint32_t crank_max_ms = 4000;
    uint32_t rest_ms = 8000;
    uint8_t crank_attempts = 3;
    uint32_t remote_run_ms = 15u * 60u * 1000u;
    uint32_t lock_pulse_ms = 400;
    uint32_t emergency_hold_ms = 3000;
    uint32_t fob_grace_ms = 60000;     // key crank allowed this long after the fob was inside
    bool immobiliser = true;           // use the ST cut relay at all
    bool require_park_brake = true;    // NSW can't tell P from N: the hand brake must be on
    bool push_start = false;           // cabin START/STOP button (off: Connor chose remote start only, 2026-12-11)
    bool latch_on_key_start = false;   // also latch IG when the key starts it (key OFF then needs key-out)
    bool imm_bypass = true;            // truck has the transponder immobiliser: bypass it during our starts
    uint32_t imm_hold_ms = 5000;       // keep the spare chip there this long after the engine runs
                                       // [VERIFY at the truck: if the ECU re-checks, raise to remote_run_ms]
};

class StartLogic {
  public:
    explicit StartLogic(Config c = Config()) : c_(c) {}

    // Call once after power-up, before the first tick. The latching relays
    // keep their state through a reset, so work out where we are from the
    // truck instead of assuming OFF.
    void boot(const Inputs &in) {
        state_ = in.engine_running ? State::RUN : State::OFF;
        // Running, parked, nobody's key or fob: this was our remote start. Resume it
        // (fresh 15 min timer) so it still ends on its own instead of idling forever.
        bool driver = in.key_in || (c_.push_start && in.fob_inside) || in.speed_kmh > 0.5f;
        if (in.engine_running && !driver) remote_ = true, state_ = State::REMOTE_RUN;
        ig_ = in.engine_running;     // never touch IG on a running engine
        boot_clear_ = !in.engine_running;  // stopped: make sure the latch is off
    }

    State state() const { return state_; }
    uint8_t attempts() const { return attempts_; }

    Outputs tick(const Inputs &in, uint32_t dt_ms) {
        now_ += dt_ms;
        if (in.fob_inside) last_fob_ms_ = now_, fob_seen_ = true;
        if (boot_clear_) { boot_clear_ = false; ig_ = false; }

        // Button edges and hold time.
        bool press = in.button && !btn_prev_;
        btn_prev_ = in.button;
        btn_held_ms_ = in.button ? btn_held_ms_ + dt_ms : 0;

        handle_locks(in);

        bool moving = in.speed_kmh > 0.5f;
        if (moving) stopped_ms_ = 0; else stopped_ms_ += dt_ms;

        switch (state_) {
        case State::OFF:
        case State::ACC:
        case State::IG_ON:
            idle_states(in, press);
            break;
        case State::PREHEAT:
            t_ += dt_ms;
            if (abort_start(in)) { abort(); break; }
            if (in.engine_running) { to(remote_ ? State::REMOTE_RUN : State::RUN); break; }
            if (t_ >= c_.preheat_min_ms && (!in.glow_lamp || t_ >= c_.preheat_max_ms)) to(State::CRANK);
            break;
        case State::CRANK:
            t_ += dt_ms;
            if (abort_start(in)) { abort(); break; }
            if (in.engine_running) { to(remote_ ? State::REMOTE_RUN : State::RUN); break; }
            if (t_ >= c_.crank_max_ms) {
                if (++attempts_ >= c_.crank_attempts) { fault_ = true; give_up(); }
                else to(State::REST);
            }
            break;
        case State::REST:
            t_ += dt_ms;
            if (abort_start(in)) { abort(); break; }
            if (in.engine_running) { to(remote_ ? State::REMOTE_RUN : State::RUN); break; }  // caught late
            if (t_ >= c_.rest_ms) to(State::CRANK);
            break;
        case State::REMOTE_RUN:
            t_ += dt_ms;
            imm_ms_ = imm_ms_ > dt_ms ? imm_ms_ - dt_ms : 0;
            remote_run(in);
            break;
        case State::RUN:
            run(in, press, moving);
            break;
        }
        last_cmd_ = in.cmd;
        key_was_in_ = in.key_in;

        Outputs o;
        o.acc = state_ == State::ACC || state_ == State::IG_ON || state_ == State::RUN;
        o.ig = ig_;
        // Never crank a running engine, whatever state we think we're in.
        o.st = state_ == State::CRANK && !in.engine_running;
        // K5 also stops the key from grinding the starter on a running engine.
        o.key_st_block = in.engine_running ||
                         (c_.immobiliser && !(fob_seen_ && now_ - last_fob_ms_ <= c_.fob_grace_ms));
        o.lock_pulse = lock_ms_ > 0;
        o.unlock_pulse = unlock_ms_ > 0;
        if (lock_ms_) lock_ms_ = lock_ms_ > dt_ms ? lock_ms_ - dt_ms : 0;
        if (unlock_ms_) unlock_ms_ = unlock_ms_ > dt_ms ? unlock_ms_ - dt_ms : 0;
        o.warn_no_fob = state_ == State::RUN && !in.key_in && now_ - last_fob_ms_ > 10000;
        o.fault = fault_;
        // Spare chip only while we start it (remote or push start) and briefly after a
        // remote start, never with a key in.
        bool starting = (state_ == State::PREHEAT || state_ == State::CRANK || state_ == State::REST);
        o.imm_bypass = c_.imm_bypass && !in.key_in && in.speed_kmh < 0.5f &&
                       (starting || (state_ == State::REMOTE_RUN && imm_ms_ > 0));
        return o;
    }

  private:
    void to(State s) {
        if (s == State::REMOTE_RUN && state_ != State::REMOTE_RUN) imm_ms_ = c_.imm_hold_ms;
        if (s != State::REMOTE_RUN) imm_ms_ = 0;
        state_ = s;
        t_ = 0;
        switch (s) {
        case State::OFF: ig_ = false; break;
        case State::ACC: ig_ = false; break;
        default: ig_ = true; break;
        }
    }

    void give_up() { remote_ = false; to(State::OFF); }
    // Remote: nobody is there, so switch everything off. Push start: stay at IG ON.
    void abort() { if (remote_) give_up(); else to(State::IG_ON); }

    // Anything that must stop a start sequence before or during cranking.
    bool abort_start(const Inputs &in) {
        if (in.hood_open || !in.in_park || in.speed_kmh > 0.5f) return true;
        if (remote_ && in.brake) return true;            // someone is in the seat: let them take over
        if (!remote_ && !in.brake) return true;          // push start: brake must stay down
        return false;
    }

    bool remote_start_allowed(const Inputs &in) const {
        return in.in_park && !in.hood_open && !in.brake && !in.engine_running && in.speed_kmh < 0.5f &&
               (in.park_brake || !c_.require_park_brake);
    }

    void idle_states(const Inputs &in, bool press) {
        // Engine already running here means the key started it: follow along.
        if (in.engine_running) {
            // Started with the key: by default leave it to the key (stock behaviour).
            if (state_ != State::OFF || (in.key_in && c_.latch_on_key_start)) { remote_ = false; to(State::RUN); }
            return;
        }
        if (in.cmd == Cmd::REMOTE_START && last_cmd_ != Cmd::REMOTE_START && state_ == State::OFF) {
            if (remote_start_allowed(in)) {
                remote_ = true; attempts_ = 0; fault_ = false;
                to(State::PREHEAT);
            }
            return;
        }
        if (!c_.push_start || !press || !in.fob_inside) return;
        if (in.brake && in.in_park) {            // push to start
            remote_ = false; attempts_ = 0; fault_ = false;
            to(State::PREHEAT);
            return;
        }
        if (!in.brake) {                         // OFF -> ACC -> IG ON -> OFF
            to(state_ == State::OFF ? State::ACC : state_ == State::ACC ? State::IG_ON : State::OFF);
        }
    }

    void remote_run(const Inputs &in) {
        if (!in.engine_running) { give_up(); return; }   // it died: no restart, ignition off
        // The driver gets in: key in the cylinder + brake. With push start on,
        // the fob in the cab also counts (without it the column is still locked).
        bool yours = in.key_in || (c_.push_start && in.fob_inside);
        if (in.brake && yours) { remote_ = false; to(State::RUN); return; }
        bool stop = in.hood_open || t_ >= c_.remote_run_ms || in.cmd == Cmd::REMOTE_STOP ||
                    in.brake /* no fob, no key: not ours */ || !in.in_park;
        if (stop && in.speed_kmh < 0.5f) give_up();
    }

    void run(const Inputs &in, bool press, bool moving) {
        if (moving) {
            // The only way to switch off on the move: hold the button 3 s.
            if (btn_held_ms_ >= c_.emergency_hold_ms) to(State::OFF);
            return;
        }
        if (!in.engine_running) { to(State::IG_ON); return; }  // stalled while stopped: stay on, like a key at ON
        bool stop = press && (in.fob_inside || in.key_in);
        // Key users: park, key out -> engine off.
        bool key_done = key_was_in_ && !in.key_in && in.in_park && stopped_ms_ > 2000;
        if (stop || key_done || in.cmd == Cmd::REMOTE_STOP) to(State::OFF);
    }

    void handle_locks(const Inputs &in) {
        if (in.cmd == last_cmd_) return;   // one pulse per press
        if (in.cmd == Cmd::LOCK) lock_ms_ = c_.lock_pulse_ms, unlock_ms_ = 0;
        if (in.cmd == Cmd::UNLOCK) unlock_ms_ = c_.lock_pulse_ms, lock_ms_ = 0;
    }

    Config c_;
    State state_ = State::OFF;
    bool ig_ = false, remote_ = false, fault_ = false, boot_clear_ = false;
    bool btn_prev_ = false, key_was_in_ = false, fob_seen_ = false;
    uint8_t attempts_ = 0;
    uint32_t now_ = 0, t_ = 0, btn_held_ms_ = 0, stopped_ms_ = 0, last_fob_ms_ = 0;
    uint32_t lock_ms_ = 0, unlock_ms_ = 0, imm_ms_ = 0;
    Cmd last_cmd_ = Cmd::NONE;
};

// The hardware gate in front of the IG RESET pulse (74LVC1G123 retriggered by
// SP1 pulses + RC on the button). Firmware cannot get past it.
struct HwGate {
    uint32_t no_pulse_ms = 0, held_ms = 0;
    bool allow_reset(float speed_kmh, bool button, uint32_t dt_ms) {
        no_pulse_ms = speed_kmh > 0.5f ? 0 : no_pulse_ms + dt_ms;
        held_ms = button ? held_ms + dt_ms : 0;
        return no_pulse_ms >= 2000 || held_ms >= 3000;
    }
};

}  // namespace fob
