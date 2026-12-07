// ATtiny1616 safety supervisor, rev B (relay-backed) board. Logic lives in
// src/ecu_safety/supervisor_b.h (host tested in test/test_ecu_revb); this
// file is only the pins and the timer. Pins from kicad/ecu_revb/tools/circuit.py (U5):
//
//   PA1 (17) NE_DIG     in   pump teeth (LM2903 output)
//   PA2 (18) SPV_CMD    in   our SPV command, before the gate driver
//   PA3 (19) SPV_H_DIG  in   harness spill valve coil, low = energized
//   PA4 ( 2) HB         in   STM32 heartbeat, toggled by its 1 kHz loop
//   PA5 ( 3) TDC_DIG    in   crank TDC (not used yet)
//   PA6 ( 4) RUN_A      in   dash RUN switch (VRUN through 68k/22k)
//   PA7 ( 5) SAFE_OK    out  relay coil enable (100k pull-down on the board)
//   PB5 ( 6) DRV_INH    out  our gate drivers' inhibit (10k pull-up: inhibited while we are in reset)
//   PB4 ( 7) TINY_LED   out  low = on: steady = OK, blinking = tripped
//   PB3 ( 8) TINY_RX    in   USART0 RX from the STM32 (unused)
//   PB2 ( 9) TINY_TX    out  USART0 TX to the STM32: "S <ok> <trip> <rpm>" at 10 Hz
//   PB1 (10) SPV_S_DIG  in   the stock ECU's SPV command, low = it energizes the valve
//   PB0 (11) TAKE_FUEL  in   the STM32's K1 command
//
// Build: pio run -e ecu-safety-b   Flash over UPDI (J10).
#include <avr/interrupt.h>
#include <avr/io.h>
#include <stdio.h>

#include "../ecu_safety/supervisor_b.h"

static safety::SupervisorB sup;
static volatile uint8_t tick_flag;

ISR(PORTA_PORT_vect) {
    uint8_t f = PORTA.INTFLAGS;
    PORTA.INTFLAGS = f;
    if (f & PIN1_bm) sup.ne_edge();
    if (f & PIN4_bm) sup.hb_edge();
    if (f & PIN2_bm) sup.our_spv(PORTA.IN & PIN2_bm);
}

ISR(PORTB_PORT_vect) {
    uint8_t f = PORTB.INTFLAGS;
    PORTB.INTFLAGS = f;
    if (f & PIN1_bm) sup.stock_spv(!(PORTB.IN & PIN1_bm));
}

ISR(TCB0_INT_vect) {
    TCB0.INTFLAGS = TCB_CAPT_bm;
    tick_flag = 1;
}

static void uart_put(char c) {
    while (!(USART0.STATUS & USART_DREIF_bm)) {}
    USART0.TXDATAL = c;
}

int main() {
    _PROTECTED_WRITE(CLKCTRL.MCLKCTRLB, 0);   // 20 MHz, no prescaler
    // Safe outputs first: coils off, our drivers inhibited.
    PORTA.OUTCLR = PIN7_bm;
    PORTA.DIRSET = PIN7_bm;
    PORTB.OUTSET = PIN5_bm | PIN4_bm | PIN2_bm;
    PORTB.DIRSET = PIN5_bm | PIN4_bm | PIN2_bm;
    PORTA.PIN1CTRL = PORT_ISC_RISING_gc;
    PORTA.PIN4CTRL = PORT_ISC_BOTHEDGES_gc;
    PORTA.PIN2CTRL = PORT_ISC_BOTHEDGES_gc;
    PORTB.PIN1CTRL = PORT_ISC_BOTHEDGES_gc;
    // 1 kHz tick on TCB0 (periodic interrupt, CLK_PER/2).
    TCB0.CCMP = 10000 - 1;
    TCB0.INTCTRL = TCB_CAPT_bm;
    TCB0.CTRLA = TCB_CLKSEL_CLKDIV2_gc | TCB_ENABLE_bm;
    USART0.BAUD = (uint16_t)((64UL * 20000000UL) / (16UL * 115200UL));
    USART0.CTRLB = USART_TXEN_bm;
    // Watchdog: a hung loop resets the tiny, and reset means SAFE_OK low, DRV_INH high.
    _PROTECTED_WRITE(WDT.CTRLA, WDT_PERIOD_16CLK_gc);
    sei();
    uint16_t ms = 0;
    for (;;) {
        if (!tick_flag) continue;
        tick_flag = 0;
        __asm__ __volatile__("wdr");
        safety::TickInB in;
        in.run = PORTA.IN & PIN6_bm;
        in.take_fuel = PORTB.IN & PIN0_bm;
        in.harness_on = !(PORTA.IN & PIN3_bm);
        bool ok = sup.tick(in);
        // DRV_INH goes up before SAFE_OK drops, and comes down after it rises.
        if (sup.drv_inh()) PORTB.OUTSET = PIN5_bm;
        if (ok) PORTA.OUTSET = PIN7_bm; else PORTA.OUTCLR = PIN7_bm;
        if (!sup.drv_inh()) PORTB.OUTCLR = PIN5_bm;
        ms++;
        if (sup.safe_ok()) PORTB.OUTCLR = PIN4_bm;
        else if ((ms & 0x7F) == 0) PORTB.OUTTGL = PIN4_bm;
        if (ms >= 100) {
            ms = 0;
            char buf[24];
            int n = snprintf(buf, sizeof buf, "S %u %u %u\n", sup.safe_ok(), sup.last_trip(), sup.rpm());
            for (int i = 0; i < n; i++) uart_put(buf[i]);
        }
    }
}
