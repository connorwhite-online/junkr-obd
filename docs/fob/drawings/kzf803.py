"""KZF-803: what happens when you press the buttons (black and white).

    python3 kzf803.py  ->  KZF-803_sequences.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def step(ax, x, y, w, title, sub, dark=False):
    ax.add_patch(Rectangle((x, y), w, 9, ec=K, fc=K if dark else "white", lw=1.8))
    c = "white" if dark else K
    ax.text(x + w / 2, y + 6.1, title, ha="center", va="center", fontsize=8.8, fontweight="bold", color=c)
    ax.text(x + w / 2, y + 2.6, sub, ha="center", va="center", fontsize=6.6, color=c)


def lane(ax, y, title, steps, notes):
    ax.text(2, y + 13, title, fontsize=11.5, fontweight="bold")
    x = 2
    for i, (t, s, w, d) in enumerate(steps):
        step(ax, x, y, w, t, s, d)
        if i < len(steps) - 1:
            ax.annotate("", (x + w + 3.2, y + 4.5), (x + w, y + 4.5),
                        arrowprops=dict(arrowstyle="-|>", color=K, lw=1.4, mutation_scale=12))
        x += w + 3.6
    for i, n in enumerate(notes):
        ax.text(4, y - 3.6 - i * 3.2, n, fontsize=7.2)


fig, ax = plt.subplots(figsize=(17, 11))
ax.set_xlim(0, 200)
ax.set_ylim(-6, 122)
ax.set_aspect("equal")
ax.axis("off")
ax.text(100, 118, "KZF-803  WHAT THE BUTTONS DO", ha="center", fontsize=14, fontweight="bold")

lane(ax, 90, "REMOTE START   (fob: LOCK, then hold START 2 s)", [
    ("CHECK", "P/N, hood shut, no brake", 30, False),
    ("IG ON", "K2+K3 latch, ACC off", 24, False),
    ("GLOW", "wait for lamp out, max 15 s", 30, False),
    ("CRANK", "K4, max 4 s, 3 tries", 24, False),
    ("RUNNING", "15 min, doors stay locked", 32, True),
    ("OFF", "time out / STOP / hood", 26, False)], [
    "Fob LED: blinks while glowing, solid when running, 3 flashes = gave up.  Range: BLE long range, about 100 m.",
    "Brake pressed without the key in = someone else in the seat: engine off (only when stopped)."])

lane(ax, 50, "GETTING IN", [
    ("UNLOCK", "fob or old fob", 26, False),
    ("KEY IN, ON", "engine keeps running", 32, False),
    ("BRAKE", "key in = yours", 22, False),
    ("DRIVE", "box latch backs up the key", 34, True),
    ("PARK, KEY OUT", "engine off", 30, False)], [
    "Brake or shifter moved without the key in = not you: engine off.  A fob alone never hands over (push start off).",
    "With push start on later: fob within 1.5 m (UWB) + brake also hands over."])

lane(ax, 10, "PUSH TO START   (later: off for now, see README)", [
    ("BRAKE + PRESS", "in P, fob inside", 34, False),
    ("GLOW", "lamp out", 20, False),
    ("CRANK", "until running", 24, False),
    ("RUN", "latched IG", 18, True),
    ("STOP", "press when stopped", 28, False)], [
    "No brake: each press steps ACC -> IG ON -> OFF.  On the move a press does nothing; hold 3 s = emergency off.",
    "Stall at the lights: ignition stays on (gauges, brake lights), brake + press to restart."])

ax.add_patch(Rectangle((148, -5), 50, 9, ec=K, fc="white", lw=1.6))
ax.text(150, 1.6, "JUNKR KEY  KZF-803  rev 0", fontsize=8.6, fontweight="bold", va="center")
ax.text(150, -2.4, "Logic: src/fob/start_logic.h (24 host tests)", fontsize=6.6, va="center")
fig.savefig(os.path.join(HERE, "KZF-803_sequences.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-803_sequences.pdf"), bbox_inches="tight", facecolor="white")
