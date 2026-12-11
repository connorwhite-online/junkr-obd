// JUNKR Key fob shell, two versions from one file.
//
//   VARIANT = "B": our board only (replaces the old receiver).
//   VARIANT = "A": our board plus a bay for the old fob's circuit board, so
//                  the old receiver keeps doing the locks/alarm.
//   PART = "top" | "bottom" | "both" (preview, opened)
//
//   openscad -D 'VARIANT="B"' -D 'PART="top"' -o fob_B_top.stl fob_shell.scad
//
// Print: PETG or MJF nylon (PA12). FDM is fine for fit tests.
// Assembly: 2x M2 x 6 self-tapping screws (plastic thread), from the back.

VARIANT = "B";
PART = "both";

$fn = 48;

// ---- our board (FOB-1) --------------------------------------------------
// Bluetooth-only build: a 30 x 58 mm piece of 2.54 mm perfboard (1.6 mm).
// Top side: Seeed XIAO nRF52840 soldered flat (castellated pads) at the end,
// its own USB-C at the shell's end and its RGB LED under the light pipe; three
// 6 x 6 x 4.3 mm tact switches. Underside: the LiPo (XIAO BAT+/BAT- pads).
pcb_w = 30;     // [mm]
pcb_l = 58;
pcb_t = 1.6;
sw_h = 4.3;                            // tact switch, board to actuator top
usb_zc = 2.8;                          // XIAO USB-C centre above the perfboard
bat_l = 30; bat_w = 20; bat_t = 4.2;   // 402030 LiPo, ~200 mAh
usb_w = 9.6; usb_h = 3.9;              // opening for the XIAO's USB-C

// ---- old fob board (variant A) --------------------------------------------
// [MEASURE] the old fob's board and its button positions, then edit these.
old_l = 42; old_w = 28; old_t = 6;     // board + its own buttons + coin cell
old_btn = [[-6, 8], [6, 8], [0, -6]]; // button centres from the bay centre
old_btn_d = 7;

// ---- shell -----------------------------------------------------------------
wall = 1.8;
r = 7;               // corner radius
gap = 0.3;           // clearance around boards
extra = VARIANT == "A" ? old_l + 4 : 0;   // the A fob is longer
L = pcb_l + 2 * wall + 2 * gap + 10 + extra;   // +10: key ring end
W = pcb_w + 2 * wall + 2 * gap;
H_bot = wall + bat_t + 1.2 + pcb_t;    // battery under the board
H_top = wall + sw_h + 0.9;             // switches + cap flange above the board

btns = [[0, 1, "LOCK"], [0, -10, "UNLOCK"], [0, -21, "START"]];  // on the perfboard, from its centre
btn_d = 9;

module rr(l, w, h, rad) {
    hull() for (x = [-l / 2 + rad, l / 2 - rad], y = [-w / 2 + rad, w / 2 - rad])
        translate([x, y, 0]) cylinder(r = rad, h = h);
}

// Board centre along the length (x). Key ring at -x, USB-C at +x end of our board.
pcb_cx = L / 2 - wall - gap - pcb_l / 2;
old_cx = pcb_cx - pcb_l / 2 - 2 - old_l / 2;
ring_x = -L / 2 + 5;
screws = [[pcb_cx - pcb_l / 2 - 1.2, 0], [L / 2 - wall - 2.6, W / 2 - wall - 2.6]];

module bottom() {
    difference() {
        rr(L, W, H_bot, r);
        // board + battery cavity
        translate([pcb_cx, 0, wall]) rr(pcb_l + 2 * gap, pcb_w + 2 * gap, 20, 2);
        if (VARIANT == "A") translate([old_cx, 0, wall]) rr(old_l + 2 * gap, old_w + 2 * gap, 20, 2);
        // key ring hole
        translate([ring_x, 0, -1]) cylinder(d = 5, h = 20);
        // screw holes (through, countersunk from below)
        for (s = screws) translate([s[0], s[1], -1]) {
            cylinder(d = 2.3, h = 30);
            cylinder(d1 = 4.4, d2 = 2.3, h = 2.1);
        }
        // name, debossed on the back
        translate([pcb_cx, 0, 0.5]) rotate([180, 0, 0]) linear_extrude(1)
            text("JUNKR", size = 6, halign = "center", valign = "center", font = "DejaVu Sans:style=Bold");
    }
    // board ledge: PCB rests on these, battery underneath
    for (x = [-1, 1], y = [-1, 1])
        translate([pcb_cx + x * (pcb_l / 2 - 3), y * (pcb_w / 2 - 3), wall - 0.01])
            cylinder(d = 4, h = H_bot - wall - pcb_t + 0.01);
    // screw bosses
    for (s = screws) translate([s[0], s[1], wall - 0.01]) difference() {
        cylinder(d = 5, h = H_bot - wall + 0.01);
        translate([0, 0, -1]) cylinder(d = 2.3, h = 30);
    }
}

module top() {
    difference() {
        rr(L, W, H_top, r);
        translate([pcb_cx, 0, -1]) rr(pcb_l + 2 * gap, pcb_w + 2 * gap, H_top - wall + 1, 2);
        if (VARIANT == "A") {
            translate([old_cx, 0, -1]) rr(old_l + 2 * gap, old_w + 2 * gap, H_top - wall + 1, 2);
            for (b = old_btn) translate([old_cx + b[0], b[1], -1]) cylinder(d = old_btn_d, h = 30);
        }
        // our buttons: round windows, a printed cap sits in each
        for (b = btns) translate([pcb_cx + b[1], b[0], -1]) cylinder(d = btn_d + 0.6, h = 30);
        // LED light pipe
        translate([pcb_cx + pcb_l / 2 - 8, 4, -1]) cylinder(d = 2.2, h = 30);  // over the XIAO RGB LED [check]
        translate([ring_x, 0, -1]) cylinder(d = 5, h = 20);
        // labels next to the buttons
        for (b = btns) translate([pcb_cx + b[1], -btn_d / 2 - 2.5, H_top - 0.5])
            linear_extrude(1) text(b[2], size = 2.4, halign = "center", valign = "top",
                                   font = "DejaVu Sans Mono:style=Bold");
        // the XIAO's USB-C, all in the top half
        translate([L / 2 - wall - 1, -usb_w / 2, usb_zc - usb_h / 2]) cube([wall + 2, usb_w, usb_h]);
        for (s = screws) translate([s[0], s[1], -1]) cylinder(d = 1.6, h = H_top - 0.6);
    }
    for (s = screws) translate([s[0], s[1], 0]) difference() {
        cylinder(d = 5, h = H_top - wall);
        translate([0, 0, -1]) cylinder(d = 1.6, h = 30);
    }
}

// One printed cap per button: flange keeps it in, stem presses the switch.
// Printed knob-down: knob through the lid (stands 0.8 proud), flange inside,
// flange underside 0.1 mm above the switch actuator.
module cap() {
    cylinder(d = btn_d, h = wall + 0.8);
    translate([0, 0, wall + 0.8]) cylinder(d = btn_d + 2.4, h = 0.8);
}

if (PART == "bottom") bottom();
else if (PART == "top") rotate([180, 0, 0]) top();   // print face down
else if (PART == "cap") cap();
else {
    bottom();
    translate([0, W + 8, H_top]) rotate([180, 0, 0]) top();
    for (i = [0 : 2]) translate([-L / 2 + 8 + i * 14, -W / 2 - 10, 0]) cap();
}
