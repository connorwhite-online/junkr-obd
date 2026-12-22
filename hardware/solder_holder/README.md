# Soldering holder for the rev B ECU board

![KZH-702](KZH-702_holder.png)

Two rectangular end frames that screw into the board's four M3 mounting holes.
The board then has two ways to sit on the bench: parts side up (push the
through-hole parts in) and solder side up (solder their legs). Lift it and
turn it over to switch. No hinge, no clamps, no helping hands.

This is version 2 (December 22). Version 1 used octagon frames that rested
every 45 degrees; you only need the two positions, so it was simplified.
If you have version 1 files (octagon shape), delete them and print these.

| File | What |
|---|---|
| `holder_left.stl` | Nucleo end (board x = 0, holes H1 and H3), engraved "L NUCLEO END" |
| `holder_right.stl` | Relay end (board x = 200, holes H4 and H2), engraved "R RELAY END" |
| `solder_holder.scad` | Source. Hole positions come from `kicad/ecu_revb/junkr_ecu_b.kicad_pcb` |

The two frames are different: the relay end's upper hole is at y = 30, the
Nucleo end's at y = 46. Print one of each.

## Print

- PETG if you have it (a stray touch from the iron won't mark it), PLA is fine.
- Outer face down as the STL comes, no supports. 0.2 mm layers, 4 walls, 20 % infill.
- Each frame is 160 x 100 x 16 mm, so it fits any common bed.

## Use

1. Screw each frame on with an M3 x 10 mm screw from the parts side into each
   tab (4 total, any head). The tabs have 2.8 mm pilot holes and the screw cuts
   its own thread, so no nuts. Snug, not tight.
2. Check the engraving: L at the Nucleo end, "PARTS SIDE UP" on top when the parts face up.
3. Parts side up: push the through-hole parts in. Hold them with Kapton or masking tape.
4. Turn it over ("SOLDER SIDE UP" now reads on top) and solder the legs.

Clearance: the board sits 50 mm off the bench either way up. Upside down, the
tallest part (Nucleo stack, about 28 mm) stays about 20 mm off the bench.
The frames touch the board only at the tabs under the four mounting holes, and
the tabs stay clear of the nearest leads (J8, 3 mm away).
The harness tails hang off the header edge; lift them out of the way before you roll.

Rebuild:

```sh
openscad -D 'part="left"'  -o holder_left.stl  solder_holder.scad
openscad -D 'part="right"' -o holder_right.stl solder_holder.scad
```
