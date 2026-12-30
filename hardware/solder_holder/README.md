# Soldering holder for the rev B ECU board (v3, no hardware)

![KZH-703](KZH-703_holder.png)

Two printed end frames. Nothing else to buy: no screws, no nuts, no clamps.

| File | What |
|---|---|
| `holder_left.stl` | Nucleo end (board x = 0, holes H1 and H3), engraved "L NUCLEO END" |
| `holder_right.stl` | Relay end (board x = 200, holes H4 and H2), engraved "R RELAY END" |
| `solder_holder.scad` | Source. Hole positions come from `kicad/ecu_revb/junkr_ecu_b.kicad_pcb` |

Version 3 (December 30). If you have older holder files (octagon v1, or v2
with screw holes), delete them and print these.

## Print

- Eono3D PHA, PLA or PETG. 0.2 mm layers, 4 walls, 20 % infill.
- Flat side down as the STL comes, no supports. Each frame is 160 x 58 x 15 mm.
- Print one of each: the relay end's upper hole is at y = 30, the Nucleo end's at y = 46.

## Use

1. **Slide the frames on.** Each frame has two jaws. Slide the board edge
   into them until the small bump in each jaw clicks into the mounting hole.
   L goes on the Nucleo end, with "PARTS SIDE UP" on top.
2. **Parts side up:** push the through-hole parts in.
3. **Flip onto a sponge.** Put an ordinary kitchen sponge (about 25 mm thick) on
   the bench. Cup a hand over the parts, turn the rig over and set it down on
   the sponge. "SOLDER SIDE UP" now reads on top. The parts face down, 31 mm
   above the bench, and the sponge pushes every one of them, short or tall,
   flat against the board. Solder the legs.
4. Work in the manual's order (C1/C3, then Q4/Q5/Q7, K1/K2, J7-J10, the Nucleo,
   then J1), a few parts at a time, so the sponge only has to cover one area.
   For the short headers (J7-J10, under 10 mm) fold the sponge or add a
   second one.

Clearance: the frames touch the board only at the jaws by the four mounting
holes, and the jaws stay clear of the nearest part (J8, 0.9 mm away at H4)
and of every solder joint. The parts-side jaw lip is 3 mm tall. The bump is a
45 degree cone, 2.6 mm wide, so it slides in and out without a tool. The
jaw opening is 1.9 mm for the 1.6 mm board.

Rebuild:

```sh
openscad -D 'part="left"'  -o holder_left.stl  solder_holder.scad
openscad -D 'part="right"' -o holder_right.stl solder_holder.scad
```
