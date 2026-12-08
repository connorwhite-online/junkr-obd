# The Junkr ECU on any car: scope

Research, not a hardware design. The question: what would it take to build the
same kind of ECU for any car, sight unseen, the way rev B was built for a 1996
KZJ95 1KZ-TE with almost no documentation?

**Short answer.** The part that made the KZJ95 possible is not the board. It is
the pattern: keep the stock ECU in and powered, watch everything it does
(shadow mode), and take over only the one or two actuators you care about
through relays that rest on the stock ECU. That pattern carries to most cars
built between about 1985 and 2008 with little change, because the hard,
car-specific knowledge (the maps) is learned from the stock ECU on the car
instead of being looked up. Per car you write a "car pack": a connector, a
pinout, a trigger pattern, one or two driver cards and a fault table. Newer
cars (common rail, direct injection, drive-by-wire, CAN-integrated) still fit
for logging and piggyback, but not for taking over fuel. Full standalone
replacement is off the table for road cars, by the never-stall rule.

## 1. What carries over, what does not

![platform vs car pack](drawings/KZX-601_platform.png)

**Common platform (built once, already exists for the KZJ95):**

| Piece | In the repo today | Why it is car-neutral |
| --- | --- | --- |
| Hand-back chain | RUN switch x STM32 TAKE x ATtiny SAFE_OK, relay off = stock | Any actuator that can sit behind a relay gets the same chain. |
| Supervisor | `src/ecu_safety_b`, heartbeat, stuck-on, stall watch | Rules are "is the MCU alive, is the output sane, is the engine turning". Only the limits change. |
| Engine MCU, power, AUX CAN, logs | Nucleo-class STM32, LM2592HV, J7 | Same on any 12 V car. 24 V trucks need a different regulator and relay coils. |
| Hand-over state machine | `src/ecu/core/handover.h` | Shadow, agree, take one output, take the next, hand back on any fault. Nothing in it names a 1KZ. |
| Shadow learner | `src/ecu/core/shadow.h` | Turns stock output edges into the quantity it asked for. Per car only the decode changes. |
| Sim rig and fault tests | `src/ecu/sim`, `test/test_ecu_revb` | The fault list is generic (MCU hang, sensor dead, driver open/short, map wrong). The engine model is per car. |
| App, logging, off-board analysis | PWA, log decoder | Car-neutral already. |

**Car pack (per engine):**

| Piece | KZJ95 value | Effort on a new car |
| --- | --- | --- |
| ECU connector + tails | TE 176122-6 header, 17451x-6 plugs | Days if it is a known TE/Yazaki/Sumitomo family, weeks if it has to be measured and printed. |
| Pinout | EWD269F pp. 206-210 | Hours with a factory wiring diagram; see section 3 if there is none. |
| Which pins are cut | SPV (E5-11), TCV (E5-12) | A decision, not research: as few as possible. |
| Trigger decoder | NE 52 teeth with 3 missing at 4 places (in the pump), TDC on the crank | Hours if rusEFI or Speeduino already decode it, a week if new. |
| Driver cards | peak-and-hold (SPV), low-side PWM (TCV) | Pick from a small set (below). New card only for a new actuator type. |
| Dummy loads | J8, optional | Needed wherever the stock ECU checks its outputs for an open circuit (most OBD2 cars). |
| Fault table limits | overspeed, SPV on-time, 450 rpm stall line | Minutes, from the logs. |
| Engine model for the sim | 1KZ model in `src/ecu/sim` | Fitted to shadow logs. A day or two. |

The driver card set covers most engines from 1985 to 2008:

| Card | Drives | Example |
| --- | --- | --- |
| Low-side PWM | idle valves, timing valves, boost solenoids, EGR | KZJ95 TCV |
| Peak-and-hold | low-impedance injectors, spill valves | KZJ95 SPV |
| Saturated low-side | high-impedance port injectors (12-16 ohm) | most 1990s petrol |
| Logic coil trigger | coil-on-plug with built-in igniter (5 V signal) | most 2000s petrol |
| H-bridge | throttle motor, stepper idle | listed for completeness, see section 4 |

## 2. Which cars fit

![coverage](drawings/KZX-602_coverage.png)

The test for "take over an actuator, relay-backed" is three questions:

1. **Is there a stock ECU to hand back to?** No ECU (carburettor, mechanical
   diesel pumps such as the 1HZ or the 12-valve Cummins) means nothing to fall
   back on. These get logging and bolt-on sensors only.
2. **Can the actuator sit behind a relay?** A relay needs the signal to be slow
   and modest: rev B's G2RL is rated 8 A, and every switch-over must land
   between two pulses. Rotary diesel valves, port injectors and idle valves
   pass. Common-rail injectors (boosted to tens of volts for solenoids, about
   100-140 V for piezo) and GDI injectors (about 65 V) do not: the relay would
   switch high voltage with microsecond timing, and the stock ECU's injector
   monitor sees the switch-over as a failed injector.
3. **Does the stock ECU stay healthy with that output disconnected?** On the
   KZJ95 this is still a bench `[VERIFY]` (rev B J8 dummy load). OBD2 cars
   check injector and coil circuits and will set a code and may go to limp
   mode, so dummy loads become mandatory, one per cut output.

Rough grades by family:

- **Electronic rotary diesel (Denso ECD-V3/V4, Bosch VE with EDC, VP37).** The
  sweet spot, and where the KZJ95 sits. One to three slow actuators control
  everything. Land Cruisers, Hiluxes, Patrols, early TDIs, Transit and
  Sprinter-era vans all have a cousin of this pump.
- **Bosch VP44 (pump with its own computer, on CAN).** Same idea, but fuel is a
  CAN message from the engine ECU to the pump computer, so the way in is a
  CAN man-in-the-middle, not a relay (KZX-604 C).
- **Port injection petrol, OBD1 and early OBD2 (about 1985-2005).** Fits, with
  more outputs. Take fuel first (4-8 injectors on one multi-pole relay bank),
  leave ignition with the stock ECU, add ignition later only if wanted. The
  stock ECU's long-term fuel trims will drift while we fuel, so the hand-over
  must match its command or the trims must be watched.
- **Drive-by-wire petrol (2002 on).** Fuel and ignition as above, with care.
  The throttle motor is never taken over: it is the one output where a stuck
  driver means unintended acceleration.
- **Common-rail diesel and GDI petrol.** Logging and piggyback (KZX-604 A)
  only. Rail pressure or boost requests can be shaped at the sensor, and the
  stock ECU keeps every limit.
- **CAN-integrated, torque-based (about 2008 on).** The engine ECU talks to
  the gearbox, ABS/ESC, cluster and immobilizer. Logging and selected
  piggyback inputs work. Rewriting messages runs into authenticated frames on
  newer cars (AUTOSAR SecOC), which is a hard stop.
- **Hybrid and EV.** Out of scope.

## 3. Sight unseen: how a new car gets onboarded

![onboarding](drawings/KZX-603_onboarding.png)

The KZJ95 had no public ECU dumps, maps or tuning community, and the ECU program
is likely in mask ROM ([stock-ecu-readout research](../ECU_INTERPOSER_RESEARCH.md)).
It still worked, because only the electrical facts had to be known in advance.
The behaviour came from shadow logging.

What must be known before touching the car:

1. **Engine and ECU variant.** VIN, engine code, ECU part number, gearbox.
2. **Pinout.** The factory wiring diagram (EWD) is the best single source;
   it gave every KZJ95 pin on four pages. Fallbacks: repair manual ECU terminal
   tables, the rusEFI wiki's pinout pages, forum threads.
3. **Connector family.** TE, Yazaki and Sumitomo publish drawings and often
   STEP models. One FDM fit print before buying (the E8 test in October).
4. **Actuator type and resistance.** Repair manual specs (KZJ95: SPV 1-2 ohm,
   TCV 10-14 ohm) and the pump or injector manual.
5. **Trigger pattern.** Repair manual, rusEFI's trigger list, and a scope trace
   in shadow mode to confirm.

What gets learned on the car, with the stock ECU driving:

6. **Stock behaviour.** Shadow logs give the stock fuel, timing and idle
   commands at every operating point. No ROM dump, no seed-key, no flashing.
7. **Engine model + fault table.** Fitted from the logs, then every fault is
   injected in the sim before the car is touched again.
8. **Bench, then take one actuator at a time.** The rev B `[VERIFY]` list is
   the template: hand-back gap, stock ECU with its output open, peak current
   against the relay rating, trigger polarity.

A **discovery tap** would make steps 2, 4 and 5 nearly automatic on a car with
no wiring diagram: a generic interposer (or a breakout with probe clips) that
logs every ECU pin through key-on, cranking and idle and labels each one
(ground, +B, 5 V reference, analog sensor, VR or Hall trigger, low-side
output and its duty). The rev C tap board already does this for the pins it
taps; a 64-channel version is the main new tool the ecosystem would need.

Rough effort for a new car, if it is in the "fits" rows: one to two weeks of
desk work and parts, a day of shadow logging, then the same bench and road
sequence rev B is about to go through. Most of that time is the connector.

## 4. Three ways in

![three ways in](drawings/KZX-604_three_ways_in.png)

Pick per signal, cheapest first. All three keep the stock ECU running.

- **A. Shift an input (piggyback).** Change what the stock ECU sees, for
  example the boost or coolant sensor. Works on every car with analog sensors,
  including common rail and GDI. Fails safe by passing the raw signal through.
  Can only move the stock ECU inside its own limits. This was the original
  tap-box plan (stage 1).
- **B. Swap an output (relay-backed).** Rev B. Our driver takes the actuator,
  relay off is stock. Only for slow, modest-current actuators.
- **C. Rewrite a message (CAN man-in-the-middle).** Two CAN ports, everything
  forwarded unchanged by default, one frame edited. A relay joins the two bus
  halves when the board is off or faulted. For pump computers like VP44 and
  for torque requests on CAN-era cars. Stops at authenticated messages.

## 5. Hard limits

- **Never stall.** A road car keeps its stock ECU installed and powered, and
  every fault hands back rather than cuts. This rules out full standalone
  replacement on the road for every family, and rules out relay takeover where
  the switch-over itself can drop an injection event (common rail, GDI).
- **Immobilizer.** Because the stock ECU stays in, its key handshake stays
  intact and nothing here needs to touch it. A full replacement would have to
  emulate or remove the immobilizer, which defeats theft protection and is not
  something this project should do.
- **Safety-critical outputs.** Throttle motors, brakes, steering and airbag
  lines are never cut, on any car.
- **Emissions law.** In the US, selling or installing anything whose main
  effect is to defeat emission controls is a civil violation under Clean Air
  Act section 203(a)(3), and EPA was still settling cases in 2025. Road-legal
  aftermarket engine parts in California need a CARB Executive Order showing
  they do not raise emissions. Logging, diagnostics and piggyback within stock
  limits are low-risk. Taking over fuel on a road car is the owner's call
  under their local rules, and a public product would need the CARB route.
  The stock ECU's own OBD monitors keep running in this pattern, which helps.
- **Secure ECUs.** Nothing here reads or flashes the stock ECU, so seed-key,
  secure boot and encrypted calibrations do not matter. Authenticated CAN
  frames (SecOC) are the one security feature that blocks way C.
- **24 V trucks, very cold or hot bays, and diesels with exhaust aftertreatment
  (DPF, SCR)** each add hardware or calibration work; aftertreatment also adds
  legal weight to any fuel change.

## 6. How broad and how configurable

A realistic ecosystem has three layers:

1. **Everyone (any car with an ECU):** logging, shadow capture, gauges,
   discovery tap. No car pack beyond a connector and a pinout.
2. **Most 1985-2008 cars:** piggyback inputs and relay-backed takeover of one
   to a few slow actuators, with the platform as is plus a car pack.
3. **Rotary-pump diesels (the KZJ95 family):** full fuel and timing control
   with hand-back. Smallest car packs, biggest gains, and an under-served
   community, since rusEFI and Speeduino target petrol port injection.

What would make it configurable instead of re-engineered per car:

- **One car-pack file** as the single source of truth, the way `circuit.py`
  is for the board today: connector, pinout, which pins are cut, driver card
  per cut pin, trigger pattern, sensor scaling, fault limits. Firmware pin maps,
  the harness drawing, the BOM and the sim config would all be generated from
  it. Sketch for the KZJ95:

  ```yaml
  car: toyota-1kz-te-ecdv3-at
  ecu: {connectors: [{name: E5, pins: 26, family: TE-176122-6}, {name: E6, pins: 16}, {name: E8, pins: 22}]}
  trigger: {ne: {slots: 64, teeth: 52, gaps: 4, gap_teeth: 3, where: pump, type: VR}, tdc: {where: crank, type: VR}}
  cut:
    - {pin: E5-11, name: SPV, card: peak_hold, peak_a: 8, hold_a: 2}
    - {pin: E5-12, name: TCV, card: lowside_pwm, hz: 250}
  limits: {stall_rpm: 450, overspeed_rpm: 4600, spv_max_on_ms: 12}
  ```

  Pins and the tooth count are real; the currents, frequency and limits are illustrative; the real
  numbers live in `board_pins_revb.h` and the fault table.
- **Driver cards on a carrier** instead of one board per car: the core board
  (MCU, supervisor, relays, power, CAN) stays the same, and one or two small
  cards plug in for the car's actuator types.
- **A shared trigger library.** rusEFI and Speeduino already decode hundreds
  of tooth patterns; their formats are a good reference for ours.

**Recommended next step, if Connor wants to go further:** finish the KZJ95
bench and road tests first, since every claim above about hand-back rests on
them. Then pick one contrasting second car on paper (a 1990s port-injected
petrol is the most useful contrast) and write its car pack, to find out which
parts of the platform are really generic.

## Sources

- rusEFI scope (petrol port injection, no supported diesel):
  [rusEFI wiki](https://github.com/rusefi/rusefi/wiki/FAQ-Basic-Wiring-and-Connections),
  [forum, diesel status](https://www.rusefi.com/forum/viewtopic.php?p=30481)
- Piezo injector drive voltage (100-140 V):
  [SeoulTech paper](https://pure.seoultech.ac.kr/en/publications/development-of-diesel-piezo-injector-driver-using-microcontroller/);
  peak-and-hold and boost on solenoid injectors:
  [Energies 12(3):564](https://dx.doi.org/10.3390/en12030564),
  [US5717562A](https://patents.google.com/patent/US5717562)
- US tampering law and enforcement:
  [EPA expedited settlement, 2025](https://yosemite.epa.gov/OA/RHC/EPAAdmin.nsf/Filings/85258996005B720585258E100062C0CC/$File/Enclosure%202-Expedited%20Settlement%20Alleged%20Violations%20and%20Final%20Adjusted%20Penalty%20Summary.pdf),
  [DOJ pulls back criminal cases, civil remains](https://www.truckinginfo.com/news/justice-department-pulls-back-on-criminal-prosecution-of-diesel-emissions-delete)
- CARB aftermarket exemptions (Executive Orders):
  [CARB aftermarket parts](https://ww2.arb.ca.gov/our-work/programs/aftermarket-performance-and-add-parts)
- KZJ95 facts: this repo, [docs/ecu-revb](../ecu-revb/README.md),
  [FIRMWARE.md](../ecu-revb/FIRMWARE.md),
  [standalone-ecu/DESIGN.md](../standalone-ecu/DESIGN.md),
  [ECU_INTERPOSER_RESEARCH.md](../ECU_INTERPOSER_RESEARCH.md).
