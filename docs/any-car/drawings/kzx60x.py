"""KZX-601..604: the Junkr ECU pattern on any car (black and white).

    python3 kzx60x.py  ->  KZX-601_platform.png, KZX-602_coverage.png,
                           KZX-603_onboarding.png, KZX-604_three_ways_in.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def box(ax, x, y, w, h, text, hatch=None, lw=1.4, fs=10, ls="-", bold=False, fc="white"):
    ax.add_patch(Rectangle((x, y), w, h, ec=K, fc=fc, lw=lw, hatch=hatch, ls=ls))
    if text:
        t = ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                    fontweight="bold" if bold else "normal")
        if hatch:
            t.set_bbox(dict(fc="white", ec="none", pad=1.5))


def arrow(ax, x1, y1, x2, y2, lw=1.4, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                 color=K, lw=lw, ls=ls))


def canvas(w, h, title, sub):
    fig = plt.figure(figsize=(w, h), dpi=150, facecolor="white")
    fig.text(0.5, 0.965, title, ha="center", fontsize=21, fontweight="bold")
    fig.text(0.5, 0.94, sub, ha="center", fontsize=11.5)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.89])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(HERE, name), facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- KZX-601
def platform():
    fig, ax = canvas(17, 12.5, "KZX-601  What stays the same, what changes per car",
                     "Plain boxes are the common platform (built once). Hatched boxes are the car pack "
                     "(written per engine).")
    # stock side
    box(ax, 2, 70, 20, 18, "STOCK ECU\nstays in, powered,\nkeeps immobilizer,\nOBD, CAN, gearbox", lw=2.4)
    box(ax, 2, 40, 20, 18, "CAR HARNESS\nunchanged,\nno cuts", lw=2.4)
    box(ax, 2, 8, 20, 22, "ENGINE\nsensors in,\nactuators out", lw=2.4)
    # middle: interposer
    box(ax, 27, 40, 18, 48, "", hatch="//", lw=1.6)
    ax.text(36, 84, "INTERPOSER", ha="center", fontsize=11, fontweight="bold").set_bbox(
        dict(fc="white", ec="none"))
    for i, t in enumerate(["ECU header +\ntails (per\nconnector family)",
                           "which pins\nare cut through\nthe relays",
                           "sensor scaling,\npull-ups"]):
        box(ax, 29, 70 - i * 12.5, 14, 10, t, fs=8.5)
    # platform board
    box(ax, 50, 8, 48, 80, "", lw=2.4)
    ax.text(74, 84.5, "JUNKR CORE BOARD + FIRMWARE", ha="center", fontsize=12, fontweight="bold")
    common = [
        (52, 70, 21, 11, "hand-back chain\nRUN x TAKE x SAFE_OK\nrelay off = stock"),
        (75, 70, 21, 11, "supervisor MCU\nheartbeat, stuck-on,\nstall watch"),
        (52, 56, 21, 11, "engine MCU\n(Nucleo-class)\ntables, governor"),
        (75, 56, 21, 11, "power, load dump,\nreverse, 5 V / 3.3 V"),
        (52, 42, 21, 11, "shadow learner\nstock cmd -> our\nplan, agreement"),
        (75, 42, 21, 11, "logs, AUX CAN,\nWi-Fi app, sim rig\nfault-injection tests"),
    ]
    for c in common:
        box(ax, *c, fs=8.5)
    pack = [
        (52, 23.5, 13.5, 13, "trigger\ndecoder\n(tooth\npattern)"),
        (67.25, 23.5, 13.5, 13, "actuator\ndriver\ncards"),
        (82.5, 23.5, 13.5, 13, "engine\nmodel for\nthe sim"),
        (52, 10, 21, 12, "fault table limits\n(rpm, on-time,\nstall line)"),
        (75, 10, 21, 12, "dummy loads so the\nstock ECU sees no\nopen circuit"),
    ]
    for c in pack:
        box(ax, *c, hatch="//", fs=8.5)
    ax.add_patch(Rectangle((50.8, 8.8), 46.4, 32.2, ec=K, fc="none", lw=1.2, ls=":"))
    ax.text(74, 39.4, "car pack  (one config file + one or two driver cards)", ha="center", fontsize=9)
    # wires
    arrow(ax, 22, 79, 27, 79)
    arrow(ax, 27, 49, 22, 49)
    arrow(ax, 12, 40, 12, 30)
    arrow(ax, 45, 64, 50, 64)
    arrow(ax, 50, 52, 45, 52)
    # legend
    box(ax, 2, 93, 3, 2.5, "")
    ax.text(6, 94.2, "common platform", va="center", fontsize=9.5)
    box(ax, 24, 93, 3, 2.5, "", hatch="//")
    ax.text(28, 94.2, "car pack", va="center", fontsize=9.5)
    ax.text(40, 94.2, "KZJ95 1KZ-TE today: car pack = TE 176122-6 header, 2 cut pins (SPV, TCV), "
            "52-3x4 NE + TDC, peak-hold + PWM cards", va="center", fontsize=9.5)
    save(fig, "KZX-601_platform.png")


# ---------------------------------------------------------------- KZX-602
def coverage():
    fig, ax = canvas(17, 14, "KZX-602  Which cars fit the relay-backed pattern",
                     "Rows: engine families. Columns: what the board can do. "
                     "Solid = yes, half = with work, hatched = never on the road, blank = no.")
    cols = ["log +\nshadow", "piggyback\ninputs", "take one\nactuator", "take fuel\n+ timing",
            "full\nstandalone"]
    rows = [
        ("Carb / mechanical diesel\n(pre-1985, 1HZ, 12V Cummins)", "no ECU: nothing\nto hand back to", "B", "-", "-", "-", "X"),
        ("Electronic rotary diesel\n(ECD-V3/4, VE-EDC, VP37)", "THE SWEET SPOT\n1-3 slow actuators", "F", "F", "F", "F", "X"),
        ("VP44 / pump computer\n(Bosch PSG on CAN)", "intercept CAN,\nnot wires", "F", "F", "H", "H", "X"),
        ("Port injection, OBD1/2\nbatch or sequential (85-05)", "many outputs:\nfuel first", "F", "F", "F", "H", "X"),
        ("Drive-by-wire petrol\n(2002+)", "never touch the\nthrottle motor", "F", "F", "H", "H", "X"),
        ("Common-rail diesel\n(EDC15/16/17, Denso, 1997+)", "48-200 V injectors,\nmicrosecond timing", "F", "F", "H", "-", "X"),
        ("Direct-injection petrol\n(GDI, 2008+)", "65 V injectors,\nHP pump", "F", "F", "H", "-", "X"),
        ("CAN-integrated, torque-\nbased (2008+, SecOC 2018+)", "stock ECU must\nstay the bus node", "F", "H", "H", "-", "X"),
        ("Hybrid / EV", "out of scope", "H", "-", "-", "-", "-"),
    ]
    x0, wlab, wnote, wc = 1, 25, 18, 10.6
    top, rh = 82, 8.4
    for j, c in enumerate(cols):
        ax.text(x0 + wlab + wnote + wc * j + wc / 2, top + 4, c, ha="center", va="center",
                fontsize=10, fontweight="bold")
    ax.text(x0 + 1, top + 4, "engine family", va="center", fontsize=10, fontweight="bold")
    ax.text(x0 + wlab + 1, top + 4, "why", va="center", fontsize=10, fontweight="bold")
    for i, r in enumerate(rows):
        y = top - (i + 1) * rh
        lw = 2.6 if i == 1 else 1.0
        ax.add_patch(Rectangle((x0, y), wlab + wnote + wc * 5, rh, ec=K, fc="white", lw=lw))
        ax.text(x0 + 1, y + rh / 2, r[0], va="center", fontsize=9.3)
        ax.text(x0 + wlab + 1, y + rh / 2, r[1], va="center", fontsize=8.5, style="italic")
        for j, v in enumerate(r[2:]):
            cx = x0 + wlab + wnote + wc * j
            ax.add_patch(Rectangle((cx, y), wc, rh, ec=K, fc="none", lw=0.8))
            mx, my, s = cx + wc / 2, y + rh / 2, 2.6
            if v == "F":
                ax.add_patch(Rectangle((mx - s, my - s), 2 * s, 2 * s, fc=K, ec=K))
            elif v == "H":
                ax.add_patch(Rectangle((mx - s, my - s), 2 * s, 2 * s, fc="white", ec=K, lw=1.4))
                ax.add_patch(Rectangle((mx - s, my - s), s, 2 * s, fc=K, ec=K))
            elif v == "X":
                ax.add_patch(Rectangle((mx - s, my - s), 2 * s, 2 * s, fc="white", ec=K,
                                       hatch="xxx", lw=1.2))
            elif v == "B":
                ax.text(mx, my, "bolt-on\nsensors", ha="center", va="center", fontsize=7.5)
    ax.text(x0, 3.5, "Full standalone is hatched for every road car: it removes the stock ECU, "
            "so there is nothing to hand back to (breaks the never-stall rule)\nand it usually "
            "breaks the immobilizer and emissions law. Bold row = where Connor's truck sits.",
            fontsize=9.5, va="center")
    save(fig, "KZX-602_coverage.png")


# ---------------------------------------------------------------- KZX-603
def onboarding():
    fig, ax = canvas(17, 13, "KZX-603  Onboarding a car sight unseen",
                     "Left: the question. Middle: where the answer comes from. "
                     "Right: what the KZJ95 needed. Shadow logging replaces the missing maps.")
    steps = [
        ("1  Which engine and ECU?", "VIN, engine code, ECU part no.,\nowner photos", "1KZ-TE, ECD-V3, RHD, A/T"),
        ("2  Pinout", "factory EWD, ECU connector page,\nforum pinouts, rusEFI wiki", "EWD269F pp. 206-210\n(E5/E6/E8 = 26/16/22)"),
        ("3  Connector family", "TE / Yazaki / Sumitomo catalogue,\nSTEP files, FDM fit print", "TE 176122-6 header,\n17451x-6 plugs, fit test"),
        ("4  Which pins are actuators,\n    and what kind", "EWD symbols, repair manual\nresistance specs, pump manual", "SPV 1-2 ohm peak-hold,\nTCV 10-14 ohm PWM"),
        ("5  Trigger pattern", "repair manual, rusEFI trigger\nlist, scope in shadow mode", "NE 52 teeth in pump;\nTDC on the crank"),
        ("6  How the stock ECU behaves", "SHADOW LOG on the car\n(no ROM dump needed)", "stock Q, timing, idle\nlearned live"),
        ("7  Model + faults in the sim", "fit the engine model to logs,\nrun the fault table", "test_ecu_revb:\n16 faults x 2 points"),
        ("8  Bench, then take one\n    actuator at a time", "hand-back gap, open-output\nbehaviour, peak current", "rev B [VERIFY] list"),
    ]
    rh, top = 10.2, 89
    for i, (q, src, kz) in enumerate(steps):
        y = top - (i + 1) * rh
        hatch = "//" if i == 5 else None
        box(ax, 1, y + 1, 28, rh - 2, q, fs=10, bold=True)
        box(ax, 35, y + 1, 33, rh - 2, src, fs=9.5, hatch=hatch, lw=2.2 if i == 5 else 1.4)
        box(ax, 74, y + 1, 25, rh - 2, kz, fs=9, ls="--")
        arrow(ax, 29, y + rh / 2, 35, y + rh / 2)
        arrow(ax, 68, y + rh / 2, 74, y + rh / 2, ls="--")
        if i < len(steps) - 1:
            arrow(ax, 15, y + 1, 15, y - 1, lw=1.0)
    ax.text(15, 91, "QUESTION", ha="center", fontsize=11, fontweight="bold")
    ax.text(51.5, 91, "SOURCE", ha="center", fontsize=11, fontweight="bold")
    ax.text(86.5, 91, "KZJ95 (done)", ha="center", fontsize=11, fontweight="bold")
    ax.text(1, 3.5, "Steps 1-5 are desk research (days). Step 6 needs the car (an hour of driving per "
            "operating point). A universal discovery tap could\nautomate steps 2, 4 and 5: log every "
            "pin through key-on, crank and idle, and classify it (ground, +B, 5 V ref, sensor, VR, "
            "low-side output).", fontsize=9.5, va="center")
    save(fig, "KZX-603_onboarding.png")


# ---------------------------------------------------------------- KZX-604
def three_ways():
    fig, ax = canvas(17, 9.5, "KZX-604  Three ways in, side by side",
                     "Every way keeps the stock ECU running. Pick per signal, cheapest first.")
    panels = [
        ("A  Shift an input", "piggyback", 1,
         ["sensor", "our divider /\nDAC (fail = pass-\nthrough)", "stock ECU", "actuator"],
         "stock ECU still decides.\nWorks on every car with\nanalog sensors. Can't\nexceed stock limits.\nCR diesel, GDI, DBW."),
        ("B  Swap an output", "relay-backed (rev B)", 34,
         ["stock ECU", "relay NC\nNO = our driver", "actuator", "sensor -> both"],
         "we decide fuel/timing.\nRelay off = stock.\nNeeds slow actuators\n(< 10 kHz, < 8 A, < 60 V).\nRotary diesel, port inj."),
        ("C  Rewrite a message", "CAN man-in-the-middle", 67,
         ["stock ECU", "two CAN ports\nforward by default", "pump / module", "sensor -> stock"],
         "we edit one frame.\nPower off = bridge\nrelay closes the bus.\nVP44, torque requests.\nWatch for SecOC/MACs."),
    ]
    for title, sub, x, chain, foot in panels:
        ax.add_patch(Rectangle((x, 4), 32, 88, ec=K, fc="white", lw=2.2))
        ax.text(x + 16, 87, title, ha="center", fontsize=13, fontweight="bold")
        ax.text(x + 16, 82.5, sub, ha="center", fontsize=10, style="italic")
        for i, t in enumerate(chain[:3]):
            y = 66 - i * 17
            box(ax, x + 6, y, 20, 11, t, fs=9.5, hatch="//" if i == 1 else None,
                lw=2.4 if i == 1 else 1.4)
            if i < 2:
                arrow(ax, x + 16, y, x + 16, y - 6)
        ax.text(x + 16, 27, foot, ha="center", va="top", fontsize=9.3)
    save(fig, "KZX-604_three_ways_in.png")


if __name__ == "__main__":
    platform()
    coverage()
    onboarding()
    three_ways()
