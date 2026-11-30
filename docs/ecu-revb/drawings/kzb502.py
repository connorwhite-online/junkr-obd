"""KZB-502: rev A vs rev B side by side, plus the rev B board zones (black and white).

    python3 kzb502.py  ->  KZB-502_rev_a_vs_b.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def zone(ax, x, y, w, h, label, hatch=None, lw=1.4, fs=9):
    """Board coords: mm, origin top-left, y down."""
    ax.add_patch(Rectangle((x, y), w, h, ec=K, fc="white", lw=lw, hatch=hatch))
    t = ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs)
    t.set_bbox(dict(fc="white", ec="none", pad=1.2))


def board(ax, title, zones, foot):
    ax.set_xlim(-4, 204)
    ax.set_ylim(150, -18)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(100, -12, title, ha="center", fontsize=14, fontweight="bold")
    ax.add_patch(Rectangle((0, 0), 200, 140, ec=K, fc="white", lw=2.4))
    for z in zones:
        zone(ax, *z)
    for hx, hy in ((4, 46), (196, 136), (4, 136), (196, 30)):
        ax.add_patch(plt.Circle((hx, hy), 1.8, ec=K, fc="white", lw=1.2))
    ax.text(100, 147, foot, ha="center", fontsize=9)


def main():
    fig = plt.figure(figsize=(17, 20), dpi=150, facecolor="white")
    fig.text(0.5, 0.975, "Rev A (ordered design) vs rev B (relay-backed minimal)", ha="center",
             fontsize=23, fontweight="bold")
    fig.text(0.5, 0.957, "Same outline, same harness header, same tray and lid. Rev B keeps only what fuel, "
             "timing and safety need.", ha="center", fontsize=12.5)

    a = fig.add_axes([0.02, 0.6, 0.47, 0.34])
    board(a, "Rev A: full replacement, 6 layers", [
        (59, 0, 100, 12, "harness header J1 + tails", None),
        (4, 16, 60, 40, "STM32H743\nbare LQFP-144\n+ 48 ch muxes", "//"),
        (68, 16, 60, 40, "ESP32-S3\nWi-Fi + SD card", "//"),
        (132, 16, 64, 50, "7 relays\nK1-K7\n4 output groups", None),
        (4, 60, 124, 45, "precision analog\nop-amps, reference,\n16 output drivers", "//"),
        (132, 70, 64, 35, "SPV / TCV drivers\nglow, EGR, trans", None),
        (4, 109, 192, 27, "6 V-36 V discrete buck, CAN, AUX, safety logic", None),
    ], "353 parts, 95 BOM lines, machine assembled (JLCPCB PCBA)")

    b = fig.add_axes([0.51, 0.6, 0.47, 0.34])
    board(b, "Rev B: relay-backed minimal, 4 layers", [
        (59, 0, 100, 12, "harness header J1 + tails J2-J4", None),
        (156, 13, 40, 20, "AUX J7\nCAN", None),
        (2, 34, 145, 32, "input dividers, VR comparator,\nATtiny supervisor", None),
        (149, 34, 48, 32, "K1 SPV\nK2 TCV", None),
        (8, 68, 139, 70, "NUCLEO-H743ZI2\nsoldered flat\n(the whole MCU,\nUSB, regulator)", "..."),
        (149, 68, 48, 28, "SPV + TCV\ndrivers", None),
        (149, 98, 48, 40, "12 V -> 5 V\nLM2596", None),
    ], "168 parts, 60 BOM lines, hand soldered (nothing finer than SOT-23 / SOIC)")

    t = fig.add_axes([0.02, 0.05, 0.96, 0.52])
    t.set_xlim(0, 100)
    t.set_ylim(0, 100)
    t.axis("off")
    rows = [
        ("", "Rev A", "Rev B"),
        ("What it drives", "everything: fuel, timing,\ntrans, glow, EGR, SVR", "fuel (SPV) and timing (TCV)\nstock ECU keeps the rest"),
        ("Stock ECU", "optional, shadow kit", "always in, always powered"),
        ("Fallback", "7 relays, 4 groups", "2 relays: off = stock"),
        ("Engine CPU", "bare STM32H743 chip", "NUCLEO-H743ZI2 board"),
        ("Wi-Fi / logging", "ESP32-S3 on board", "AUX plug-in (J7) later"),
        ("Stock SPV current", "cannot measure (shunt in\nour leg only)", "measured in shadow mode\n(shunt in harness leg)"),
        ("Layers", "6", "4"),
        ("Parts / BOM lines", "353 / 95", "168 / 60"),
        ("Assembly", "JLCPCB PCBA + 11 by hand", "all by hand, kit from Mouser"),
        ("Cost for one (est.)", r"~\$385 assembled", r"~\$40 board + ~\$150 parts"),
    ]
    ys = [95 - i * 8.6 for i in range(len(rows))]
    xs = (1, 30, 65)
    for i, (r, y) in enumerate(zip(rows, ys)):
        for j, (x, s) in enumerate(zip(xs, r)):
            t.text(x, y, s, fontsize=12 if i == 0 else 10.8, va="center",
                   fontweight="bold" if i == 0 or j == 0 else "normal")
        if i < len(rows) - 1:
            t.plot([0.5, 99.5], [y - 4.3, y - 4.3], color=K, lw=1.5 if i == 0 else 0.6)
    t.add_patch(Rectangle((0.5, ys[-1] - 4.3), 99, 99.5 - ys[-1] + 4.3, ec=K, fc="none", lw=1.4))
    t.plot([28.5, 28.5], [ys[-1] - 4.3, 99.5], color=K, lw=0.6)
    t.plot([63.5, 63.5], [ys[-1] - 4.3, 99.5], color=K, lw=0.6)
    fig.text(0.02, 0.03, "Hatched = dense machine-placed area.  Dotted = the Nucleo board sits here "
             "(nothing else under it).  Costs are estimates, not quotes.", fontsize=10)
    fig.text(0.98, 0.012, "JUNKR ECU  KZB-502  rev A vs rev B  2026-11-30", ha="right", fontsize=9)
    out = os.path.join(HERE, "KZB-502_rev_a_vs_b.png")
    fig.savefig(out, dpi=150, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
