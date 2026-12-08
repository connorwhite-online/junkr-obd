# JUNKR ECU rev B: assembly manual

[JUNKR_ECU_revB_Assembly_Manual.pdf](JUNKR_ECU_revB_Assembly_Manual.pdf) is a 53-page, Toyota repair-manual
style guide to building the rev B board as ordered: JLCPCB fitted the 151 SMD parts, and you fit the 17 hand
parts, crimp the three tails, flash both chips and run the bench checks. It is written for someone who has
never soldered.

| Code | Section |
|------|---------|
| IN | Introduction, how the board works, board map and build order |
| SF | Safety |
| TL | Tools, iron settings, materials |
| PK | Parts identification, inventory, incoming board check |
| SS | Soldering school, with practice on a spare bare board |
| CR | Crimping school |
| AS | Assembly steps A to I with checkpoints 1 to 4 |
| TT | Flashing the STM32 and the ATtiny, bench function check |
| FI | Final inspection and rules before the truck |
| TS | Troubleshooting |
| AP | Tail pin tables, glossary, build record |

## Rebuilding

Every board drawing is generated from `kicad/ecu_revb/junkr_ecu_b.kicad_pcb`, so positions and pin numbers
match the real board.

```
cd docs/ecu-revb/manual/src
python3 build.py --check     # writes ../*.html and ../*.pdf, reports any page that overflows
```

Needs Python 3 and Node with Playwright (Chromium). The text is in `content.py`; the drawings are in
`board.py` (board views), `ill_solder.py`, `ill_parts.py`, `ill_crimp.py` and `ill_bench.py`.
`python3 gallery.py ill_parts out.html` previews one module's figures.

## Things to confirm at the bench

- The bench power lead (AS-9) pushes terminals onto J1 at E8-12 and E5-13. The row positions in that drawing
  are inferred, so the manual has you beep each terminal to its tail pad before switching on.
- Plug cavity numbering may be mirrored relative to the drawings. AS-17's one-wire test finds cavity 1 on the
  real plug before any tail is loaded.
- Tail length is 150 mm by design. AS-16 says to mock the route up in the truck first and go up to 250 mm.
