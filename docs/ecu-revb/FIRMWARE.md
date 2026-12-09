# Rev B firmware: hand-over and safety

Rev B drives only the spill valve (SPV) and the timing valve (TCV). The stock
ECU stays powered and keeps computing its own commands the whole time, so the
answer to every fault is the same: **give both valves back to the stock ECU**.
Nothing in rev B cuts fuel to protect the engine. The engine keeps running.

| Build | What |
| --- | --- |
| `pio run -e ecu-b` | STM32 (Nucleo) firmware, `src/ecu/stm32_b/main.cpp` |
| `pio run -e ecu-safety-b` | ATtiny1616 supervisor, `src/ecu_safety_b/main.cpp` |
| `pio test -e native -f test_ecu_revb` | the whole hand-over chain in software, with faults |

## How takeover works

1. **Shadow.** The stock ECU drives. We decode every stock SPV command, turn it
   into the Q it asks for, learn its idle speed, and count how long our own
   plan agrees with it.
2. **Take timing.** Only when all of these hold: RUN switch on, SAFE_OK,
   app request, 10 s running, 600-2400 rpm and steady (±60 rpm for 1.5 s),
   the stock ECU alive, our plan agreeing with it, no sensor fault, battery
   above 10 V. Our TCV loop starts from the stock ECU's measured duty.
3. **Take fuel.** Once our timing loop has tracked for 0.5 s. Our idle
   governor starts from the stock ECU's live Q, and K1 switches right after a
   stock injection ends, so no fuel pulse is cut.
4. **Driving.** We idle where the stock ECU idles, so its own governor (still
   running, outputs disconnected) never winds up, and a hand-back is smooth.

`ho_wait` in the log says which condition is holding takeover back. The log goes out of J7 (2 Mbaud) and
the Nucleo's ST-LINK USB (921600), and both take the one-letter commands T and S;
`python3 tools/junkrlog.py capture PORT` records it and shows the live status.

## What hands back, and how fast

Simulated on the host (`test_ecu_revb`), at warm idle in D and at a steady
1370 rpm cruise. "Back" is from the fault to both relays resting on the stock
ECU. The stall line in the tests is 450 rpm.

| Fault | Caught by | Back (idle / cruise) | Lowest rpm (idle / cruise) |
| --- | --- | --- | --- |
| STM32 hangs | ATtiny heartbeat (50 ms), IWDG reset | 54 / 54 ms | 698 / 1371 |
| STM32 hangs with SPV on | ATtiny SPV stuck-on | 26 / 15 ms | 698 / 1371 |
| NE comparator dead | ATtiny stall check (no tooth 40 ms) | 33 / 43 ms | 698 / 1351 |
| NE noise | STM32 sync loss, from the NE ISR | 5 / 4 ms | 698 / 1371 |
| TDC comparator dead | STM32 timing feedback lost | 0.6 / 0.6 s | 666 / 1371 |
| SPV driver open | ATtiny SPV open + STM32 harness check | 44 / 21 ms | 666 / 1308 |
| SPV driver shorted | STM32 harness check | 6 / 6 ms | 699 / 1371 |
| TCV driver open | STM32 TCV harness check | 24 / 24 ms | 697 / 1366 |
| RUN switch off | hardware (coil supply) | 3 / 3 ms | 698 / 1371 |
| App: back to shadow | STM32 | 5 / 5 ms | 698 / 1371 |
| MAP or pedal sensor bad | STM32 DTC | 5 / 5 ms | 698 / 603 * |
| Our map 50 % lean | STM32 low rpm / divergence | 0.3 / 0.4 s | 599 / 773 |
| Our spill model 40 % off | STM32 divergence (idle: governor holds it) | stays / 0.4 s | 679 / 1371 |
| Starter pressed | STM32 | 4 / 4 ms | 698 / 1371 |
| Battery 8.8 V | STM32 | 5 / 5 ms | 698 / 1371 |

\* The stock ECU's own pedal limp, after the hand-back.

Plus 24 random faults at random moments (lowest 603 rpm), a 20 Nm load hit
at idle (584 rpm, same as the stock ECU alone), a lift-off from cruise (588
rpm, stock alone 591), a minute of takeover then hand-back (±60 rpm), and a
fault that clears itself (stays on the stock ECU until the engine stops).

Urgent reasons (supervisor, sync, valve, overspeed, loop overrun, RUN,
starter) drop the relays at once. The rest wait for the end of our current
injection, at most one segment. Every automatic hand-back latches until the
engine stops; after 3 in one drive, takeover is not offered again.

## The ATtiny (supervisor_b.h)

It owns SAFE_OK (in series with both coils) and DRV_INH (our gate drivers).
While we own the valves it trips on: heartbeat lost, rpm below 500 or no NE
tooth for 40 ms, rpm above 5000, SPV on longer than 8 teeth or 30 ms, SPV
commanded but the harness not energized, harness energized with our command
off, and six stock injections in a row with none from us. The STM32's own
floor is 560 rpm with a 150 ms trend look-ahead, so it normally acts first.

## Tuning done in this pass

- Idle governor: kp 0.035, ki 0.05, plus kd 0.008 on falling rpm. Lift-off
  undershoot went from 494 to 588 rpm in the simulator.
- Shadow comparison fixed: stock edges are commands, so they now get the same
  valve-response lead as our plan (it was biased by 3-4 degrees at 2000 rpm and
  could never agree there).
- Shadow mode no longer winds up our idle integrator against an engine it
  does not control.
- TDC loss is now detected (the old phase stayed "valid" forever).

## Still for the bench [VERIFY]

The simulator's stock ECU is our own controller with Toyota-like settings.
The real one may behave differently with its outputs on the 2k2 pull-up. In
shadow mode on the truck, check in this order:

1. `stock_q` and `q` agree at idle and at a steady cruise (`agree_run` climbs).
2. `stock_tcv_duty` reads sensibly, and the TCV frequency (set `TCV_HZ`).
3. Stock SPV peak and hold current on ISPV (set `SPV_PEAK_US` / `SPV_HOLD_PCT`).
4. Relay make and break times on a scope (the rig assumes 7 ms / 3 ms).
5. RUN switch hand-back at idle with the engine running, before any driving.
6. Then the README [VERIFY] list (stock ECU with open outputs first).
