"""KZF-806 concept: PET / TPU / PET sandwich enclosure around the fob core (a starting point, not final).

    /root/venv/bin/python concept.py

Writes hardware/fob/concept/junkr_fob_sandwich_concept.step (+ STLs) and adds the parts to
$LA_ROOT/fob_concept.glb (with the core) for the renderer. Core frame (fob_model.py).
"""
import os
import sys
import numpy as np
import trimesh
from build123d import (Box, Cylinder, Pos, Compound, export_step, export_stl, fillet, Axis, Rot, SlotCenterToCenter,
                       extrude, Plane, RectangleRounded, Circle, Sketch, Location)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fob_model as F  # noqa: E402

OUTD = os.path.join(F.REPO, "hardware", "fob", "concept")
GAP, WALL, FLOOR, R = 0.3, 1.4, 1.2, 3.0
X_IN0, X_IN1 = -F.PCB_L / 2 - GAP, F.PCB_L / 2 + 0.4          # cavity
Y_IN = F.PCB_W / 2 + GAP
RING = 10.0                                                     # key-ring tab
X0, X1 = X_IN0 - WALL - RING, X_IN1 + WALL
YO = Y_IN + WALL
Z0 = -FLOOR
Z_TRAY = 9.0                                                    # tray wall top = TPU skirt bottom
Z_PLUNGER = F.Z_PCB1 + F.SW_H                                   # 10.9
NUB_GAP, NUB_H, MEM = 0.15, 0.5, 0.8
Z_MEM0 = Z_PLUNGER + NUB_GAP + NUB_H                            # 11.55 membrane underside
Z_MEM1 = Z_MEM0 + MEM                                           # 12.35
TOP_T = 1.2
Z_TOP1 = Z_MEM1 + TOP_T                                         # 13.55
DOME_D, DOME_PROUD, HINGE_D, HINGE_T = 6.5, 1.0, 9.5, 0.5
USB_Z = F.Z_PCB1 + F.XIAO_T + F.USB_H / 2                       # 9.1
SCREWS = [(X_IN0 - WALL - 3.5, 6.0), (X_IN0 - WALL - 3.5, -6.0)]
RING_X = X0 + 4.0
LED = (F.X_XIAO1 - 3.75, 6.0)


def rbox(x0, x1, y0, y1, z0, z1, r):
    b = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)
    return fillet(b.edges().filter_by(Axis.Z), r)


def cyl(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def usb_cut(z0, z1, grow=0.0):
    w, h = 9.6 + grow, 3.9 + grow
    b = Pos(X1 - 1, 0, USB_Z) * Box(6, w, h)
    return fillet(b.edges().filter_by(Axis.X), h / 2 - 0.01) if True else b


def build():
    outline = lambda z0, z1: rbox(X0, X1, -YO, YO, z0, z1, R)
    # PET bottom tray
    tray = outline(Z0, Z_TRAY) - rbox(X_IN0, X_IN1, -Y_IN, Y_IN, 0, 30, 1.5)
    tray -= usb_cut(0, 0)
    tray -= cyl(RING_X, 0, -5, 30, 5.0)
    for x, y in SCREWS:
        tray -= cyl(x, y, Z_TRAY - 6, 30, 1.6)
    # TPU inlay: skirt (seal ring, visible band) + membrane + domes + nubs + USB plug
    skirt = outline(Z_TRAY, Z_MEM0) - rbox(X_IN0, X_IN1, -Y_IN, Y_IN, 0, 30, 1.5)
    mem = outline(Z_MEM0, Z_MEM1)
    inlay = skirt + mem
    for x, _ in F.SW:
        inlay -= cyl(x, 0, Z_MEM1 - (MEM - HINGE_T), Z_MEM1 + 1, HINGE_D)       # thin hinge ring
        inlay += cyl(x, 0, Z_MEM1 - (MEM - HINGE_T) - 0.01, Z_TOP1 + DOME_PROUD, DOME_D)
        inlay += cyl(x, 0, Z_PLUNGER + NUB_GAP, Z_MEM0 + 0.01, 3.0)
    inlay -= usb_cut(0, 0)
    inlay -= cyl(RING_X, 0, -5, 30, 5.0)
    for x, y in SCREWS:
        inlay -= cyl(x, y, 0, 30, 2.4)
    plug = Pos(X1 + 0.5, 0, USB_Z) * Box(1.0, 11.0, 5.4)
    plug += Pos(X1 - 2.0, 0, USB_Z) * fillet((Box(4.0, 9.6, 3.9)).edges().filter_by(Axis.X), 1.9)
    plug = fillet(plug.edges().filter_by(Axis.X), 0.4) if False else plug
    # PET top frame: one window over the three domes, LED hole, screw holes
    top = outline(Z_MEM1, Z_TOP1)
    xs = [x for x, _ in F.SW]
    top -= rbox(min(xs) - 5.0, max(xs) + 5.0, -5.0, 5.0, Z_MEM1 - 1, Z_TOP1 + 1, 4.99)
    top -= cyl(LED[0], LED[1], Z_MEM1 - 1, Z_TOP1 + 1, 2.5)
    top -= cyl(RING_X, 0, -5, 30, 5.0)
    for x, y in SCREWS:
        top -= cyl(x, y, 0, 30, 2.4)
        top -= cyl(x, y, Z_TOP1 - 1.2, 30, 4.2)
    return {"pet_tray": tray, "tpu_inlay": inlay, "tpu_plug": plug, "pet_top": top}


def main():
    os.makedirs(OUTD, exist_ok=True)
    ps = build()
    for k, s in ps.items():
        s.label = k
        export_stl(s, os.path.join(OUTD, k + ".stl"), tolerance=0.02)
    core = F.parts()
    for k, s in core.items():
        s.label = k
    export_step(Compound(children=list(ps.values()) + list(core.values()), label="junkr_fob_sandwich_concept"),
                os.path.join(OUTD, "junkr_fob_sandwich_concept.step"))
    sc = trimesh.Scene()
    for k, s in list(ps.items()) + list(core.items()):
        sc.add_geometry(F.tess(s), node_name=k, geom_name=k)
    sc.export(os.path.join(F.ROOT, "fob_concept.glb"))
    print("outer:", round(X1 - X0, 2), "x", round(2 * YO, 2), "x", round(Z_TOP1 - Z0, 2), "+ domes", DOME_PROUD)


if __name__ == "__main__":
    main()
