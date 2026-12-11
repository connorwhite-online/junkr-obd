"""Writes junkr_key_lite.docs.json (Loadpath docpack manifest) and the meshes for the bought fob
parts, all in the assembled fob frame (hardware/fob/fob_shell.scad variant B).

    /root/venv/bin/python make_manifest.py
    /root/venv/bin/python ../art/guide_art.py           # the step pictures (line art, high resolution)
    /root/venv/bin/python make_guide.py                 # guide.html/pdf + the combined PDF

The geometry comes from docs/fob/art/fob_model.py (the fob core, KZF-805), so the BOM, the
pictures and the enclosure STEP all agree.
Prices are estimates (2026-12-11) unless a source is given; not quotes.
"""
import json
import os
import sys

import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "art"))
import fob_model as F  # noqa: E402

STL = "../../../hardware/fob/stl/"
MESH = os.path.join(HERE, "mesh")
os.makedirs(MESH, exist_ok=True)
for f in os.listdir(MESH):
    os.remove(os.path.join(MESH, f))
L, H_bot, H_top = F.SHELL_L, F.H_BOT, F.H_TOP
pcb_cx = F.PCB_CX
_core = F.parts()


def mesh(name, keys):
    m = trimesh.util.concatenate([F.tess(_core[k], 0.05) for k in keys])
    m.apply_translation([F.PCB_CX, 0, F.WALL])
    m.export(os.path.join(MESH, name + ".stl"))
    return "mesh/" + name + ".stl"


perf = mesh("perfboard", ["perfboard"])
mesh("xiao", ["xiao", "xiao_can", "xiao_usb", "xiao_ant", "xiao_led", "xiao_rst"])
mesh("switches", ["sw1", "sw2", "sw3"])
mesh("lipo", ["battery", "battery_pcm", "bat_leads", "heatshrink"])
mesh("wires", ["wires"])
mesh("foam", ["foam"])

R_flip = [[1, 0, 0], [0, -1, 0], [0, 0, -1]]
caps = []
for i, (dx, _) in enumerate(F.SW):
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
    {"id": "perfboard", "name": "Perfboard 21 x 8 holes (53.34 x 20.32 mm), 2.54 mm pitch, cut from a 50 x 70",
     "kind": "purchased", "mesh": perf, "unitCostCents": C(1.0), "notes": "estimate"},
    {"id": "xiao", "name": "Seeed XIAO nRF52840", "kind": "electronic", "mesh": "mesh/xiao.stl",
     "unitCostCents": C(9.90), "sourceUrl": "https://www.switch-science.com/products/8145",
     "notes": "US$9.90 maker retail price per that listing; soldered flat by its castellated pads"},
    {"id": "wires", "name": "Wire 26 AWG, red + black, 40 mm each", "kind": "purchased", "mesh": "mesh/wires.stl",
     "notes": "XIAO BAT+ / BAT- pads (underside) to the battery leads; from the wire in the install kit"},
    {"id": "foam", "name": "Double-sided foam tape 1 mm, 25 x 15 mm", "kind": "purchased", "mesh": "mesh/foam.stl",
     "unitCostCents": C(0.2), "notes": "estimate"},
    {"id": "switches", "name": "Tact switch 6 x 6 x 4.3 mm, through-hole", "kind": "electronic", "qty": 3,
     "mesh": "mesh/switches.stl", "unitCostCents": C(0.10), "notes": "estimate; one mesh holds all three"},
    {"id": "lipo", "name": "LiPo 402030, 3.7 V about 200 mAh, protected, with leads + 2 heat-shrink", "kind": "electronic",
     "mesh": "mesh/lipo.stl", "unitCostCents": C(5.0), "notes": "estimate; leads joined to the two wires"},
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
     "notes": "K1, K4, K5, K6 coils + LOCK, UNLOCK outputs; estimate"},
    {"id": "k6", "name": "Omron G5V-1-DC12 signal relay (K6, immobiliser loop)", "kind": "electronic", "unitCostCents": C(2.5),
     "notes": "only if the truck has the immobiliser (EWD p. 389). Switches the loop, microamps"},
    {"id": "imm_chip", "name": "Spare transponder chip, cloned from your key by a locksmith (Toyota 4C/4D)", "kind": "purchased",
     "unitCostCents": C(25), "notes": "only if immobiliser fitted; locksmith price estimate [VERIFY chip type with the locksmith]"},
    {"id": "imm_loop", "name": "0.3 mm enamelled wire, 10 turns over the key cylinder ring + 2-core lead to the box", "kind": "purchased",
     "unitCostCents": C(2), "notes": "only if immobiliser fitted"},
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
    {"title": "Two wires on the XIAO's underside pads", "parts": ["xiao", "wires"], "axis": [0, 0, -1], "distance": 10,
     "tools": ["soldering iron 330 C", "flux"],
     "note": "Red to BAT+, black to BAT-. Flash the fob firmware over USB-C now, while it is easy to reach."},
    {"title": "XIAO flat on the perfboard, USB-C over the end", "parts": ["perfboard"], "axis": [0, 0, -1], "distance": 14,
     "tools": ["soldering iron 330 C"],
     "note": "Wires down through the two holes under the pads first. Then solder every castellated pad."},
    {"title": "Three switches", "parts": ["switches"], "axis": [0, 0, -1], "distance": 12,
     "tools": ["soldering iron 330 C", "flush cutters"],
     "note": "LOCK nearest the XIAO, then UNLOCK, then START. Cut the legs flush underneath."},
    {"title": "Battery under the board", "parts": ["foam", "lipo"], "axis": [0, 0, 1], "distance": 12,
     "tools": ["soldering iron 330 C", "lighter or heat gun"],
     "note": "Join red to red, black to black, heat-shrink both. Foam tape on, press the battery under the switch end."},
    {"title": "Into the bottom shell", "parts": ["fob_bottom"], "axis": [0, 0, 1], "distance": 18, "tools": [],
     "note": "USB-C end first; the board sits on the two posts at that end."},
    {"title": "Caps, lid, two screws from the back", "parts": ["cap1", "cap2", "cap3", "fob_top"],
     "axis": [0, 0, -1], "distance": 14,
     "fasteners": [{"id": "m2x6", "qty": 2, "into": "fob_bottom"}], "tools": ["#0 Phillips"],
     "note": "Caps knob-up into the lid, lid down (its rim drops into the groove), then the screws. Snug only."},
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
man = {"name": "JUNKR Key, Bluetooth build", "version": "rev A (2026-12-11)", "parts": parts, "steps": steps,
       "wiring": {"nodes": nodes, "links": links, "root": "box"}}
with open(os.path.join(HERE, "junkr_key_lite.docs.json"), "w") as f:
    json.dump(man, f, indent=1)
print("ok", round(L, 1), H_bot, H_top)
