"""KZF-805: fob core, component stack and build volume (for designing an enclosure).

    /root/venv/bin/python ../art/fob_model.py && /root/venv/bin/python kzf805.py
"""
import os
import sys

from matplotlib.patches import Rectangle, Circle

from sheet import sheet, View, ortho, jobs_run, K, TMP, HERE, ART
sys.path.insert(0, ART)
import fob_model as F  # noqa: E402
from shots import CORE, SHELL  # noqa: E402

OX, OZ = F.PCB_CX, F.WALL           # fob.glb world = core + (OX, 0, OZ)
core = [c for c in CORE if c != "xiao_pads"]
ST = {**{k: "hide" for k in SHELL + ["xiao_pads"]}, "foam": "light"}

fig, ax = sheet("KZF-805", "FOB CORE: COMPONENT STACK AND BUILD VOLUME",
                "What the enclosure has to hold.  Board 21 x 8 holes, XIAO nRF52840 + 3 tact switches on top, "
                "402030 LiPo underneath.  STEP: hardware/fob/core/junkr_fob_core.step")

# ---- top view ----------------------------------------------------------------
uc, W_, H_ = 0.6, 62, 26
png = ortho("805_top", "/fob.glb", [0, 0, 1], [0, 1, 0], [OX + uc, 0, OZ + 5], W_, H_, ST)
tv = View(ax, 108, 214, 3, uc, 0)
tv.image(png, (uc - W_ / 2, uc + W_ / 2, -H_ / 2, H_ / 2))
tv.text(uc - 30.5, 12.0, "TOP", fontsize=9, fontweight="bold")
L0, L1, Wb = -F.PCB_L / 2, F.PCB_L / 2, F.PCB_W / 2
usb1 = F.X_XIAO1 + F.USB_OVER
tv.dim((L0, Wb), (usb1, Wb), 11, "54.54 overall (board 53.34 + USB-C 1.2)")
tv.dim((L0, Wb), (L1, Wb), 4.5)
tv.dim((L0, -Wb), (L0, Wb), -7, "20.32")
sw = sorted(x for x, _ in F.SW)
tv.dim((L0, -Wb), (sw[0], -Wb), -6, "5.08")
tv.dim((sw[0], -Wb), (sw[1], -Wb), -6, "10.16")
tv.dim((sw[1], -Wb), (sw[2], -Wb), -6, "10.16")
tv.dim((F.X_XIAO0, -Wb), (F.X_XIAO1, -Wb), -6, "XIAO 21.0")
tv.dim((F.X_XIAO1, -F.XIAO_W / 2), (F.X_XIAO1, F.XIAO_W / 2), 9, "17.8")
# battery outline (hidden, under the board)
tv.line([(F.X_BAT0, -F.BAT_W / 2), (F.X_BAT1, -F.BAT_W / 2), (F.X_BAT1, F.BAT_W / 2), (F.X_BAT0, F.BAT_W / 2),
         (F.X_BAT0, -F.BAT_W / 2)], color=K, lw=0.9, ls=(0, (4, 2.5)), zorder=4)
# antenna keep-out
a0, a1 = F.X_XIAO0, F.X_XIAO0 + 5
x0, y0 = tv.p(a0, -F.XIAO_W / 2)
x1, y1 = tv.p(a1, F.XIAO_W / 2)
ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, hatch="////", ec="0.45", lw=0.6, zorder=4))
tv.leader(a0 + 2.5, F.XIAO_W / 2 - 1, *tv.p(a0 - 4, 17.6), "antenna end: keep metal 5 mm away", ha="right")
tv.leader(F.X_XIAO1 - 3.75, 6.0, *tv.p(31, 17.6), "RGB LED", ha="left")
tv.text(uc - 25.5, 12.2, "(dashed: LiPo under the board)", fontsize=7.5)

# ---- side view ----------------------------------------------------------------
zc, HS = 5.45, 15
png = ortho("805_side", "/fob.glb", [0, -1, 0], [0, 0, 1], [OX + uc, 0, OZ + zc], W_, HS, ST)
sv = View(ax, 108, 146, 3, uc, zc)
sv.image(png, (uc - W_ / 2, uc + W_ / 2, zc - HS / 2, zc + HS / 2))
sv.text(uc - 30.5, 12.6, "FRONT", fontsize=9, fontweight="bold")
zs = [0, F.BAT_T, F.Z_PCB0, F.Z_PCB1, F.Z_PCB1 + F.SW_H]
labels = ["LiPo 4.0", "foam 1.0", "board 1.6", "switch 4.3"]
for i in range(4):
    sv.dim((L0, zs[i]), (L0, zs[i + 1]), -3, labels[i], horiz=False, fs=7)
uz = F.Z_PCB1 + F.XIAO_T
sv.dim((usb1, uz), (usb1, uz + F.USB_H), 4, "3.0", horiz=False, fs=7)
sv.text(F.X_XIAO0 + 3, F.Z_PCB1 + 6.0, "XIAO 4.0 tall incl. USB-C [MEASURE]", fontsize=7)
sv.dim((F.X_XIAO1, -0.5), (usb1, -0.5), -5, "1.2", fs=7)

# ---- end view (from the USB-C end) ------------------------------------------
png = ortho("805_end", "/fob.glb", [1, 0, 0], [0, 0, 1], [OX, 0, OZ + zc], 26, HS, ST)
ev = View(ax, 252, 146, 3, 0, zc)
ev.image(png, (-13, 13, zc - HS / 2, zc + HS / 2))
ev.text(-12.5, 12.6, "USB-C END", fontsize=9, fontweight="bold")
ev.dim((-F.USB_W / 2, uz + F.USB_H), (F.USB_W / 2, uz + F.USB_H), 6, "8.94", fs=7)
ev.dim((-Wb, 0), (Wb, 0), -6, "20.32", fs=7)
ev.dim((Wb, 0), (Wb, zs[-1]), 5, "10.9 total", horiz=False)
ev.dim((-F.USB_W / 2, F.Z_PCB1), (-F.USB_W / 2, uz + F.USB_H / 2), -15, "2.5 to centre", horiz=False, fs=7)

# ---- exploded iso with balloons ---------------------------------------------
off = {**{k: [0, 0, -12] for k in ["battery", "battery_pcm", "bat_leads", "heatshrink"]}, "foam": [0, 0, -6],
       **{k: [0, 0, 9] for k in ["xiao", "xiao_can", "xiao_usb", "xiao_ant", "xiao_led", "xiao_rst", "sw1", "sw2", "sw3"]}}
pts = {"1": [OX - 18, -10.16, OZ + F.Z_PCB1], "2": [OX + 12, -8.9, OZ + F.Z_PCB1 + 9 + 1.0],
       "3": [OX - 11.43, -3, OZ + F.Z_PCB1 + 9 + 2], "4": [OX - 15, -10, OZ - 12 + 2],
       "5": [OX - 8, -8.5, OZ + F.BAT_T - 6 + 1], "6": [OX + 10, -1.27, OZ + 2 - 12]}
iso = os.path.join(TMP, "805_iso.png")
m = jobs_run([dict(out=iso, dir=[1.0, -1.5, 1.0], width=2200, height=1800, styles=ST, offsets=off, anchors=pts,
                   margin=0.06)])[0]
ix0, iy0, iw = 268, 128, 140
ih = iw * 1800 / 2200
from PIL import Image  # noqa: E402
import numpy as np  # noqa: E402
ax.imshow(np.asarray(Image.open(iso).convert("L")), cmap="gray", vmin=0, vmax=255,
          extent=(ix0, ix0 + iw, iy0, iy0 + ih), interpolation="lanczos")
for k, (px, py) in m["anchors"].items():
    x, y = ix0 + px / 2200 * iw, iy0 + ih - py / 1800 * ih
    bx, by = (x - 9, y - 4) if k in "146" else (x + 8, y + 5)
    ax.plot([x, bx], [y, by], color=K, lw=0.6)
    ax.add_patch(Circle((bx, by), 2.6, fc="white", ec=K, lw=0.9, zorder=6))
    ax.text(bx, by, k, ha="center", va="center", fontsize=7.5, fontweight="bold", zorder=7)

# ---- parts and build volume ---------------------------------------------------
rows = [("1", "Perfboard, 2.54 mm, 21 x 8 holes", "53.34 x 20.32 x 1.6", "cut from a 50 x 70 board"),
        ("2", "Seeed XIAO nRF52840", "21.0 x 17.8, ~4.0 tall", "soldered flat; USB-C 1.2 past the edge"),
        ("3", "Tact switch 6 x 6 x 4.3, THT (x3)", "6 x 6, plunger d3.5", "0.25 mm travel, ~1.6 N; legs cut flush"),
        ("4", "LiPo 402030, ~200 mAh, protected", "30 x 20 x 4.0", "swells: leave 0.4 mm"),
        ("5", "Foam tape", "1.0 thick", "cushions the battery, clears the cut legs"),
        ("6", "2 wires to BAT+ / BAT- (XIAO underside)", "through 2 holes", "joined to the battery leads, heat-shrink")]
y = 112
ax.text(14, y, "PARTS", fontsize=10, fontweight="bold")
for i, r in enumerate(rows):
    yy = y - 7 - i * 6.2
    ax.add_patch(Circle((17, yy), 2.2, fc="white", ec=K, lw=0.8))
    ax.text(17, yy, r[0], ha="center", va="center", fontsize=7, fontweight="bold")
    ax.text(22, yy, r[1], fontsize=7.5, va="center")
    ax.text(110, yy, r[2], fontsize=7.5, va="center")
    ax.text(150, yy, r[3], fontsize=7, va="center", color="0.25")
ax.add_patch(Rectangle((14, 30), 185, 34, fill=False, lw=1.4, ec=K))
ax.text(18, 58, "BUILD VOLUME", fontsize=10, fontweight="bold")
ax.text(18, 51, "Box around everything:  54.6 x 20.4 x 10.9 mm  (12.1 cm3).", fontsize=8.5)
ax.text(18, 45.5, "Cavity with 0.3 mm clearance:  55.2 x 21.0 x 11.2 mm.", fontsize=8.5)
ax.text(18, 40, "Stepped: the battery layer is only 30 x 20 (under the switch end).", fontsize=8.5)
ax.text(18, 34.5, "Mass about 11 g (XIAO 3, LiPo 5, board 2, switches 1).", fontsize=8.5)

notes = ["DESIGNING AROUND IT",
         "Buttons: plunger tops 10.9 above the battery's underside.  Leave 0.1-0.2 mm",
         "  between your membrane / cap and each plunger; the switch needs 0.25 mm and ~1.6 N.",
         "USB-C: opening at least 9.6 x 3.9, centre 2.5 above the board top.  Cable plugs",
         "  are ~12.5 x 7 outside, so keep the wall at the port to 1.0 mm or recess it.",
         "Antenna (end of the XIAO away from USB-C): no screws, inserts or foil within 5 mm.",
         "  PET, PETG and TPU are fine over it.",
         "Battery: never clamp it.  The foam layer takes up tolerance and swelling.",
         "Support: two posts or a ledge under the board at the XIAO end; the other end",
         "  rests on the foam.  The lid pressing on the XIAO's corners is enough to hold it.",
         "LED: under translucent TPU it glows through; otherwise a 2.5 mm light pipe hole."]
for i, t in enumerate(notes):
    ax.text(212, 112 - i * 6.6, t, fontsize=8.5 if i else 10, fontweight="bold" if i == 0 else None)
fig.savefig(os.path.join(HERE, "KZF-805_fob_stack.png"), dpi=220, facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-805_fob_stack.pdf"), facecolor="white")
print("ok")
