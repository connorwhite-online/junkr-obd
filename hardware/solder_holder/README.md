# Soldering holder for the rev B ECU board (v4, no hardware)

![KZH-704](KZH-704_holder.png)

Two printed end frames. There's nothing to buy: no screws, nuts or clamps.
You also need one ordinary kitchen sponge.

| File | What |
|---|---|
| `holder_left.stl` | Nucleo end (board x = 0, holes H1 and H3), rails engraved "L" |
| `holder_right.stl` | Relay end (board x = 200, holes H4 and H2), rails engraved "R" |
| `jaw_test.stl` | Optional 4 g test piece: one jaw, to try on the bare board first |
| `solder_holder.scad` | Source. Hole positions come from `kicad/ecu_revb/junkr_ecu_b.kicad_pcb` |

Version 4 (December 30). Delete any older holder files (octagons, or ones with
screw holes or a click bump).

## Print (Bambu A1 mini, 0.4 mm nozzle, Eono3D PHA)

- Both frames fit on one plate. Flat side down as the STL comes, **no supports, no brim**.
- 0.2 mm layers, 4 walls, 20 % gyroid infill. Use the PHA filament preset (70 °C bed).
- Sliced at these settings in PrusaSlicer 2.7 with a 180 mm bed: no warnings, 29 g for
  both frames, no supports needed. The only overhangs are the engraved rail
  letters (0.5 mm deep) and the jaw gussets, which stay under 40°.
- If a corner lifts on your plate, add a 5 mm brim. A 9 mm wide ring frame in PHA
  shouldn't need one.

## Use

1. **Try the jaw (optional, about 15 min).** Print `jaw_test.stl` and push it onto the
   bare board at hole H1 (left edge, 46 mm from the harness edge). It should slide
   on firmly and hold the board when you lift it.
2. **Push the frames on.** Each frame has two jaws with a tapered slot. Push the
   board edge in until it's snug. The slot narrows from 2.5 mm to 1.2 mm, so any
   board from 1.44 to 1.76 mm thick wedges tight at some point along it.
   L goes on the Nucleo end, "PARTS SIDE UP" on top. To take a frame off, wiggle
   it and pull it straight out.
3. **Parts side up:** push the through-hole parts in.
4. **Flip onto a sponge.** Put the sponge on the bench, soft side up. Cup a hand
   over the parts, turn the rig over and set it on the sponge. "SOLDER SIDE UP" now
   reads on top. The board is 31 mm above the bench and the sponge presses
   the parts flat against it. Solder the legs.
5. Work in the manual's order, a few parts at a time, with the sponge under
   just that group: C1/C3, then Q4/Q5/Q7, K1/K2, J7-J10, the Nucleo, and J1 last.
   For the short headers (J7-J10, under 10 mm), fold the sponge so it reaches them.
   If a stiff sponge lifts the rig off its rails, squeeze less sponge under it or
   use a softer one. The parts stay pressed either way.

## Why it holds

- The frames touch the board only at the jaws by the four mounting holes. The
  jaws clear every part and solder joint (the closest is J8, 0.9 mm from the H4 jaw).
- The taper is 8.5° on one face. That's below the friction angle of plastic on
  solder mask, so the wedge locks on its own. Pushing harder seats it deeper.
- With the solder side up, the sponge pushes the board into the thick lower
  jaws, not the thin ones. Gravity only hangs the board's own weight (about
  200 g) on the upper jaws, which are 3 mm thick with a gusset behind them.
- In use, the jaws are only loaded across the layer lines by board weight and
  sponge force. Each jaw root is 10 x 11 mm.

## What hasn't been tested

The grip strength and how deep the board seats in PHA. Shrinkage of the slot
only changes how deep the board seats (each 0.1 mm moves it 0.7 mm), and even
the worst case covers 3.7 mm of board. That's why `jaw_test.stl` is there.

Rebuild:

```sh
openscad -D 'part="left"'     -o holder_left.stl  solder_holder.scad
openscad -D 'part="right"'    -o holder_right.stl solder_holder.scad
openscad -D 'part="jaw_test"' -o jaw_test.stl     solder_holder.scad
```
