# EGT + wideband on rev B, no welding

![KZB-503](drawings/KZB-503_exhaust_sensors.png)

## Where it stands

- **Board: done.** AUX J7 (Micro-Fit 2x6) has two 0-5 V inputs, AN1 on pin 7
  and AN2 on pin 8, plus 12 V and GND. Each input goes through a 100k/150k
  divider to the Nucleo ADC (PF6, PF7). The divider pulls an unplugged
  input to 0 V, so rev B needs no 1 MΩ pull-downs (the rev A note in
  `docs/standalone-ecu/EXHAUST.md` doesn't apply). Its 250 kΩ load suits
  both boxes below.
- **Firmware: done.** `src/ecu/stm32_b/main.cpp` reads both into
  `aux_v[]`, and `core/exhaust.h` logs `egt` and `lambda`, derates fuel on
  high EGT, and trims the smoke limit from lambda. To switch it on, set
  `aux_use = {AuxUse::Egt, AuxUse::Wideband}` in `src/ecu/core/calib.h`.
- **Still to do:** the outside half, which is the parts below, the two
  mounts, and one small harness.

## How it helps the rev B trials

1. **Shadow drives** (stock ECU fueling): EGT and lambda are logged next to
   everything else. That shows where the stock smoke limit sits and how hot
   the truck runs when towing or climbing, before JUNKR fuels at all.
2. **Takeover drives:** EGT derate is the safety net. If the exhaust gets
   too hot while JUNKR fuels, it pulls fuel. The rich floor (λ < 1.10)
   catches a boost leak.

Neither sensor is needed for the first parked takeover. Both should be in
before the first takeover on the road.

## Mounts: no welding

There's no no-weld way to put a probe **before** the turbo. That means
taking the manifold off to drill and tap it. So start **after** the turbo,
on the straight front pipe, with band clamps. Each needs one drilled hole.

| Sensor | Mount | Fits pipe OD | Hole |
|---|---|---|---|
| EGT | [Innovate 3869](https://www.cspracing.com/innovate-3869-clamp-for-egt-probe/inv-3869/) band clamp, ~$25. It takes a 3/16" probe. | 1-9/16" to 2-1/2" | 3/16" |
| Wideband | [GlowShift clamp-on bung](https://www.glowshiftdirect.com/blog/easier-install-with-clampon-wideband-oxygen-sensor-bung-adapters/) (1-3/4"-2", 2-1/4"-2-1/2", 2-3/4"-3", 3-1/4"-3-1/2") or [AEM 30-2355-200/-300](https://frsport.com/aem-electronics-30-2355-300-no-weld-o2-oxygen-sensor-bung-mount-3-0), M18x1.5 | per size | 7/8" to 15/16" |

- GlowShift's own clamp-on EGT bracket (GS-EGT-BRK-2) fits only 3-1/8" to
  5" pipe and only their V2 probes. It won't fit the stock front pipe.
- One buyer found GlowShift's 2-1/4"-2-1/2" O2 clamp too small for 2.5"
  pipe. Measure first and pick the size with the pipe in the middle of its
  range.
- **Measure:** wrap a string around the front pipe just after the turbo
  flange. Outside diameter = length / 3.14.
- EGT 75-150 mm after the turbo, probe tip in mid-stream. Wideband
  300-450 mm after the turbo, tip between 10 and 2 o'clock so water runs off.
  Keep it away from the flex joint, and from any leak upstream.

### Post-turbo EGT reads lower

After the turbo, EGT reads roughly 100-200 °C lower than before it under
load, and it lags. The derate defaults (650 → 750 °C) are pre-turbo numbers.
For a post-turbo probe, start at `egt_derate_start_c = 550`,
`egt_derate_end_c = 650` [VERIFY]. Shadow logs will show the real gap. Move
the probe pre-turbo later only if the logs say it's needed.

## Parts

| Part | Qty | ~Price | Where |
|---|---|---|---|
| 14Point7 Spartan 3 Lite v2 **with LSU 4.9** | 1 | $135 | [14point7.com](https://www.14point7.com/products/spartan-3-lite-v2) / [DIYAutoTune](https://diyautotune.com/products/spartan-3-lite-v2-wideband) |
| Clamp-on M18 O2 bung, sized to the pipe | 1 | $20-40 | GlowShift or AEM (table above) |
| Reveltronics EGT-K amplifier (0-5 V = 0-1250 °C, 8-32 V) | 1 | see site | [reveltronics.com](https://www.reveltronics.com/en/products/egt-k-thermocouple-amplifier-type-k-0-5v) |
| Type K probe, 3/16" sheath, exposed or fast tip | 1 | $30-60 | Innovate or any 3/16" probe |
| Innovate 3869 EGT band clamp | 1 | $25 | above |
| Type K extension wire, 2 m | 1 | $10 | any |
| Molex 43025-1200 (J7 plug) + 43030-0007 crimps | 1 + 6 | $3 | Mouser/DigiKey |
| Add-a-fuse tap + 5 A fuse (Spartan includes a fuse holder) | 1 | $8 | any |
| 20 AWG wire, heat-shrink | | have | from the tail-wire kit |

About $300 in all, with the EGT amp the one price still to check.

## Wiring

| J7 pin | Goes to |
|---|---|
| 3 (+12 V, 0.5 A PTC) | EGT amp + |
| 4 (GND) | EGT amp GND |
| 7 (AN1) | EGT amp out |
| 8 (AN2) | Spartan linear out |
| 6 (GND) | Spartan signal ground |

- The Spartan's heater power comes from its own 5 A fused ignition feed and
  a chassis ground, never from J7.
- Program the Spartan linear output for at least λ 0.7-2.0 (diesels run
  lean), then put its 0 V and 5 V lambda into `wb_v0/wb_l0/wb_v1/wb_l1`.
- Run the thermocouple in Type K wire all the way to the amp. Copper in
  between adds an error.

## Bench check before the truck

1. J7 plugged, sensors unplugged: `egt_v` and `wb_v` read about 0 V.
2. Bench supply 2.50 V on pin 7: `egt` ≈ 625 °C. On pin 8: `lambda` sits mid-span.
3. In the truck, Spartan in free-air calibration per its manual, then a
   shadow drive. Lambda should read high (lean) at idle and drop under load.
