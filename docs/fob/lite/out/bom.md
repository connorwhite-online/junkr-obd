# Bill of materials: JUNKR Key, Bluetooth build

## Printed parts

| Part | Qty | Material | Mass each | Mass source |
|---|--:|---|--:|---|
| Fob bottom shell | 1 | PETG | 8.42 g | solid mesh volume x density (upper bound: no infill model) |
| Fob lid | 1 | PETG | 7.34 g | solid mesh volume x density (upper bound: no infill model) |
| LOCK button cap | 1 | PETG | 0.2 g | solid mesh volume x density (upper bound: no infill model) |
| UNLOCK button cap | 1 | PETG | 0.2 g | solid mesh volume x density (upper bound: no infill model) |
| START button cap | 1 | PETG | 0.2 g | solid mesh volume x density (upper bound: no infill model) |

## Purchased parts

| Item | Qty | Unit price | Source / notes |
|---|--:|--:|---|
| Perfboard 21 x 8 holes (53.34 x 20.32 mm), 2.54 mm pitch, cut from a 50 x 70 | 1 | $1.00 | estimate |
| Wire 26 AWG, red + black, 40 mm each | 1 |  | XIAO BAT+ / BAT- pads (underside) to the battery leads; from the wire in the install kit |
| Double-sided foam tape 1 mm, 25 x 15 mm | 1 | $0.20 | estimate |
| Spare transponder chip, cloned from your key by a locksmith (Toyota 4C/4D) | 1 | $25.00 | only if immobiliser fitted; locksmith price estimate [VERIFY chip type with the locksmith] |
| 0.3 mm enamelled wire, 10 turns over the key cylinder ring + 2-core lead to the box | 1 | $2.00 | only if immobiliser fitted |
| PCB blade fuse holder + fuse (25 A x2, 1 A x1) | 3 | $1.50 | estimate |
| Screw terminal blocks: 6-way 30 A (power) + 12-way 5 mm (signals) | 1 | $4.00 | estimate |
| Box board: 2-layer PCB (to draw) or 70 x 90 perfboard with 2.0 mm2 bus wire on the 30 A paths | 1 | $5.00 | estimate |
| Enclosure about 100 x 70 x 40 mm, printed or Hammond 1591-style | 1 | $6.00 | estimate |
| Ignition switch Y-harness: Toyota I19 8-pin male + female housings, 6x 2.0 mm2 leads | 1 | $15.00 | [VERIFY] housing part numbers; estimate |
| Posi-Tap clip-on taps (pack of 10) | 1 | $12.00 | 7 used (9 with fob B locks); estimate |
| Hood pin switch, ground when open | 1 | $8.00 | estimate |
| Wire: 2.0 mm2 red 2 m, 0.5 mm2 multicolour 6 m, ring terminal | 1 | $8.00 | estimate |

## Fasteners

| Item | Qty | Unit price | Source / notes |
|---|--:|--:|---|
| M2 x 6 self-tapping screw (plastic) | 2 |  |  |

## Electronics

| Item | Qty | Unit price | Source / notes |
|---|--:|--:|---|
| Seeed XIAO nRF52840 | 1 | $9.90 | https://www.switch-science.com/products/8145 |
| Tact switch 6 x 6 x 4.3 mm, through-hole | 3 | $0.10 | estimate; one mesh holds all three |
| LiPo 402030, 3.7 V about 200 mAh, protected, with leads + 2 heat-shrink | 1 | $5.00 | estimate; leads joined to the two wires |
| Seeed XIAO nRF52840 (start box) | 1 | $9.90 | https://www.switch-science.com/products/8145 |
| Adafruit DRV8871 H-bridge breakout (3190), drives one latching relay | 2 | $7.50 | https://www.digikey.com.au/en/products/detail/adafruit-industries-llc/3190/6138098 |
| Latching (bistable) 12 V relay, >= 30 A, single coil: TE Micro Relay K bistable | 2 | $10.00 | K2 IG1, K3 IG2. [VERIFY] exact TE part number; price estimate |
| TE V23086-C1001-A403 12 V SPDT 30 A PCB relay | 3 | $2.50 | https://uk.rs-online.com/web/p/automotive-relays/6194369 |
| ULN2803A driver, DIP-18 | 1 | $1.00 | K1, K4, K5, K6 coils + LOCK, UNLOCK outputs; estimate |
| Omron G5V-1-DC12 signal relay (K6, immobiliser loop) | 1 | $2.50 | only if the truck has the immobiliser (EWD p. 389). Switches the loop, microamps |
| PC847 quad optocoupler, DIP-16 | 2 | $1.00 | 8 inputs from the truck, isolated; estimate |
| CD4538 dual monostable, DIP-16 (speed gate) | 1 | $0.80 |  |
| CD4081 quad AND, DIP-14 (speed gate) | 1 | $0.50 |  |
| Pololu D36V6F5 5 V step-down (up to 50 V in) | 1 | $8.00 | estimate |
| Resistors, diodes, caps, TVS (SMBJ24A) for the box | 1 | $4.00 | estimate |

Printed: 5 parts, 16.4 g. Purchased components: $177.10 (reference prices).
