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
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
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


def main():
    z = gerbers()
    rows = bom()
    print("gerbers:", z)
    print("bom: %d lines, %d parts" % (len(rows), sum(r[4] for r in rows)))


if __name__ == "__main__":
    main()
