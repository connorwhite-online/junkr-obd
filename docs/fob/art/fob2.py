"""JUNKR Key fob v2 concept, thin: a custom 34 x 24 x 0.8 mm board (nRF52840 module, charger, IPX7 USB-C,
three metal snap domes, all on top) over a 2 mm LiPo, inside a flat PET / TPU / PET pebble with three big pads.

    /root/venv/bin/python fob2.py

Writes hardware/fob/v2/{junkr_fob2_core.step, junkr_fob2_concept.step, *.stl} and $LA_ROOT/fob2.glb.
Frame: board centred on x/y, +x = antenna end, -x = USB-C end, z = 0 at the battery's underside.
Part sizes: E73-2G4M08S1C 13 x 18 (Ebyte manual) x 2.0 [VERIFY height]; 4 mm metal snap domes 0.35 tall;
2 mm LiPo 20 x 25 [VERIFY]; IPX7 mid-mount USB-C ~9.3 x 7.4 x 3.6 [VERIFY part].
"""
import math
import os
import sys

import numpy as np
import trimesh
from build123d import (Box, Cylinder, Pos, Compound, export_step, export_stl, fillet, Axis, Polyline, Spline,
                       make_face, extrude, loft, Plane, Wire, Location, Solid, Rot, offset, Kind)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fob_model as F  # noqa: E402

OUT = os.path.join(F.REPO, "hardware", "fob", "v2")

# ---- core ------------------------------------------------------------------------
# Single-sided 34 x 24 x 0.8 board; everything on top; a 2 mm LiPo under it.
BL, BW, BT, BR = 34.0, 24.0, 0.8, 6.0
BAT_L, BAT_W, BAT_T = 25.0, 20.0, 2.0                   # 202025-class 2 mm LiPo, ~50 mAh [VERIFY]
TAPE = 0.1
Z_B0 = BAT_T + TAPE                                     # 2.1 board underside
Z_B1 = Z_B0 + BT                                        # 2.9 board top
MOD_L, MOD_W, MOD_T = 13.0, 18.0, 2.0                   # E73 module turned: 13 along x, antenna at +x edge
X_MOD1 = BL / 2
DOME_D, DOME_H = 4.0, 0.35                              # 4 mm metal snap dome under dome tape
Z_SW = Z_B1 + DOME_H                                    # 3.25 dome tops
SW = [("LOCK", -7.0, 6.5), ("UNLOCK", -7.0, -6.5), ("START", 2.0, 0.0)]
USB_W, USB_H, USB_D, USB_OVER = 9.3, 3.6, 7.4, 1.0     # IPX7 mid-mount [VERIFY part]
USB_ZC = Z_B0 + BT / 2                                  # 2.5: mid-mount, centred on the board
X_USB1 = -BL / 2 - USB_OVER
X_BAT0 = X_USB1 + USB_D + 0.4                           # battery starts behind the receptacle
Z_TOP_PARTS = Z_B1 + MOD_T                              # 4.9 module top = tallest part


def bx(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cy(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def rrect(l, w, h, r, z0=0.0):
    return fillet((Pos(0, 0, z0 + h / 2) * Box(l, w, h)).edges().filter_by(Axis.Z), r)


def core():
    p = {}
    pcb = rrect(BL, BW, BT, BR, Z_B0)
    pcb -= bx(-BL / 2 - 1, X_USB1 + USB_D, Y_USB - USB_W / 2 - 0.2, Y_USB + USB_W / 2 + 0.2, 0, 20)   # mid-mount notch
    p["pcb"] = pcb
    p["module"] = bx(X_MOD1 - MOD_L, X_MOD1, -MOD_W / 2, MOD_W / 2, Z_B1, Z_B1 + MOD_T)
    p["module_ant"] = bx(X_MOD1 - 3.0, X_MOD1 - 0.6, 1.0, 5.0, Z_B1 + MOD_T, Z_B1 + MOD_T + 0.05)
    usb = bx(X_USB1, X_USB1 + USB_D, Y_USB - USB_W / 2, Y_USB + USB_W / 2, USB_ZC - USB_H / 2, USB_ZC + USB_H / 2)
    usb = fillet(usb.edges().filter_by(Axis.X), USB_H / 2 - 0.05)
    usb -= fillet(bx(X_USB1 - 1, X_USB1 + 5, Y_USB - 3.9, Y_USB + 3.9, USB_ZC - 1.0, USB_ZC + 1.0).edges().filter_by(Axis.X), 0.95)
    p["usb"] = usb
    p["charger"] = Compound(children=[bx(-4.5, -1.5, 9.0, 10.6, Z_B1, Z_B1 + 1.1),     # MCP73831 SOT-23-5
                                      bx(-4.5, -1.5, -10.6, -9.0, Z_B1, Z_B1 + 1.1),   # LDO
                                      bx(-8.6, -7.8, -1.0, 1.0, Z_B1, Z_B1 + 0.6)])
    for n, (name, x, y) in enumerate(SW, 1):
        d = cy(x, y, Z_B1, Z_B1 + 0.1, DOME_D + 1.2)                   # dome tape
        d += Pos(x, y, Z_B1 + 0.1) * Solid.make_cone(DOME_D / 2, 1.0, DOME_H - 0.1)
        p[f"sw{n}"] = d
    p["led"] = bx(-1.2, 0.2, -0.7, 0.7, Z_B1, Z_B1 + 0.6)
    bat = bx(X_BAT0, X_BAT0 + BAT_L, -BAT_W / 2, BAT_W / 2, 0, BAT_T)
    p["battery"] = fillet(bat.edges().filter_by(Axis.Z), 1.2)
    p["tape"] = bx(X_BAT0 + 3, X_BAT0 + BAT_L - 3, -BAT_W / 2 + 2, BAT_W / 2 - 2, BAT_T, BAT_T + TAPE)
    return p


# ---- pebble concept ----------------------------------------------------------------
# The flip blade (TOY43 profile, Kaba Ilco TOY43FB-style flip head) lies in a spine along the +y side and swings out
# towards +x around a pin near the -x end. The transponder chip sits beside the pin, so it is right at the key
# cylinder ring when the blade is in the lock.
KEY_L, KEY_W, KEY_T = 40.0, 8.0, 2.0      # blade shank past the pivot boss [MEASURE the truck key]
KEY_BOSS = 7.0                            # round head the blade turns on
PIV_D = 3.0                               # steel pivot pin (riveted through the spine)
CHIP_L, CHIP_W, CHIP_T = 7.0, 4.0, 1.8    # pocket for a 4C/4D carbon transponder [VERIFY with the locksmith]
WALL = 0.9                                # TPU band at the sides
GAP = 0.3
Y_SP0 = BW / 2 + GAP + 0.8                # 13.1: spine starts (wall between board and blade)
Y_KC = Y_SP0 + 0.5 + KEY_W / 2            # 17.6: blade centre line
X_PIV = ((KEY_L + 0.5 + 0.96) - KEY_BOSS / 2) / 2       # pivot at the +x end: the blade swings out away from the USB-C
N = 5.0                                   # superellipse power: soft pebble, room for the blade tip
YC = (Y_KC + KEY_W / 2 + 0.9 - (BW / 2 + GAP + WALL + 1.0)) / 2     # outline centre (shifted to +y)
B = (Y_KC + KEY_W / 2 + 0.9 + (BW / 2 + GAP + WALL + 1.0)) / 2
A = None                                  # solved in fit_a() so the folded blade stays inside
Z0 = -0.7                                 # PET base 0.7
NUB_GAP, MEM = 0.1, 0.5
Z_M0 = Z_TOP_PARTS + 0.1                  # 5.0 membrane underside (clears the module)
Z_M1 = Z_M0 + MEM                         # 5.5
Z1 = Z_M1 + 1.2                           # pad crown (0.8 pad + 0.4 dome)
Z_CUP = 0.0                               # PET base / TPU split: the TPU insert is the whole side band
Z_KEY = (Z0 + Z1) / 2 - 0.6               # blade mid-plane
X_TIP = X_PIV - (KEY_L + KEY_BOSS / 2 - 3 + 3.96)   # folded blade tip (apex, toward the USB-C end)
Y_USB = YC                                # USB-C centred on its end face (side to side)
BTN_D = 8.0                               # release button, big enough for a thumb


def superellipse(a, b, n=N, k=96, yc=0.0):
    pts = []
    for i in range(k):
        t = 2 * math.pi * i / k
        c, s = math.cos(t), math.sin(t)
        pts.append((a * math.copysign(abs(c) ** (2 / n), c), yc + b * math.copysign(abs(s) ** (2 / n), s)))
    return pts


def inside(a, b, x, y, n=N):
    return abs(x / a) ** n + abs((y - YC) / b) ** n <= 1.0


def fit_a():
    """smallest half-length that keeps the folded blade (tip corner + 0.9 wall) and the boss inside the waist."""
    a = 20.0
    while not (inside(a, B, X_TIP - 0.8, Y_KC) and inside(a, B, X_TIP + 3.5, Y_KC + KEY_W / 2)
               and inside(a, B, X_PIV + KEY_BOSS / 2 + 0.9, Y_KC + 1.5)
               and inside(a, B, -BL / 2 - 1.5, -BW / 2) and inside(a, B, BL / 2 + 1.5, -BW / 2)):
        a += 0.1
    return round(a, 1)


A = fit_a()


def pebble():
    """lofted superellipse sections: rounded bottom edge, softly domed top."""
    zs, scales = [], []
    for i in range(13):
        u = i / 12                                     # 0 bottom .. 1 top
        z = Z0 + u * (Z1 - Z0)
        if u < 0.3:                                    # bottom round
            v = (0.3 - u) / 0.3
            s = 1 - 0.05 * (v ** 2.0)
        elif u > 0.6:                                  # top: wide soft dome
            v = (u - 0.6) / 0.4
            s = 1 - 0.12 * (v ** 2.2)
        else:
            s = 1.0
        zs.append(z); scales.append(s)
    secs = [make_face(Spline(*[(x, y, z) for x, y in superellipse(A * s, B * s, yc=YC)], periodic=True))
            for z, s in zip(zs, scales)]
    return loft(secs)


def slab(z0, z1, a=60, b=60):
    return bx(-a, a, -b, b, z0, z1)


def pad_plans():
    """three pads cover the board area: LOCK and UNLOCK on the USB-C half, START across the module half; 1.2 seams."""
    seam = 1.2
    xs, ytop = 0.0, Y_SP0 - 0.3
    return {"pad_lock": bx(-40, xs - seam / 2, seam / 2, ytop, -10, 30),
            "pad_unlock": bx(-40, xs - seam / 2, -40, -seam / 2, -10, 30),
            "pad_start": bx(xs + seam / 2, 40, -40, ytop, -10, 30)}


def blade(open_=False):
    """TOY43-style blade with its round boss; folded toward -x, or open (swung 180 deg out to +x)."""
    boss = cy(0, 0, -KEY_T / 2, KEY_T / 2, KEY_BOSS) - cy(0, 0, -5, 5, PIV_D + 0.1)
    shank = bx(0, KEY_L + KEY_BOSS / 2 - 3, -KEY_W / 2, KEY_W / 2, -KEY_T / 2, KEY_T / 2)
    tip = Pos(KEY_L + KEY_BOSS / 2 - 3, 0, 0) * (Rot(0, 0, 45) * Box(5.6, 5.6, KEY_T))
    tip &= bx(0, 60, -KEY_W / 2, KEY_W / 2, -5, 5)
    b = boss + shank + tip
    b -= bx(4, KEY_L, KEY_W / 2 - 1.2, KEY_W / 2 + 1, -KEY_T / 2 + 0.6, KEY_T)    # milled track (look only)
    b -= bx(4, KEY_L, -KEY_W / 2 - 1, -KEY_W / 2 + 1.2, -KEY_T, KEY_T / 2 - 0.6)
    b = Pos(X_PIV, Y_KC, Z_KEY) * (b if open_ else Rot(0, 0, 180) * b)
    return b


SP_T = 0.6                                # stainless spine 0.6 mm (laser cut + one fold)
SP_LO0, SP_LO1 = Z_KEY - KEY_T / 2 - 0.2 - SP_T, Z_KEY - KEY_T / 2 - 0.2      # lower plate (whole spine)
SP_UP0, SP_UP1 = Z_KEY + KEY_T / 2 + 0.2, Z_KEY + KEY_T / 2 + 0.2 + SP_T      # upper ear (clevis over the boss)
Y_WEB = Y_KC - KEY_W / 2 - 0.3            # web on the board side of the slot = hard stop both ways


def spine():
    """Stiff L-section spine: lower plate along the whole slot, folded web on the board side, and an upper ear that
    makes a clevis around the blade boss.  The pivot pin is riveted through both and the base screws into it, so
    turning a stiff lock loads steel, not TPU."""
    inset = extrude(make_face(Spline(*[(x, y, 0) for x, y in superellipse(A - 1.0, B - 1.0, yc=YC)], periodic=True)), 20)
    inset = Pos(0, 0, -5) * inset
    x0, x1 = X_TIP + 1.0, X_PIV + KEY_BOSS / 2 + 1.5
    lower = bx(x0, x1, Y_WEB - SP_T, Y_KC + KEY_W / 2 + 0.6, SP_LO0, SP_LO1)
    web = bx(x0, x1, Y_WEB - SP_T, Y_WEB, SP_LO0, SP_UP1)
    ear = bx(X_PIV - KEY_BOSS / 2 - 1.5, x1, Y_WEB - SP_T, Y_KC + KEY_BOSS / 2 + 0.8, SP_UP0, SP_UP1)
    f = (lower + web + ear) & inset
    f = f - cy(X_PIV, Y_KC, 0, 9, PIV_D) - cy(X_TIP + 5, Y_KC, 0, 9, 1.6) - cy(0, Y_KC, 0, 9, 1.6)
    cut = (bx(x0 - 0.1, x1 + 0.1, Y_WEB - SP_T - 0.1, Y_KC + KEY_W / 2 + 0.7, SP_LO0 - 0.05, SP_LO1)
           + bx(x0 - 0.1, x1 + 0.1, Y_WEB - SP_T - 0.1, Y_WEB, SP_LO0 - 0.05, SP_UP1 + 0.05)
           + bx(X_PIV - KEY_BOSS / 2 - 1.6, x1 + 0.1, Y_WEB - SP_T - 0.1, Y_KC + KEY_BOSS / 2 + 0.9, SP_UP0, SP_UP1 + 0.05))
    return f, cut & inset


ICON_H = 0.45                             # icons stand 0.45 proud of the pad, following its curve
PAD_C = {"pad_lock": (-13.0, 6.7), "pad_unlock": (-13.0, -6.3), "pad_start": (13.0, 0.3)}


def _icon_shapes():
    """chubby 2D icons, local (u right, v up), up = +x (toward the blade pivot)."""
    from shapely.geometry import LineString, Point, box as sbox
    from shapely import affinity
    import numpy as np

    def arc(cx, cy, r, a0, a1, n=40):
        t = np.radians(np.linspace(a0, a1, n))
        return LineString(np.c_[cx + r * np.cos(t), cy + r * np.sin(t)])

    st = 1.5
    body = affinity.translate(sbox(-3.6, -2.7, 3.6, 2.7).buffer(-1.3).buffer(1.3), 0, -1.7)
    hole = Point(0, -1.4).buffer(0.85).union(sbox(-0.35, -3.0, 0.35, -1.6))
    lock = body.union(arc(0, 1.1, 2.3, 0, 180).union(LineString([(-2.3, 1.1), (-2.3, 0.6)]))
                      .union(LineString([(2.3, 1.1), (2.3, 0.6)])).buffer(st / 2)).difference(hole)
    unl = body.union(arc(0, 2.9, 2.3, 0, 180).union(LineString([(-2.3, 2.9), (-2.3, 0.6)]))
                     .union(LineString([(2.3, 2.9), (2.3, 2.5)])).buffer(st / 2)).difference(hole)
    unl = affinity.translate(unl, 0, -0.8)
    pw = arc(0, -0.3, 4.2, 130, 410).buffer(0.95).union(LineString([(0, 0.6), (0, 4.6)]).buffer(0.95))
    return {"pad_lock": lock, "pad_unlock": unl, "pad_start": pw}


def icons(peb):
    out = {}
    up = Pos(0, 0, ICON_H) * peb
    for k, g in _icon_shapes().items():
        cx, cy_ = PAD_C[k]
        polys = getattr(g, "geoms", [g])
        sol = None
        for pg in polys:
            def face(ring):
                pts = [(cx + v, cy_ - u, 0) for u, v in list(ring.coords)[:-1]]
                return make_face(Polyline(*pts, close=True))
            f = Pos(0, 0, Z_M1 + 0.5) * extrude(face(pg.exterior), 4.0)
            for h in pg.interiors:
                f -= Pos(0, 0, Z1 - 2.5) * extrude(face(h), 5.0)
            sol = f if sol is None else sol + f
        out[k] = sol & up
    return out


def concept():
    peb = pebble()
    inner = make_face(Spline(*[(x, y, 0) for x, y in superellipse(BL / 2 + GAP, BW / 2 + GAP, 3.8)], periodic=True))
    cavity = extrude(inner, Z_M0)
    base = (peb & slab(Z0, Z_CUP)) - Pos(0, 0, Z_CUP - 0.3) * extrude(inner, 1)       # PET base, shallow dish
    tpu = (peb & slab(Z_CUP, Z1 + 5)) - cavity
    rim_in = make_face(Spline(*[(x, y, 0) for x, y in superellipse(A - 2.2, B - 2.2, yc=YC)], periodic=True))
    pads = {}
    ic = icons(peb)
    for k, plan in pad_plans().items():
        pk = (peb & (Pos(0, 0, Z_M1) * extrude(rim_in, 10))) & plan
        pk += ic[k]
        pads[k] = pk
        tpu -= pk
    for _, x, y in SW:
        tpu += cy(x, y, Z_SW + NUB_GAP, Z_M0 + 0.01, 2.0)
    # blade slot: open to the +y side, along -x for the folded blade and across the +x end for the swing
    slot_z0, slot_z1 = Z_KEY - KEY_T / 2 - 0.2, Z_KEY + KEY_T / 2 + 0.2
    slot = bx(-60, X_PIV, Y_KC - KEY_W / 2 - 0.3, 60, slot_z0, slot_z1)
    slot += cy(X_PIV, Y_KC, slot_z0, slot_z1, KEY_BOSS + 0.6)
    slot += bx(X_PIV, 60, Y_KC, 60, slot_z0, slot_z1)                    # swing path out of the +x end
    tpu -= slot
    base -= slot
    fr, fr_cut = spine()
    tpu -= fr_cut
    pin = cy(X_PIV, Y_KC, Z0 + 0.2, SP_UP1 + 0.2, PIV_D)
    spring = cy(X_PIV, Y_KC, SP_UP1 + 0.05, SP_UP1 + 0.55, KEY_BOSS - 0.6) - cy(X_PIV, Y_KC, 0, 9, PIV_D + 0.6)
    tpu -= cy(X_PIV, Y_KC, SP_UP1, SP_UP1 + 0.6, KEY_BOSS)
    button = cy(X_PIV, Y_KC, SP_UP1 + 0.6, Z1 - 0.5, BTN_D) & peb
    button += Pos(X_PIV, Y_KC, Z1 - 0.5) * Solid.make_cone(BTN_D / 2, BTN_D / 2 - 0.9, 0.7)
    tpu -= cy(X_PIV, Y_KC, SP_UP1, Z1 + 1, BTN_D + 0.4)
    screws = cy(X_TIP + 5, Y_KC, Z0, SP_LO1, 1.6) + cy(0, Y_KC, Z0, SP_LO1, 1.6)
    base -= screws
    tpu -= screws
    # transponder chip: pocket in the slot roof over the shank, just inboard of the pivot; the folded blade closes it
    x1 = X_PIV - KEY_BOSS / 2 - 2.0
    yc = Y_KC - 1.5
    chip = bx(x1 - CHIP_L, x1, yc - CHIP_W / 2, yc + CHIP_W / 2, slot_z1 + 0.05, slot_z1 + 0.05 + CHIP_T)
    tpu -= bx(x1 - CHIP_L - 0.2, x1 + 0.2, yc - CHIP_W / 2 - 0.2, yc + CHIP_W / 2 + 0.2, slot_z1 - 0.01,
              slot_z1 + 0.15 + CHIP_T)
    # USB-C: the TPU grips the receptacle all round (the seal); counterbore for the plug's overmould
    usb_hole = fillet(bx(X_USB1 - 0.01, X_USB1 + USB_D, Y_USB - USB_W / 2 + 0.1, Y_USB + USB_W / 2 - 0.1,
                         USB_ZC - USB_H / 2 + 0.1, USB_ZC + USB_H / 2 - 0.1).edges().filter_by(Axis.X), 1.6)
    plug = fillet(bx(-40, X_USB1, Y_USB - 6.1, Y_USB + 6.1, USB_ZC - 3.0, USB_ZC + 3.0).edges().filter_by(Axis.X), 2.9)
    tpu -= usb_hole + plug
    base -= plug
    lan = Pos(A - 4.0, YC - B + 4.0, -5) * Cylinder(1.3, 30)            # lanyard hole through the far corner
    parts = {"pet_base": base - lan, "tpu_insert": tpu - lan, **pads,
             "blade": blade(), "pivot_pin": pin, "release_button": button, "blade_spring": spring, "chip": chip,
             "spine": fr, "spine_screws": screws}
    return parts, peb

def tess(s, tol=0.02):
    return F.tess(s, tol)


def main():
    os.makedirs(OUT, exist_ok=True)
    c = core()
    con, peb = concept()
    for k, s in {**c, **con}.items():
        s.label = k
    export_step(Compound(children=list(c.values()), label="junkr_fob2_core"), os.path.join(OUT, "junkr_fob2_core.step"))
    export_step(Compound(children=list(con.values()) + list(c.values()), label="junkr_fob2_concept"),
                os.path.join(OUT, "junkr_fob2_concept.step"))
    blade_open = blade(True)
    blade_open.label = "blade_open"
    for k, s in con.items():
        export_stl(s, os.path.join(OUT, k + ".stl"), tolerance=0.02)
    sc = trimesh.Scene()
    for k, s in {**c, **con, "blade_open": blade_open}.items():
        sc.add_geometry(tess(s), node_name=k, geom_name=k)
    sc.export(os.path.join(F.ROOT, "fob2.glb"))
    bb = peb.bounding_box()
    print("outer", round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2), "vol cm3", round(peb.volume / 1000, 2))
    allc = Compound(children=list(c.values())).bounding_box()
    print("core bbox", [round(v, 2) for v in (allc.size.X, allc.size.Y, allc.size.Z)])
    print("A B YC", A, round(B, 2), round(YC, 2), "blade tip x", X_TIP, "pivot", X_PIV, Y_KC, "z", Z_KEY)
    print("old fob vol", round(F.SHELL_L * 24.52 * 15.4 / 1000, 1), "box")


if __name__ == "__main__":
    main()
