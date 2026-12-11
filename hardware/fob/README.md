# JUNKR Key fob shell

`fob_shell.scad` makes both fobs. STLs in `stl/`:

| File | What |
|---|---|
| fob_B_top.stl / fob_B_bottom.stl | fob B, 74 x 38 x 14 mm |
| fob_A_top.stl / fob_A_bottom.stl | fob A, with a bay for the old fob's board (placeholder 42 x 28 x 6 mm, [MEASURE]) |
| fob_button_cap.stl | print 3 per fob |

Print the top face down. PETG for fit tests; MJF PA12 for the keeper. Close with 2x M2 x 6 self-tapping screws from the back.
Keep metal and screws away from the USB-C end: the UWB antenna is there.

Regenerate:

    for v in A B; do for p in top bottom; do
      openscad -D "VARIANT=\"$v\"" -D "PART=\"$p\"" -o stl/fob_${v}_${p}.stl fob_shell.scad; done; done
    openscad -D 'PART="cap"' -o stl/fob_button_cap.stl fob_shell.scad
