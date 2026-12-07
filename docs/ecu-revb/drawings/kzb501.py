"""KZB-501: how rev B decides who drives fuel and timing (black and white).

    python3 kzb501.py  ->  KZB-501_handover.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, title, sub="", style="plain", fs=10.5):
    fc, tc, ls, lw = {"drive": (K, "white", "-", 2.4), "listen": ("white", K, (0, (5, 3)), 2.0),
                      "idle": ("white", K, (0, (1, 2.5)), 1.6), "plain": ("white", K, "-", 1.6),
                      "stop": ("white", K, "-", 2.4)}[style]
    ax.add_patch(Rectangle((x, y), w, h, ec=K, fc=fc, lw=lw, ls=ls))
    if style == "stop":
        ax.add_patch(Rectangle((x + 0.9, y + 0.9), w - 1.8, h - 1.8, ec=K, fc="none", lw=1.1))
    ax.text(x + w / 2, y + h / 2 + (1.8 if sub else 0), title, ha="center", va="center", fontsize=fs,
            fontweight="bold", color=tc)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 2.0, sub, ha="center", va="center", fontsize=fs - 2.2, color=tc)


def wire(ax, pts, lw=1.6, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=K, lw=lw, ls=ls, solid_capstyle="round")


def dot(ax, x, y):
    ax.add_patch(Circle((x, y), 0.55, color=K))


def switch(ax, x, y, closed, label, w=7):
    """A switch drawn left to right, contacts at x and x+w."""
    ax.add_patch(Circle((x, y), 0.6, ec=K, fc="white", lw=1.4, zorder=3))
    ax.add_patch(Circle((x + w, y), 0.6, ec=K, fc="white", lw=1.4, zorder=3))
    if closed:
        wire(ax, [(x, y), (x + w, y + 0.3)], lw=2.2)
    else:
        wire(ax, [(x, y), (x + w - 0.8, y + 3.2)], lw=2.2)
    ax.text(x + w / 2, y - 2.6, label, ha="center", va="top", fontsize=8.6)


def relay_pole(ax, x, y, on, label):
    """COM at left (harness), NC up (stock), NO down (ours)."""
    ax.add_patch(Circle((x, y), 0.6, ec=K, fc="white", lw=1.4, zorder=3))
    ax.add_patch(Circle((x + 7, y + 3.5), 0.6, ec=K, fc="white", lw=1.4, zorder=3))
    ax.add_patch(Circle((x + 7, y - 3.5), 0.6, ec=K, fc="white", lw=1.4, zorder=3))
    wire(ax, [(x, y), (x + 6.4, y - 3.2)] if on else [(x, y), (x + 6.4, y + 3.2)], lw=2.6)
    ax.text(x + 8.2, y + 3.5, "NC", va="center", fontsize=8)
    ax.text(x + 8.2, y - 3.5, "NO", va="center", fontsize=8)
    ax.text(x + 3.5, y + 6.2, label, ha="center", fontsize=9, fontweight="bold")


def scene(fig, pos, title, run, take, safe):
    on = run and take and safe
    ax = fig.add_axes(pos)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 72)
    ax.axis("off")
    ax.add_patch(Rectangle((0.4, 0.4), 99.2, 71.2, ec=K, fc="white", lw=1.2))
    ax.text(2.5, 67.5, title, fontsize=12.5, fontweight="bold", va="center")

    # coil chain: +12 V -> RUN switch -> coil -> STM32 FET -> supervisor FET -> ground
    ax.text(4, 58, "+12 V", fontsize=9.5, fontweight="bold", va="center")
    wire(ax, [(10, 58), (13, 58)])
    switch(ax, 13, 58, run, "RUN switch\n(dash)")
    wire(ax, [(20, 58), (26, 58)])
    ax.add_patch(Rectangle((26, 55), 9, 6, ec=K, fc=K if on else "white", lw=1.8))
    ax.text(30.5, 58, "COIL", ha="center", va="center", fontsize=8.5, fontweight="bold",
            color="white" if on else K)
    wire(ax, [(35, 58), (40, 58)])
    switch(ax, 40, 58, take, "STM32\nTAKE_FUEL / TIME")
    wire(ax, [(47, 58), (53, 58)])
    switch(ax, 53, 58, safe, "ATtiny\nSAFE_OK")
    wire(ax, [(60, 58), (64, 58), (64, 55)])
    for i, w in enumerate((3.0, 2.0, 1.0)):
        wire(ax, [(64 - w, 55 - i * 0.9), (64 + w, 55 - i * 0.9)], lw=1.6)
    ax.text(68, 58, "all three closed\n= coil powered\n\nany one open\n= coil off = STOCK",
            fontsize=8.6, va="center")
    # dashed link coil -> poles
    wire(ax, [(30.5, 55), (30.5, 41)], lw=1.2, ls=(0, (3, 2)))

    # the valve and the poles
    box(ax, 3, 24, 14, 13, "VALVE", "SPV or TCV\non the pump", style="plain", fs=9.5)
    wire(ax, [(17, 30.5), (24, 30.5)], lw=3.2 if on else 1.6)
    relay_pole(ax, 24, 30.5, on, "K1 / K2")
    wire(ax, [(31.6, 34), (44, 34)], lw=1.6 if on else 3.2)
    wire(ax, [(31.6, 27), (44, 27)], lw=3.2 if on else 1.6)
    box(ax, 44, 30, 23, 8, "STOCK ECU", "standing by" if on else "drives the valve",
        style="idle" if on else "drive", fs=9.5)
    box(ax, 44, 20.5, 23, 8, "THIS BOARD", "drives the valve" if on else "listens only",
        style="drive" if on else "listen", fs=9.5)
    ax.text(70, 34, "via the tails\n(stock ECU\nnever unplugged)", fontsize=8.2, va="center")
    ax.text(70, 24.5, "only connected\nwhile the coil\nis powered", fontsize=8.2, va="center")

    # result line
    if on:
        msg = "This board runs fuel and timing.\nThe stock ECU still reads every sensor, shifts the gearbox\nand watches its own fuel plan, ready to take back."
    elif not run:
        msg = "Stock fuel and timing. RUN switch off.\nThis board keeps learning: it compares its own plan with\nthe stock ECU on every injection (live shadow)."
    elif not safe:
        msg = "Fault: the supervisor dropped SAFE_OK.\nThe coil lets go in ~3 ms and the stock ECU drives again.\nThe engine keeps running. Nothing to unplug."
    else:
        msg = "The STM32 handed back on its own\n(lost sync, sensor fault, rpm falling, plan disagrees)."
    ax.text(50, 9.5, msg, ha="center", va="center", fontsize=9.6)
    return ax


def main():
    fig = plt.figure(figsize=(16, 21), dpi=150, facecolor="white")
    fig.text(0.5, 0.975, "Rev B: who drives fuel and timing", ha="center", fontsize=25, fontweight="bold")
    fig.text(0.5, 0.955, "Two relays, three switches in series. Relay off is always the stock ECU.",
             ha="center", fontsize=13)
    W, H = 0.47, 0.25
    scene(fig, [0.02, 0.68, W, H], "1. Learning (shadow mode)", run=False, take=False, safe=True)
    scene(fig, [0.51, 0.68, W, H], "2. Driving on rev B", run=True, take=True, safe=True)
    scene(fig, [0.02, 0.41, W, H], "3. Supervisor trips", run=True, take=True, safe=False)
    scene(fig, [0.51, 0.41, W, H], "4. Main CPU hands back", run=True, take=False, safe=True)

    # what makes each switch open
    ax = fig.add_axes([0.02, 0.05, 0.96, 0.34])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 50)
    ax.axis("off")
    ax.add_patch(Rectangle((0.2, 0.2), 99.6, 49.6, ec=K, fc="white", lw=1.2))
    ax.text(1.5, 46.5, "What opens each switch (any one is enough: the engine keeps running on the stock ECU)",
            fontsize=12.5, fontweight="bold", va="center")
    cols = [
        ("RUN switch (you)", ["Flip it off at any time.", "Also cuts power to the coils", "if its wire breaks.", "",
                              "Board unplugged, fuse blown,", "no 12 V: same result."]),
        ("STM32 (main firmware)", ["Lost pump or crank sync", "Sensor out of range", "Pedal and idle switch disagree",
                                   "Rpm falling toward a stall", "Its plan disagrees with the", "stock ECU's live plan",
                                   "Coolant cold, cranking"]),
        ("ATtiny supervisor", ["No heartbeat from the STM32 for 50 ms", "Overspeed (its own NE count)",
                               "Our spill valve held on > 8 teeth", "Valve energised while we say off",
                               "Rpm below 550 while we drive", "", "Default at power-up: open"]),
    ]
    for i, (head, lines) in enumerate(cols):
        x = 2 + i * 33
        ax.add_patch(Rectangle((x, 3), 31, 39, ec=K, fc="white", lw=1.4))
        ax.text(x + 1.5, 39, head, fontsize=11.5, fontweight="bold", va="center")
        ax.plot([x + 1.5, x + 29.5], [37, 37], color=K, lw=1)
        for j, ln in enumerate(lines):
            ax.text(x + 1.5, 34 - j * 3.6, ("- " if ln and not ln[0].islower() else "  ") + ln if ln else "",
                    fontsize=9.6, va="center")
    fig.text(0.02, 0.03, "Legend:  black box = drives the valve   dashed = listens only   dotted = standing by.  "
             "Thick line = the path the valve current takes.", fontsize=10)
    fig.text(0.98, 0.012, "JUNKR ECU  KZB-501  rev B hand-over  2026-11-30", ha="right", fontsize=9)
    out = os.path.join(HERE, "KZB-501_handover.png")
    fig.savefig(out, dpi=150, facecolor="white")
    print(out)


if __name__ == "__main__":
    main()
