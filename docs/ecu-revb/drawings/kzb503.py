"""KZB-503: EGT + wideband on the rev B AUX port, no welding (black and white).

    python3 kzb503.py  ->  KZB-503_exhaust_sensors.png
"""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, Wedge

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, label, fs=10, lw=1.6, hatch=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4", ec=K, fc="white",
                                lw=lw, hatch=hatch))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs)


def callout(ax, xy, text_xy, text, fs=9.5, ha="left"):
    ax.annotate(text, xy=xy, xytext=text_xy, fontsize=fs, ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", lw=0.9, color=K, shrinkA=2, shrinkB=0),
                bbox=dict(fc="white", ec="none", pad=1))
    ax.add_patch(Circle(xy, 0.9, fc=K, ec=K))


def wire(ax, pts, lw=1.5, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=K, lw=lw, ls=ls, solid_capstyle="round")


def exhaust_panel(ax):
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 120)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(100, 116, "1  WHERE THEY GO: the front pipe after the turbo", ha="center",
            fontsize=13, fontweight="bold")

    # turbo housing (side view)
    ax.add_patch(Circle((30, 70), 17, ec=K, fc="white", lw=2))
    ax.add_patch(Circle((30, 70), 7, ec=K, fc="white", lw=1.2, hatch="////"))
    ax.text(30, 46, "turbo\n(exhaust side)", ha="center", fontsize=9.5)
    # outlet flange
    ax.add_patch(Rectangle((45, 62), 4, 16, ec=K, fc="white", lw=1.6))
    # front pipe: straight run then a bend down and away
    top, bot = 77.5, 62.5
    wire(ax, [(49, top), (150, top)], lw=2)
    wire(ax, [(49, bot), (150, bot)], lw=2)
    for a0, r in ((top, 30), (bot, 15)):
        pass
    th = [math.radians(a) for a in range(90, -1, -5)]
    ax.plot([150 + 22.5 * math.cos(t) for t in th], [55 + 22.5 * math.sin(t) for t in th], color=K, lw=2)
    ax.plot([150 + 7.5 * math.cos(t) for t in th], [55 + 7.5 * math.sin(t) for t in th], color=K, lw=2)
    wire(ax, [(172.5, 55), (172.5, 22)], lw=2)
    wire(ax, [(157.5, 55), (157.5, 22)], lw=2)
    ax.text(165, 16, "to cat / muffler", ha="center", fontsize=9)
    # flow arrows
    for x in (70, 120):
        ax.annotate("", xy=(x + 10, 70), xytext=(x, 70),
                    arrowprops=dict(arrowstyle="-|>", lw=1, color=K))

    # EGT clamp (narrow band) close to the turbo
    ex = 68
    ax.add_patch(Rectangle((ex - 2.5, bot - 1.5), 5, 17, ec=K, fc="white", lw=1.4, hatch="||||"))
    ax.add_patch(Rectangle((ex - 1.2, top + 1.5), 2.4, 6, ec=K, fc="white", lw=1.4))
    wire(ax, [(ex, top + 7.5), (ex, 98)], lw=1.2)
    wire(ax, [(ex, top), (ex, 70)], lw=1.2, ls=(0, (2, 1.5)))   # probe tip inside, mid-stream
    callout(ax, (ex, 98), (14, 103), "EGT probe + Innovate 3869 band clamp\n"
            "3/16\" probe tip in mid-stream, 75-150 mm after the turbo", fs=9)

    # O2 clamp-on bung further down, upper half of the pipe
    ox = 120
    ax.add_patch(Rectangle((ox - 6, bot - 1.5), 12, 17, ec=K, fc="white", lw=1.4, hatch="\\\\"))
    ax.add_patch(Polygon([(ox - 3, top + 1.5), (ox + 3, top + 1.5), (ox + 7, top + 14),
                          (ox + 1, top + 14)], closed=True, ec=K, fc="white", lw=1.4))
    ax.add_patch(Rectangle((ox + 1.5, top + 14), 5, 9, ec=K, fc="white", lw=1.4, angle=-17))
    callout(ax, (ox + 6, top + 24), (126, 106), "LSU 4.9 in a clamp-on M18 bung\n"
            "300-450 mm after the turbo,\ntip at 10 to 2 o'clock", fs=9)

    # clock inset: pipe cross-section, allowed zone
    cx, cy, r = 40, 18, 11
    ax.add_patch(Wedge((cx, cy), r + 6, 30, 150, ec=K, fc="white", lw=1, hatch="....", width=6))
    ax.add_patch(Circle((cx, cy), r, ec=K, fc="white", lw=1.8))
    ax.text(cx, cy, "pipe\nend view", ha="center", va="center", fontsize=8)
    ax.text(cx + 22, cy + 9, "O2 sensor here:\n10 to 2 o'clock,\nwater runs off it", fontsize=8.5, va="center")
    ax.text(cx + 22, cy - 6, "never underneath", fontsize=8.5, va="center")
    ax.text(70, 33, "Both clamps fit a straight run. Measure the pipe first:\n"
            "outside diameter = string around it / 3.14", ha="left", fontsize=9)


def wiring_panel(ax):
    ax.set_xlim(0, 200)
    ax.set_ylim(0, 105)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(100, 101, "2  HOW THEY WIRE: one plug into the board's AUX port (J7)", ha="center",
            fontsize=13, fontweight="bold")

    # J7: only the five pins used, one row each
    rows = [(3, "+12 V (0.5 A PTC)", 86), (4, "GND", 76), (7, "AN1  EGT", 66),
            (8, "AN2  lambda", 46), (6, "GND", 36)]
    jx = 150
    ax.add_patch(Rectangle((jx, 30), 12, 62, ec=K, fc="white", lw=2.2))
    ax.text(jx + 6, 95.5, "J7 plug  Molex 43025-1200\n+ 43030-0007 crimps", ha="center", fontsize=9)
    for n, lab, y in rows:
        ax.add_patch(Rectangle((jx + 3, y - 2.5), 6, 5, ec=K, fc=K))
        ax.text(jx + 6, y, str(n), ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
        ax.text(jx + 15, y, lab, va="center", fontsize=9.5)
    ax.text(jx + 15, 56, "pins 1, 2, 5, 9-12: empty", va="center", fontsize=8.5, style="italic")

    box(ax, 62, 64, 44, 24, "EGT amplifier\nReveltronics EGT-K\n0-5 V = 0-1250 C\n4 mV per C", fs=9)
    box(ax, 62, 32, 44, 18, "Wideband controller\n14Point7 Spartan 3\nLite v2", fs=9)
    box(ax, 6, 71, 30, 10, "EGT probe\ntype K", fs=9)
    box(ax, 6, 36, 30, 10, "LSU 4.9\nO2 sensor", fs=9)
    wire(ax, [(37, 76), (61, 76)])
    ax.text(49, 78.5, "K-type wire only", ha="center", fontsize=7.5)
    wire(ax, [(37, 41), (61, 41)])
    ax.text(49, 43.5, "sensor lead", ha="center", fontsize=7.5)

    for y, lab in ((86, "+12 V in"), (76, "GND"), (66, "out")):
        wire(ax, [(106.6, y), (jx + 2.5, y)])
        ax.text(109, y + 1.6, lab, fontsize=8)
    wire(ax, [(106.6, 46), (jx + 2.5, 46)])
    ax.text(109, 47.6, "linear out (set lambda 0.7-2.0)", fontsize=8)
    wire(ax, [(106.6, 36), (jx + 2.5, 36)])
    ax.text(109, 37.6, "signal GND", fontsize=8)

    # heater power and power ground: their own wires, not J7
    box(ax, 40, 8, 40, 9, "5 A fuse  <-  ignition 12 V\n(add-a-fuse in the fuse box)", fs=8.5)
    wire(ax, [(70, 17.5), (70, 31.4)], lw=2.2)
    wire(ax, [(98, 31.4), (98, 12)], lw=2.2)
    for i, w in enumerate((8, 5, 2)):
        wire(ax, [(98 - w / 2, 12 - i * 1.6), (98 + w / 2, 12 - i * 1.6)], lw=1.4)
    ax.text(101, 13, "chassis ground", fontsize=8.5)
    ax.text(110, 22, "Heater power never comes from J7:\nit pulls 1-2 A, the J7 feed is 0.5 A.",
            fontsize=9)


def main():
    fig = plt.figure(figsize=(17, 19), dpi=150, facecolor="white")
    fig.text(0.5, 0.977, "KZB-503  EGT + wideband O2 on the rev B ECU, no welding", ha="center",
             fontsize=22, fontweight="bold")
    fig.text(0.5, 0.96, "The board and firmware already read both. This is the outside half: "
             "two clamp-on mounts, two small boxes, one plug.", ha="center", fontsize=12.5)
    exhaust_panel(fig.add_axes([0.03, 0.47, 0.94, 0.47]))
    wiring_panel(fig.add_axes([0.03, 0.02, 0.94, 0.44]))
    fig.savefig(os.path.join(HERE, "KZB-503_exhaust_sensors.png"), facecolor="white")


if __name__ == "__main__":
    main()
