#!/usr/bin/env python3
"""Fabrication outputs from the routed board: Gerbers + drills (bare board), BOM.

    /usr/bin/python3 gen_fab.py   ->  ../fab/{junkr_ecu_b_gerbers_jlcpcb.zip, bom.csv}

Rev B is hand soldered, so JLCPCB only makes the bare board (no CPL, no
assembly BOM). bom.csv is the parts kit: one line per value and footprint,
with an order quantity that includes spares of the small parts.
"""
import collections
import csv
import os
import shutil
import subprocess
import zipfile

import pcbnew as P

import circuit as CIR

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FAB = os.path.join(ROOT, "fab")
BOARD = os.environ.get("FAB_BOARD", os.path.join(ROOT, "junkr_ecu_b.kicad_pcb"))



def gerbers():
    gdir = os.path.join(FAB, "gerbers")
    shutil.rmtree(gdir, ignore_errors=True)
    os.makedirs(gdir, exist_ok=True)
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
    subprocess.check_call(["kicad-cli", "pcb", "export", "gerbers", "-o", gdir + "/", "-l", layers,
                           "--subtract-soldermask", BOARD], stdout=subprocess.DEVNULL)
    subprocess.check_call(["kicad-cli", "pcb", "export", "drill", "-o", gdir + "/", "--format", "excellon",
                           "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", BOARD],
                          stdout=subprocess.DEVNULL)
    zpath = os.path.join(FAB, "junkr_ecu_b_gerbers_jlcpcb.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        # Layers and drills only, at the top level: JLC's parser chokes on extras.
        for f in sorted(os.listdir(gdir)):
            if f.endswith(".gbrjob") or "drl_map" in f:
                continue
            z.write(os.path.join(gdir, f), f)
    return zpath


MOUSER = "https://www.mouser.com/c/?q=%s"

# Generic passives: one sensible MPN per value so the kit can be ordered as is.
PASSIVE = {
    ("R", "0805"): "Yageo RC0805FR-07%sL", ("C", "0805"): "%s X7R 50 V 0805 (Samsung CL21 / Murata GRM21)",
}
# Lines circuit.py leaves without an MPN.
FILL = {
    ("10u", "C_1206"): "CL31B106KBHNNNE (10 uF 50 V X7R 1206)",
    ("1u 100V", "C_1206"): "GRM31CR72A105KA01L",
    ("2k2", "R_1206"): "Yageo RC1206FR-072K2L (0.25 W)",
    ("green", "LED_0805"): "Lite-On LTST-C171GKT",
    ("yellow", "LED_0805"): "Lite-On LTST-C171YKT",
    ("UPDI", "PinHeader_1x03"): "any 2.54 mm 1x3 header (Wurth 61300311121)",
}
SPARE = {"0805": 10, "SOT-23": 2}   # extra small parts to order, they get lost


def bom():
    board = P.LoadBoard(BOARD)
    parts = {p.ref: p for p in CIR.c.parts}
    groups = collections.OrderedDict()
    for fp in sorted(board.GetFootprints(), key=lambda f: (parts[f.GetReference()].sheet if f.GetReference() in parts else "", f.GetReference())):
        ref = fp.GetReference()
        if ref not in parts:
            continue
        p = parts[ref]
        key = (p.value, p.fp)
        g = groups.setdefault(key, {"refs": [], "mpn": p.fields.get("MPN", ""), "note": p.fields.get("note", ""),
                                    "sheet": p.sheet})
        g["refs"].append(ref)
    os.makedirs(FAB, exist_ok=True)
    rows = []
    for (value, fpn), g in groups.items():
        fps = fpn.split(":")[1]
        kind = g["refs"][0].rstrip("0123456789")
        mpn = g["mpn"]
        if not mpn and kind in ("R", "C") and "0805" in fps:
            v = value.replace(" ", "")
            if kind == "R":
                v = v.upper() if any(ch in v for ch in "kKM") else (v if "R" in v else v + "R")
            mpn = PASSIVE[(kind, "0805")] % v
        for (fv, ff), m in FILL.items():
            if not mpn and value == fv and fps.startswith(ff):
                mpn = m
        if g["refs"][0] in ("J2", "J3", "J4"):
            mpn = "wire + new TE plug (see BUILD.md)"
        qty = len(g["refs"])
        order = qty + (SPARE["0805"] if "0805" in fps else SPARE["SOT-23"] if "SOT-23" in fps else 0)
        link = MOUSER % g["mpn"].replace(" ", "+") if g["mpn"] else ""
        rows.append([value, ",".join(g["refs"]), fps, mpn, qty, order, g["sheet"], link, g["note"]])
    with open(os.path.join(FAB, "bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Value", "Designator", "Footprint", "MPN", "Qty", "Order qty", "Block", "Buy link", "Note"])
        w.writerows(rows)
    return rows


# ---- JLCPCB assembly (small parts) + Mouser cart (the parts Connor solders) ----
# JLC fits every SMD part that has an LCSC number in sourcing.csv. These stay
# with the builder: through-hole parts, the Nucleo, the tails, and U1 (the TI
# buck regulator, bought from Mouser).
HAND_REFS = {"U1", "U2", "J1", "J2", "J3", "J4", "J7", "J8", "J9", "J10", "K1", "K2", "Q4", "Q5", "Q7", "C1", "C3"}

# Mouser cart for ONE board: manufacturer part number, maker, qty, refs, note.
MOUSER_CART = [
    ("NUCLEO-H753ZI", "STMicroelectronics", 1, "U2", "engine CPU, same MB1364 board as the obsolete H743ZI2; move JP2 to 5-6 before soldering"),
    ("176122-6", "TE Connectivity", 1, "J1", "harness header; not stocked at Mouser/DigiKey, buy Ballenger Motorsports CONN-100747"),
    ("G2RL-2 DC12", "Omron", 2, "K1,K2", "SPV and TCV relays"),
    ("IRL540NPBF", "Infineon", 2, "Q4,Q7", "SPV and TCV low side"),
    ("IRF9540NPBF", "Infineon", 1, "Q5", "SPV recirculation"),
    ("LM2592HVS-5.0/NOPB", "Texas Instruments", 1, "U1", "5 V buck, TO-263-5, 60 V in, 2 A; same pinout as LM2596"),
    ("EEU-FC1J470", "Panasonic", 1, "C1", "47 uF 63 V input cap, 8 mm, 3.5 mm pitch"),
    ("EEU-FR1E221", "Panasonic", 1, "C3", "220 uF 25 V output cap, 8 mm, 3.5 mm pitch"),
    ("43045-1212", "Molex", 1, "J7", "AUX header"),
    ("43045-0412", "Molex", 1, "J8", "dummy-load header"),
    ("43045-0212", "Molex", 1, "J9", "RUN switch header"),
    ("43025-0200", "Molex", 1, "J9 mate", "RUN switch plug"),
    ("43030-0007", "Molex", 4, "J9 mate", "Micro-Fit crimp terminals (2 + spares)"),
    ("61300311121", "Wurth Elektronik", 1, "J10", "UPDI header"),
    ("174516-6", "TE Connectivity", 1, "J2 tail", "E5 plug housing (check the key digit on your harness plug)"),
    ("174514-6", "TE Connectivity", 1, "J3 tail", "E6 plug housing (check the key digit); not at Mouser, DigiKey stocks it"),
    ("174515-6", "TE Connectivity", 1, "J4 tail", "E8 plug housing (check the key digit)"),
    ("173716-1 (Loose Piece)", "TE Connectivity", 55, "tails", "small receptacles, 48 + spares, 22 AWG; Mouser 571-173716-1-LP"),
    ("173631-6 (Loose Piece)", "TE Connectivity", 20, "tails", "big receptacles, 16 + spares, 18 AWG; Mouser 571-173631-6-LP (173631-1 is reel only)"),
]


# JLC's part models for SOIC packages sit 90 deg off KiCad's (checked in JLC's
# placement preview 2026-12-07: U5 at 0 deg showed leads top/bottom, U4 at 90
# deg showed pin 1 bottom-right). Added to the KiCad rotation in the CPL.
JLC_ROT = {"SOIC-": 270}


def sourcing():
    with open(os.path.join(HERE, "sourcing.csv")) as f:
        rows = list(csv.DictReader(f))
    def find(value, fps):
        for r in rows:
            if r["Comment"] == value and fps.startswith(r["Footprint"]):
                return r
        return None
    return find


def jlc():
    find = sourcing()
    board = P.LoadBoard(BOARD)
    parts = {p.ref: p for p in CIR.c.parts}
    lines = collections.OrderedDict()
    cpl, missing = [], []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref not in parts or ref in HAND_REFS:
            continue
        p = parts[ref]
        fps = p.fp.split(":")[1]
        src = find(p.value, fps)
        if not src:
            missing.append(ref)
            continue
        line = lines.setdefault(src["LCSC"], [src["MPN"], [], fps, src["LCSC"], src["JLC library"]])
        line[1].append(ref)
        pos = fp.GetPosition()
        rot = fp.GetOrientationDegrees() + sum(v for k, v in JLC_ROT.items() if fps.startswith(k))
        cpl.append((ref, P.ToMM(pos.x), -P.ToMM(pos.y), "Bottom" if fp.IsFlipped() else "Top", rot))
    if missing:
        raise SystemExit("no LCSC part for: " + ",".join(missing))
    jdir = os.path.join(FAB, "jlcpcb")
    os.makedirs(jdir, exist_ok=True)
    with open(os.path.join(jdir, "bom_jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for mpn, refs, fps, lcsc, _ in lines.values():
            w.writerow([mpn, ",".join(refs), fps, lcsc])
    with open(os.path.join(jdir, "cpl_jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, x, y, side, rot in cpl:
            w.writerow([ref, "%.3fmm" % x, "%.3fmm" % y, side, "%.1f" % (rot % 360)])
    with open(os.path.join(FAB, "mouser_cart.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Mfr Part Number", "Manufacturer", "Quantity", "Designator", "Note"])
        for row in MOUSER_CART:
            w.writerow(row)
    return lines, cpl


def main():
    z = gerbers()
    rows = bom()
    lines, cpl = jlc()
    print("jlc: %d lines (%d extended), %d placements" % (
        len(lines), sum(1 for l in lines.values() if l[4] != "basic"), len(cpl)))
    print("gerbers:", z)
    print("bom: %d lines, %d parts" % (len(rows), sum(r[4] for r in rows)))


if __name__ == "__main__":
    main()
