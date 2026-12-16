# Junkr ECU rev B: relay-backed minimal

Rev B is the simplified version of the standalone ECU. It drives only two things,
fuel quantity (the spill valve, SPV) and injection timing (the timing control
valve, TCV). The stock ECU stays in the truck, plugged in and powered, and keeps
everything else: the gearbox, glow plugs, EGR, the SVR relay and the dash lamps.

Two relays decide who drives the two valves. **Relay off is always the stock
ECU.** The relays only pull in while three switches in series are all closed:
your RUN switch, the STM32's TAKE command and the ATtiny supervisor's SAFE_OK.
If any one of them opens, or the board loses power, the stock ECU drives the
valves again within about 3 ms. The engine keeps running.

![hand-over](drawings/KZB-501_handover.png)

![rev A vs rev B](drawings/KZB-502_rev_a_vs_b.png)

## What is on the board

| Block | Parts | Notes |
| --- | --- | --- |
| Harness | J1 TE 176122-6, tails J2-J4 to the stock ECU | Every pin passes straight through except SPV (E5-11) and TCV (E5-12). |
| Relays | K1 (SPV), K2 (TCV): Omron G2RL-2-DC12 | Pole 1: COM = harness, NC = stock ECU, NO = this board. Pole 2 puts an optional dummy load (J8) on the stock output while we drive. |
| Coil chain | J9 RUN switch, Q1/Q2 (STM32 TAKE_FUEL/TAKE_TIME), Q3 (ATtiny SAFE_OK, shared), 1N4148W + BZT52C24 clamps | 24 V zener clamp so the relays drop out fast. |
| Engine CPU | NUCLEO-H753ZI (or the obsolete H743ZI2: same MB1364 board, same firmware) soldered flat on its morpho pins | ST-LINK USB at the left board edge for flashing and the console. Powered from 5 V via 5V_EXT (JP2 on 5-6). |
| Supervisor | ATtiny1616 | Watches the heartbeat, NE overspeed, SPV on-time, valve state against command, and rpm while we drive. Drives SAFE_OK and the driver inhibit line. |
| SPV driver | UCC27517 + IRL540N, SMCJ58A fast-decay clamp, IRF9540N recirculation | Peak and hold; the clamp is switched in for a fast close. |
| TCV driver | UCC27517 + IRL540N, SS310 freewheel | PWM. |
| Shadow sense | 20 mΩ shunt + INA240A1 in the **harness** leg of SPV; valve edge dividers on both sides of each relay | Measures the stock ECU's SPV current while it is driving (rev A could not). |
| Inputs | 0-5 V dividers, 12 V dividers, LM2903 VR comparators for NE and TDC | High impedance only. The stock ECU still supplies VC and the sensor pull-ups. |
| Power | SS310 diode-OR of +B and IGSW, 1.1 A PTC, SMCJ33A, LM2592HVS-5.0 (60 V in, 2 A, LM2596 pinout) | 3.3 V comes from the Nucleo's own regulator. |
| AUX J7 | Micro-Fit 2x6: CAN, 12 V and 5 V (0.5 A PTCs), 2 analog in, log UART, BOOT0, NRST | For EGT and wideband: [EXHAUST_SENSORS.md](EXHAUST_SENSORS.md). |

Numbers: 168 parts, 60 BOM lines, 4 layers, 200 x 140 mm (the rev A outline and
holes, so the rev A tray and lid fit). Routed with 0 unconnected pads and 0 DRC
errors. The remaining DRC items are warnings: silkscreen overlaps and the
generic library path.

## Files

| What | Where |
| --- | --- |
| Circuit (source of truth) | `kicad/ecu_revb/tools/circuit.py` |
| Schematic, board | `kicad/ecu_revb/junkr_ecu_b.kicad_sch`, `junkr_ecu_b.kicad_pcb` |
| Gerbers + drills (JLCPCB) | `kicad/ecu_revb/fab/junkr_ecu_b_gerbers_jlcpcb.zip` |
| Parts kit BOM | `kicad/ecu_revb/fab/bom.csv` |
| Board pictures | `kicad/ecu_revb/renders/` |
| Firmware pin map | `src/ecu/board_pins_revb.h` |
| Build and ordering | [BUILD.md](BUILD.md), [ORDERING.md](ORDERING.md) |
| Firmware, hand-over, fault table | [FIRMWARE.md](FIRMWARE.md) |

Regenerate everything from `kicad/ecu_revb/tools/`:

```
python3 circuit.py && /usr/bin/python3 gen_sch.py && python3 check_netlist.py
/usr/bin/python3 gen_pcb.py && /usr/bin/python3 route.py
/usr/bin/python3 gen_fab.py && /usr/bin/python3 gen_renders.py && python3 gen_pins.py
```

## Still to check on the bench [VERIFY]

These are open, and they decide whether rev B is allowed to drive on the road.

1. **Stock ECU with its SPV/TCV outputs open.** While we drive, the stock ECU's
   SPV and TCV pins see only the 2k2 pull-up (or the J8 dummy load). If it
   flags a fault or goes into limp mode, fit dummy loads on J8.
2. **Hand-back gap.** Time from SAFE_OK dropping to the stock ECU driving the
   valve. The design assumes about 3 ms. Measure it at idle and at 2500 rpm.
3. **SPV peak current** against the G2RL contact rating (8 A). Measure the
   stock peak with the shunt in shadow mode first.
4. **VR edge polarity** for NE and TDC on the LM2903 outputs.
5. **Stock SPV clamp voltage.** The INA240 is protected by an SMCJ70A. If the
   stock ECU clamps higher than about 70 V, swap it for a higher one.
6. **PB3 as TDC.** PB3 is the Nucleo's SWO line. The ST-LINK only listens on
   it, but confirm nothing on the Nucleo loads it.
7. **Cranking dip.** The LM2592HV may drop out below about 7 V while cranking.
   That is accepted: the board only takes over after the engine is idling, and
   the relays are off during cranking.
8. **Nucleo morpho tail length** through the 1.6 mm board (about 3 mm expected).

## Firmware

Done: STM32 HAL on the rev B pins (`pio run -e ecu-b`), ATtiny supervisor
with the stall check and DRV_INH (`pio run -e ecu-safety-b`), and the
hand-over tested end to end in software with injected faults
(`pio test -e native -f test_ecu_revb`). See [FIRMWARE.md](FIRMWARE.md).

Open: ISPV peak detection on COMP1 (the HAL reads SPV_H edges today), CAN.

The log goes out of the Nucleo's ST-LINK USB as well as J7 (921600 baud), so one USB cable from a laptop
flashes, logs and sends the t / s commands: `python3 tools/junkrlog.py capture PORT drive1.jlog`.

## Next board revision (to do)

- USB-C port on the board itself for flashing and logs, so the laptop cable does not go to the Nucleo's
  Micro-B socket. Rev B gets the same result through the Nucleo's ST-LINK port.
