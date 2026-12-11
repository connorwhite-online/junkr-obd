# JUNKR Key: remote start + push to start

Two fobs and one start box for the KZJ95 (1KZ-TE, automatic, RHD).

| | Fob A: keeps your receiver | Fob B: replaces it |
|---|---|---|
| Locks | old receiver, via the old fob's board inside fob A | start box (two wires to the door lock relay) |
| Remote start | start box | start box |
| Push to start | later (off for now) | later (off for now) |
| Old fob | still works | retired |
| Old receiver | stays | comes out |
| Size | 120 x 38 x 14 mm (bay is a placeholder) | 74 x 38 x 14 mm |

Both fobs use the **same fob board**, and both trucks use the **same start box**. Fob A only adds a bay that holds the old fob's circuit board, so its own buttons still talk to the old receiver.

Drawings (black and white, sources next to them):

- [KZF-801](drawings/KZF-801_two_fobs.png): the two fobs side by side
- [KZF-802](drawings/KZF-802_truck_wiring.png): how the start box wires into the truck
- [KZF-803](drawings/KZF-803_sequences.png): what the buttons do

**Open question for Connor:** what is the current receiver? The RHD wiring manual has no factory keyless entry, so it's either a JDM factory unit or an aftermarket alarm or engine starter (Comtec, Yupiteru and Carmate are common on JDM imports). Fob A's bay gets sized from the old fob's board. If the receiver turns out to be an engine starter already, it may already have outputs we can reuse.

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

Plus: alternator L / CHG (Y wire, pre-heat timer p. 367) for "engine running", the key unlock warning switch U1 for "key in", a new hood pin switch, and a START/STOP button on the dash.

Fob B only: the box grounds the door lock relay inputs for 0.4 s, the same as the door switch does: I21-5B LOCK (L-W) and I21-6B UNLOCK (L-Y), printed p. 469.

## Safety rules (the engine never stalls while driving)

1. Our relays sit **in parallel** with the key. The only part in series with the key is K5, and it's normally closed: a dead box means the key works as stock.
2. IG1 and IG2 are on **latching relays**. A reset, a crash or a voltage dip during cranking leaves them where they are. On boot the box reads "engine running" and stays in RUN.
3. A **hardware gate** sits in front of the relay OFF pulse: it only lets it through once there have been no speed pulses for 2 s, or START/STOP has been held 3 s. A firmware bug can't switch the engine off on the move.
4. The firmware never asks for IG off on the move either. The 24 host tests include a fuzz test: 300 drives with random brake, fob, key, hood and button inputs, plus random box resets. It fails if the engine stops on the move, and a deliberately broken build does fail it.
5. Losing the fob while driving only gives a warning.
6. Remote start: only in P or N, with the hood shut and no brake pressed. It waits for the glow lamp to go out, cranks for at most 4 s, makes 3 tries, then gives up. It runs for 15 minutes. If the brake is pressed or the shifter leaves P without the key in the cylinder, the engine goes off (only when stopped).

### Getting in after a remote start (key only)

1. Unlock, get in, put the key in and turn it to ON. The engine keeps running: the box is still holding the ignition, and the key now feeds it too.
2. Press the brake. The box sees the key in the cylinder (key-in switch) and hands over, so the engine is now yours. Shift and drive.
3. The box keeps its ignition relays latched while you drive as a backup to the key. Back home, in P: turn the key off and take it out, and the engine stops.

The box can't tell ON from ACC, because its relays sit in parallel with the key. It can tell the key is in, though, and nobody can steer without the key anyway, because the column lock stays on. A fob alone never hands over while push to start is off.
7. The 3 s emergency hold is the one deliberate way to switch off on the move, the same as OEM push-start cars. **Connor: tell me if you'd rather not have it.**

The logic is in `src/fob/start_logic.h`; run the tests with `pio test -e native -f test_fob`.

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
- The immobiliser (K5) means the key can't crank unless a paired fob has been in the cab within the last minute. Set `immobiliser = false` for pure stock.
- Gained: the start box radio is the same chip family as an iPhone's UWB, so phone-as-key can come later through the companion app. Qorvo says the DWM3001C works with Apple's U1/U2 chips [VERIFY with Apple's Nearby Interaction accessory docs].

## Build order

1. Bench: start box on 12 V with switches standing in for the truck. Check the latching relays survive a power cut and that the gate blocks OFF while a 10 Hz pulse runs into SP1.
2. Truck, sense only: log E8 and CHG during key starts and drives, and confirm NSW and G-IND levels.
3. Truck, remote start in the driveway, key in your pocket.
4. Later, if wanted: push to start (needs the steering lock choice).
