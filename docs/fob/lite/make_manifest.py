"""Writes junkr_key_lite.docs.json (Loadpath docpack manifest) and the simple
placeholder meshes for the bought fob parts, all in the assembled fob frame.

    python3 make_manifest.py
    python -m loadpath docpack junkr_key_lite.docs.json --check
    python -m loadpath docpack junkr_key_lite.docs.json --out out

Fob frame: from hardware/fob/fob_shell.scad (variant B): shell 72.2 x 34.2,
bottom half z 0..8.8, perfboard top at z = 8.8, lid z 8.8..15.8.
Prices are estimates (2026-12-11) unless a source is given; not quotes.
"""
import json
import os

import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
STL = "../../../hardware/fob/stl/"
MESH = os.path.join(HERE, "mesh")
os.makedirs(MESH, exist_ok=True)

# fob_shell.scad numbers (variant B)
wall, gap, pcb_l, pcb_w, pcb_t = 1.8, 0.3, 58, 30, 1.6
L = pcb_l + 2 * wall + 2 * gap + 10
H_bot = wall + 4.2 + 1.2 + pcb_t
H_top = wall + 4.3 + 0.9
pcb_cx = L / 2 - wall - gap - pcb_l / 2
board_top = H_bot


def box(name, size, centre):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(centre)
    m.export(os.path.join(MESH, name + ".stl"))
    return "mesh/" + name + ".stl"


def cyl(name, d, h, centre):
    m = trimesh.creation.cylinder(radius=d / 2, height=h, sections=32)
    m.apply_translation(centre)
    return m


perf = box("perfboard", (pcb_l, pcb_w, pcb_t), (pcb_cx, 0, board_top - pcb_t / 2))
xiao_x = pcb_cx + pcb_l / 2 - 10.5 - 1.0
x = trimesh.util.concatenate([
    trimesh.creation.box(extents=(21, 17.8, 1.2)).apply_translation((xiao_x, 0, board_top + 0.6)),
    trimesh.creation.box(extents=(7.4, 9.0, 3.2)).apply_translation((xiao_x + 8.2, 0, board_top + 2.8)),
    trimesh.creation.box(extents=(8, 9, 1.4)).apply_translation((xiao_x - 3, 0, board_top + 1.9)),
])
x.export(os.path.join(MESH, "xiao.stl"))
sw = []
for dx in (1, -10, -21):
    sw.append(trimesh.creation.box(extents=(6, 6, 3.5)).apply_translation((pcb_cx + dx, 0, board_top + 1.75)))
    sw.append(cyl("", 3.5, 0.8, (pcb_cx + dx, 0, board_top + 3.9)))
trimesh.util.concatenate(sw).export(os.path.join(MESH, "switches.stl"))
box("lipo", (30, 20, 4.2), (pcb_cx - 8, 0, wall + 0.6 + 2.1))

R_flip = [[1, 0, 0], [0, -1, 0], [0, 0, -1]]
caps = []
for i, dx in enumerate((1, -10, -21)):
    caps.append({"id": f"cap{i + 1}", "name": ["LOCK", "UNLOCK", "START"][i] + " button cap", "kind": "printed",
                 "mesh": STL + "fob_button_cap.stl", "material": "PETG",
                 "placement": {"R": R_flip, "T": [pcb_cx + dx, 0, H_bot + H_top + 0.8]}})

C = lambda usd: int(round(usd * 100))
parts = [
    # ---- fob (printed) ----
    {"id": "fob_bottom", "name": "Fob bottom shell", "kind": "printed", "mesh": STL + "fob_B_bottom.stl",
     "material": "PETG"},
    {"id": "fob_top", "name": "Fob lid", "kind": "printed", "mesh": STL + "fob_B_top.stl", "material": "PETG",
     "placement": {"R": R_flip, "T": [0, 0, H_bot]}},
    *caps,
    # ---- fob (bought) ----
    {"id": "perfboard", "name": "Perfboard 30 x 58 mm, 2.54 mm pitch (cut from a 50 x 70)", "kind": "purchased",
     "mesh": perf, "unitCostCents": C(1.0), "notes": "estimate; drill a 2.5 mm hole at the USB-end corner for the screw boss"},
    {"id": "xiao", "name": "Seeed XIAO nRF52840", "kind": "electronic", "mesh": "mesh/xiao.stl",
     "unitCostCents": C(9.90), "sourceUrl": "https://www.switch-science.com/products/8145",
     "notes": "US$9.90 maker retail price per that listing; soldered flat by its castellated pads"},
    {"id": "switches", "name": "Tact switch 6 x 6 x 4.3 mm, through-hole", "kind": "electronic", "qty": 3,
     "mesh": "mesh/switches.stl", "unitCostCents": C(0.10), "notes": "estimate; one mesh holds all three"},
    {"id": "lipo", "name": "LiPo 402030, 3.7 V about 200 mAh, with leads", "kind": "electronic",
     "mesh": "mesh/lipo.stl", "unitCostCents": C(5.0), "notes": "estimate; to the XIAO BAT+ / BAT- pads"},
    {"id": "m2x6", "name": "M2 x 6 self-tapping screw (plastic)", "kind": "fastener", "diameter": 2, "length": 6},
    # ---- start box (no meshes yet: board drawing is the next step) ----
    {"id": "box_xiao", "name": "Seeed XIAO nRF52840 (start box)", "kind": "electronic", "unitCostCents": C(9.90),
     "sourceUrl": "https://www.switch-science.com/products/8145"},
    {"id": "drv8871", "name": "Adafruit DRV8871 H-bridge breakout (3190), drives one latching relay", "kind": "electronic",
     "qty": 2, "unitCostCents": C(7.5), "sourceUrl": "https://www.digikey.com.au/en/products/detail/adafruit-industries-llc/3190/6138098",
     "notes": "A$10.92 there, about US$7.50"},
    {"id": "k_latch", "name": "Latching (bistable) 12 V relay, >= 30 A, single coil: TE Micro Relay K bistable",
     "kind": "electronic", "qty": 2, "unitCostCents": C(10), "notes": "K2 IG1, K3 IG2. [VERIFY] exact TE part number; price estimate"},
    {"id": "k_mono", "name": "TE V23086-C1001-A403 12 V SPDT 30 A PCB relay", "kind": "electronic", "qty": 3,
     "unitCostCents": C(2.5), "sourceUrl": "https://uk.rs-online.com/web/p/automotive-relays/6194369",
     "notes": "K1 ACC, K4 ST, K5 ST cut (uses the NC contact). GBP 1.82 there"},
    {"id": "uln2803", "name": "ULN2803A driver, DIP-18", "kind": "electronic", "unitCostCents": C(1.0),
     "notes": "K1, K4, K5 coils + LOCK, UNLOCK outputs; estimate"},
    {"id": "pc847", "name": "PC847 quad optocoupler, DIP-16", "kind": "electronic", "qty": 2, "unitCostCents": C(1.0),
     "notes": "8 inputs from the truck, isolated; estimate"},
    {"id": "cd4538", "name": "CD4538 dual monostable, DIP-16 (speed gate)", "kind": "electronic", "unitCostCents": C(0.8)},
    {"id": "cd4081", "name": "CD4081 quad AND, DIP-14 (speed gate)", "kind": "electronic", "unitCostCents": C(0.5)},
    {"id": "buck", "name": "Pololu D36V6F5 5 V step-down (up to 50 V in)", "kind": "electronic", "unitCostCents": C(8),
     "notes": "estimate"},
    {"id": "fuseholder", "name": "PCB blade fuse holder + fuse (25 A x2, 1 A x1)", "kind": "purchased", "qty": 3,
     "unitCostCents": C(1.5), "notes": "estimate"},
    {"id": "terminals", "name": "Screw terminal blocks: 6-way 30 A (power) + 12-way 5 mm (signals)", "kind": "purchased",
     "unitCostCents": C(4), "notes": "estimate"},
    {"id": "box_board", "name": "Box board: 2-layer PCB (to draw) or 70 x 90 perfboard with 2.0 mm2 bus wire on the 30 A paths",
     "kind": "purchased", "unitCostCents": C(5), "notes": "estimate"},
    {"id": "box_case", "name": "Enclosure about 100 x 70 x 40 mm, printed or Hammond 1591-style", "kind": "purchased",
     "unitCostCents": C(6), "notes": "estimate"},
    {"id": "passives", "name": "Resistors, diodes, caps, TVS (SMBJ24A) for the box", "kind": "electronic",
     "unitCostCents": C(4), "notes": "estimate"},
    # ---- truck install ----
    {"id": "yharness", "name": "Ignition switch Y-harness: Toyota I19 8-pin male + female housings, 6x 2.0 mm2 leads",
     "kind": "purchased", "unitCostCents": C(15), "notes": "[VERIFY] housing part numbers; estimate"},
    {"id": "posi", "name": "Posi-Tap clip-on taps (pack of 10)", "kind": "purchased", "unitCostCents": C(12),
     "notes": "7 used (9 with fob B locks); estimate"},
    {"id": "hoodsw", "name": "Hood pin switch, ground when open", "kind": "purchased", "unitCostCents": C(8), "notes": "estimate"},
    {"id": "wire", "name": "Wire: 2.0 mm2 red 2 m, 0.5 mm2 multicolour 6 m, ring terminal", "kind": "purchased",
     "unitCostCents": C(8), "notes": "estimate"},
]

steps = [
    {"title": "Solder the XIAO flat on the perfboard, USB-C over the edge", "parts": ["perfboard", "xiao"],
     "axis": [0, 0, -1], "distance": 14, "tools": ["soldering iron 330 C", "flux"],
     "note": "Every castellated pad gets a joint. Flash the fob firmware over USB before closing anything."},
    {"title": "Solder the three switches", "parts": ["switches"], "axis": [0, 0, -1], "distance": 12,
     "tools": ["soldering iron 330 C"], "note": "LOCK nearest the XIAO, then UNLOCK, then START."},
    {"title": "Battery under the board, leads to BAT+ / BAT-", "parts": ["lipo"], "axis": [0, 0, 1], "distance": 12,
     "tools": ["soldering iron 330 C"], "note": "Red to BAT+. Polarity reversed kills the XIAO charger."},
    {"title": "Board into the bottom shell", "parts": ["fob_bottom"], "axis": [0, 0, 1], "distance": 18, "tools": [],
     "note": "Battery side down, USB-C to the slot end."},
    {"title": "Caps into the lid, lid on, two screws from the back", "parts": ["cap1", "cap2", "cap3", "fob_top"],
     "axis": [0, 0, -1], "distance": 14,
     "fasteners": [{"id": "m2x6", "qty": 2, "into": "fob_bottom"}], "tools": ["#0 Phillips"], "render": True,
     "note": "Snug only: the thread is printed."},
]


def port(i, kind="signal", volts=None, **kw):
    p = {"id": i, "kind": kind}
    if volts is not None:
        p["volts"] = volts
    p.update(kw)
    return p


# Truck-side wiring only (what the installer connects). The box's insides are
# the board schematic, drawn next.
nodes = [
    {"id": "box", "label": "START BOX terminals", "ports": [
        port("P1 AM1 in", "power", 12), port("P2 AM2 in", "power", 12), port("P3 ACC out", "power", 12),
        port("P4 IG1 out", "power", 12), port("P5 IG2 out", "power", 12), port("P6 ST2 key in", "power", 12),
        port("P7 ST2 out", "power", 12), port("GND", "gnd"),
        port("S1 TACH", "signal"), port("S2 CHARGE", "signal"), port("S3 GLOW", "signal"), port("S4 SPEED", "signal"),
        port("S5 HAND BRAKE", "signal"), port("S6 BRAKE", "signal"), port("S7 KEY IN", "signal"),
        port("S8 HOOD", "signal"), port("S9 LOCK", "signal", optional=True), port("S10 UNLOCK", "signal", optional=True)]},
    {"id": "yh", "label": "Y-harness at ignition switch I19", "ports": [
        port("AM1 pin 2 W-L", "power", 12), port("AM2 pin 7 W-R", "power", 12), port("ACC pin 3 L-R", "power", 12),
        port("IG1 pin 4 B-Y", "power", 12), port("IG2 pin 6 B-R", "power", 12), port("ST2 key side pin 8", "power", 12),
        port("ST2 harness side B-W", "power", 12)]},
    {"id": "cl", "label": "Gauge cluster plugs", "ports": [
        port("C13-15 tach"), port("C13-11 charge lamp"), port("C14-12 glow lamp"), port("C12-1 speed V-W"),
        port("C12-8 brake lamp R-W")]},
    {"id": "ped", "label": "Brake pedal switch", "ports": [port("+12 V when pressed")]},
    {"id": "key", "label": "Key-in switch U1", "ports": [port("key in")]},
    {"id": "hood", "label": "Hood pin switch (new)", "ports": [port("to GND when open")]},
    {"id": "door", "label": "Door lock lines (fob B only)", "ports": [port("LOCK L-W", optional=True),
                                                                      port("UNLOCK L-Y", optional=True)]},
    {"id": "gnd", "label": "Dash frame bolt", "ports": [port("ring", "gnd")]},
]
P = lambda a, b, net, conn, wire="2.0 mm2", kind="power": {"a": a, "b": b, "kind": kind, "wire": wire, "net": net,
                                                           "connector": conn}
links = [
    P("yh.AM1 pin 2 W-L", "box.P1 AM1 in", "AM1", "Y-harness"),
    P("yh.AM2 pin 7 W-R", "box.P2 AM2 in", "AM2", "Y-harness"),
    P("box.P3 ACC out", "yh.ACC pin 3 L-R", "ACC", "Y-harness"),
    P("box.P4 IG1 out", "yh.IG1 pin 4 B-Y", "IG1", "Y-harness"),
    P("box.P5 IG2 out", "yh.IG2 pin 6 B-R", "IG2", "Y-harness"),
    P("yh.ST2 key side pin 8", "box.P6 ST2 key in", "ST2 key", "Y-harness"),
    P("box.P7 ST2 out", "yh.ST2 harness side B-W", "ST2", "Y-harness"),
    P("box.GND", "gnd.ring", "GND", "ring 9", kind="gnd"),
    P("cl.C13-15 tach", "box.S1 TACH", "TACH", "Posi-Tap 3", "0.5 mm2", "signal"),
    P("cl.C13-11 charge lamp", "box.S2 CHARGE", "CHG", "Posi-Tap 4", "0.5 mm2", "signal"),
    P("cl.C14-12 glow lamp", "box.S3 GLOW", "GLOW", "Posi-Tap 5", "0.5 mm2", "signal"),
    P("cl.C12-1 speed V-W", "box.S4 SPEED", "SPD", "Posi-Tap 6", "0.5 mm2", "signal"),
    P("cl.C12-8 brake lamp R-W", "box.S5 HAND BRAKE", "PKB", "Posi-Tap 7", "0.5 mm2", "signal"),
    P("ped.+12 V when pressed", "box.S6 BRAKE", "STP", "Posi-Tap 8", "0.5 mm2", "signal"),
    P("key.key in", "box.S7 KEY IN", "KEY", "Posi-Tap 2", "0.5 mm2", "signal"),
    P("hood.to GND when open", "box.S8 HOOD", "HOOD", "new switch 10", "0.5 mm2", "signal"),
    P("box.S9 LOCK", "door.LOCK L-W", "LOCK", "Posi-Tap 11", "0.5 mm2", "signal"),
    P("box.S10 UNLOCK", "door.UNLOCK L-Y", "UNLOCK", "Posi-Tap 12", "0.5 mm2", "signal"),
]
man = {"name": "JUNKR Key, Bluetooth build", "version": "rev 0 (2026-12-11)", "parts": parts, "steps": steps,
       "wiring": {"nodes": nodes, "links": links, "root": "box"},
       "closeups": [{"part": "fob_bottom", "name": "USB-C end (XIAO port opening + screw boss)",
                     "at": [L / 2 - 2, 0, H_bot + 2.8], "normal": [1, 0, 0], "span": 34}]}
with open(os.path.join(HERE, "junkr_key_lite.docs.json"), "w") as f:
    json.dump(man, f, indent=1)
print("ok", round(L, 1), H_bot, H_top)
