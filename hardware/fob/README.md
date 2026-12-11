# JUNKR Key fob shell

`fob_shell.scad` makes both fobs. STLs in `stl/`:

| File | What |
|---|---|
| fob_B_top.stl / fob_B_bottom.stl | fob B, 71 x 25 x 16 mm (with the caps) |
| fob_A_top.stl / fob_A_bottom.stl | fob A, 117 x 32 x 16 mm, with a bay for the old fob's board (placeholder 42 x 28 x 6 mm, [MEASURE]) |
| fob_button_cap.stl | print 3 per fob |

Print the top face down. PETG for fit tests; MJF PA12 for the keeper. Close with 2x M2 x 6 self-tapping screws from
the back at the key-ring end; a tongue on the lid drops into a groove in the bottom all round, which holds the
USB-C end. Keep metal away from the end of the XIAO opposite its USB-C: its antenna is there.

The board inside is the compact fob core (21 x 8 hole perfboard, LiPo underneath): see
`docs/fob/drawings/KZF-805` and `core/junkr_fob_core.step`. `concept/` holds the PET / TPU / PET sandwich
concept from KZF-806 (STEP + STLs), a starting point for a sealed fob with flexing TPU buttons.

Regenerate:

    for v in A B; do for p in top bottom; do
      openscad -D "VARIANT=\"$v\"" -D "PART=\"$p\"" -o stl/fob_${v}_${p}.stl fob_shell.scad; done; done
    openscad -D 'PART="cap"' -o stl/fob_button_cap.stl fob_shell.scad
