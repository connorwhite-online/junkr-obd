"""KZF-806: enclosure concept, PET / TPU / PET sandwich (starting point for Connor's own design).

    /root/venv/bin/python ../art/concept.py && /root/venv/bin/python kzf806.py
"""
import os
import sys

import matplotlib
import numpy as np
from matplotlib.patches import Rectangle, Circle
from PIL import Image
from shapely.geometry import box as sbox

from sheet import sheet, View, jobs_run, section, fill, K, TMP, HERE, ART
sys.path.insert(0, ART)
import fob_model as F  # noqa: E402
import concept as C  # noqa: E402

matplotlib.rcParams["hatch.linewidth"] = 0.45
ps = C.build()
core = F.parts()
M = {k: F.tess(s, 0.03) for k, s in {**ps, **core}.items() if k not in ("xiao_pads", "foam")}
MAT = {"pet_tray": ("////", "white"), "pet_top": ("////", "white"), "tpu_inlay": ("xxxx", "white"),
       "tpu_plug": ("xxxx", "white")}
CORE_ST = {k: "dim" for k in core}
CORE_ST.update({"xiao_pads": "hide", "foam": "hide"})
TPU_ST = {"tpu_inlay": "light", "tpu_plug": "light"}

fig, ax = sheet("KZF-806", "ENCLOSURE CONCEPT: PET / TPU / PET SANDWICH",
                "A starting point, not a final part.  The TPU layer is the seal, the side stripe and the buttons.  "
                "STEP: hardware/fob/concept/junkr_fob_sandwich_concept.step")

# ---- exploded + assembled iso ---------------------------------------------------
pts = {"top": [C.X0 + 12, -C.YO, C.Z_TOP1 + 24], "inlay": [C.X0 + 14, -C.YO, C.Z_MEM0 + 13],
       "dome": [-11.43, -3.25, C.Z_TOP1 + 1 + 13], "tray": [C.X0 + 14, -C.YO, 3], "plug": [C.X1 + 12, 5.5, C.USB_Z + 2.7],
       "core": [-5, -10.16, F.Z_PCB1]}
ex = os.path.join(TMP, "806_expl.png")
asm = os.path.join(TMP, "806_asm.png")
meta = jobs_run([dict(glb="/fob_concept.glb", out=ex, dir=[1.0, -1.5, 1.0], width=2200, height=1800,
                      styles={**CORE_ST, **TPU_ST}, anchors=pts,
                      offsets={"pet_top": [0, 0, 24], "tpu_inlay": [0, 0, 13], "tpu_plug": [12, 0, 0]}),
                 dict(glb="/fob_concept.glb", out=asm, dir=[1.0, -1.5, 0.9], width=1800, height=1150,
                      styles={**{k: "hide" for k in core}, **TPU_ST}, margin=0.08)])
ix0, iy0, iw, ih = 14, 150, 150, 150 * 1800 / 2200
ax.imshow(np.asarray(Image.open(ex).convert("L")), cmap="gray", extent=(ix0, ix0 + iw, iy0, iy0 + ih),
          interpolation="lanczos")
lab = {"top": "PET top plate 1.2  (one window for the 3 domes)", "inlay": "TPU inlay: seal skirt + 0.8 membrane",
       "dome": "TPU domes with nubs underneath", "tray": "PET bottom tray, floor 1.2, walls 1.4",
       "plug": "TPU USB-C plug (tether it to the inlay)", "core": "fob core (KZF-805)"}
side = {"top": (172, 258), "inlay": (172, 248), "dome": (172, 238), "tray": (172, 168), "plug": (172, 178),
        "core": (172, 158)}
for k, (px, py) in meta[0]["anchors"].items():
    x, y = ix0 + px / 2200 * iw, iy0 + ih - py / 1800 * ih
    tx, ty = side[k]
    ax.plot([x, tx - 1], [y, ty], color=K, lw=0.6)
    ax.add_patch(Circle((x, y), 0.7, color=K))
    ax.text(tx, ty, lab[k], fontsize=7.5, va="center")
ax.imshow(np.asarray(Image.open(asm).convert("L")), cmap="gray", extent=(300, 404, 205, 205 + 104 * 1150 / 1800),
          interpolation="lanczos")
ax.text(300, 202, "Assembled: 66.8 x 23.7 x 14.8 mm, domes 1.0 proud", fontsize=7.5)

# ---- section A-A (lengthwise, through the buttons and the USB-C) -------------------
toA = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])
secA = section(M, [0, 0, 0], [0, 1, 0], toA)
va = View(ax, 140, 100, 3, -4.5, 6.6)
for k, polys in secA.items():
    h, fc = MAT.get(k, (None, "0.86"))
    fill(va, polys, hatch=h, fc=fc, lw=0.9 if k in MAT else 0.5, z=3 if k in MAT else 2)
va.text(C.X0, C.Z_TOP1 + 4.5, "SECTION A-A  (through the buttons, 3:1)", fontsize=9, fontweight="bold")
va.dim((C.X0, C.Z0), (C.X1, C.Z0), -6, "66.84")
va.dim((C.X1, C.Z0), (C.X1, C.Z_TOP1), 14, "14.75", horiz=False)
va.dim((C.X1, C.Z_TOP1), (C.X1, C.Z_TOP1 + 1.0), 14, "+1.0 domes", horiz=False, fs=6.5)
for z0, z1, t in [(C.Z0, C.Z_TRAY, "PET tray 10.2"), (C.Z_TRAY, C.Z_MEM0, "TPU skirt 2.55"),
                  (C.Z_MEM0, C.Z_MEM1, "membrane 0.8"), (C.Z_MEM1, C.Z_TOP1, "PET top 1.2")]:
    va.dim((C.X0, z0), (C.X0, z1), -4, t, horiz=False, fs=6.5)
va.leader(C.SCREWS[0][0], C.Z_TOP1 - 2, *va.p(C.X0 + 3, C.Z_TOP1 + 3.0), "ring end: 2 screws, outside the seal (not in this cut)", fs=7)
va.leader(F.X_XIAO1 + 1, C.USB_Z, *va.p(C.X1 - 8, C.Z_TOP1 + 3.0), "USB-C: TPU plug", fs=7)

# ---- detail B: one button, across --------------------------------------------------
xb = -11.43
toB = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -xb], [0, 0, 0, 1.0]])
secB = section(M, [xb, 0, 0], [1, 0, 0], toB)
clip = sbox(-7.5, 9.6, 7.5, 15.6)
vb = View(ax, 345, 148, 8, 0, 12.6)
for k, polys in secB.items():
    h, fc = MAT.get(k, (None, "0.86"))
    polys = [q for p in polys for q in getattr(p.intersection(clip), "geoms", [p.intersection(clip)]) if not q.is_empty
             and q.geom_type == "Polygon"]
    fill(vb, polys, hatch=h, fc=fc, lw=0.9 if k in MAT else 0.5)
x0, y0 = vb.p(-7.5, 9.6)
x1, y1 = vb.p(7.5, 15.6)
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ls=(0, (5, 3)), lw=0.6, ec=K))
vb.text(-7.5, 18.2, "DETAIL B  (one button, across, 8:1)", fontsize=9, fontweight="bold")
Zp = C.Z_PLUNGER
vb.dim((-1.5, Zp), (-1.5, Zp + C.NUB_GAP), -24, "0.15 gap", horiz=False, fs=6.5)
vb.dim((1.5, Zp + C.NUB_GAP), (1.5, C.Z_MEM0), 20, "nub 0.5", horiz=False, fs=6.5)
vb.dim((6.5, C.Z_MEM0), (6.5, C.Z_MEM1), 5, "0.8", horiz=False, fs=6.5)
vb.dim((-4.2, C.Z_MEM1 - 0.3), (-4.2, C.Z_MEM1), -18, "hinge 0.5", horiz=False, fs=6.5)
vb.dim((-C.DOME_D / 2, C.Z_TOP1 + 1.0), (C.DOME_D / 2, C.Z_TOP1 + 1.0), 4, "dome 6.5", fs=6.5)
vb.dim((-5.0, C.Z_TOP1), (5.0, C.Z_TOP1), 18, "window 10.0", fs=6.5)
vb.text(-7.2, 9.85, "switch: 0.25 travel", fontsize=6.5)

# ---- notes ------------------------------------------------------------------------------
notes = ["HOW THE SANDWICH WORKS",
         "PET (print PETG; or laser-cut 1.2 PET sheet for the top) carries the shape and the screws.",
         "TPU is one printed piece: the skirt between the PET halves is the seal and the coloured side",
         "  stripe; the membrane carries the three domes.  Press a dome: the 0.5 hinge ring flexes,",
         "  the nub closes the 0.15 gap and moves the switch 0.25.  About 0.4 mm of movement, no travel.",
         "Seal: make the skirt 0.25 mm taller than the gap so the screws squeeze it ~10 %.",
         "  Screws sit outside the seal line, so there is no hole into the cavity.",
         "USB-C: the only opening.  A tethered TPU plug closes it; leave the plug out while charging.",
         "Rating to expect: rain and splashes (IPX4-ish), not a dunk.",
         "TPU: 95A prints easily; 85-90A feels softer but strings more.  0.8 membrane = 4 layers of 0.2.",
         "Translucent TPU lets the XIAO's LED glow through (charging, button feedback)."]
for i, t in enumerate(notes):
    ax.text(14, 62 - i * 4.6, t, fontsize=8.6 if i else 10, fontweight="bold" if i == 0 else None)
fig.savefig(os.path.join(HERE, "KZF-806_sandwich_concept.png"), dpi=220, facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-806_sandwich_concept.pdf"), facecolor="white")
print("ok")
