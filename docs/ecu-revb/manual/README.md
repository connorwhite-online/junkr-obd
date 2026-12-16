# JUNKR ECU rev B: assembly manual

[JUNKR_ECU_revB_Assembly_Manual.pdf](JUNKR_ECU_revB_Assembly_Manual.pdf) is a 40-page, IKEA-style build guide
for the rev B board as ordered: JLCPCB fitted the 151 SMD parts, and you fit the 17 hand parts, crimp the three
tails, flash both chips, run the bench checks, then plug it in beside the stock ECU, log shadow drives and do
the first takeover parked. It is written for someone who has never soldered.

The pictures carry the instructions. Words are short numbered lines that match the bubbles in the picture and
say only what a picture cannot: a number, a temperature, a warning. One big step number per page, with chips
for the parts, tip and time. Pages:

| Pages | What |
|-------|------|
| 1-5 | Cover, safety and order of work, tools and iron settings, parts with counts, incoming board check |
| 6-13 | Learn: soldering (4 pages), practice exercises, crimping (3 pages) |
| 14-30 | Build: steps 1 to 14 with checkpoints 1 to 4 |
| 31-32 | Flash both chips, bench check and final inspection |
| 33-35 | In the truck: what plugs into what, shadow drives with a laptop logging over the Nucleo's USB, first takeover (parked) |
| 36-40 | Troubleshooting, tail pin tables, build record |

The pipeline is reusable: the `ship-documentation` skill in connorwhite-online/loadpath describes the same
method for any PCB or harness kit (see its "Electronics kits" section).

## Rebuilding

Every board drawing is generated from `kicad/ecu_revb/junkr_ecu_b.kicad_pcb`, so positions and pin numbers
match the real board.

```
cd docs/ecu-revb/manual/src
python3 build.py --check     # writes ../*.html and ../*.pdf, reports any page that overflows
```

Needs Python 3 and Node with Playwright (Chromium). The text is in `content.py`.

### The drawings are rendered from 3D models

Every picture of a real object is hidden-line art rendered from a dimensioned 3D model, not drawn by hand:

- **The board** (`la/scene.py`): every footprint placed from the KiCad PCB with KiCad's own STEP models;
  J1 (TE 176122-6), the Micro-Fit headers, the fuses and the Nucleo are modelled from their datasheets.
  `fig3d.py` makes the board views (placement, insertion lines, solder-side pad marks, tail maps).
- **Hand skills and parts** (`la/kit.py`, `la/tools.py`, `fig3dk.py`): plated holes cut in half with real
  1.6 mm FR4 and copper, solder fillets for each defect, Hakko-style tips, TE 040/070 receptacles open and
  B-crimped, crimp dies, a housing cavity cut away, the tools plate and the parts plate.
- **The renderer** (`la/render.html`, run by `la/render.js` in headless Chromium with three.js): silhouettes
  and part edges from a depth/ID buffer, creases from normals, and section caps hatched like a service manual
  (FR4 45°, metal the other way, copper solid, solder grey). Renders are cached by job in `$LA_ROOT/cache`.

One-time setup (fetches the KiCad STEP models, installs three.js, builds `board.glb` in `$LA_ROOT`,
default `/home/user/la`):

```
pip install trimesh manifold3d shapely scipy cascadio pillow
python3 la/setup.py
```

Schematic-only diagrams (meter dials, bench lead, JP2, tail route, plug face numbering) are still drawn in
`ill_bench.py`, `ill_parts.py` and `ill_crimp.py`. `python3 gallery.py ill_parts out.html` previews one
module's figures.

## How the connector facts were settled

- **J1 rows and ends (Checkpoint 1 bench lead).** J1's pads put pins 1-11 of E8 (and the first row of E6, E5) on the
  row farther from the board edge, which on a right-angle header is the upper row. The wide 3.5 mm column pitch
  sits at E8 pins 1, 2, 11 and E5 pins 1, 2, 11, 12, 13, the same columns where EWD269F p.210 draws the wide
  power and ground terminals, and TE's 175110-6 model puts the plug's lock on that upper row. E8 is on the
  right seen from outside the board edge, matching the plug order observed in the truck (wire side: E5, E6, E8
  left to right).
- **Tail plug cavity 1 (step 10).** Toyota's rule (EWD269F p.5): female plugs are drawn from the mating face with
  the lock on top and numbered from the upper left. The 2-wide / 1- or 3-wide terminal pattern on E8 and E5
  makes the orientation unambiguous. The one-wire beep in step 10 is now a check of the builder's hands only.
- **Tail length (step 9).** Not fixed by any drawing, because the tray's position beside the stock ECU is chosen
  in the truck (the install sheet flags this too). The manual gives a rule: measure L from the lid slots to the
  ECU plug face along the route and cut L + 80 mm, at least 150 mm, or 250 mm without measuring.
