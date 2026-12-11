"""KZF-801: the two fobs side by side (black and white).

    python3 kzf801.py  ->  KZF-801_two_fobs.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, title, sub="", dashed=False, bold=False, crossed=False, fs=10):
    ax.add_patch(Rectangle((x, y), w, h, ec=K, fc="white", lw=2.4 if bold else 1.5,
                           ls=(0, (5, 3)) if dashed else "-"))
    ax.text(x + w / 2, y + h / 2 + (1.4 if sub else 0), title, ha="center", va="center",
            fontsize=fs, fontweight="bold")
    if sub:
        ax.text(x + w / 2, y + h / 2 - 1.6, sub, ha="center", va="center", fontsize=fs - 2.4)
    if crossed:
        ax.plot([x, x + w], [y, y + h], color=K, lw=1.2)
        ax.plot([x, x + w], [y + h, y], color=K, lw=1.2)


def arrow(ax, p, q, label="", radio=False, lw=1.5, off=(0, 1.0)):
    ax.annotate("", q, p, arrowprops=dict(arrowstyle="-|>", color=K, lw=lw,
                                          ls=(0, (2, 2)) if radio else "-", mutation_scale=14))
    if label:
        ax.text((p[0] + q[0]) / 2 + off[0], (p[1] + q[1]) / 2 + off[1], label, ha="center",
                fontsize=7.6, style="italic" if radio else "normal")


def fob(ax, x, y, s, variant):
    """Top view, true proportions (mm * s), from hardware/fob/fob_shell.scad. x,y = key-ring end centre."""
    W = 32.2 if variant == "A" else 24.52
    L = 116.54 if variant == "A" else 70.54
    ax.add_patch(FancyBboxPatch((x, y - W * s / 2), L * s, W * s, boxstyle=f"round,pad=0,rounding_size={4 * s}",
                                ec=K, fc="white", lw=2.0))
    ax.add_patch(Circle((x + 5 * s, y), 2.5 * s, ec=K, fc="white", lw=1.3))
    pcb_cx = L - 1.8 - 0.3 - 26.67
    for dx, lab in ((-1.27, "LOCK"), (-11.43, "UNLOCK"), (-21.59, "START")):
        cx = x + (pcb_cx + dx) * s
        ax.add_patch(Circle((cx, y), 3.5 * s, ec=K, fc="white", lw=1.6))
        ax.text(cx, y - 7.0 * s, lab, ha="center", va="center", fontsize=5.6, fontweight="bold")
    ax.add_patch(Circle((x + (pcb_cx + 22.97) * s, y + 6 * s), 1.0 * s, color=K))
    ax.add_patch(Rectangle((x + L * s - 0.6 * s, y - 4.7 * s), 0.8 * s, 9.4 * s, color=K))
    ax.text(x + L * s + 1.2 * s, y, "USB-C", va="center", fontsize=6.6)
    if variant == "A":
        ox = pcb_cx - 26.67 - 2 - 21
        ax.add_patch(Rectangle((x + (ox - 21) * s, y - 14 * s), 42 * s, 28 * s, ec=K, fc="none", lw=1.1,
                               ls=(0, (3, 2))))
        for bx, by in ((-6, 8), (6, 8), (0, -6)):
            ax.add_patch(Circle((x + (ox + bx) * s, y + by * s), 3.5 * s, ec=K, fc="white", lw=1.3,
                                hatch="////"))
        ax.text(x + ox * s, y - 19 * s, "old fob board + its buttons", ha="center", fontsize=6.6)
    return L * s


def panel(ax, x0, title, variant):
    ax.text(x0 + 48, 96, title, ha="center", fontsize=13, fontweight="bold")
    ax.plot([x0 + 4, x0 + 92], [94, 94], color=K, lw=1.2)
    s = 0.62 if variant == "B" else 0.48
    Lf = fob(ax, x0 + (48 - (70.54 if variant == "B" else 116.54) * s / 2), 83, s, variant)
    ax.text(x0 + 48, 71.5 if variant == "B" else 70.5, "FOB A  (117 x 32 x 16 mm, bay sized after the old fob is measured)" if variant == "A"
            else "FOB B  (71 x 25 x 16 mm)", ha="center", fontsize=7.8)

    # truck side
    box(ax, x0 + 30, 42, 36, 12, "START BOX", "XIAO nRF52840, relays, gate", bold=True)
    box(ax, x0 + 2, 18, 26, 10, "IGNITION SW", "Y-harness at I19")
    box(ax, x0 + 35, 18, 26, 10, "ECU PLUG E8", "sense: STP NSW SP1 G-IND")
    box(ax, x0 + 68, 18, 26, 10, "START/STOP", "button on dash")
    arrow(ax, (x0 + 36, 42), (x0 + 20, 28))
    arrow(ax, (x0 + 48, 28), (x0 + 48, 42))
    arrow(ax, (x0 + 81, 28), (x0 + 58, 42))
    arrow(ax, (x0 + 48, 70), (x0 + 48, 54), "Bluetooth (long range)", radio=True, off=(0, 1.8))

    if variant == "A":
        box(ax, x0 + 2, 46, 20, 10, "OLD RECEIVER", "stays as is", fs=9)
        box(ax, x0 + 2, 32, 20, 8, "DOOR LOCKS", "alarm, as now", fs=9)
        arrow(ax, (x0 + 20, 70), (x0 + 12, 56), "old radio", radio=True, off=(-6.5, 0))
        arrow(ax, (x0 + 12, 46), (x0 + 12, 40))
        ax.text(x0 + 48, 4, "Locks: old receiver.  Start: start box.\nOld fob keeps working. No lock wiring.",
                ha="center", fontsize=8.6)
    else:
        box(ax, x0 + 70, 46, 24, 10, "OLD RECEIVER", "removed", dashed=True, crossed=True)
        box(ax, x0 + 4, 46, 22, 8, "DOOR LOCKS", "integration relay")
        arrow(ax, (x0 + 30, 48), (x0 + 26, 48))
        ax.text(x0 + 48, 4, "Locks and start: start box.\nOne radio, one fob.",
                ha="center", fontsize=8.6)


fig, ax = plt.subplots(figsize=(17, 11))
ax.set_xlim(0, 200)
ax.set_ylim(-12, 100)
ax.set_aspect("equal")
ax.axis("off")
panel(ax, 2, "FOB A: KEEPS YOUR RECEIVER", "A")
ax.plot([100, 100], [0, 98], color=K, lw=1.0, ls=(0, (1, 3)))
panel(ax, 102, "FOB B: REPLACES IT", "B")

# title block
ax.add_patch(Rectangle((120, -11), 78, 9, ec=K, fc="white", lw=1.6))
ax.text(122, -4.2, "JUNKR KEY: REMOTE START + PUSH TO START", fontsize=9.5, fontweight="bold", va="center")
ax.text(122, -8.4, "KZF-801  two fobs, one start box   KZJ95 1KZ-TE A/T   rev 0", fontsize=8, va="center")
ax.text(2, -6, "Dashed arrows: radio.  Same start box and same fob board in both.  "
        "Fob A only adds a bay for the old fob's board.", fontsize=8.2, va="center")
fig.savefig(os.path.join(HERE, "KZF-801_two_fobs.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-801_two_fobs.pdf"), bbox_inches="tight", facecolor="white")
