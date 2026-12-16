// STM32H743 engine firmware for the JUNKR ECU rev B (relay-backed minimal
// board, NUCLEO-H743ZI2 soldered flat). Pins: src/ecu/board_pins_revb.h.
//   pio run -e ecu-b
//
// Rev B drives only the spill valve (SPV) and the timing valve (TCV), through
// relays K1/K2 whose rest position is the stock ECU. Everything that decides
// who drives is ecu::Engine + ecu::Handover (host tested in test_ecu_revb);
// this file only moves pins.
//
// Timing:
//   TIM2  32-bit, 1 MHz. Input capture: CH1 NE (PA15), CH2 TDC (PB3),
//         CH3 SPV_H harness valve (PB10), CH4 SPV_S stock command (PB11).
//   TIM5  32-bit, 1 MHz output compare: our SPV close / peak end / open.
//   TIM4  1 MHz capture: CH1 TCV_H harness (PD12), CH2 TCV_S stock (PD13).
//   TIM1  CH1 (PE9) SPV gate PWM 20 kHz: 100 % for the peak, then hold.
//   TIM8  CH1 (PC6) TCV PWM.
//
// Safety in hardware, not here: each relay coil needs the RUN switch, our
// TAKE line and the ATtiny's SAFE_OK. The ATtiny also holds DRV_INH. This
// firmware adds the independent watchdog: a hang resets the STM32, its TAKE
// pins float low (100k pull-downs) and the stock ECU has the valves.
#include <Arduino.h>
#include <HardwareTimer.h>
#include <IWatchdog.h>

#include "core/engine.h"
#include "core/table.h"
#include "core/telemetry.h"

using namespace ecu;

static Calibration cal;
static Engine eng(cal);
static Sensors sens;

static HardwareTimer t2(TIM2), t5(TIM5), t4(TIM4), t1(TIM1), t8(TIM8);
static Uart log_link(PG9, PG14);     // USART6 to the AUX logger (J7 pins 9/10)
static Uart tiny_link(PD6, PD5);     // USART2 from the ATtiny

#ifndef FW_VERSION
#define FW_VERSION "dev"
#endif
#define LINK_BAUD 2000000   // the AUX logger (src/ecu_comms) must match
// The same log also goes out of the Nucleo's ST-LINK USB (virtual COM port, USART3), so one laptop cable
// flashes and records (tools/junkrlog.py capture PORT). The log averages about 14 kB/s (100 Hz samples plus
// one frame per injection), so 921600 baud leaves 6x headroom. [VERIFY] on the bench: bad_frames = 0.
#define USB_LOG_BAUD 921600

struct UartTx : LinkTx {
    size_t room() override {
        int a = log_link.availableForWrite(), b = Serial.availableForWrite();
        return (size_t)(a < b ? a : b);
    }
    void write(const uint8_t *p, size_t n) override { log_link.write(p, n); Serial.write(p, n); }
};
static UartTx uart_tx;
static Telemetry telem(uart_tx, FW_VERSION, "junkr-ecu-revB");
static HalStatus hal;

constexpr float SPV_PEAK_US = 450;    // full current until the valve has pulled in [VERIFY: stock ISPV in shadow]
constexpr float SPV_HOLD_PCT = 35;    // hold duty at 20 kHz [VERIFY on the bench]
constexpr uint32_t TCV_HZ = 300;      // [VERIFY] match the stock TCV frequency measured in shadow mode
constexpr float SPD_PULSES_PER_KM = 2548;   // [VERIFY]

// ---------------------------------------------------------------- relay pins
static volatile uint32_t take_fuel_since_us;
static volatile bool take_fuel_pin, take_time_pin;
static void write_take(const Commands &c) {
    if (c.take_fuel && !take_fuel_pin) take_fuel_since_us = micros();
    take_fuel_pin = c.take_fuel;
    take_time_pin = c.take_time;
    digitalWrite(PD3, c.take_fuel);   // TAKE_FUEL -> K1
    digitalWrite(PD4, c.take_time);   // TAKE_TIME -> K2
}
// K1 has pulled in and settled (G2RL make time plus bounce).
static inline bool k1_ours() { return take_fuel_pin && micros() - take_fuel_since_us > 30000; }

// ---------------------------------------------------------------- SPV events
static volatile uint32_t spv_close_at, spv_open_at;
static volatile bool spv_close_armed, spv_open_armed, spv_on;
// Harness feedback: did SPV_H go low (energized) during our command?
static volatile bool h_seen;
static volatile uint8_t spv_miss, spv_short;

static inline uint32_t t5_now() { return TIM5->CNT; }
static inline uint32_t t2_now() { return TIM2->CNT; }

static void spv_set(bool on) {
    spv_on = on;
    t1.setCaptureCompare(1, on ? 100 : 0, PERCENT_COMPARE_FORMAT);
    digitalWrite(PE11, on ? HIGH : LOW);   // SPV_REC: slow decay while held, fast decay at open
}
static void t5_ch1_isr() {   // close: start of our injection
    if (!spv_close_armed) return;
    spv_close_armed = false;
    if (!take_fuel_pin) return;
    h_seen = false;
    spv_set(true);
    t5.setCaptureCompare(2, t5_now() + (uint32_t)SPV_PEAK_US, TICK_COMPARE_FORMAT);
}
static void t5_ch2_isr() {   // peak over: hold
    if (spv_on) t1.setCaptureCompare(1, (uint32_t)SPV_HOLD_PCT, PERCENT_COMPARE_FORMAT);
}
static void t5_ch3_isr() {   // open: end of our injection
    if (!spv_open_armed) return;
    spv_open_armed = false;
    bool was_on = spv_on;
    spv_set(false);
    if (was_on && k1_ours()) spv_miss = h_seen ? 0 : (uint8_t)(spv_miss + 1);
    if (was_on && h_seen) spv_short = 0;
}
static inline uint32_t to_t5(uint32_t t2_tick) { return t2_tick + (t5_now() - t2_now()); }

// ---------------------------------------------------------------- edge ISRs
static void ne_isr() {
    uint32_t t = t2.getCaptureCompare(1, TICK_COMPARE_FORMAT);
    eng.on_ne(t);
    const Commands &c = eng.commands();
    if (c.take_fuel != take_fuel_pin || c.take_time != take_time_pin) write_take(c);   // hand-back from the ISR
    const NeDecoder &ne = eng.ne();
    if (ne.synced() && ne.tooth_index() == 0) telem.on_segment(eng);
    const SpvPlan &p = eng.spv_plan();
    if (!take_fuel_pin || !ne.synced() || !p.inject) {
        if (spv_on) spv_set(false);
        spv_close_armed = spv_open_armed = false;
        return;
    }
    uint32_t pitch = ne.pitch_us();
    if (ne.tooth_index() == 0) {
        spv_close_at = to_t5(t) + (uint32_t)(p.close_deg / NE_PITCH_DEG * pitch);
        spv_close_armed = true;
        t5.setCaptureCompare(1, spv_close_at, TICK_COMPARE_FORMAT);
    }
    if (ne.tooth_index() == p.open_tooth) {
        spv_open_at = to_t5(t) + p.open_delay_us;
        spv_open_armed = true;
        t5.setCaptureCompare(3, spv_open_at, TICK_COMPARE_FORMAT);
    }
}
static void tdc_isr() { eng.on_tdc(t2.getCaptureCompare(2, TICK_COMPARE_FORMAT)); }

// SPV_H: the harness valve. Low = energized, whoever drives it.
static void spv_h_isr() {
    (void)t2.getCaptureCompare(3, TICK_COMPARE_FORMAT);
    if (digitalRead(PB10)) return;   // rising: released / flyback
    if (spv_on) h_seen = true;
    else if (k1_ours() && spv_short < 255) spv_short++;   // energized with our command off
}
// SPV_S: the stock ECU's command. Rising = it released the valve = its end of injection.
static volatile float stock_tcv_duty;
static void spv_s_isr() {
    uint32_t t = t2.getCaptureCompare(4, TICK_COMPARE_FORMAT);
    if (!digitalRead(PB11)) return;
    eng.on_stock_spv_open(t, stock_tcv_duty, sens);
    const Commands &c = eng.commands();
    if (c.take_fuel != take_fuel_pin) write_take(c);   // take K1 between injections
}
// TCV_S (stock) duty from TIM4 CH2; TCV_H (harness) activity from CH1.
static volatile uint16_t tcv_s_fall, tcv_s_period, tcv_s_low;
static volatile uint32_t tcv_h_edges;
static void tcv_s_isr() {
    uint16_t t = (uint16_t)t4.getCaptureCompare(2, TICK_COMPARE_FORMAT);
    if (!digitalRead(PD13)) { tcv_s_period = (uint16_t)(t - tcv_s_fall); tcv_s_fall = t; }   // low = on
    else tcv_s_low = (uint16_t)(t - tcv_s_fall);
    if (tcv_s_period) stock_tcv_duty = 100.0f * tcv_s_low / tcv_s_period;
}
static void tcv_h_isr() { tcv_h_edges++; }

// ---------------------------------------------------------------- speed
static volatile uint32_t spd_last, spd_period;
static void spd_isr() {
    uint32_t t = micros();
    spd_period = t - spd_last;
    spd_last = t;
}

// ---------------------------------------------------------------- analog
// The Nucleo's ADC reference is its 3.3 V (VDDA). 0-5 V sensors come through
// 100k/150k (x0.6), 12 V signals through 68k/22k (x0.2444).
static float pin_v(uint32_t pin) { return analogRead(pin) * (3.3f / 4095.0f); }
static float sensor_v(uint32_t pin) { return pin_v(pin) / 0.6f; }
static float twelve_v(uint32_t pin) { return pin_v(pin) * (90.0f / 22.0f); }

static Table1D<7> ntc{{0.0f, 0.37f, 0.85f, 1.6f, 2.5f, 3.4f, 4.1f}, {140, 100, 75, 50, 25, 0, -20}};
static Table1D<2> pim{{0.5f, 4.5f}, {20, 250}};   // [VERIFY] against the stock sensor in shadow mode
static Table1D<2> va{{0.6f, 4.0f}, {0, 100}};     // [VERIFY] closed / wide-open volts on the truck

static void read_sensors() {
    // Ratiometric: PIM and VA are fractions of the stock ECU's VC, minus E2.
    float e2 = sensor_v(PF5);
    float vc = sensor_v(PF4) - e2;
    float k = vc > 4.0f && vc < 5.6f ? 5.0f / vc : 1.0f;
    sens.va_v = (sensor_v(PA4) - e2) * k;
    sens.pedal = clampf(va.at(sens.va_v), 0, 100);
    sens.idl = twelve_v(PF13) < 2.0f;   // IDL closes to E2 when the pedal is up [VERIFY polarity]
    sens.ect_v = sensor_v(PA5) - e2;
    sens.ect_c = ntc.at(sens.ect_v);
    sens.map_v = (sensor_v(PA0) - e2) * k;
    sens.map_kpa = pim.at(sens.map_v);
    sens.vbatt = twelve_v(PF8);
    sens.starter = twelve_v(PF14) > 7;
    sens.brake = twelve_v(PF9) > 7;
    sens.range = Range::D;               // rev B leaves the gearbox to the stock ECU
    uint32_t per = spd_period;
    sens.speed_kmh = (per && micros() - spd_last < 500000) ? 3.6e9f / (per * SPD_PULSES_PER_KM) : 0;
    sens.arm_switch = twelve_v(PA3) > 7;   // RUN switch (VRUN)
    sens.supervisor_ok = digitalRead(PE3);
    sens.aux_v[0] = sensor_v(PF6);
    sens.aux_v[1] = sensor_v(PF7);
    sens.stock_tcv_duty = stock_tcv_duty;
}

// Harness feedback for the hand-over: our SPV command must energize the
// valve, nothing else may energize it while K1 is ours, and the TCV line
// must switch while we command duty.
static uint32_t tcv_h_seen, tcv_quiet_ms;
static void valve_feedback(const Commands &c) {
    uint32_t e = tcv_h_edges;
    bool switching = e != tcv_h_seen;
    tcv_h_seen = e;
    tcv_quiet_ms = (take_time_pin && c.tcv_duty > 2 && !switching) ? tcv_quiet_ms + 1 : 0;
    if (!take_fuel_pin) spv_miss = spv_short = 0;
    sens.valve_fault = spv_miss >= 2 || spv_short >= 2 || tcv_quiet_ms > 20;
}

// ---------------------------------------------------------------- ATtiny status line
static char tiny_buf[24];
static uint8_t tiny_n, tiny_trip;
static void poll_tiny() {
    while (tiny_link.available()) {
        char ch = (char)tiny_link.read();
        if (ch != '\n') { if (tiny_n < sizeof tiny_buf - 1) tiny_buf[tiny_n++] = ch; continue; }
        tiny_buf[tiny_n] = 0;
        tiny_n = 0;
        unsigned ok, trip, rpm;
        if (sscanf(tiny_buf, "S %u %u %u", &ok, &trip, &rpm) == 3 && trip != tiny_trip) {
            tiny_trip = (uint8_t)trip;
            telem.event(t2_now(), jlog::E_TINY, trip, rpm);
        }
    }
}

// ---------------------------------------------------------------- commands
// One letter from the AUX logger or the ST-LINK USB:
//   T  request takeover (the hand-over still decides)   S  back to shadow
static void command(int ch) {
    if (ch == 'S') eng.set_mode(Mode::Shadow);
    if (ch == 'T') {
        eng.set_mode(Mode::Takeover);
        if (eng.handover().not_ready_bits())
            telem.event(t2_now(), jlog::E_TAKEOVER_DENIED, eng.learner().agree_run(), eng.handover().not_ready_bits());
    }
}

// ---------------------------------------------------------------- setup / loop
void setup() {
    // Relays off and the heartbeat low before anything else.
    const uint32_t outs[] = {PD3, PD4, PE2, PE11};
    for (uint32_t p : outs) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
    pinMode(PE3, INPUT);   // SAFE_OK (ATtiny)
    pinMode(PE4, INPUT);   // DRV_INH (ATtiny drives it; we only read it)
    Serial.begin(USB_LOG_BAUD);  // ST-LINK USB: the log out, t / s commands in
    log_link.begin(LINK_BAUD);
    tiny_link.begin(115200);
    analogReadResolution(12);

    t2.setPrescaleFactor(t2.getTimerClkFreq() / 1000000);
    t2.setOverflow(0xFFFFFFFF, TICK_FORMAT);
    t2.setMode(1, TIMER_INPUT_CAPTURE_RISING, PA15);
    t2.setMode(2, TIMER_INPUT_CAPTURE_RISING, PB3);    // [VERIFY] VR edge polarity on the bench
    t2.setMode(3, TIMER_INPUT_CAPTURE_BOTHEDGE, PB10);
    t2.setMode(4, TIMER_INPUT_CAPTURE_BOTHEDGE, PB11);
    t2.attachInterrupt(1, ne_isr);
    t2.attachInterrupt(2, tdc_isr);
    t2.attachInterrupt(3, spv_h_isr);
    t2.attachInterrupt(4, spv_s_isr);
    t2.setInterruptPriority(0, 0);

    t5.setPrescaleFactor(t5.getTimerClkFreq() / 1000000);
    t5.setOverflow(0xFFFFFFFF, TICK_FORMAT);
    t5.setMode(1, TIMER_OUTPUT_COMPARE);
    t5.setMode(2, TIMER_OUTPUT_COMPARE);
    t5.setMode(3, TIMER_OUTPUT_COMPARE);
    t5.attachInterrupt(1, t5_ch1_isr);
    t5.attachInterrupt(2, t5_ch2_isr);
    t5.attachInterrupt(3, t5_ch3_isr);
    t5.setInterruptPriority(0, 0);

    t4.setPrescaleFactor(t4.getTimerClkFreq() / 1000000);
    t4.setOverflow(0xFFFF, TICK_FORMAT);
    t4.setMode(1, TIMER_INPUT_CAPTURE_FALLING, PD12);
    t4.setMode(2, TIMER_INPUT_CAPTURE_BOTHEDGE, PD13);
    t4.attachInterrupt(1, tcv_h_isr);
    t4.attachInterrupt(2, tcv_s_isr);
    t4.setInterruptPriority(1, 0);

    t1.setPWM(1, PE9, 20000, 0);
    t8.setPWM(1, PC6, TCV_HZ, 0);
    t2.resume();
    t5.resume();
    t4.resume();
    attachInterrupt(digitalPinToInterrupt(PD14), spd_isr, RISING);   // SP1

    // Rev B always runs beside the stock ECU: shadow until the hand-over says otherwise.
    eng.set_standalone(false);
    eng.set_mode(Mode::Shadow);
    IWatchdog.begin(20000);   // 20 ms: a hang resets us, and reset = relays off
}

void loop() {
    static uint32_t last_us = micros(), n = 0, late = 0, late_window = 0;
    uint32_t now = micros();
    if (now - last_us < 1000) return;
    // A loop that starts more than 2 ms late, three times in 100 ms, is overrun.
    if (now - last_us > 3000) late++;
    if (++late_window >= 100) { late_window = 0; late = 0; }
    last_us = now - last_us > 3000 ? now : last_us + 1000;
    sens.loop_overrun = late >= 3;
    read_sensors();
    const Commands &c = eng.update(t2_now(), sens, 0.001f);
    write_take(c);
    if (!take_time_pin) t8.setCaptureCompare(1, 0, PERCENT_COMPARE_FORMAT);
    else t8.setCaptureCompare(1, (uint32_t)c.tcv_duty, PERCENT_COMPARE_FORMAT);
    valve_feedback(c);
    digitalWrite(PE2, ++n & 1);   // HB to the ATtiny
    IWatchdog.reload();
    hal.stock_tcv_duty = stock_tcv_duty;
    hal.loop_us = micros() - now;
    hal.arm = take_fuel_pin;
    telem.poll(t2_now(), eng, cal, sens, hal);
    poll_tiny();
    if (log_link.available()) command(log_link.read());
    if (Serial.available()) command(Serial.read());
}
