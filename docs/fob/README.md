# JUNKR Key: remote start + push to start

Two fobs and one start box for the KZJ95 (1KZ-TE, automatic, RHD).

| | Fob A: keeps your receiver | Fob B: replaces it |
|---|---|---|
| Locks | old receiver, via the old fob's board inside fob A | start box (two wires to the door lock relay) |
| Remote start | start box | start box |
| Push to start | later (off for now) | later (off for now) |
| Old fob | still works | retired |
| Old receiver | stays | comes out |
| Size | 117 x 32 x 16 mm (bay is a placeholder) | 71 x 25 x 16 mm |

Both fobs use the **same fob board**, and both trucks use the **same start box**. Fob A only adds a bay that holds the old fob's circuit board, so its own buttons still talk to the old receiver.

Drawings (black and white, sources next to them):

- [KZF-801](drawings/KZF-801_two_fobs.png): the two fobs side by side
- [KZF-802](drawings/KZF-802_truck_wiring.png): how the start box wires into the truck
- [KZF-803](drawings/KZF-803_sequences.png): what the buttons do
- [KZF-804](drawings/KZF-804_install.png): installing the start box
- [KZF-805](drawings/KZF-805_fob_stack.png): the fob core's component stack and build volume (54.6 x 20.4 x 10.9 mm), for designing an enclosure. CAD: `hardware/fob/core/junkr_fob_core.step` (one named solid per part) and `junkr_fob_envelope.stl`
- [KZF-806](drawings/KZF-806_sandwich_concept.png): enclosure concept, PET / TPU / PET sandwich (TPU seal skirt, membrane and flex domes). CAD: `hardware/fob/concept/`

Each drawing has a PNG (300 dpi, or 220 dpi for the A3 sheets) and a vector PDF next to it. The 3D line art
comes from `docs/fob/art/` (the core and concept CAD in build123d, rendered by the same three.js line renderer
as the ECU manual); the build guide's step pictures are made there too (`guide_art.py`).

**Open question for Connor:** what is the current receiver? The RHD wiring manual has no factory keyless entry, so it's either a JDM factory unit or an aftermarket alarm or engine starter (Comtec, Yupiteru and Carmate are common on JDM imports). Fob A's bay gets sized from the old fob's board. If the receiver turns out to be an engine starter already, it may already have outputs we can reuse.

## The build: Bluetooth-only (Connor, 2026-12-11)

Remote start only, the key does the handover, so the ultra-wideband (UWB) distance check has nothing to do yet. The build uses a **Seeed XIAO nRF52840** ($9.90, Bluetooth with USB-C and battery charging built in) in the box and in each fob. Everything is through-hole and hand-solderable. The safety rules, the logic and the tests are unchanged. UWB and push to start can come back with Rev C.

| | Cost (reference prices and estimates, 2026-12-11) |
|---|---|
| Start box | about $90. Most of it is 2 latching 30 A relays ($10 each, [VERIFY] part number) and their 2 DRV8871 driver boards ($7.50 each) |
| Each fob | about $17 (XIAO, 3 switches, LiPo, perfboard) plus about 21 g of PETG |
| Install parts | about $45 (Y-harness housings, Posi-Taps, hood switch, wire) |
| **Total, box + 1 fob** | **about $150**; a second fob adds about $17 |

Full BOM, wiring table and the illustrated fob build guide (Loadpath docpack, from `lite/junkr_key_lite.docs.json`): `lite/out/bom.md`, `lite/out/wiring.svg`, `lite/out/guide.pdf`. Rebuild with `python3 lite/make_manifest.py && python -m loadpath docpack lite/junkr_key_lite.docs.json --out lite/out`.

**Install** ([KZF-804](drawings/KZF-804_install.png)): **1 plug, 7 clip-on taps, 1 ground bolt, 1 new hood switch**, nothing cut, all around the steering column.

1. Ignition switch: unplug, fit the Y-harness, replug (6 heavy wires to the box).
2. Key-in switch U1: clip-on tap.
3. to 7. Back of the gauge cluster (4 screws): tach C13-15, charge lamp C13-11, glow lamp C14-12, speed C12-1 (V-W), brake lamp C12-8 (R-W, lit = hand brake on). From EWD269F printed pp. 504-506. Check each with a meter first: key ON engine off, then running.
8. Brake pedal switch: clip-on tap (+12 V when pressed).
9. Ground: ring terminal on a dash bolt.
10. Hood pin switch: new, one wire through the firewall grommet.
11. and 12. (fob B only) door lock lines L-W and L-Y.

The ECU plug E8 isn't needed for this build: the cluster has the same signals right next to the column. The box reads "running" as tach turning **or** charge lamp out. There's no P/N sensor: the neutral start switch still blocks cranking in gear, the hand brake must be on, and brake = engine off without the key.

**Inside the box**: XIAO, 2x DRV8871 (latching IG relays), ULN2803 (K1, K4, K5, K6, lock outputs), 2x PC847 optocouplers (8 isolated inputs), CD4538 + CD4081 speed gate (blocks IG-off while speed pulses arrive), 5 V buck, 25 A + 25 A + 1 A fuses, screw terminals. Next step: draw it as a 2-layer through-hole board.

## The original design (UWB), for later

## How it works

- **Fob**: Qorvo DWM3001C module (nRF52833 Bluetooth LE + DW3110 ultra-wideband (UWB) in one 27 x 19 mm module), three buttons (LOCK, UNLOCK, START), an LED, a 200 mAh LiPo and USB-C charging.
- **Start box**: the same DWM3001C as the radio and brain, plus relays. It sits under the dash by the steering column and plugs in between the ignition switch and its plug (a Y-harness, nothing cut).
- **Radio**: Bluetooth LE long range (coded PHY, about 100 m) for button presses. Every press is signed: AES-128 CMAC over a rolling counter, so a recorded press can't be replayed.
- **Distance**: for push to start and for taking over a remote-started engine, the box measures how far the fob is with UWB (secure ranging with STS). The fob has to be within about 1.5 m. Unlike Bluetooth signal strength, a relay box can't fake that distance, so the "relay attack" used to steal keyless cars doesn't work.
- **Pairing**: key ON, brake held, then hold LOCK + UNLOCK on the new fob for 5 s. The box stores up to 4 fobs.

## Truck connections (from EWD269F, RHD pages)

Ignition switch I19 (printed p. 354 and p. 444):

| Pin | Name | Wire | Start box |
|---|---|---|---|
| 2 | AM1 (50A AM1) | W-L | feed for K1, K2 |
| 3 | ACC | L-R | K1 ACC, in parallel with the key |
| 4 | IG1 | B-Y | K2 IG1, **latching**, in parallel |
| 7 | AM2 (30A AM2) | W-R | feed for K3, K4 |
| 6 | IG2 | B-R | K3 IG2, **latching**, in parallel |
| 8 | ST2 | B-W | K4 ST in parallel; K5 ST cut (normally closed) in series with the key |

ST2 still runs through the neutral start switch to the starter relay, so the starter can't crank outside P or N, whatever the box does.

Sense inputs (all at ECU plug E8, glovebox side, from `hardware/ecu_interposer/pinout_kzj95_at.csv`):

| Pin | Signal | Wire | Used for |
|---|---|---|---|
| E8-4 | STP | G-W | brake pedal |
| E8-22 | NSW | B-W | P or N [VERIFY level on the bench] |
| E8-9 | SP1 | V-W | speed pulses (logic and the hardware gate) |
| E8-7 | G-IND | R | glow lamp: crank only once it goes out |
| E8-14 | IGSW | B-O | IG is really on |
| E8-18 | TAC | B | tach: engine running (second source, with CHG) |

Plus: alternator L / CHG (Y wire, pre-heat timer p. 367) for "engine running" (CHG **or** TAC counts as running), the parking brake switch (brake warning lamp wire, [VERIFY colour]), the key unlock warning switch U1 for "key in", a new hood pin switch, and a START/STOP button on the dash.

Fob B only: the box grounds the door lock relay inputs for 0.4 s, the same as the door switch does: I21-5B LOCK (L-W) and I21-6B UNLOCK (L-Y), printed p. 469.

## Safety rules (the engine never stalls while driving)

1. Our relays sit **in parallel** with the key. The only part in series with the key is K5, and it's normally closed: a dead box means the key works as stock.
2. IG1 and IG2 are on **latching relays**. A reset, a crash or a voltage dip during cranking leaves them where they are. On boot the box reads "engine running" and stays in RUN.
3. A **hardware gate** sits in front of the relay OFF pulse: it only lets it through once there have been no speed pulses for 2 s, or START/STOP has been held 3 s. A firmware bug can't switch the engine off on the move.
4. The firmware never asks for IG off on the move either. The 27 host tests include a fuzz test: 300 drives with random brake, fob, key, hood and button inputs, plus random box resets. It fails if the engine stops on the move, and a deliberately broken build does fail it.
5. Losing the fob while driving only gives a warning.
6. Remote start: only in P or N, with the hood shut and no brake pressed. It waits for the glow lamp to go out, cranks for at most 4 s, makes 3 tries, then gives up. It runs for 15 minutes. If the brake is pressed or the shifter leaves P without the key in the cylinder, the engine goes off (only when stopped).

### Getting in after a remote start (key only)

1. Unlock, get in, put the key in and turn it to ON. The engine keeps running: the box is still holding the ignition, and the key now feeds it too.
2. Press the brake. The box sees the key in the cylinder (key-in switch) and hands over, so the engine is now yours. Shift and drive.
3. The box keeps its ignition relays latched while you drive as a backup to the key. Back home, in P: turn the key off and take it out, and the engine stops.

The box can't tell ON from ACC, because its relays sit in parallel with the key. It can tell the key is in, though, and nobody can steer without the key anyway, because the column lock stays on. A fob alone never hands over while push to start is off.
7. The 3 s emergency hold is the one deliberate way to switch off on the move, the same as OEM push-start cars. **Connor: tell me if you'd rather not have it.**

The logic is in `src/fob/start_logic.h`; run the tests with `pio test -e native -f test_fob`.

## The engine immobiliser (if your truck has it)

The 1KZ-TE was offered **with an engine immobiliser** (EWD269F printed p. 389, marked "*1 w/ Engine Immobiliser"). If fitted, a coil ring around the key cylinder (T4, transponder key amplifier) reads a chip in the key head, and the transponder key computer (T5) only tells the engine ECU to run (EFII/EFIO lines) when it reads a registered key. A remote start has no key in the cylinder, so without help the engine cranks, fires and dies.

**How to tell**: a grey or black plastic ring around the ignition barrel with a thin lead, and a security light on the dash that flashes with the key out. A key with a thick plastic head usually carries the chip.

**What we do** (the standard remote-start method): a locksmith clones the key's chip onto a spare chip. The spare chip sits in a 10-turn loop of wire taped over the key cylinder ring, and the loop is broken by **K6**, a small relay in the box. K6 closes only while the box itself is starting the engine (preheat, crank, and 5 s after it starts), never with a key in the cylinder and never on the move. The rest of the time the loop is open and the ring can't see the spare chip. Tested in `test_fob` (the model truck won't start without the bypass when the immobiliser is fitted; the fuzz drives fail if K6 ever closes with the key in or while moving).

**What it costs in security**: someone would have to get under the dash, find the box and short K6 to use the spare chip. That's the same trade every bypass-type remote start makes. The ECU checks the key only at start [VERIFY on the truck: if the engine dies when K6 opens 5 s after starting, raise `imm_hold_ms` to 900000 to hold K6 for the whole 15 min remote run].

**Flip key**: the blade can move to a flip-out blade in the fob (Kaba Ilco TOY43FB, TOY43 profile). Its chip goes in the fob near the blade pivot, either the original chip moved over or a new one programmed by a locksmith.

**Slim fob v2 (KZF-807, `docs/fob/art/fob2.py`, STEP in `hardware/fob/v2/`)**: 57.0 x 28.7 x 6.8 mm, 10 cm3 with the key blade inside. Narrow 44 x 16 board with the nRF52840 module and a 2 mm LiPo side by side underneath; three full-width pads in a row (UNLOCK, LOCK, START). The blade swings out of the end opposite the USB-C (centred on its face). The blade boss sits in a 0.6 mm stainless clevis on a riveted pin, on a steel spine screwed to the PET base (target 3 N.m, [VERIFY] by test). The transponder chip rides in the release button. Raised chubby icons on the pads.

## Dangers, and what handles each

| Danger | What stops it |
|---|---|
| **Remote start in a closed garage (carbon monoxide).** | Nothing in the box can tell. **Never remote start indoors or in an attached garage.** The fob says so on the back of the manual card. 15 min max run. |
| Starter firing on a running engine (re-pressing START, key twisted to START) | The logic never cranks if CHG **or** TAC says running (two separate signals); a check right at the output; K5 also blocks the key's START while the engine runs. Tested, and the fuzz drives fail if it ever happens. |
| Truck rolling away after a remote start | The neutral start switch is in the starter wiring (no crank in gear, hardware). It can't tell P from N, so remote start also needs the **hand brake on**. Brake or shifter moved without the key in = engine off. |
| Engine stopping while driving | Latching relays, the hardware gate, never-stall logic (see above). |
| Box crashes during a remote run | On reboot it sees running + parked + no key and **resumes the remote run with its timer**, so it still switches off on its own. Tested. |
| Box completely dead with the latching relays on | The engine keeps idling, and a dead box can't see the brake. **Pull the box's two 25 A fuses**: they're its kill switch. Keep a fuse puller in the glovebox. |
| Short in the new wiring | **Own fuses on both taps**: 25 A on the AM1 tap, 25 A on the AM2 tap (blade fuses on the Y-harness, 2.0 mm² wire), plus 2 A on the logic supply. The stock 50 A AM1 / 30 A AM2 fuses are too big to protect thin added wire. |
| Starter relay contact (K4) welding | K4 only switches the starter relay coil (about 0.2 A), so welding is very unlikely. The box also watches STA (E8-11): starter signal with no crank asked for = fault LED. [bench check] |
| Spare transponder chip (immobiliser trucks) | It's in a loop that's broken by K6, which only closes while the box starts the engine, never with a key in. Someone has to reach the box under the dash to use it. |
| Theft while it idles | Doors stay locked, the column lock stays on (no key), brake or shifter without the key = engine off, K5 stops key-blank cranking. |

## Push to start and the steering lock

**Decision (Connor, 2026-12-11): remote start only for now.** You drive with the key as usual. Push to start stays in the code behind `Config::push_start` (off by default) and is tested, so it can come later. It needs a choice about the column lock first: a spare key parked at ACC (reversible), or removing the lock (can't be undone). The START/STOP button and its wiring can be left out of the first build.

## Parts (rough)

Per fob, about $65:

- Qorvo DWM3001C ($40 to $50)
- 402030 LiPo ($5)
- MCP73831 charger
- TPS7A02 3.3 V LDO
- 3x tact switches
- LED
- USB-C receptacle (GCT USB4105)
- 34 x 60 mm 2-layer PCB
- Printed shell: `hardware/fob/stl/` (PETG or MJF PA12, 2x M2 x 6 self-tapping screws, 3 printed caps)

Start box, about $120:

- DWM3001C
- 2x bistable 30 A relays (TE Micro Relay K latching, [VERIFY part number]) with 2x small H-bridges
- 3x 30 A PCB automotive relays (K1, K4, K5 using its NC contact)
- 74LVC1G123 gate
- 60 V buck to 3.3 V
- TVS
- 9 protected inputs
- 2x lock MOSFETs
- Y-harness for I19 ([VERIFY] Toyota housing numbers)
- E8 sense tap
- Hood pin switch
- 19 mm illuminated START/STOP button

## What changes, and what you lose

- Fob B removes the old receiver. If it also runs an alarm or siren, that goes unless we add it to the box. This is why the receiver question matters.
- Our own extra immobiliser (K5, separate from Toyota's transponder one) means the key can't crank unless a paired fob has been in the cab within the last minute. Set `immobiliser = false` for pure stock.
- Gained: the start box radio is the same chip family as an iPhone's UWB, so phone-as-key can come later through the companion app. Qorvo says the DWM3001C works with Apple's U1/U2 chips [VERIFY with Apple's Nearby Interaction accessory docs].

## Why not just fire the starter relay, and the ECU boards

Firing the starter alone doesn't start a diesel. IG1 and IG2 have to be on first, and stay on: they power the ECU, the pump's fuel cut and the glow timer. The glow plugs need a few seconds before cranking, and the ignition has to stay on for the whole run. That's why the box has the IG relays and the glow-lamp input, not just a starter relay.

**Rev B** (the board being built now) can't do this out of the box. It only drives the pump's SPV and TCV, it has no ignition-switch wiring, and its Nucleo has no radio.

**Rev C** brings the radio back on board, so the two can merge:

- The **logic** (`src/fob/start_logic.h`) is plain C++ with no hardware calls, so it can run as-is on the Rev C MCU or on the start box's nRF52833.
- The **power pod** (Y-harness at I19, K1-K5, the 25 A fuses and the hardware gate) stays a small separate board at the steering column. High-current ignition wiring shouldn't run across the dash to the ECU behind the glovebox. The pod and the ECU are joined by one small cable: K1-K5 drive lines, the gate's speed input, and 12 V/GND.
- **Shared signals**: Rev C already sees speed (SP1), brake (STP), NSW, the glow lamp and engine speed at the ECU plugs. In a merged build the pod reads them from the ECU over CAN or that cable, so there's no second E8 sense tap. The CAN frames get reserved next to the 0x120 gauge range when Rev B/C CAN is written.
- **Radio**: the fob protocol (signed BLE presses, UWB ranging) stays the same. Rev C needs a UWB part as well as BLE to take over from the start box's DWM3001C. That's worth putting on the Rev C list now.

Until Rev C exists, the start box is self-contained and doesn't need the ECU at all.

### Option: built into Rev C (no separate box)

| | Separate start box (BLE-only) | Built into Rev C |
|---|---|---|
| Radio + logic | XIAO nRF52840 in the box | Rev C's own radio and MCU |
| Sense wiring | own E8 tap (about 6 wires) | none: Rev C already reads them at the ECU plugs |
| At the column | the box (Y-harness, K1-K5, fuses, gate) | relay pod only: Y-harness, K1-K5, 25 A fuses, gate |
| Parts | about $60 | about $55-65 for the pod. Most of the cost is the 5 relays (the two latching ones are about $10 each), fuse holders and the Y-harness housings, so dropping the radio saves little |
| Link | none | one cable from Rev C behind the glovebox to the pod (drive lines + speed for the gate + 12 V/GND) |
| Fobs | about $20 each (XIAO) | same |
| When | now | when Rev C is built |

The pod keeps its own hardware gate and latching relays, so the never-stall rules don't depend on the Rev C firmware. Plan: build the BLE start box now if you want remote start this winter, then move its logic into Rev C and turn the box into the pod (its relay section is the pod).

## Build order

1. Bench: start box on 12 V with switches standing in for the truck. Check the latching relays survive a power cut and that the gate blocks OFF while a 10 Hz pulse runs into SP1.
2. Truck, sense only: log E8 and CHG during key starts and drives, and confirm NSW and G-IND levels.
3. Truck, remote start in the driveway, key in your pocket.
4. Later, if wanted: push to start (needs the steering lock choice).
