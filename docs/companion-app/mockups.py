"""Black-and-white mockups for the companion app plan.

    python3 docs/companion-app/mockups.py   (needs matplotlib + numpy)

Writes KZC-601..603 PNGs beside this file. Values are made up.
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle, Wedge, Arc, Ellipse

HERE = os.path.dirname(os.path.abspath(__file__))
K = "black"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
rng = np.random.default_rng(7)


def box(ax, x, y, w, h, r=0.02, lw=1.2, ls="-", fill="white", z=1):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                       lw=lw, ls=ls, ec=K, fc=fill, zorder=z)
    ax.add_patch(p)
    return p


def text(ax, x, y, s, size=8, w="normal", ha="center", va="center", z=8, color=K, **kw):
    ax.text(x, y, s, fontsize=size, fontweight=w, ha=ha, va=va, color=color, zorder=z, **kw)


def arrow(ax, x0, y0, x1, y1, label=None, ls="-", lw=1.2, off=(0, 0.018), size=7):
    ax.annotate("", (x1, y1), (x0, y0),
                arrowprops=dict(arrowstyle="-|>", lw=lw, ls=ls, color=K, shrinkA=0, shrinkB=0))
    if label:
        text(ax, (x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1], label, size=size,
             bbox=dict(fc="white", ec="none", pad=1))


def frame(fig, num, title):
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.add_patch(Rectangle((0.01, 0.015), 0.98, 0.97, fill=False, lw=1.5, ec=K))
    ax.plot([0.01, 0.99], [0.075, 0.075], color=K, lw=1)
    text(ax, 0.025, 0.045, title, size=10, w="bold", ha="left")
    text(ax, 0.975, 0.045, f"{num}   JUNKR companion app   sheet 1/1   not to scale",
         size=8, ha="right")
    return ax


def spark(ax, x, y, w, h, data, lw=1.0, ls="-", limit=None):
    d = np.asarray(data, float)
    lo, hi = d.min(), d.max()
    if limit is not None:
        hi = max(hi, limit)
    xs = x + np.linspace(0, w, len(d))
    ys = y + (d - lo) / (hi - lo + 1e-9) * h
    ax.plot(xs, ys, color=K, lw=lw, ls=ls, zorder=6)
    if limit is not None:
        ly = y + (limit - lo) / (hi - lo + 1e-9) * h
        ax.plot([x, x + w], [ly, ly], color=K, lw=0.7, ls=(0, (2, 2)), zorder=6)


# ---------------------------------------------------------------- KZC-601
def sheet_601():
    fig = plt.figure(figsize=(11.69, 8.27), dpi=150)
    ax = frame(fig, "KZC-601", "Where the data goes: ECU to dash gauge to phone to CarPlay")

    # truck boundary
    box(ax, 0.03, 0.135, 0.56, 0.785, r=0.01, ls=(0, (6, 3)), lw=1)
    text(ax, 0.045, 0.895, "IN THE TRUCK (hardware)", size=8, w="bold", ha="left")

    box(ax, 0.06, 0.62, 0.2, 0.2)
    text(ax, 0.16, 0.785, "JUNKR ECU (rev B)", w="bold", size=9)
    text(ax, 0.16, 0.73, "STM32: shadow / take\nATtiny: SAFE_OK\nrelays: off = stock", size=7.5)
    text(ax, 0.16, 0.65, "AUX J7: log UART, CAN, 5 V", size=7)

    box(ax, 0.06, 0.33, 0.2, 0.2)
    text(ax, 0.16, 0.495, "Stock Toyota ECU", w="bold", size=9)
    text(ax, 0.16, 0.43, "always powered\ntakes the valves back\nin ~3 ms on any fault", size=7.5)
    arrow(ax, 0.16, 0.62, 0.16, 0.53, "hand-back", off=(0.045, 0))

    # round gauge = the Bluetooth bridge (default)
    box(ax, 0.36, 0.52, 0.2, 0.32, lw=2)
    text(ax, 0.46, 0.815, "ROUND DASH GAUGE = BRIDGE", w="bold", size=8.5)
    AR = 8.27 / 11.69
    ax.add_patch(Ellipse((0.46, 0.715), 0.1 * AR, 0.1, fill=False, ec=K, lw=1.2))
    ax.add_patch(Arc((0.46, 0.715), 0.075 * AR, 0.075, theta1=-45, theta2=225, lw=3, color=K))
    text(ax, 0.46, 0.715, "12.4\npsi", size=6.5)
    text(ax, 0.46, 0.6, "Qualia ESP32-S3 (already planned)\nscreen: live 20-50 Hz\n+ Bluetooth LE: live + health", size=7.5)
    text(ax, 0.46, 0.535, "view only, except one command: GO STOCK", size=6.5, style="italic")
    arrow(ax, 0.26, 0.7, 0.36, 0.7, "CAN 500k", off=(0, 0.02))

    # optional link box
    box(ax, 0.36, 0.18, 0.2, 0.25, ls=(0, (6, 3)))
    text(ax, 0.46, 0.4, "OPTIONAL: JUNKR LINK", w="bold", size=8.5)
    text(ax, 0.46, 0.31, "ESP32-S3 + microSD on AUX J7\nfor builds with no gauge,\nor for full-rate logs on a card\n(same Bluetooth service)", size=7.5)
    arrow(ax, 0.26, 0.64, 0.36, 0.35, "jlog UART", ls=(0, (4, 2)), off=(0.0, -0.02))

    # phone
    box(ax, 0.66, 0.5, 0.12, 0.38, r=0.015, lw=1.5)
    text(ax, 0.72, 0.85, "iPhone", w="bold", size=9)
    text(ax, 0.72, 0.69, "JUNKR app\n\nrecords drives\nfrom the 10 Hz stream\ngraphs\nhealth trends", size=7.5)
    text(ax, 0.72, 0.535, "BLE in background", size=6.5, style="italic")
    arrow(ax, 0.56, 0.72, 0.66, 0.72, "BLE 10 Hz", off=(0, 0.02))
    arrow(ax, 0.56, 0.3, 0.66, 0.55, "BLE / Wi-Fi", ls=(0, (4, 2)), off=(0.0, 0.0))

    # carplay
    box(ax, 0.83, 0.52, 0.14, 0.34, r=0.01, lw=1.5)
    text(ax, 0.9, 0.83, "CarPlay screen", w="bold", size=9)
    box(ax, 0.845, 0.69, 0.05, 0.1, r=0.008, lw=0.8)
    box(ax, 0.845, 0.575, 0.05, 0.1, r=0.008, lw=0.8)
    text(ax, 0.87, 0.74, "widget", size=6)
    text(ax, 0.87, 0.625, "widget", size=6)
    box(ax, 0.905, 0.575, 0.055, 0.215, r=0.008, lw=0.8, ls=(0, (3, 2)))
    text(ax, 0.9325, 0.68, "Live\nActivity\n(Dash-\nboard)", size=6)
    arrow(ax, 0.78, 0.7, 0.83, 0.7, "iOS 26", off=(0, 0.02))

    # cloud
    box(ax, 0.66, 0.2, 0.31, 0.2, ls=(0, (6, 3)))
    text(ax, 0.815, 0.36, "LATER: off-board analysis", w="bold", size=8)
    text(ax, 0.815, 0.28, "full .jlog files uploaded from the phone or home Wi-Fi\n"
         "tools/junkrlog.py, map fitting, run-to-run trends", size=7)
    arrow(ax, 0.72, 0.5, 0.72, 0.4, None, ls=(0, (4, 2)))

    # rate legend
    text(ax, 0.5, 0.1, "Speed of each screen:  dash gauge = live   |   phone app = 10 Hz   |   "
         "CarPlay Live Activity = seconds   |   CarPlay widget = minutes", size=8, ha="center")
    fig.savefig(os.path.join(HERE, "KZC-601_data_path.png"))
    plt.close(fig)


# ---------------------------------------------------------------- KZC-602
def carplay_frame(ax, x, y, w, h, title):
    box(ax, x, y, w, h, r=0.02, lw=2)
    box(ax, x + 0.008, y + 0.015, w - 0.016, h - 0.03, r=0.012, lw=0.8)
    text(ax, x + w / 2, y + h + 0.03, title, w="bold", size=10)
    # left dock
    ax.plot([x + 0.06, x + 0.06], [y + 0.015, y + h - 0.015], color=K, lw=0.8)
    text(ax, x + 0.034, y + h - 0.05, "9:41", size=8, w="bold")
    for i, lab in enumerate(["map", "music", "JUNKR"]):
        cy = y + h - 0.13 - i * 0.085
        box(ax, x + 0.018, cy - 0.03, 0.032, 0.055, r=0.008, lw=0.8,
            fill="black" if lab == "JUNKR" else "white")
        if lab == "JUNKR":
            text(ax, x + 0.034, cy - 0.003, "J", size=8, w="bold", color="white")


def sheet_602():
    fig = plt.figure(figsize=(11.69, 8.27), dpi=150)
    ax = frame(fig, "KZC-602", "CarPlay: widgets on Home, the drive Live Activity on Dashboard")

    # --- left: Home screen with widget stack
    x, y, w, h = 0.03, 0.42, 0.46, 0.44
    carplay_frame(ax, x, y, w, h, "A. CarPlay Home: widget stack (refresh: minutes)")
    # widget 1: control state
    wx = x + 0.075
    box(ax, wx, y + 0.235, 0.16, 0.175, r=0.015, lw=1.2)
    text(ax, wx + 0.01, y + 0.385, "CONTROL", size=6.5, ha="left", w="bold")
    box(ax, wx + 0.01, y + 0.31, 0.14, 0.05, r=0.01, fill="black")
    text(ax, wx + 0.08, y + 0.335, "JUNKR DRIVING", size=8.5, w="bold", color="white")
    text(ax, wx + 0.01, y + 0.285, "relays: taken  |  SAFE_OK", size=6.5, ha="left")
    text(ax, wx + 0.01, y + 0.26, "last hand-back: none today", size=6.5, ha="left")
    # widget 2: temps
    box(ax, wx, y + 0.035, 0.16, 0.185, r=0.015, lw=1.2)
    text(ax, wx + 0.01, y + 0.2, "ENGINE HEALTH", size=6.5, ha="left", w="bold")
    for i, (lab, v, f, wf) in enumerate([("Coolant", "196°F", 0.62, 0.8),
                                         ("EGT", "880°F", 0.55, 0.85),
                                         ("Battery", "14.1 V", 0.7, 0.3)]):
        yy = y + 0.16 - i * 0.042
        text(ax, wx + 0.01, yy, lab, size=6.5, ha="left")
        text(ax, wx + 0.15, yy, v, size=6.5, ha="right", w="bold")
        ax.add_patch(Rectangle((wx + 0.01, yy - 0.02), 0.14, 0.007, fill=False, ec=K, lw=0.6))
        ax.add_patch(Rectangle((wx + 0.01, yy - 0.02), 0.14 * f, 0.007, fc=K, ec=K, lw=0.6))
        ax.plot([wx + 0.01 + 0.14 * wf] * 2, [yy - 0.024, yy - 0.009], color=K, lw=1)
    text(ax, wx + 0.08, y + 0.045, "max today: 1012°F EGT", size=6, style="italic")
    # stack dots
    for i in range(3):
        ax.add_patch(Circle((wx + 0.172, y + 0.32 - i * 0.015), 0.003,
                            fc=K if i == 0 else "white", ec=K, lw=0.6))
    # app grid
    gx = x + 0.26
    for r in range(2):
        for c in range(4):
            box(ax, gx + c * 0.048, y + 0.26 - r * 0.12, 0.035, 0.07, r=0.008, lw=0.6)
    text(ax, gx + 0.095, y + 0.06, "(normal CarPlay app icons)", size=6.5, style="italic")

    # --- right: Dashboard with Live Activity
    x2 = 0.51
    carplay_frame(ax, x2, y, w, h, "B. CarPlay Dashboard: drive Live Activity (refresh: seconds)")
    # map tile
    box(ax, x2 + 0.075, y + 0.035, 0.22, 0.375, r=0.012, lw=0.8)
    for k in range(6):
        ax.plot([x2 + 0.08 + k * 0.04, x2 + 0.11 + k * 0.03], [y + 0.04, y + 0.4], color=K, lw=0.4)
    ax.plot([x2 + 0.1, x2 + 0.16, x2 + 0.2, x2 + 0.27], [y + 0.06, y + 0.17, y + 0.25, y + 0.38],
            color=K, lw=2.2)
    text(ax, x2 + 0.185, y + 0.39, "maps", size=6.5, style="italic")
    # live activity tile
    lx = x2 + 0.305
    box(ax, lx, y + 0.225, 0.14, 0.185, r=0.015, lw=1.6)
    text(ax, lx + 0.01, y + 0.39, "JUNKR  drive 0:42", size=6.5, ha="left", w="bold")
    box(ax, lx + 0.01, y + 0.335, 0.06, 0.035, r=0.008, fill="black")
    text(ax, lx + 0.04, y + 0.352, "JUNKR", size=7, w="bold", color="white")
    text(ax, lx + 0.075, y + 0.352, "since 0:03", size=6, ha="left")
    for i, (lab, v) in enumerate([("EGT", "905°F"), ("Coolant", "198°F"), ("Boost", "9 psi")]):
        yy = y + 0.31 - i * 0.027
        text(ax, lx + 0.01, yy, lab, size=6.5, ha="left")
        text(ax, lx + 0.13, yy, v, size=7, ha="right", w="bold")
    text(ax, lx + 0.07, y + 0.235, "no alerts", size=6, style="italic")
    # second tile: music
    box(ax, lx, y + 0.035, 0.14, 0.175, r=0.015, lw=0.8)
    text(ax, lx + 0.07, y + 0.12, "(now playing)", size=6.5, style="italic")

    # --- bottom: alert banner
    yb = 0.12
    box(ax, 0.03, yb, 0.94, 0.22, r=0.01, ls=(0, (6, 3)), lw=0.8)
    text(ax, 0.05, yb + 0.195, "C. Alert: the Live Activity update with an alert shows as a banner over any CarPlay screen",
         size=9, w="bold", ha="left")
    box(ax, 0.12, yb + 0.05, 0.42, 0.09, r=0.02, lw=2)
    box(ax, 0.135, yb + 0.065, 0.06, 0.06, r=0.01, fill="black")
    text(ax, 0.165, yb + 0.095, "!", size=14, w="bold", color="white")
    text(ax, 0.21, yb + 0.112, "EGT HIGH  1265°F", size=10, w="bold", ha="left")
    text(ax, 0.21, yb + 0.078, "Ease off. Same alert as the dash gauge, logged at 0:31.", size=8, ha="left")
    text(ax, 0.58, yb + 0.12, "Rules", size=8, w="bold", ha="left")
    text(ax, 0.58, yb + 0.06,
         "Alerts are decided by the dash gauge (its existing alert rules),\n"
         "so they do not depend on the phone app being awake.\n"
         "CarPlay is view-only: nothing on it can request takeover.",
         size=7.5, ha="left")
    fig.savefig(os.path.join(HERE, "KZC-602_carplay.png"))
    plt.close(fig)


# ---------------------------------------------------------------- KZC-603
def phone(ax, x, y, w, h, title):
    box(ax, x, y, w, h, r=0.025, lw=2)
    box(ax, x + 0.04 * w, y + 0.025, w * 0.92, h - 0.05, r=0.015, lw=0.6)
    box(ax, x + w * 0.38, y + h - 0.045, w * 0.24, 0.018, r=0.008, fill="black")
    text(ax, x + w / 2, y + h + 0.025, title, w="bold", size=9)


def axes_box(ax, x, y, w, h, label, unit):
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=K, lw=0.6))
    text(ax, x + 0.003, y + h - 0.012, label, size=6, ha="left", w="bold")
    text(ax, x + w - 0.003, y + h - 0.012, unit, size=5.5, ha="right")


def sheet_603():
    fig = plt.figure(figsize=(11.69, 8.27), dpi=150)
    ax = frame(fig, "KZC-603", "iPhone app: health, one drive, scatter, and trends across drives")
    W, H, Y = 0.215, 0.76, 0.13
    xs = [0.03, 0.27, 0.51, 0.75]

    # 1 health
    x = xs[0]
    phone(ax, x, Y, W, H, "1. Health (home)")
    ix, iw = x + 0.02, W - 0.04
    text(ax, ix, Y + 0.685, "KZJ95 Prado  1KZ-TE", size=8, w="bold", ha="left")
    text(ax, ix, Y + 0.66, "linked: JUNKR ECU rev B, BLE", size=6.5, ha="left")
    box(ax, ix, Y + 0.585, iw, 0.055, r=0.008, fill="black")
    text(ax, ix + iw / 2, Y + 0.612, "ENGINE OK   control: STOCK", size=7.5, w="bold", color="white")
    items = [("Coolant warm-up", "8.5 min", [9, 9.2, 8.8, 8.9, 8.6, 8.5]),
             ("Peak EGT / drive", "1012°F", [940, 980, 1010, 990, 1030, 1012]),
             ("Cranking volts min", "10.1 V", [10.6, 10.5, 10.4, 10.3, 10.2, 10.1]),
             ("Spool rpm @ 10 psi", "2150", [2050, 2060, 2080, 2100, 2120, 2150]),
             ("Hand-backs (30 d)", "2", [0, 0, 1, 0, 1, 0])]
    for i, (lab, v, d) in enumerate(items):
        yy = Y + 0.53 - i * 0.085
        box(ax, ix, yy - 0.06, iw, 0.07, r=0.008, lw=0.6)
        text(ax, ix + 0.006, yy - 0.003, lab, size=6.5, ha="left")
        text(ax, ix + iw - 0.006, yy - 0.003, v, size=8, ha="right", w="bold")
        spark(ax, ix + 0.006, yy - 0.05, iw - 0.012, 0.03, d)
    text(ax, ix + iw / 2, Y + 0.06, "tap a card for its graph", size=6, style="italic")

    # 2 drive graph
    x = xs[1]
    phone(ax, x, Y, W, H, "2. One drive: stacked graphs")
    ix, iw = x + 0.02, W - 0.04
    text(ax, ix, Y + 0.685, "Drive 0012   Dec 7   0:42", size=8, w="bold", ha="left")
    t = np.linspace(0, 1, 300)
    rpm = 1500 + 900 * np.sin(6 * t) ** 2 + rng.normal(0, 40, 300)
    boost = np.clip(np.sin(6 * t) ** 2 * 14 + rng.normal(0, 0.4, 300), 0, None)
    egt = 600 + 400 * np.convolve(np.sin(6 * t) ** 2, np.ones(15) / 15, "same")
    ect = 120 + 78 * (1 - np.exp(-t * 6))
    chans = [("rpm", "rpm", rpm, None), ("boost", "psi", boost, 15), ("EGT", "°F", egt, 1150),
             ("coolant", "°F", ect, 221)]
    for i, (lab, u, d, lim) in enumerate(chans):
        yy = Y + 0.54 - i * 0.12
        axes_box(ax, ix, yy, iw, 0.1, lab, u)
        spark(ax, ix + 0.004, yy + 0.008, iw - 0.008, 0.07, d, lw=0.7, limit=lim)
    # control band
    yy = Y + 0.06
    ax.add_patch(Rectangle((ix, yy), iw, 0.03, fill=False, ec=K, lw=0.6))
    ax.add_patch(Rectangle((ix + iw * 0.3, yy), iw * 0.45, 0.03, fc=K, ec=K))
    text(ax, ix + iw * 0.15, yy + 0.015, "stock", size=6)
    text(ax, ix + iw * 0.525, yy + 0.015, "JUNKR", size=6, color="white", w="bold")
    text(ax, ix + iw * 0.875, yy + 0.015, "stock", size=6)
    ax.plot([ix + iw * 0.62] * 2, [yy, Y + 0.64], color=K, lw=0.6, ls=(0, (1, 1.5)))
    text(ax, ix + iw * 0.62, Y + 0.655, "cursor 0:26", size=6)

    # 3 scatter
    x = xs[2]
    phone(ax, x, Y, W, H, "3. Scatter: EGT vs boost by rpm")
    ix, iw = x + 0.02, W - 0.04
    text(ax, ix, Y + 0.685, "Last 5 drives, pedal > 80 %", size=8, w="bold", ha="left")
    px, py, pw, ph = ix + 0.02, Y + 0.3, iw - 0.025, 0.33
    ax.add_patch(Rectangle((px, py), pw, ph, fill=False, ec=K, lw=0.8))
    n = 260
    b = rng.uniform(2, 16, n)
    r = rng.uniform(1600, 3600, n)
    e = 700 + b * 30 + (r - 1600) * 0.06 + rng.normal(0, 35, n)
    sx = px + (b - 0) / 18 * pw
    sy = py + (e - 650) / 750 * ph
    lo = r < 2600
    ax.scatter(sx[lo], sy[lo], s=4, facecolors="white", edgecolors=K, lw=0.5, zorder=6)
    ax.scatter(sx[~lo], sy[~lo], s=4, c=K, zorder=6)
    for lim, lab in [(1150, "warn 1150"), (1250, "red 1250")]:
        ly = py + (lim - 650) / 750 * ph
        ax.plot([px, px + pw], [ly, ly], color=K, lw=0.8 if lim == 1250 else 0.6,
                ls="-" if lim == 1250 else (0, (3, 2)), zorder=7)
        text(ax, px + 0.004, ly + 0.008, lab, size=5.5, ha="left")
    text(ax, px + pw / 2, py - 0.018, "boost psi", size=6.5)
    text(ax, px - 0.012, py + ph / 2, "EGT °F", size=6.5, rotation=90)
    ax.scatter([ix + 0.01], [Y + 0.23], s=8, facecolors="white", edgecolors=K, lw=0.6)
    text(ax, ix + 0.02, Y + 0.23, "< 2600 rpm", size=6.5, ha="left")
    ax.scatter([ix + 0.1], [Y + 0.23], s=8, c=K)
    text(ax, ix + 0.11, Y + 0.23, "≥ 2600 rpm", size=6.5, ha="left")
    text(ax, ix, Y + 0.17, "Other presets:\n- boost real vs ECU-seen\n- our Q vs stock Q (shadow)\n"
         "- boost vs rpm at full pedal\n- any channel vs any channel", size=6.5, ha="left", va="top")

    # 4 trends
    x = xs[3]
    phone(ax, x, Y, W, H, "4. Trends across drives")
    ix, iw = x + 0.02, W - 0.04
    text(ax, ix, Y + 0.685, "Spool rpm at 10 psi, full pedal", size=8, w="bold", ha="left")
    px, py, pw, ph = ix + 0.015, Y + 0.42, iw - 0.02, 0.22
    ax.add_patch(Rectangle((px, py), pw, ph, fill=False, ec=K, lw=0.8))
    d = 2050 + np.cumsum(rng.normal(3, 8, 40))
    dx = px + np.linspace(0.005, pw - 0.005, 40)
    dy = py + (d - 1950) / 400 * ph
    ax.plot(dx, dy, color=K, lw=0.6)
    ax.scatter(dx, dy, s=5, c=K, zorder=6)
    fit = np.polyfit(np.arange(40), d, 1)
    ax.plot(dx, py + (np.polyval(fit, np.arange(40)) - 1950) / 400 * ph, color=K, lw=1.2, ls=(0, (4, 2)))
    text(ax, px + pw / 2, py - 0.018, "drives (oldest to newest)", size=6.5)
    box(ax, ix, Y + 0.25, iw, 0.11, r=0.008, lw=0.8)
    text(ax, ix + 0.006, Y + 0.345, "What it means", size=7, w="bold", ha="left", va="top")
    text(ax, ix + 0.006, Y + 0.32, "Spool is ~100 rpm later than in\nOctober. Check for a boost leak\n"
         "or a sticky wastegate.", size=6.5, ha="left", va="top")
    text(ax, ix, Y + 0.21, "Same view for:\n- warm-up time per cold start\n- cranking volts, glow time\n"
         "- peak EGT, peak coolant on climbs\n- hand-backs and why", size=6.5, ha="left", va="top")
    fig.savefig(os.path.join(HERE, "KZC-603_phone_app.png"))
    plt.close(fig)


if __name__ == "__main__":
    sheet_601()
    sheet_602()
    sheet_603()
    print("ok")
