# JUNKR companion app: engine health and graphs on iPhone and CarPlay

Plan only. Nothing here is built yet.

**Short answer.** Yes, and it needs no special permission from Apple. Since
iOS 26, CarPlay shows an iPhone app's normal widgets and Live Activities. So
one iPhone app can:

- read the ECU over Bluetooth,
- keep every drive on the phone and graph it,
- put engine health on the CarPlay screen as widgets and a "drive" Live Activity.

CarPlay cannot be a live gauge. Widgets refresh every few minutes and a Live
Activity every few seconds. Live boost stays on the round dash gauge, which
reads CAN directly. CarPlay is for "is the engine OK, who is in control, and
how hot did it get". The phone app, used while parked, is where the graphs are.

To make it work across future boards (other cars too), every JUNKR board talks
the same way. A small **JUNKR Link** box speaks one Bluetooth protocol, and the
data describes itself (the jlog SCHEMA we already log). The app never hard-codes
a car: it reads a **vehicle profile** from the board and builds its screens
from that.

![data path](KZC-601_data_path.png)

## 1. What goes on which screen

| Screen | Speed | What it is for |
| --- | --- | --- |
| Round dash gauge (CAN) | live, 20-50 Hz | boost, EGT, coolant while driving. Alerts. Unchanged ([SENSORS_GAUGE_LOGGING.md](../SENSORS_GAUGE_LOGGING.md)) |
| CarPlay Live Activity (Dashboard) | seconds | this drive: who is in control, EGT, coolant, boost, any alert |
| CarPlay widgets (Home) | minutes | control state and last hand-back, engine health with today's peaks |
| CarPlay banner | when it happens | an alert (EGT HIGH, COOLANT HIGH, hand-back, CHECK ENGINE) |
| iPhone app | 10 Hz live, full rate from logs | graphs of every drive, scatter plots, trends across drives, log export |

![CarPlay mockups](KZC-602_carplay.png)

![iPhone app mockups](KZC-603_phone_app.png)

## 2. Apple's limits (checked December 2026)

| Thing | What Apple allows | Source |
| --- | --- | --- |
| Widgets in CarPlay | Any app's `systemSmall` widget shows in CarPlay on iOS 26. No CarPlay app or entitlement is needed. Shown in stacks left of the CarPlay Home screen, background removed. The driver picks them in Settings > General > CarPlay. Touch works on touchscreen cars. | [WWDC25 "Turbocharge your app for CarPlay"](https://developer.apple.com/videos/play/wwdc2025/216/), [StandBy and CarPlay widgets](https://developer.apple.com/documentation/widgetkit/adding-standby-and-carplay-support-to-your-widget) |
| Widget refresh | About 40 to 70 refreshes a day for a widget you look at often. Reloads asked for while the app is in the foreground do not count. So "minutes", not seconds. | [Keeping a widget up to date](https://developer.apple.com/documentation/widgetkit/keeping-a-widget-up-to-date) |
| Live Activities in CarPlay | A Live Activity started on the phone shows on the CarPlay Dashboard by itself, using the `small` activity family (the Apple Watch Smart Stack size). Without it, CarPlay falls back to the Dynamic Island compact views. If the Dashboard is not on screen, an update with an alert shows as a banner. No CarPlay entitlement needed. | WWDC25 session above, [Apple forum](https://developer.apple.com/forums/thread/849315) |
| Live Activity refresh | The app can update it from the background, for example while Bluetooth keeps it awake. Apple does not publish a rate. Expect a few seconds, and plan for iOS slowing it down. **Measure on the phone.** | [Apple forum on budgets](https://developer.apple.com/forums/thread/731715) |
| A full CarPlay app | Needs an Apple entitlement in a fixed category: audio, communication, driving task, EV charging, fueling, navigation, parking, public safety, quick food ordering, voice chat. Only fixed templates (lists and grids), no custom drawing, and Apple says to leave out maintenance features. **Not worth it for us.** Widgets and the Live Activity cover it. | [CarPlay guide](https://developer.apple.com/carplay/documentation/CarPlay-App-Programming-Guide.pdf), [9to5Mac Feb 2026](https://9to5mac.com/2026/02/18/ios-26-4-adds-support-for-voice-based-ai-apps-to-carplay/) |
| Wireless CarPlay | Uses the iPhone's Wi-Fi to talk to the head unit, so the phone cannot also sit on the `JUNKR-ECU` Wi-Fi while driving. **This is why the live link is Bluetooth.** Wi-Fi is only for downloading whole logs when parked. | |
| Bluetooth in the background | Core Bluetooth's background mode keeps the app getting data with the phone locked and CarPlay in front. iOS can relaunch the app when the box comes back in range. | Core Bluetooth background execution |

What the truck needs: a CarPlay head unit (aftermarket, as the 1996 dash has
none) and an iPhone on iOS 26 or later.

## 3. Hardware: JUNKR Link

Rev B has no radio. Its AUX connector J7 already carries the log UART, CAN,
12 V and 5 V. The Link is a small box on that connector:

- **ESP32-S3** (DevKitC-1 N8R8, the board we already use on the tap box) with
  **microSD**.
- J7 cable: log UART in, CAN through a TJA1051, 5 V from J7's 0.5 A PTC.
- Firmware: the rev A logger [`src/ecu_comms/main.cpp`](../../src/ecu_comms/main.cpp)
  (it already writes every jlog byte to the card, runs the Wi-Fi drive list,
  and uploads at home), plus a Bluetooth LE service (NimBLE).
- Parts about $25 (DevKitC, microSD socket, CAN transceiver, Micro-Fit plug, printed box).

The same Link firmware runs on any JUNKR board that sends jlog on a UART or
frames on CAN: the stage 1 tap box, rev B, and later boards for other cars.
That makes it the one thing the app talks to.

**Safety.** The Link is read-only to the ECU with one exception: **GO STOCK**
(the existing "App: back to shadow" request, hand-back in 5 ms per
[FIRMWARE.md](../ecu-revb/FIRMWARE.md)). Takeover can never be requested over
Bluetooth, from the app or from CarPlay. It stays on the RUN switch and the
Wi-Fi page, where the STM32 still checks every condition. The phone being
there or not changes nothing about how the engine runs.

## 4. The shared standard (what makes it modular)

Three pieces. Any board that provides them works with the app unchanged.

### 4.1 Bluetooth service "JUNKR v1"

One GATT service with five characteristics (UUIDs fixed once we build it).

| Characteristic | Direction | Content |
| --- | --- | --- |
| `info` | read | vehicle profile JSON (4.3), firmware versions, board id, serial |
| `live` | notify, 10 Hz | jlog frames: a SCHEMA when you connect, then SAMPLEs with only the live channels (about 20 values, about 60 bytes) |
| `health` | notify, 1 Hz and on change | control state, alerts, DTCs, drive peaks (4.4) |
| `files` | write + notify | list drives, read a drive in 4 KB chunks with CRC, mark one as downloaded |
| `command` | write, paired phones only | `GO_STOCK`, `ACK_ALERT`, set clock. Nothing else |

The live stream is jlog, the same framing as the log files
([`shared/ecu_log.h`](../../shared/ecu_log.h)). So the app, `tools/junkrlog.py`
and the SD card all parse one format. jlog already describes itself: every
stream starts with a SCHEMA (name, unit, type, scale per channel), so a board
can add channels without an app update.

Throughput: at 10 Hz with about 60 bytes a sample, live data is about 1 KB/s.
BLE with 2M PHY moves about 50-100 KB/s in practice, so the full-rate log of a
one-hour drive (about 30 MB) takes 5-10 minutes. That is fine in the driveway.
At home the phone can also use Wi-Fi (the existing `/api/drives` API) when
CarPlay is off.

### 4.2 Signal dictionary (core channel names)

Boards may log anything, but if a value is one of these it uses this name and
unit. The app's built-in screens are built only from core names. Units are
metric on the wire, and the app converts (°F and psi for Connor by default).

| Name | Unit | Meaning | Rev B source |
| --- | --- | --- | --- |
| `rpm` | rpm | engine speed | `rpm` |
| `speed` | km/h | road speed | `speed` |
| `pedal` | % | driver demand | `pedal` |
| `map` | kPa abs | manifold pressure (boost = map - baro) | `map` |
| `baro` | kPa abs | ambient | MAP node 0x103 |
| `ect` | C | coolant | `ect` |
| `iat` | C | intake air | THA (tap) |
| `egt` | C | exhaust before the turbo | `egt` |
| `oil_p`, `oil_t` | kPa, C | oil, when fitted | AUX later |
| `atf_t` | C | gearbox fluid | THO (tap) |
| `fuel_t` | C | fuel | THF (tap) |
| `vbatt` | V | battery | `vbatt` |
| `lambda` | - | wideband | `lambda` |
| `fuel_q` | mm3/stroke (diesel) or ms (petrol) | fuel per injection | `q` |
| `adv` | deg BTDC | injection or spark timing | `adv` |
| `control` | enum | 0 stock, 1 shadow, 2 taking over, 3 JUNKR driving, 4 locked out | `ho_state` + flags |
| `dtc` | bits | board faults | `dtc` |

Rev B logs most of these under these names already. A small rename table in
the Link firmware covers the rest (for example `ho_state` to `control`).

### 4.3 Vehicle profile

A JSON file on the Link's SD card, sent over `info`. It is what turns a generic
app into "your truck": the names, which channels matter, and the warning
limits. The same limits feed the dash gauge, so the two can never disagree.

```json
{
  "profile": 1,
  "vehicle": "1996 Toyota Land Cruiser Prado KZJ95",
  "engine": "1KZ-TE", "fuel": "diesel", "cylinders": 4,
  "board": "junkr-ecu-revb",
  "units": {"temp": "F", "pressure": "psi"},
  "limits": {
    "egt":   {"warn": 621, "alarm": 677, "hold_s": 2},
    "ect":   {"warn": 105, "alarm": 110},
    "atf_t": {"warn": 110, "alarm": 127},
    "boost": {"warn": 103, "alarm": 117},
    "vbatt": {"low": 12.4, "after_start_s": 10}
  },
  "carplay": {"activity": ["egt", "ect", "boost"], "widget": ["ect", "egt", "vbatt"]},
  "health": ["warmup", "peak_egt", "crank_v", "spool_rpm", "handbacks"]
}
```

Limits are in wire units (°C, kPa of boost). These match the gauge's alert
table: EGT 1150/1250 °F, coolant 221/230 °F, ATF 230/260 °F, boost 15/17 psi.

### 4.4 Health frame

Sent on `health`, and what the widgets and Live Activity show. The **Link**
works this out, not the phone, so alerts keep working when the app is asleep
and match the dash gauge's rules exactly.

- `control` and the last hand-back (time and reason bits from `E_HANDBACK`)
- active alerts (gauge numbering, as in CAN 0x115)
- this drive: time, peaks (EGT, coolant, boost, ATF), minimum volts
- DTC mask, sync losses, log status (recording, card free space)

## 5. CarPlay: what we build

| Piece | Shows | Refresh |
| --- | --- | --- |
| **Widget: Control** | STOCK / SHADOW / JUNKR DRIVING, last hand-back | minutes, plus a reload on every change while the app is awake |
| **Widget: Engine health** | coolant, EGT, battery bars with warn ticks, today's peak | minutes |
| **Widget: Last drive** (optional) | small EGT or boost sparkline for the last drive, with Swift Charts | after each drive |
| **Live Activity: Drive** | starts when the Link connects with the engine running and ends 2 min after engine off. Control state, EGT, coolant, boost, alert line | as often as iOS allows (seconds) |
| **Alert banners** | a Live Activity update with an alert when the Link raises one | when it happens |

Black text on a clear background, system fonts, no colour needed. CarPlay
removes the widget background.

## 6. iPhone app screens

1. **Health** (home): one line "ENGINE OK, control: STOCK", then cards with a
   sparkline across recent drives: warm-up time, peak EGT, cranking volts,
   spool rpm at 10 psi, hand-backs. Tap a card for its graph.
2. **Drive**: stacked time graphs sharing one cursor (rpm, boost, EGT,
   coolant, plus any channel you add), a stock/JUNKR control band along the
   bottom, alerts and hand-backs as markers. Pinch to zoom, scrub with a finger.
3. **Scatter**: any channel against any other, coloured (in black and white:
   hollow or filled) by a third, filtered by pedal or rpm, with the limits
   drawn in. Presets from the gauge plan: EGT against boost, real against
   ECU-seen boost, our Q against stock Q in shadow mode, boost against rpm at
   full pedal.
4. **Trends**: one number per drive over months: warm-up, cranking volts and
   glow time, peak EGT on climbs, spool rpm. A short "what it means" line,
   like "spool is 100 rpm later than in October: check for a boost leak".
5. **Live**: the same channels as the dash gauge at 10 Hz, for the passenger
   or the bench.
6. **Logs**: drive list, download state, share the `.jlog` file, upload to the
   off-board analysis later.

Built with SwiftUI, Swift Charts, Core Bluetooth, WidgetKit and ActivityKit.
Drives are stored as the raw `.jlog` plus a small summary in SwiftData. A
Swift port of the jlog decoder is checked against `tools/test_junkrlog.py`'s
test files, so both decoders agree.

## 7. Build order

| Step | What | Needs |
| --- | --- | --- |
| 1 | JUNKR v1 spec and signal dictionary in `shared/` (header + JSON schema), host tests | nothing |
| 2 | Link firmware: BLE service on the ESP32-S3, fed by a recorded `.jlog` on the bench so it works before the truck does | DevKitC |
| 3 | iPhone app: connect, live view, drive download, Drive and Scatter graphs | Mac with Xcode, iPhone |
| 4 | Widgets and the Drive Live Activity, tried in the Xcode CarPlay simulator and then in the truck | CarPlay head unit |
| 5 | Health trends, vehicle profile editor, upload | a few weeks of drives |

Steps 1 and 2 can start now, with recorded logs from the simulator rig
(`test_ecu_revb`). Nothing in the truck has to change until step 4.

## 8. Open questions

1. **Head unit.** Does the truck have a CarPlay head unit yet, and is it
   wired or wireless? Wireless rules out Wi-Fi for the live link (planned for
   already).
2. **Apple Developer Program** ($99 a year). Without it, an app you install
   from Xcode stops working after 7 days. With it, TestFlight installs last 90 days.
3. **Android.** Not looked at yet. The Bluetooth service is not tied to
   iPhone, so an Android app could use it later. The Wi-Fi PWA (the October
   plan) stays as the no-install fallback for any phone.
