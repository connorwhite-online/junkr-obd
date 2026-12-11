"""KZF-807: fob v2 concept, thin: custom board over a 2 mm LiPo in an organic PET / TPU pebble with three big pads
and a flip-out key blade (TOY43) with its transponder chip beside the pivot.

    /root/venv/bin/python ../art/fob2.py && /root/venv/bin/python kzf807.py
"""
import os
import sys

import matplotlib
import numpy as np
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon as MPoly
from PIL import Image

from sheet import sheet, View, jobs_run, section, fill, K, TMP, HERE, ART
sys.path.insert(0, ART)
import fob2 as V  # noqa: E402
import fob_model as F  # noqa: E402

matplotlib.rcParams["hatch.linewidth"] = 0.45
c = V.core()
con, peb = V.concept()
M = {k: F.tess(s, 0.03) for k, s in {**c, **con}.items()}
CORE = list(c)
MAT = {"pet_base": ("////", "white"), "pad_lock": ("////", "white"), "pad_unlock": ("////", "white"),
       "pad_start": ("////", "white"), "tpu_insert": ("xxxx", "white"), "release_button": ("////", "white"),
       "blade": (None, "0.45"), "pivot_pin": (None, "0.45"), "chip": (None, "0.15"), "spine": (None, "0.1"),
       "spine_screws": (None, "0.45")}
G = "/fob2.glb"
bb = peb.bounding_box()
LX, LY, LZ = bb.size.X, bb.size.Y, bb.size.Z
VOL = peb.volume / 1000

fig, ax = sheet("KZF-807", "FOB v2 CONCEPT: THIN PEBBLE, BIG PADS, FLIP KEY",
                f"Custom 34 x 24 x 0.8 board over a 2 mm LiPo, in a PET base + TPU insert with three PET pads and a "
                f"flip-out TOY43 key blade.  {LX:.1f} x {LY:.1f} x {LZ:.1f} mm.  STEP: hardware/fob/v2/")


def place(png, x0, y0, w):
    im = Image.open(png).convert("L")
    h = w * im.height / im.width
    ax.imshow(np.asarray(im), cmap="gray", extent=(x0, x0 + w, y0, y0 + h), interpolation="lanczos")
    return h


# ---- exploded + assembled (folded, open) ------------------------------------------------------
st = {**{k: "dim" for k in CORE}, "tpu_insert": "light", "tape": "hide", "blade_open": "hide"}
pts = {"pads": [8, 0, V.Z1 + 24 - 0.4], "tpu": [V.A - 2, V.YC - 6, 6 + 14], "board": [10, -V.BW / 2, V.Z_B1],
       "bat": [3, -V.BAT_W / 2, 1.0 - 5], "base": [V.A - 3, V.YC - 8, -14 + 0.0],
       "blade": [V.X_TIP + 8, V.Y_KC + 24 + V.KEY_W / 2, V.Z_KEY + 7], "chip": [V.X_PIV - 9, V.Y_KC + 24 - 1.5, V.Z_KEY + 9 + 2.6],
       "spine": [V.X_TIP + 3, V.Y_WEB + 24, V.SP_LO0 + 3.5],
       "btn": [V.X_PIV, V.Y_KC, V.Z1 + 30]}
ex = os.path.join(TMP, "807_expl.png")
asm = os.path.join(TMP, "807_asm.png")
opn = os.path.join(TMP, "807_open.png")
shell_only = {**{k: "hide" for k in CORE}, "tpu_insert": "light"}
meta = jobs_run([dict(glb=G, out=ex, dir=[-1.0, -1.5, 1.0], width=1800, height=2100, styles=st, anchors=pts,
                      offsets={"pad_lock": [0, 0, 24], "pad_unlock": [0, 0, 24], "pad_start": [0, 0, 24],
                               "tpu_insert": [0, 0, 14], "pet_base": [0, 0, -14], "battery": [0, 0, -5],
                               "blade": [0, 24, 7], "blade_spring": [0, 24, 7], "chip": [0, 24, 9],
                               "release_button": [0, 0, 30], "pivot_pin": [0, 24, 7], "spine": [0, 24, 3.5], "spine_screws": [0, 24, 3.5]}),
                 dict(glb=G, out=asm, dir=[-1.0, -1.5, 1.1], width=1800, height=1250,
                      styles={**shell_only, "blade_open": "hide"}, margin=0.08),
                 dict(glb=G, out=opn, dir=[-1.0, -1.5, 1.1], width=1800, height=1250,
                      styles={**shell_only, "blade": "hide"}, margin=0.06)])
ix0, iy0, iw = 12, 118, 112
ih = place(ex, ix0, iy0, iw)
lab = {"btn": "release button (PET) on the pivot pin", "pads": "3 PET pads: LOCK, UNLOCK, START",
       "tpu": "TPU insert: band, seams, membrane, nubs, USB-C seal, blade slot",
       "chip": "transponder chip, in the slot roof by the pivot", "blade": "TOY43 flip blade + spring", "spine": "stainless spine 0.6 (clevis + web)",
       "board": "custom board 34 x 24 x 0.8", "bat": "2 mm LiPo 20 x 25, ~50 mAh", "base": "PET base 0.7"}
side = {"btn": 264, "pads": 252, "tpu": 240, "chip": 228, "blade": 216, "spine": 202, "board": 186, "bat": 168, "base": 140}
for k, (px, py) in meta[0]["anchors"].items():
    x, y = ix0 + px / 1800 * iw, iy0 + ih - py / 2100 * ih
    ax.plot([x, 130], [y, side[k]], color=K, lw=0.6)
    ax.add_patch(Circle((x, y), 0.7, color=K))
    ax.text(131, side[k], lab[k], fontsize=7.5, va="center")
place(asm, 262, 204, 72)
ax.text(262, 200, "blade folded", fontsize=8, fontweight="bold")
place(opn, 336, 204, 76)
ax.text(336, 200, "blade out (press the button)", fontsize=8, fontweight="bold")

# ---- section B-B across the chip, blade, LiPo and LOCK/UNLOCK (x = -8) ------------------------------
xb = 10.0
toB = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -xb], [0, 0, 0, 1.0]])
vb = View(ax, 282, 150, 2.6, V.YC, 3.0)
for k, polys in section(M, [xb, 0, 0], [1, 0, 0], toB).items():
    h, fc = MAT.get(k, (None, "0.86"))
    fill(vb, polys, hatch=h, fc=fc, lw=0.9 if k in MAT else 0.5, z=3 if k in MAT else 2)
vb.text(V.YC - 18, 13.5, "SECTION B-B (across, through chip and module; 2.6:1)", fontsize=8.5, fontweight="bold")
vb.dim((V.YC - V.B, V.Z0), (V.YC + V.B, V.Z0), -5, f"{LY:.1f}", fs=7)
vb.dim((V.YC + V.B, V.Z0), (V.YC + V.B, V.Z1), 5, f"{LZ:.1f}", horiz=False, fs=7)
zs = [V.Z0, 0, V.BAT_T + V.TAPE, V.Z_B1, V.Z_TOP_PARTS, V.Z1]
for i, t in enumerate(["base .7", "LiPo 2.1", "board .8", "module 2", "pad + membrane 1.8"]):
    vb.dim((V.YC - V.B - 1, zs[i]), (V.YC - V.B - 1, zs[i + 1]), -2 - 7 * (i % 2), t, horiz=False, fs=5.5)
vb.leader(V.Y_KC, V.Z_KEY, *vb.p(V.YC + 13, -6.5), "blade 2.0 in a 2.4 slot", fs=7)
vb.leader(V.Y_KC - 1.5, V.Z_KEY + 2.2, *vb.p(V.YC + 13, 12.0), "chip", fs=7)
vb.leader(V.Y_WEB - 0.3, 2.0, *vb.p(V.YC + 4, -7.5), "steel spine", fs=7, ha="right")

# ---- section C-C through the pivot (x = X_PIV) -------------------------------------------------------
xc = V.X_PIV
toC = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -xc], [0, 0, 0, 1.0]])
vc = View(ax, 282, 95, 2.6, V.YC, 3.0)
for k, polys in section(M, [xc, 0, 0], [1, 0, 0], toC).items():
    h, fc = MAT.get(k, (None, "0.86"))
    fill(vc, polys, hatch=h, fc=fc, lw=0.9 if k in MAT else 0.5, z=3 if k in MAT else 2)
vc.text(V.YC - 18, 12.0, "SECTION C-C (through the pivot)", fontsize=8.5, fontweight="bold")
vc.leader(V.Y_KC + 2.5, V.Z1 - 0.8, *vc.p(V.YC + 20, 11.0), "push: unlocks, spring flips it out", fs=6.5)
vc.leader(V.Y_KC + 0.5, V.SP_UP1 - 0.3, *vc.p(V.YC + 23, 6.0), "steel clevis + riveted pin", fs=6.5)
vc.leader(V.Y_KC + 2.8, V.Z_KEY, *vc.p(V.YC + 23, 1.0), "blade boss", fs=6.5)

# ---- thickness next to things you know (true scale x 2) ---------------------------------------------
ax.text(214, 80, "HOW THICK (side on, 2:1)", fontsize=9, fontweight="bold")
things = [(f"this fob {LZ:.1f}", LZ, K, 1.6), ("AirTag 8.0", 8.0, "0.45", 0.9), ("iPhone 17 ~7.8 (approx.)", 7.8, "0.45", 0.9),
          ("AA battery 14.5", 14.5, "0.45", 0.9), ("Toyota smart key ~15", 15.0, "0.45", 0.9),
          ("v1 perfboard fob 16", 16.0, "0.45", 0.9)]
x = 216
for name, t, col, lw in things:
    ax.add_patch(FancyBboxPatch((x, 40), 18, 2 * t, boxstyle="round,pad=0,rounding_size=1.2",
                                fill=False, ec=col, lw=lw))
    ax.text(x + 9, 36, name, ha="center", va="top", fontsize=6, color=col if col != K else K, wrap=True)
    x += 31

# ---- actual size plan ------------------------------------------------------------------------------
ax.text(214, 40.5, "", fontsize=1)
ox, oy = 374, 150
ax.text(ox - 30, 174, "ACTUAL SIZE (A3 at 100 %)", fontsize=8.5, fontweight="bold")
ax.add_patch(MPoly([(ox + x, oy + y - V.YC) for x, y in V.superellipse(V.A, V.B, yc=V.YC)], closed=True,
                   fill=False, ec=K, lw=1.4))
bl = [(V.X_PIV - V.KEY_BOSS / 2, V.Y_KC - V.KEY_W / 2), (V.X_TIP - 4, V.Y_KC - V.KEY_W / 2), (V.X_TIP, V.Y_KC),
      (V.X_TIP - 4, V.Y_KC + V.KEY_W / 2), (V.X_PIV - V.KEY_BOSS / 2, V.Y_KC + V.KEY_W / 2)]
ax.add_patch(MPoly([(ox + x, oy + y - V.YC) for x, y in bl], closed=True, fill=False, ec="0.45", lw=0.8, ls=(0, (3, 1.5))))
ax.add_patch(Circle((ox + V.X_PIV, oy + V.Y_KC - V.YC), V.BTN_D / 2, fill=False, ec=K, lw=0.8))
ax.text(ox, oy - V.B - 4, f"{LX:.1f} x {LY:.1f}", ha="center", fontsize=7)

# ---- notes ------------------------------------------------------------------------------------------
rows = ["WHAT CHANGED FROM v1 (KZF-805/806)",
        f"Thickness: {LZ:.1f} mm (v1 16).  Volume {VOL:.0f} cm3 with the key blade inside (v1 ~27 cm3, no blade).",
        "Board: one custom single-sided 34 x 24 x 0.8 board instead of perfboard + XIAO, everything on top:",
        "  Ebyte E73 nRF52840 module (same chip and firmware as the XIAO), charger, LDO, LED, mid-mount",
        "  IPX7 USB-C, three 4 mm metal snap domes.  The 2 mm LiPo sits under the board (~50 mAh; the fob",
        "  sleeps at a few uA and only talks when pressed, so still months per charge, estimate).",
        "Buttons: three PET pads cover the board area; each floats on the TPU membrane with a nub over",
        "  its dome.  The TPU seams between them are the hinges.  START is the big one.",
        "USB-C: no plug.  The receptacle is sealed (IPX7) and the TPU insert grips its shell all round.",
        "Key: a TOY43 flip blade lies in a side slot and swings out of the end opposite the USB-C.  Press",
        "  the 8 mm button: it frees the pin's lock and a torsion spring flips the blade out and locks it.",
        "  Its transponder chip sits by the pivot, so it lands at the ignition ring.  Blade 40 x 8 x 2 [MEASURE].",
        "Rigid when cranking a stiff lock: the blade boss is clamped in a 0.6 mm stainless clevis on a riveted",
        "  steel pin, and the spine (plate + web, full length) screws to the PET base.  The web is the hard",
        "  stop, so twist goes into steel, never TPU.  Target 3 N.m without play [VERIFY: 3 kg on a 10 cm bar].",
        "Icons: chubby LOCK, UNLOCK and START (power) symbols stand 0.45 mm proud of the pads; up = blade end.",
        "USB-C centred side to side on its end (0.5 mm below the middle, set by the board).",
        "[VERIFY] module, USB-C, LiPo, snap dome, blade kit and chip type before the board is drawn.",
        "[VERIFY] blade near the antenna: test range with the blade in."]
for i, t in enumerate(rows):
    ax.text(12, 113 - i * 5.3, t, fontsize=7.6 if i else 9.5, fontweight="bold" if i == 0 else None)
fig.savefig(os.path.join(HERE, "KZF-807_fob_v2_pebble.png"), dpi=220, facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-807_fob_v2_pebble.pdf"), facecolor="white")
print("ok", LX, LY, LZ, VOL)
