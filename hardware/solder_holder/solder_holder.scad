// JUNKR ECU rev B: soldering holder, v4 (no hardware, tuned for FDM).
//
// Two end frames push onto the ends of the board. Each frame has two
// printed jaws with a tapered slot that wedges onto the board edge at its
// mounting holes. No screws, no nuts.
//
// The frame has two flat sides, so the rig sits on the bench two ways:
//   PARTS SIDE UP:  push the through-hole parts in.
//   SOLDER SIDE UP: the parts face down, 31 mm above the bench. Put a
//                   kitchen sponge on the bench under them first: it
//                   presses every part, short or tall, flat against the
//                   board while you solder the legs.
//
//   openscad -D 'part="left"'  -o holder_left.stl  solder_holder.scad
//   openscad -D 'part="right"' -o holder_right.stl solder_holder.scad
//
// Print: PHA, PLA or PETG. 0.2 mm layers, 4 walls, 20 % infill, flat side
// down as exported, no supports. Each frame is 160 x 58 x 15.4 mm.
//
// Coordinates: board space as in KiCad (x right, y down from the
// harness edge, mm). Board bottom face at z = 0, top face at z = 1.6.

part = "assembly";
$fn = 48;

BW = 200; BH = 140; BT = 1.6;   // board outline (Edge.Cuts) and thickness

// Mounting holes from kicad/ecu_revb/junkr_ecu_b.kicad_pcb (H1..H4):
// [x, y, y_min, y_max] where y_min..y_max is the strip the upper jaw may
// cover without touching a part (J8 starts at y = 33.9 near H4).
HOLES_LEFT  = [[4, 46, 41, 51],   [4, 136, 131, 141]];   // H1, H3 (Nucleo end, x = 0)
HOLES_RIGHT = [[196, 30, 25, 33], [196, 136, 131, 141]]; // H4, H2 (relay end,  x = 200)

PARTS_GAP = 31;   // board top face to bench when solder side up (J1 shroud ~24 mm)
UNDER     = 25;   // board bottom face to bench when parts side up
FW    = 160;      // frame width along board y: board 140 + 10 each side
RIM   = 9;        // frame rim width
T     = 6;        // frame plate thickness (along board x)
BAR_H = 16;       // cross bar height, below the board
TAB_W = 10;       // jaw width along y
TAB_T = 6;        // lower jaw thickness
LIP_T = 3;        // upper jaw thickness
// Taper-lock slot: the jaw opening narrows from S_MOUTH at the tip to
// S_BACK at the frame face (8.5 degrees, self-locking). Push the frame
// on and the board edge wedges tight wherever its thickness (1.6 +-0.16 mm)
// and the print's shrinkage happen to put it. No click bump to wear out.
LEAD    = 0.6;    // lead-in chamfer on both jaw tips
TAPER   = 0.15;   // opening grows 0.15 mm per mm (8.5 deg, under PHA-on-solder-mask friction)
S_BACK  = 1.2;    // opening at the frame face
REACH_MAX = 7.8;  // jaw reach into a thin (1.44 mm) board; stays clear of the Nucleo at x = 8.3
TIP     = T + (1.44 - S_BACK) / TAPER + REACH_MAX;   // jaw tip, from the outer face
S_MOUTH = S_BACK + TAPER * (TIP - LEAD - T);          // opening at the mouth (2.5 mm)
GUSSET  = 5;      // gusset depth; 5 over 6.5 mm keeps overhangs under 40 degrees
GAP   = (BT - S_BACK) / TAPER;   // nominal 1.6 mm board edge seats this far from the frame (2.7 mm)

CY = BH / 2;                        // frame centre, board y
ZT = BT + PARTS_GAP; ZB = -UNDER;   // frame top and bottom (outer edges)
ZC = (ZT + ZB) / 2; FH = ZT - ZB;   // frame centre and height

module rect2d(w, h, r = 3) {
    offset(r = r) square([w - 2 * r, h - 2 * r], center = true);
}

// One end frame, modelled in print orientation: u = board y, v = height
// (z in the truck), w = inward from the outer face (0 .. T is the plate,
// jaws grow toward +w). Outer face (w = 0) goes on the print bed.
module frame(holes) {
    edge = holes[0][0] < BW / 2 ? 0 : BW;
    flip = edge == 0 ? 1 : 0;   // left frame is seen mirrored from outside
    difference() {
        union() {
            // rectangular rim: its top and bottom rails are the two feet
            linear_extrude(T) translate([CY, ZC]) difference() {
                rect2d(FW, FH);
                rect2d(FW - 2 * RIM, FH - 2 * RIM, 1);
            }
            // cross bar under the board plane, rim to rim
            translate([CY - FW / 2 + 2, -BAR_H, 0]) cube([FW - 4, BAR_H, T]);
            for (h = holes) {
                tip = TIP;
                u0 = max(h[2], h[1] - TAB_W / 2); u1 = min(h[3], h[1] + TAB_W / 2);
                // lower jaw: top face = board bottom face (v = 0), chamfered tip
                translate([h[1] - TAB_W / 2, 0, 0]) rotate([90, 0, 90])
                    linear_extrude(TAB_W) polygon([[-TAB_T - GUSSET, 0], [-TAB_T - GUSSET, T], [-TAB_T, tip - 2],
                        [-TAB_T, tip], [-LEAD, tip], [0, tip - LEAD], [0, 0]]);
                // upper jaw over the part-free strip by the hole: tapered
                // underside, chamfered mouth, gusset on its outer side
                translate([u0, 0, 0]) rotate([90, 0, 90])
                    linear_extrude(u1 - u0) polygon([[-1, 0], [-1, T - 3], [S_BACK, T], [S_MOUTH, tip - LEAD],
                        [S_MOUTH + LEAD, tip], [S_MOUTH + LIP_T, tip], [S_MOUTH + LIP_T, tip - 2],
                        [S_MOUTH + LIP_T + GUSSET, T], [S_MOUTH + LIP_T + GUSSET, 0]]);
            }
        }
        // labels engraved on the outer edges of the two rails, so each reads
        // from above when its side is up (no text on the bed face: that
        // would need bridges over the letters)
        side = edge == 0 ? "L" : "R";
        rail_text(str(side, "  PARTS SIDE UP"), ZT, 1, edge == 0 ? -1 : 1);
        rail_text(str(side, "  SOLDER SIDE UP"), ZB, -1, edge == 0 ? 1 : -1);
    }
}

// Engrave text into a rail edge at height v (normal +1 = top, -1 = bottom).
module rail_text(t, v, normal, xdir) {
    multmatrix([[xdir, 0, 0, CY], [0, 0, -normal, v + normal * 0.01], [0, 1, 0, T / 2], [0, 0, 0, 1]])
        linear_extrude(0.5) text(t, size = 3.4, halign = "center", valign = "center",
                                 font = "Liberation Sans:style=Bold");
}

// Print-ready parts. The right frame is the mirror image of the left one
// (its holes differ too), turned over so its outer face is on the bed.
module left_part()  { frame(HOLES_LEFT); }
module right_part() { mirror([0, 1, 0]) frame(HOLES_RIGHT); }

// Place a frame in board space.
module placed_left()  { translate([-GAP - T, 0, 0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0]]) frame(HOLES_LEFT); }
module placed_right() { translate([BW + GAP + T, 0, 0]) multmatrix([[0,0,-1,0],[1,0,0,0],[0,1,0,0]]) frame(HOLES_RIGHT); }

// Board with stand-ins for the through-hole parts, to check clearance.
module board(c = true) {
    color(c ? "darkgreen" : undef) difference() {
        cube([BW, BH, BT]);
        for (h = concat(HOLES_LEFT, HOLES_RIGHT)) translate([h[0], h[1], -1]) cylinder(d = 3.2, h = 5);
    }
    color(c ? "gray" : undef) translate([0, 0, BT]) {
        translate([41, -0.5, 0]) cube([118, 18.5, 24]);       // J1 TE header (enclosure [VERIFY] height)
        translate([8.3, 67.8, 0]) cube([138, 71, 1.6]);       // Nucleo PCB, flat on the board
        translate([20, 72, 1.6]) cube([16, 16, 13.5]);        // Nucleo RJ45
        translate([150.2, 35.5, 0]) cube([13, 29.3, 15.7]);   // K1
        translate([164.2, 35.5, 0]) cube([13, 29.3, 15.7]);   // K2
        for (x = [150.3, 162.3, 174.3]) translate([x, 69.6, 0]) cube([10.5, 4.9, 20]); // Q4 Q5 Q7
        translate([168.25, 111.5, 0]) cylinder(d = 8, h = 11.5);   // C1
        translate([179, 113.25, 0]) cylinder(d = 8, h = 11.5);     // C3
        translate([166.9, 3, 0]) cube([23.2, 9.8, 9.5]);      // J7
        translate([188, 33.9, 0]) cube([9.8, 11.2, 9.5]);     // J8
        translate([188, 51.9, 0]) cube([9.8, 8.2, 9.5]);      // J9
    }
}

// Quick test (about 15 min, 4 g): one jaw (H1) on a scrap of frame. Push
// it onto the bare board at H1 before printing the frames.
module jaw_test() {
    intersection() {
        left_part();
        translate([46 - 12, -BAR_H, 0]) cube([24, BAR_H + S_MOUTH + LIP_T + GUSSET + 1, TIP + 1]);
    }
}

if (part == "jaw_test") jaw_test();
if (part == "left")  left_part();
if (part == "right") right_part();
if (part == "assembly") { board(); color("white") { placed_left(); placed_right(); } }

// Illustration: the rig at `pose` degrees (0 = parts up, 180 = solder up,
// resting on a kitchen sponge that the parts sink into).
pose = 0;
module posed() {
    translate([0, 0, pose == 0 ? UNDER : BT + PARTS_GAP]) rotate([pose, 0, 0]) translate([0, -CY, 0]) children();
}
if (part == "pose") {
    posed() { board(false); placed_left(); placed_right(); }
    if (pose != 0) difference() {
        translate([12, -68, 0]) cube([176, 136, 24]);   // sponge, parts pressed into it
        posed() board(false);
    }
    translate([-40, -120, -2]) cube([BW + 80, 240, 2]);
}
