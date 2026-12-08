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

## How the connector facts were settled

- **J1 rows and ends (AS-9 bench lead).** J1's pads put pins 1-11 of E8 (and the first row of E6, E5) on the
  row farther from the board edge, which on a right-angle header is the upper row. The wide 3.5 mm column pitch
  sits at E8 pins 1, 2, 11 and E5 pins 1, 2, 11, 12, 13, the same columns where EWD269F p.210 draws the wide
  power and ground terminals, and TE's 175110-6 model puts the plug's lock on that upper row. E8 is on the
  right seen from outside the board edge, matching the plug order observed in the truck (wire side: E5, E6, E8
  left to right).
- **Tail plug cavity 1 (AS-17).** Toyota's rule (EWD269F p.5): female plugs are drawn from the mating face with
  the lock on top and numbered from the upper left. The 2-wide / 1- or 3-wide terminal pattern on E8 and E5
  makes the orientation unambiguous. The one-wire beep in AS-17 is now a check of the builder's hands only.
- **Tail length (AS-16).** Not fixed by any drawing, because the tray's position beside the stock ECU is chosen
  in the truck (the install sheet flags this too). The manual gives a rule: measure L from the lid slots to the
  ECU plug face along the route and cut L + 80 mm, at least 150 mm, or 250 mm without measuring.
