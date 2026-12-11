"""KZF-802: how the start box wires into the truck (black and white).

Pins and colours from EWD269F (RHD): ignition switch I19 printed p. 354 / 444,
pre-heating timer p. 367, door lock control p. 469, ECU E8 from
hardware/ecu_interposer/pinout_kzj95_at.csv.

    python3 kzf802.py  ->  KZF-802_truck_wiring.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

plt.rcParams["font.family"] = "DejaVu Sans Mono"
K = "black"
HERE = os.path.dirname(os.path.abspath(__file__))


def wire(ax, pts, lw=1.5, ls="-"):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=K, lw=lw, ls=ls, solid_capstyle="round")


def dot(ax, x, y, r=0.55):
    ax.add_patch(Circle((x, y), r, color=K, zorder=4))


def contact(ax, x, y, closed=False, w=5):
    ax.add_patch(Circle((x, y), 0.5, ec=K, fc="white", lw=1.3, zorder=3))
    ax.add_patch(Circle((x + w, y), 0.5, ec=K, fc="white", lw=1.3, zorder=3))
    wire(ax, [(x, y), (x + w, y + (0.2 if closed else 2.4))], lw=2.0)


def relay(ax, x, y, name, sub, latching=False, nc=False):
    """Contact from x to x+5 at height y, coil box above, label above that."""
    contact(ax, x, y, closed=nc)
    ax.add_patch(Rectangle((x + 0.8, y + 3.0), 3.4, 2.6, ec=K, fc="black" if latching else "white", lw=1.3))
    wire(ax, [(x + 2.5, y + 3.0), (x + 2.5, y + 0.6)], lw=0.9, ls=(0, (2, 1.5)))
    ax.text(x + 6.5, y + 5.0, name, ha="left", fontsize=8.4, fontweight="bold")
    ax.text(x + 6.5, y + 2.2, sub, ha="left", fontsize=6.8)


fig, ax = plt.subplots(figsize=(17, 14))
ax.set_xlim(0, 200)
ax.set_ylim(-40, 140)
ax.set_aspect("equal")
ax.axis("off")
ax.text(100, 136, "KZF-802  START BOX IN THE TRUCK", ha="center", fontsize=14, fontweight="bold")
ax.text(100, 131.6, "zero cut: Y-harness at the ignition switch plug, sense tap at ECU plug E8, "
        "two wires to the door lock relay (fob B only)", ha="center", fontsize=8.6)

# ---- ignition switch ------------------------------------------------------
rows = {"AM1": 112, "ACC": 98, "IG1": 82, "AM2": 70, "IG2": 58, "ST2": 40}
ax.add_patch(Rectangle((4, 34), 30, 92, ec=K, fc="white", lw=2.2))
ax.text(19, 122, "I19 IGNITION SW", ha="center", fontsize=9.5, fontweight="bold")
ax.text(19, 118.6, "(key, stays working)", ha="center", fontsize=7.4)
pins = {"AM1": ("2", "W-L"), "ACC": ("3", "L-R"), "IG1": ("4", "B-Y"),
        "AM2": ("7", "W-R"), "IG2": ("6", "B-R"), "ST2": ("8", "B-W")}
for k, y in rows.items():
    p, col = pins[k]
    ax.text(31.5, y + 0.9, f"{k} {p}", ha="right", fontsize=7.6)
    ax.text(39, y + 0.9, col, ha="center", fontsize=6.8)
wire(ax, [(10, 112), (34, 112)], lw=1.2)
wire(ax, [(10, 112), (10, 82)], lw=1.2)
wire(ax, [(10, 70), (34, 70)], lw=1.2)
wire(ax, [(10, 70), (10, 40)], lw=1.2)
for y in (98, 82, 58, 40):
    contact(ax, 10, y, w=12)
    wire(ax, [(22, y), (34, y)], lw=1.2)
ax.text(19, 30.5, "contacts shown at OFF", ha="center", fontsize=7.0)

# ---- Y-harness / start box power section ---------------------------------
ax.add_patch(Rectangle((44, 30), 62, 98, ec=K, fc="none", lw=1.6, ls=(0, (6, 3))))
ax.text(75, 124.5, "START BOX: power section (Y-harness)", ha="center", fontsize=9, fontweight="bold")
bus1, bus2 = 52, 58
wire(ax, [(34, 112), (bus1, 112), (bus1, 87)], lw=2.2)
dot(ax, bus1, 112)
wire(ax, [(34, 70), (bus2, 70), (bus2, 45)], lw=2.2)
dot(ax, bus2, 70)
ax.text(bus1 + 1.2, 114.5, "AM1 tap", fontsize=7)
ax.text(bus2 + 1.2, 72.5, "AM2 tap", fontsize=7)
for fx, fy in ((bus1, 104), (bus2, 63)):
    ax.add_patch(Rectangle((fx - 1.3, fy - 2.6), 2.6, 5.2, ec=K, fc="white", lw=1.4, zorder=5))
    ax.plot([fx, fx], [fy - 2.6, fy + 2.6], color=K, lw=1.0, zorder=6)
    ax.text(fx + 2.0, fy, "25A", fontsize=7.4, fontweight="bold", va="center")

outs = {"ACC": 98, "IG1": 82, "IG2": 58, "ST2": 40}
specs = {"ACC": ("K1 ACC", "plain 30A"), "IG1": ("K2 IG1", "LATCHING 30A"),
         "IG2": ("K3 IG2", "LATCHING 30A"), "ST2": ("K4 ST", "plain 30A")}
x_r = 66
for k, y in outs.items():
    bus = bus1 if k in ("ACC", "IG1") else bus2
    yb = y + 5
    wire(ax, [(bus, yb), (x_r, yb)])
    dot(ax, bus, yb)
    relay(ax, x_r, yb, *specs[k], latching=k in ("IG1", "IG2"))
    wire(ax, [(x_r + 5, yb), (98, yb), (98, y)])
    dot(ax, 98, y)
    if k != "ST2":
        wire(ax, [(34, y), (112, y)], lw=2.0)    # key output straight through to the harness
    ax.text(114, y, f"to harness {k}", va="center", fontsize=7.6)
# ST2: key goes through K5 (normally closed), K4 joins after it
wire(ax, [(34, 40), (74, 40)], lw=2.0)
contact(ax, 74, 40, closed=True)
ax.add_patch(Rectangle((74.8, 33.6), 3.4, 2.6, ec=K, fc="white", lw=1.3))
wire(ax, [(76.5, 36.2), (76.5, 39.4)], lw=0.9, ls=(0, (2, 1.5)))
ax.text(80.5, 34.0, "K5 ST CUT (NC)", fontsize=8.0, fontweight="bold")
wire(ax, [(79, 40), (112, 40)], lw=2.0)
ax.text(124, 30, "K5 energised = key cannot crank\n(no fob near). Box dead = stock.",
        fontsize=7.2, va="center")

# ---- logic section ---------------------------------------------------------
ax.add_patch(Rectangle((44, -30), 62, 50, ec=K, fc="white", lw=1.6))
ax.text(75, 15.5, "START BOX: logic", ha="center", fontsize=9, fontweight="bold")
ax.add_patch(Rectangle((48, -6), 22, 14, ec=K, fc="white", lw=1.6))
ax.text(59, 3.5, "DWM3001C", ha="center", fontsize=8.6, fontweight="bold")
ax.text(59, -0.5, "nRF52833 BLE", ha="center", fontsize=7)
ax.text(59, -3.5, "+ DW3110 UWB", ha="center", fontsize=7)
ax.add_patch(Rectangle((76, -6), 26, 14, ec=K, fc="white", lw=2.2))
ax.text(89, 3.5, "IG RESET GATE", ha="center", fontsize=8.2, fontweight="bold")
ax.text(89, -0.7, "no SP1 pulse 2 s", ha="center", fontsize=6.8)
ax.text(89, -3.6, "OR button held 3 s", ha="center", fontsize=6.8)
wire(ax, [(70, 1), (76, 1)])
ax.annotate("", (89, 30), (89, 8), arrowprops=dict(arrowstyle="-|>", color=K, lw=1.4))
ax.text(91, 22, "K2/K3 RESET only", fontsize=6.8)
ax.text(48, -18, "K2/K3 SET, K1, K4, K5, lock outputs:\nstraight from the MCU", fontsize=6.8)

# ---- sense inputs ----------------------------------------------------------
ins = [("E8-4  STP", "G-W", "brake pedal"),
       ("E8-22 NSW", "B-W", "P or N  [VERIFY level]"),
       ("E8-9  SP1", "V-W", "speed pulses"),
       ("E8-7  G-IND", "R", "glow lamp (low = lit)"),
       ("E8-14 IGSW", "B-O", "IG on (check)"),
       ("E8-18 TAC", "B", "tach: running (OR CHG)"),
       ("CHG", "Y", "alternator L: running"),
       ("hand brake", "", "required for remote"),
       ("U1 unlock warn", "", "key in cylinder"),
       ("hood pin", "add", "new switch, to GND"),
       ("E8-11 STA", "R", "starter watch")]
ax.text(150, 6, "INPUTS (sense, 10k + clamp each)", fontsize=8.6, fontweight="bold")
for i, (a, c, d) in enumerate(ins):
    y = 1.5 - i * 3.4
    wire(ax, [(106, 1), (110, 1), (110, y), (148, y)], lw=0.8)
    ax.text(150, y, f"{a:<15}{c:<5}{d}", va="center", fontsize=6.9)
ax.text(150, 1.5 - len(ins) * 3.4 - 0.5, "E8 = sense tap at the ECU (glovebox side)", fontsize=6.6, style="italic")

ax.text(150, 76, "OUTPUTS, FOB B ONLY", fontsize=8.6, fontweight="bold")
ax.text(150, 71.5, "I21-5B  LOCK    L-W   pull to GND 0.4 s", fontsize=6.9)
ax.text(150, 68.2, "I21-6B  UNLOCK  L-Y   pull to GND 0.4 s", fontsize=6.9)
ax.text(150, 64.9, "(same wires the door switch grounds)", fontsize=6.6, style="italic")

ax.text(150, 58, "IMMOBILISER BYPASS (if fitted, EWD p. 389)", fontsize=8.6, fontweight="bold")
contact(ax, 152, 50, closed=False)
ax.add_patch(Rectangle((152.8, 53.0), 3.4, 2.6, ec=K, fc="white", lw=1.3))
wire(ax, [(154.5, 53.0), (154.5, 50.6)], lw=0.9, ls=(0, (2, 1.5)))
ax.text(152, 46.6, "K6", fontsize=8, fontweight="bold")
for i in range(5):
    ax.add_patch(matplotlib.patches.Arc((161 + i * 1.6, 50), 1.6, 2.4, theta1=0, theta2=180, lw=1.0, color=K))
wire(ax, [(157, 50), (160.2, 50)], lw=1.0)
wire(ax, [(169, 50), (171, 50), (171, 46.5), (150.5, 46.5), (150.5, 50), (152, 50)], lw=1.0)
ax.add_patch(Rectangle((163, 52.4), 3.2, 1.4, ec=K, fc="black"))
ax.text(173, 52.5, "spare chip in a 10-turn loop", fontsize=6.8)
ax.text(173, 49.4, "over the key cylinder ring", fontsize=6.8)
ax.text(150, 43.0, "K6 closes only while the box starts the", fontsize=6.8)
ax.text(150, 40.0, "engine + 5 s; never with a key in.", fontsize=6.8)

ax.text(150, 122, "RULES IN HARDWARE", fontsize=8.6, fontweight="bold")
for i, t in enumerate(["Our relays sit in PARALLEL with the key.",
                       "IG1/IG2 relays latch: a reset or brown-out",
                       "  leaves the engine running.",
                       "The gate blocks IG-off while SP1 pulses,",
                       "  unless START/STOP is held 3 s.",
                       "Starter still goes through the neutral",
                       "  start switch: no crank unless P or N.",
                       "Only K5 is in series with the key, and",
                       "  it is normally closed.",
                       "Own 25 A fuses on both taps: pull them",
                       "  to kill the box completely."]):
    ax.text(150, 118 - i * 3.3, t, fontsize=7.0)

ax.add_patch(Rectangle((4, -32), 40, 10, ec=K, fc="white", lw=1.6))
ax.text(6, -25, "JUNKR KEY  KZF-802  rev 0", fontsize=8.6, fontweight="bold", va="center")
ax.text(6, -29, "Black coil = latching. [VERIFY] = bench check.", fontsize=6.6, va="center")
fig.savefig(os.path.join(HERE, "KZF-802_truck_wiring.png"), dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(os.path.join(HERE, "KZF-802_truck_wiring.pdf"), bbox_inches="tight", facecolor="white")
