"""KZF-804: installing the cheap Bluetooth start box (black and white).

Everything is around the steering column (RHD: right side of the dash).
Pins from EWD269F RHD: ignition switch I19 p. 354/444, combination meter
C11-C14 p. 504-506, door lock p. 469.

    python3 kzf804.py  ->  KZF-804_install.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))

fig, ax = plt.subplots(figsize=(17, 12))
ax.set_xlim(0, 200)
ax.set_ylim(-18, 128)
ax.set_aspect("equal")
ax.axis("off")
ax.text(100, 124, "KZF-804  INSTALLING THE START BOX", ha="center", fontsize=14, fontweight="bold")
ax.text(100, 119.5, "1 plug, 7 clip-on taps, 1 ground, 1 new hood switch, 1 immobiliser loop.  Nothing cut.  All at the steering column.",
        ha="center", fontsize=9.2)


def part(x, y, w, h, title, sub="", lw=1.8, fs=9.4):
    ax.add_patch(Rectangle((x, y), w, h, ec=K, fc="white", lw=lw))
    ax.text(x + w / 2, y + h - 3.0, title, ha="center", va="center", fontsize=fs, fontweight="bold")
    if sub:
        ax.text(x + w / 2, y + h - 6.4, sub, ha="center", va="center", fontsize=7.0)


def tag(x, y, n, kind):
    """Numbered connection marker. kind: PLUG (square), TAP (circle), RING (triangle), NEW (diamond)."""
    if kind == "PLUG":
        ax.add_patch(Rectangle((x - 2, y - 2), 4, 4, ec=K, fc=K, lw=1))
    elif kind == "TAP":
        ax.add_patch(Circle((x, y), 2.1, ec=K, fc=K, lw=1))
    elif kind == "RING":
        ax.add_patch(Polygon([(x - 2.3, y - 2), (x + 2.3, y - 2), (x, y + 2.2)], closed=True, ec=K, fc=K))
    else:
        ax.add_patch(Polygon([(x, y - 2.4), (x + 2.4, y), (x, y + 2.4), (x - 2.4, y)], closed=True, ec=K, fc=K))
    ax.text(x, y - 0.1, str(n), ha="center", va="center", fontsize=7.5, color="white", fontweight="bold")


def run(pts, lw=1.4, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=K, lw=lw, ls=ls, solid_capstyle="round")


# ---- the start box, centre ------------------------------------------------
bx, by, bw, bh = 78, 40, 44, 34
ax.add_patch(FancyBboxPatch((bx, by), bw, bh, boxstyle="round,pad=0,rounding_size=2", ec=K, fc="white", lw=2.6))
ax.text(bx + bw / 2, by + bh - 3.5, "START BOX", ha="center", fontsize=11, fontweight="bold")
ax.text(bx + bw / 2, by + bh - 7.2, "under the column, zip-tied", ha="center", fontsize=7.2)
inner = [("XIAO nRF52840", "Bluetooth + logic"), ("2x latching 30A", "IG1, IG2 (+2 DRV8871)"),
         ("3x 30A relays", "ACC, ST, ST cut"), ("K6 small relay", "immobiliser loop"), ("2x 25A fuses", "= kill switch"),
         ("speed gate", "CD4538 + CD4081")]
for i, (a, b) in enumerate(inner):
    yy = by + bh - 11 - i * 3.9
    ax.text(bx + 3, yy, a, fontsize=7.4, fontweight="bold", va="center")
    ax.text(bx + 24, yy, b, fontsize=6.8, va="center")

# ---- 1: ignition switch Y-harness (left top) -------------------------------
part(8, 86, 40, 22, "IGNITION SWITCH", "behind the lower column cover")
ax.text(28, 93.6, "unplug, fit Y-harness, replug", ha="center", fontsize=7.0)
ax.text(28, 90.4, "AM1 AM2 ACC IG1 IG2 ST2", ha="center", fontsize=6.8)
tag(48, 97, 1, "PLUG")
run([(50, 97), (64, 97), (64, 70), (bx, 70)], lw=3.0)
ax.text(66, 84, "6 wires\n2.0 mm2", fontsize=6.8)
# 2: key-in switch
tag(28, 83, 2, "TAP")
ax.text(31, 83, "key-in switch (U1)", fontsize=7.2, va="center")
run([(28, 81), (28, 66), (bx, 66)])

# ---- cluster (top right) --------------------------------------------------
part(118, 86, 74, 26, "BACK OF THE GAUGE CLUSTER", "plugs C11-C14, pull the cluster 4 screws")
sig = [(3, "C13-15", "TACH", "engine running"), (4, "C13-11", "CHARGE lamp", "engine running (2nd)"),
       (5, "C14-12", "GLOW lamp", "wait before crank"), (6, "C12-1", "SPEED (V-W)", "never-stall gate"),
       (7, "C12-8", "BRAKE lamp (R-W)", "hand brake on")]
for i, (n, pin, name, use) in enumerate(sig):
    yy = 101 - i * 3.3
    tag(122, yy, n, "TAP")
    ax.text(125.5, yy, f"{pin:<7}{name:<17}{use}", va="center", fontsize=6.7)
run([(118, 92), (bx + bw - 6, 92), (bx + bw - 6, by + bh)], lw=1.4)
ax.text(bx + bw - 4, 82, "5 thin wires", fontsize=6.8)

# ---- brake pedal switch ---------------------------------------------------
part(150, 50, 42, 16, "BRAKE PEDAL SWITCH", "top of the pedal arm")
tag(150, 58, 8, "TAP")
ax.text(153.5, 54.5, "+12 V when pressed", fontsize=6.8)
run([(148, 58), (bx + bw, 58)])

# ---- immobiliser bypass loop (if the truck has the transponder immobiliser) ------
part(150, 68, 42, 15, "KEY CYLINDER RING", "immobiliser coil (EWD p. 389)")
ax.text(171, 73.2, "spare chip in a 10-turn wire loop", ha="center", fontsize=6.6)
ax.text(171, 70.4, "taped over the ring; K6 closes it", ha="center", fontsize=6.6)
tag(150, 76, 13, "NEW")
run([(147.6, 76), (bx + bw, 72)])

# ---- ground ---------------------------------------------------------------
part(150, 26, 42, 14, "GROUND", "dash frame bolt")
tag(150, 33, 9, "RING")
run([(148, 33), (bx + bw - 10, 33), (bx + bw - 10, by)])

# ---- hood switch ------------------------------------------------------------
part(8, 40, 46, 20, "HOOD PIN SWITCH (new)", "on the radiator support")
ax.text(31, 47.5, "1 wire through the firewall grommet", ha="center", fontsize=6.8)
ax.text(31, 44.4, "hood open = no remote start", ha="center", fontsize=6.8)
tag(54, 50, 10, "NEW")
run([(56.5, 50), (bx, 50)])

# ---- fob B door locks (dashed, optional) -------------------------------------
part(8, 12, 46, 20, "DOOR LOCKS (fob B only)", "driver's door switch wires", lw=1.4)
ax.text(31, 18.5, "L-W lock, L-Y unlock", ha="center", fontsize=6.8)
tag(54, 22, 11, "TAP")
tag(54, 16, 12, "TAP")
run([(56, 22), (90, 22), (90, by)], ls=(0, (4, 2)))
run([(56, 16), (94, 16), (94, by)], ls=(0, (4, 2)))

# ---- legend -----------------------------------------------------------------
lx, ly = 112, 6
ax.add_patch(Rectangle((lx - 2, -16), 90, 26, ec=K, fc="white", lw=1.4))
ax.text(lx, ly + 1, "CONNECTION TYPES", fontsize=8.6, fontweight="bold")
tag(lx + 2, ly - 4, "", "PLUG"); ax.text(lx + 6, ly - 4, "PLUG: unplug, Y-harness in, replug", fontsize=7.2, va="center")
tag(lx + 2, ly - 8.5, "", "TAP"); ax.text(lx + 6, ly - 8.5, "CLIP-ON TAP (Posi-Tap): pierces, no cut", fontsize=7.2, va="center")
tag(lx + 2, ly - 13, "", "RING"); ax.text(lx + 6, ly - 13, "RING terminal on a bolt", fontsize=7.2, va="center")
tag(lx + 52, ly - 13, "", "NEW"); ax.text(lx + 56, ly - 13, "NEW part", fontsize=7.2, va="center")
ax.text(4, -6, "Verify each cluster pin with a meter first: key ON, engine off, then running (lamps go out).",
        fontsize=7.4)
ax.text(4, -10, "JUNKR KEY  KZF-804  rev 0   Bluetooth-only build (XIAO nRF52840)", fontsize=8.4, fontweight="bold")
fig.savefig(os.path.join(HERE, "KZF-804_install.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-804_install.pdf"), bbox_inches="tight", facecolor="white")
