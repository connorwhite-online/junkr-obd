// JUNKR ECU rev B: soldering holder ("roll cage").
//
// Two octagonal end frames bolt to the board's four M3 mounting holes.
// The board then sits 85 mm above the bench with the tallest part (the
// 24 mm TE header shroud) well clear on either side. Roll it on the
// octagon flats: every 45 degrees it rests on its own, so you get
// top up, tilted 45, on edge, tilted 135 and upside down without any
// clamps. No hinge, no springs, nothing to adjust.
//
//   openscad -D 'part="left"'     -o holder_left.stl     solder_holder.scad
//   openscad -D 'part="right"'    -o holder_right.stl    solder_holder.scad
//   openscad -D 'part="assembly"' -o assembly.png        solder_holder.scad
//
// Print: PETG (best, it shrugs off a stray iron touch) or PLA.
// 0.2 mm layers, 4 walls, 20 % infill, flat side down, no supports.
// Each frame is 170 x 170 mm, so it fits a 180 mm bed.
// Hardware: 4x M3 x 10 mm screws (any head). They thread straight into
// the plastic; no nuts.
//
// Coordinates: board space as in KiCad (x right, y down from the
// harness edge, mm). Board bottom face at z = 0, top face at z = 1.6.

part = "assembly";
$fn = 48;

BW = 200; BH = 140; BT = 1.6;   // board outline (Edge.Cuts) and thickness

// Mounting holes from kicad/ecu_revb/junkr_ecu_b.kicad_pcb (H1..H4).
// They are NOT symmetric: the right end has its top hole at y = 30.
HOLES_LEFT  = [[4, 46], [4, 136]];     // H1, H3 (Nucleo end, x = 0)
HOLES_RIGHT = [[196, 30], [196, 136]]; // H4, H2 (relay end,  x = 200)

AF   = 170;   // octagon across flats: board sits AF/2 = 85 mm off the bench
RIM  = 11;    // octagon rim width
T    = 6;     // frame plate thickness (along board x)
GAP  = 1.0;   // board end to frame face (C33/J8/J9 come within 2.5 mm of x = 200)
BAR_H = 16;   // cross bar height, all below the board
TAB_W = 10;   // tab width along y
TAB_T = 7;    // tab thickness below the board
TAB_L = 10;   // tab reach past the board edge, measured from the board end
PILOT_D = 2.8;   // M3 self-tapping pilot (PETG/PLA)

CY = BH / 2;           // octagon centre, board y
CZ = BT / 2;           // octagon centre, board mid-plane

module octagon2d(af) {
    r = af / 2 / cos(22.5);
    rotate(22.5) circle(r = r, $fn = 8);
}

// One end frame, modelled in print orientation: u = board y, v = height
// (z in the truck), w = inward from the outer face (0 .. T is the plate,
// tabs grow toward +w). Outer face (w = 0) goes on the print bed.
module frame(holes, label) {
    edge = holes[0][0] < BW / 2 ? 0 : BW;
    flip = edge == 0 ? 1 : 0;   // left frame is seen mirrored from outside
    difference() {
        union() {
            // octagon rim
            linear_extrude(T) translate([CY, CZ]) difference() {
                octagon2d(AF);
                octagon2d(AF - 2 * RIM);
            }
            // cross bar under the board plane, rim to rim
            translate([CY - AF / 2 + 2, -BAR_H, 0]) cube([AF - 4, BAR_H, T]);
            for (h = holes) {
                hx = abs(h[0] - edge);                 // hole distance from the board end
                reach = T + GAP + hx + TAB_L / 2;       // tab tip
                // tab: top face = board bottom face (v = 0)
                translate([h[1] - TAB_W / 2, -TAB_T, 0]) cube([TAB_W, TAB_T, reach]);
                // gusset under the tab, stops short of the screw tip
                hull() {
                    translate([h[1] - TAB_W / 2, -BAR_H, 0]) cube([TAB_W, BAR_H - TAB_T, T]);
                    translate([h[1] - TAB_W / 2, -TAB_T - 0.01, 0]) cube([TAB_W, 0.01, T + GAP + hx - 2.5]);
                }
            }
        }
        for (h = holes) {
            hx = abs(h[0] - edge);
            // pilot hole: an M3 screw cuts its own thread in PETG/PLA
            translate([h[1], 1, T + GAP + hx]) rotate([90, 0, 0]) cylinder(d = PILOT_D, h = BAR_H + 2);
            translate([h[1], 1, T + GAP + hx]) rotate([90, 0, 0]) cylinder(d1 = PILOT_D + 1.2, d2 = PILOT_D, h = 1.6); // lead-in
        }
        // engraved labels on the outer face (read correctly from outside)
        for (t = [[label, -BAR_H / 2, 6], ["PARTS SIDE", AF / 2 - RIM / 2 + CZ, 4.5],
                  ["SOLDER SIDE", -AF / 2 + RIM / 2 + CZ, 4.5]])
            translate([CY, t[1], -0.01]) linear_extrude(0.6) mirror([flip, 0, 0])
                text(t[0], size = t[2], halign = "center", valign = "center",
                     font = "Liberation Sans:style=Bold");
    }
}

// Print-ready parts. The right frame is the mirror image of the left one
// (its holes differ too), turned over so its outer face is on the bed.
module left_part()  { frame(HOLES_LEFT,  "JUNKR  L  NUCLEO END"); }
module right_part() { mirror([0, 1, 0]) frame(HOLES_RIGHT, "JUNKR  R  RELAY END"); }

// Place a frame in board space.
module placed_left()  { translate([-GAP - T, 0, 0]) multmatrix([[0,0,1,0],[1,0,0,0],[0,1,0,0]]) frame(HOLES_LEFT, "JUNKR  L  NUCLEO END"); }
module placed_right() { translate([BW + GAP + T, 0, 0]) multmatrix([[0,0,-1,0],[1,0,0,0],[0,1,0,0]]) frame(HOLES_RIGHT, "JUNKR  R  RELAY END"); }

module board(c = true) {
    color(c ? "darkgreen" : undef) difference() {
        cube([BW, BH, BT]);
        for (h = concat(HOLES_LEFT, HOLES_RIGHT)) translate([h[0], h[1], -1]) cylinder(d = 3.2, h = 5);
    }
    // stand-ins for the tall parts, to check clearance
    color(c ? "gray" : undef) {
        translate([41, -0.5, BT]) cube([118, 18.5, 24]);       // J1 TE header
        translate([8.3, 67.8, BT]) cube([138, 71, 28]);        // Nucleo stack (generous)
        translate([150, 35.5, BT]) cube([27, 29.3, 16]);       // K1, K2
        translate([150, 69.6, BT]) cube([35, 5, 24]);          // Q4, Q5, Q7 TO-220
    }
}

if (part == "left")  left_part();
if (part == "right") right_part();
if (part == "assembly") { board(); color("white") { placed_left(); placed_right(); } }

// Illustration: the assembly rolled to `pose` degrees, resting on the bench.
pose = 0;
if (part == "pose") {
    translate([0, 0, AF / 2]) rotate([pose, 0, 0]) translate([0, -CY, -CZ]) {
        board(false); placed_left(); placed_right();
    }
    color(undef) translate([-40, -120, -2]) cube([BW + 80, 240, 2]);
}
