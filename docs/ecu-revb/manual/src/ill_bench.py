"""Tools, bench test hook-ups, and the how-it-works pictures."""
import math

import pcbgeo
from svg import MED, THIN, THK, XTHK, Svg
from ill_solder import FR4, SOLDER, _iron_tip, solder_wire

G = pcbgeo.load()


# ------------------------------------------------------------ tool drawings
def t_station(s, x, y):
    s.rect(x, y + 10, 22, 12, sw=MED, fill="#fff", r=1.2)
    s.rect(x + 2.5, y + 12.5, 9, 5, sw=MED, fill="#fff")
    s.text(x + 7, y + 16.4, "350°", size=2.6, anchor="middle", weight="bold")
    s.circle(x + 16.5, y + 15, 2.6, sw=MED)
    s.line(x + 16.5, y + 15, x + 17.8, y + 13.2, sw=MED)
    # stand + iron
    s.rect(x + 26, y + 19, 12, 3, sw=MED, fill="#fff", r=0.6)
    s.path("M%s,%s l3,-10 l4,0 l3,10" % (x + 27, y + 19), sw=MED)
    for i in range(4):
        s.ellipse(x + 32, y + 17 - i * 2.4, 3.2 - i * 0.3, 0.9, sw=THIN)
    _iron_tip(s, x + 30, y + 2, 115 - 180 + 180 - 75 + 75 - 115 + 60, L=17)
    s.path("M%s,%s q-6,6 -14,3" % (x + 22, y + 20), sw=THIN)


def t_solder(s, x, y):
    s.ellipse(x + 10, y + 6, 8, 3, sw=MED, fill="#fff")
    s.rect(x + 2, y + 6, 16, 12, sw=0, fill="#fff")
    s.line(x + 2, y + 6, x + 2, y + 18, sw=MED)
    s.line(x + 18, y + 6, x + 18, y + 18, sw=MED)
    s.path("M%s,%s a8,3 0 0 0 16,0" % (x + 2, y + 18), sw=MED)
    for i in range(5):
        s.path("M%s,%s a8,3 0 0 0 16,0" % (x + 2, y + 8 + i * 2), sw=THIN)
    s.ellipse(x + 10, y + 6, 2.2, 0.8, sw=MED, fill="#000")
    s.path("M%s,%s q6,0 10,-6 t8,-2" % (x + 18, y + 9), sw=MED)


def t_fluxpen(s, x, y):
    s.poly([(x, y + 14), (x + 26, y + 6), (x + 27.5, y + 10), (x + 1.5, y + 18)], sw=MED, fill="#fff")
    s.poly([(x + 26, y + 6), (x + 31, y + 5.2), (x + 31.5, y + 6.8), (x + 27.5, y + 10)], sw=MED, fill="url(#hatchw)")
    s.text(x + 13, y + 13.6, "FLUX", size=2.0, anchor="middle", weight="bold", rot=-17)


def t_wick(s, x, y):
    s.circle(x + 10, y + 10, 8, sw=MED, fill="#fff")
    s.circle(x + 10, y + 10, 3, sw=MED, fill="#fff")
    s.rect(x + 14, y + 2.5, 18, 2.6, sw=MED, fill="url(#hatchx)")


def t_tweezers(s, x, y):
    s.path("M%s,%s L%s,%s L%s,%s" % (x, y + 4, x + 30, y + 9.5, x + 31, y + 10), sw=MED)
    s.path("M%s,%s L%s,%s L%s,%s" % (x, y + 15, x + 30, y + 10.5, x + 31, y + 10), sw=MED)
    s.path("M%s,%s Q%s,%s %s,%s" % (x, y + 4, x - 3, y + 9.5, x, y + 15), sw=MED)


def t_cutter(s, x, y):
    s.poly([(x + 22, y + 9), (x + 33, y + 7), (x + 22, y + 12)], sw=MED, fill="#fff")
    s.poly([(x + 22, y + 12), (x + 33, y + 13), (x + 22, y + 9)], sw=MED, fill="#fff")
    s.circle(x + 22, y + 10.5, 1.3, sw=MED, fill="#fff")
    s.path("M%s,%s Q%s,%s %s,%s" % (x + 21, y + 9.6, x + 10, y + 4, x, y + 3), sw=XTHK)
    s.path("M%s,%s Q%s,%s %s,%s" % (x + 21, y + 11.4, x + 10, y + 17, x, y + 18), sw=XTHK)


def t_stripper(s, x, y):
    s.poly([(x, y + 5), (x + 24, y + 7), (x + 32, y + 7), (x + 32, y + 10), (x, y + 9)], sw=MED, fill="#fff")
    s.poly([(x, y + 12), (x + 24, y + 11), (x + 32, y + 11), (x + 32, y + 14), (x, y + 16)], sw=MED, fill="#fff")
    for i in range(4):
        s.circle(x + 25 + i * 1.8, y + 10.5, 0.5 + i * 0.12, sw=THIN)
    s.text(x + 12, y + 21.5, "22 / 18 AWG", size=1.9, anchor="middle")


def t_crimper(s, x, y):
    s.rect(x + 20, y + 5, 12, 11, sw=MED, fill="#fff", r=1)
    for i in range(3):
        s.path("M%s,%s q1,1.6 2,0 q1,1.6 2,0" % (x + 21.5, y + 8 + i * 3), sw=THIN)
    s.path("M%s,%s L%s,%s" % (x + 20, y + 7, x, y + 2), sw=XTHK)
    s.path("M%s,%s L%s,%s" % (x + 20, y + 14, x, y + 19), sw=XTHK)
    s.path("M%s,%s l-2,4" % (x + 10, y + 5), sw=THIN)
    s.text(x + 26, y + 21.5, "open barrel", size=1.9, anchor="middle")


def t_meter(s, x, y):
    s.rect(x + 6, y, 18, 24, sw=MED, fill="#fff", r=2)
    s.rect(x + 8.5, y + 2.5, 13, 6, sw=MED, fill="#fff")
    s.text(x + 15, y + 7.2, "12.6", size=3.0, anchor="middle", weight="bold")
    s.circle(x + 15, y + 15, 4, sw=MED)
    s.line(x + 15, y + 15, x + 12.5, y + 12.2, sw=MED)
    for i, px in enumerate((x + 10, x + 20)):
        s.circle(px, y + 21.5, 1, sw=MED, fill="#000" if i == 0 else "#fff")
    s.path("M%s,%s q-6,4 -8,-6" % (x + 10, y + 22), sw=MED)
    s.path("M%s,%s q6,4 8,-6" % (x + 20, y + 22), sw=MED)


def t_psu(s, x, y):
    s.rect(x, y + 3, 34, 19, sw=MED, fill="#fff", r=1.2)
    s.rect(x + 2.5, y + 5.5, 12, 5.5, sw=MED, fill="#fff")
    s.rect(x + 18, y + 5.5, 12, 5.5, sw=MED, fill="#fff")
    s.text(x + 8.5, y + 9.8, "12.0V", size=2.4, anchor="middle", weight="bold")
    s.text(x + 24, y + 9.8, "0.10A", size=2.4, anchor="middle", weight="bold")
    s.circle(x + 8.5, y + 15.5, 2.3, sw=MED)
    s.circle(x + 24, y + 15.5, 2.3, sw=MED)
    s.circle(x + 31, y + 19, 1, sw=MED, fill="#fff")
    s.circle(x + 3, y + 19, 1, sw=MED, fill="#000")
    s.text(x + 24, y + 21.2, "LIMIT", size=1.4, anchor="middle")


def t_ipa(s, x, y):
    s.rect(x + 2, y + 6, 11, 16, sw=MED, fill="#fff", r=1.4)
    s.rect(x + 5, y + 2.5, 5, 3.5, sw=MED, fill="#fff")
    s.text(x + 7.5, y + 15, "IPA\n99%", size=2.0, anchor="middle", weight="bold")
    # brush
    s.rect(x + 18, y + 4, 3, 13, sw=MED, fill="#fff")
    s.rect(x + 17.5, y + 17, 4, 2, sw=MED, fill="url(#hatchx)")
    for i in range(6):
        s.line(x + 17.8 + i * 0.7, y + 19, x + 17.4 + i * 0.8, y + 23, sw=THIN)


def t_kapton(s, x, y):
    s.circle(x + 10, y + 12, 8.5, sw=MED, fill="#fff")
    s.circle(x + 10, y + 12, 5, sw=MED, fill="url(#hatchw)")
    s.path("M%s,%s l14,-3 l1,4 l-14,3 z" % (x + 17, y + 13), sw=MED, fill="#fff")
    s.text(x + 30, y + 7, "Kapton", size=1.9, anchor="middle")


def t_holder(s, x, y):
    s.rect(x, y + 18, 32, 4, sw=MED, fill="#fff", r=0.8)
    s.line(x + 6, y + 18, x + 6, y + 6, sw=MED)
    s.line(x + 26, y + 18, x + 26, y + 6, sw=MED)
    s.rect(x + 3, y + 3, 6, 4, sw=MED, fill="#fff")
    s.rect(x + 23, y + 3, 6, 4, sw=MED, fill="#fff")
    s.rect(x + 8, y + 4.2, 16, 1.6, sw=MED, fill="url(#hatchw)")


def t_glasses(s, x, y):
    s.path("M%s,%s q7,-4 14,0 q-1,7 -7,7 q-6,0 -7,-7 z" % (x + 1, y + 8), sw=MED, fill="#fff")
    s.path("M%s,%s q7,-4 14,0 q-1,7 -7,7 q-6,0 -7,-7 z" % (x + 18, y + 8), sw=MED, fill="#fff")
    s.path("M%s,%s q1.5,-1.5 3,0" % (x + 15, y + 8), sw=MED)
    s.line(x + 1, y + 8, x - 1, y + 5, sw=MED)
    s.line(x + 32, y + 8, x + 34, y + 5, sw=MED)


def t_fan(s, x, y):
    s.rect(x + 4, y + 1, 22, 20, sw=MED, fill="#fff", r=1.5)
    s.circle(x + 15, y + 11, 8, sw=MED)
    for a in range(0, 360, 60):
        r = math.radians(a)
        s.path("M%s,%s q%s,%s %s,%s" % (x + 15, y + 11, 4 * math.cos(r + 0.6), 4 * math.sin(r + 0.6),
                                        7 * math.cos(r), 7 * math.sin(r)), sw=THIN)
    s.rect(x + 8, y + 21, 14, 2, sw=MED, fill="#fff")


def t_brass(s, x, y):
    s.rect(x + 2, y + 12, 24, 9, sw=MED, fill="#fff", r=2)
    for i in range(8):
        s.path("M%s,%s q2,-5 4,0" % (x + 4 + i * 2.6, y + 13 + (i % 2)), sw=THIN)


def t_heatshrink(s, x, y):
    for i, (L, d) in enumerate(((26, 2.4), (22, 3.2), (18, 4.2))):
        s.rect(x + 2, y + 4 + i * 6, L, d, sw=MED, fill="#fff", r=d / 2)
    s.text(x + 30, y + 21, "heat-shrink\n+ braided sleeve", size=1.8, anchor="end")


def fig_tools_plate():
    W, H = 180, 210
    s = Svg(W, H)
    tools = [
        (t_station, "SOLDERING STATION", "temperature-controlled, 60 W+,\nwith stand (not a plug-in iron)"),
        (t_solder, "SOLDER", "0.8 mm and 1.0 mm, rosin core.\n63/37 leaded is easiest to learn"),
        (t_fluxpen, "FLUX PEN / PASTE", "no-clean or rosin.\nFlux is the secret ingredient"),
        (t_wick, "DESOLDER WICK", "2.0-2.5 mm wide,\nflux-filled"),
        (t_tweezers, "TWEEZERS", "straight, fine tips\n(hold U1, place parts)"),
        (t_cutter, "FLUSH CUTTERS", "small, flat-faced:\ntrim leads and wire"),
        (t_stripper, "WIRE STRIPPER", "gauge-hole or self-adjusting,\n22 and 18 AWG"),
        (t_crimper, "CRIMPER", "open-barrel (F-type) ratchet\nor plier, fine nests"),
        (t_meter, "MULTIMETER", "with beep (continuity),\ndiode and DC volts"),
        (t_psu, "BENCH SUPPLY", "0-15 V+, adjustable\nCURRENT LIMIT (required)"),
        (t_ipa, "IPA + BRUSH", "99 % isopropyl alcohol,\nstiff acid/ESD brush"),
        (t_kapton, "KAPTON TAPE", "heat-proof polyimide,\n25-50 mm wide"),
        (t_holder, "PCB HOLDER", "holds the board solder\nside up, hands free"),
        (t_glasses, "SAFETY GLASSES", "always, when trimming\nleads or cutting wire"),
        (t_fan, "FUME FAN", "carbon filter fan or\nan open window + fan"),
        (t_brass, "BRASS TIP CLEANER", "brass curls, not a wet\nsponge (gentler on tips)"),
        (t_heatshrink, "SLEEVE / SHRINK", "for tails and the\nRUN switch lead"),
    ]
    cw, ch = 45, 41.6
    for i, (fn, name, note) in enumerate(tools):
        col, row = i % 4, i // 4
        x0, y0 = col * cw, row * ch
        s.rect(x0 + 0.5, y0 + 0.5, cw - 1, ch - 1, sw=THIN)
        fn(s, x0 + 6, y0 + 5)
        s.bubble(x0 + 4.2, y0 + 4.2, i + 1, r=2.4)
        s.text(x0 + cw / 2, y0 + 32, name, size=2.25, anchor="middle", weight="bold")
        s.text(x0 + cw / 2, y0 + 35.4, note, size=1.85, anchor="middle")
    # last cell: extras list
    x0, y0 = 1 * cw, 4 * ch
    s.rect(x0 + 0.5, y0 + 0.5, cw * 3 - 1, ch - 1, sw=THIN)
    s.text(x0 + 4, y0 + 7, "ALSO HANDY", size=2.4, weight="bold")
    s.text(x0 + 4, y0 + 12, "- Magnifier or phone camera (inspect every joint)\n- Hot-air station (optional, makes U1 easy)\n- Paint pen / fine marker (mark cavity 1, label wires)\n- Masking tape, small rubber bands, blu-tack (hold parts)\n- Spare scrap board to practise on (you have 3 bare spares)\n- USB cable for the Nucleo, USB-serial adapter for the ATtiny",
           size=2.1)
    return s.svg()


def fig_workarea():
    W, H = 88, 66
    s = Svg(W, H)
    s.rect(2, 4, 84, 58, sw=MED, r=1.5)
    s.text(4, 9, "BENCH, FROM ABOVE", size=2.3, weight="bold")
    s.rect(30, 22, 30, 22, sw=THK, fill="url(#hatchw)")
    s.text(45, 48, "board in holder\nin front of you", size=1.9, anchor="middle")
    s.rect(66, 14, 16, 12, sw=MED, fill="#fff", r=1)
    s.text(74, 29, "station + stand\n(right hand side)", size=1.8, anchor="middle")
    s.rect(6, 14, 16, 14, sw=MED, fill="#fff", r=1)
    s.text(14, 31, "fume fan,\nblowing AWAY\nfrom you", size=1.8, anchor="middle")
    s.line(14, 21, 4, 21, sw=MED, arrow="end")
    s.rect(64, 40, 18, 12, sw=MED, fill="#fff", r=1)
    s.text(73, 55.5, "meter + supply", size=1.8, anchor="middle")
    s.rect(8, 44, 18, 12, sw=MED, fill="#fff", r=1)
    s.text(17, 59, "parts tray,\nlabelled", size=1.8, anchor="middle")
    s.text(45, 59.5, "YOU", size=2.2, anchor="middle", weight="bold")
    s.line(45, 56, 45, 51.5, sw=MED, arrow="end")
    return s.svg()


# ------------------------------------------------------------ bench test
def j1_mating(s, ox, oy, k=1.0, highlight=None, label_all=False):
    """J1 seen from outside the board edge (looking at the mating face).
    Viewer's right = board -x, so the E8 end is on the RIGHT."""
    d = G["J1"]
    xs = [p["xy"][0] for p in d["pads"] if p["num"]]
    xmin, xmax = min(xs), max(xs)
    W = (xmax - xmin + 8) * k
    s.rect(ox, oy, W, 18 * k, sw=THK, fill="#fff", r=1.2)
    PAD0 = {"E8": 0, "E6": 22, "E5": 38}
    NP = {"E8": 22, "E6": 16, "E5": 26}
    def plug_of(n):
        for pl in ("E5", "E6", "E8"):
            if PAD0[pl] < n <= PAD0[pl] + NP[pl]:
                return pl, n - PAD0[pl]
    groups = {}
    for p in d["pads"]:
        if not p["num"]:
            continue
        n = int(p["num"])
        pl, pin = plug_of(n)
        X = ox + (xmax - p["xy"][0] + 4) * k
        Y = oy + (6 if p["xy"][1] > 22 else 12) * k
        groups.setdefault(pl, []).append(X)
        big = None
        hl = highlight and (pl, pin) in highlight
        s.rect(X - 0.6 * k, Y - 1.4 * k, 1.2 * k, 2.8 * k, sw=THIN, fill="#000" if hl else "#fff")
        if hl:
            s.circle(X, Y, 2.4 * k, sw=THK)
            s.text(X, Y - 3.3 * k, "%s-%d\n%s" % (pl, pin, highlight[(pl, pin)]), size=2.2, anchor="middle",
                   weight="bold")
        if label_all:
            s.text(X, Y + 3.2 * k, str(pin), size=1.4, anchor="middle")
    for pl, xx in groups.items():
        s.rect(min(xx) - 2.2 * k, oy + 2.5 * k, max(xx) - min(xx) + 4.4 * k, 13 * k, sw=MED, r=0.8)
        s.text((min(xx) + max(xx)) / 2, oy + 18 * k + 3.6, pl, size=2.6, anchor="middle", weight="bold")
    return W


def fig_bench_power():
    W, H = 180, 92
    s = Svg(W, H)
    s.text(3, 5, "BENCH POWER LEAD: TWO SPARE BIG TERMINALS PUSHED ONTO J1", size=2.5, weight="bold")
    wj = j1_mating(s, 44, 22, k=1.0, highlight={})
    d = G["J1"]
    xs = [p["xy"][0] for p in d["pads"] if p["num"]]
    xmax = max(xs)
    def pos(n):
        p = [q for q in d["pads"] if q["num"] == str(n)][0]
        return 44 + (xmax - p["xy"][0] + 4), 22 + (6 if p["xy"][1] > 22 else 12)
    red = pos(12)          # E8-12 +B
    blk = pos(38 + 13)     # E5-13 E01
    for (X, Y), t in ((red, "E8-12  +B  (RED)"), (blk, "E5-13  E01 GROUND  (BLACK)")):
        s.circle(X, Y, 2.3, sw=THK)
        s.rect(X - 0.6, Y - 1.4, 1.2, 2.8, sw=0, fill="#000")
        s.leader(X, Y - 2.3, X, 14, dot=False)
        s.text(X, 12.5, t, size=2.2, anchor="middle", weight="bold")
    t_psu(s, 8, 56)
    s.text(25, 85, "12.0 V. Current limit 0.10 A for\nthe first power-up, 0.30 A later.", size=2.0, anchor="middle")
    s.path("M%s,%s C%s,%s %s,%s %s,%s" % (39, 75, 90, 82, red[0], 70, red[0], red[1] + 2.4), sw=XTHK)
    s.path("M%s,%s C%s,%s %s,%s %s,%s" % (11, 75, 30, 92, blk[0], 66, blk[0], blk[1] + 2.4), sw=MED, dash="2 0.8")
    s.text(60, 50, "J1 seen from OUTSIDE the board edge, board below, looking at\n"
                   "the pin tips: E8 on YOUR RIGHT, E5 on your left. E8-12 is the\n"
                   "right end of the LOWER row (next to the board), E5-13 the left\n"
                   "end of the UPPER row. Both are wide pins. Beep each terminal to\n"
                   "its tail pad once pushed on: red to E8 pad 12, black to E5 pad 13.", size=2.0)
    s.text(100, 75, "solid = red lead (+)\ndashed = black lead (-)", size=2.0)
    return s.svg()


def fig_meter():
    W, H = 180, 56
    s = Svg(W, H)
    s.text(3, 5, "FOUR METER SETTINGS USED IN THIS MANUAL", size=2.5, weight="bold")
    modes = [("BEEP", "continuity: a beep means\nthe two points are joined\n(under about 30 Ω)", "•))"),
             ("Ω", "resistance: read the number.\nCapacitors make it climb:\nwait 5 s", "Ω"),
             ("V⎓", "DC volts: black probe on\nground, red on the point.\nBoard powered", "V⎓"),
             ("▶|", "diode: checks a diode or\nprotection part. Reads\n0.2-0.7 V one way", "▶|")]
    for i, (t, n, sym) in enumerate(modes):
        x0 = 4 + i * 44
        s.circle(x0 + 11, 22, 9, sw=MED, fill="#fff")
        for k in range(8):
            a = math.radians(-90 + k * 45)
            s.line(x0 + 11 + 9 * math.cos(a), 22 + 9 * math.sin(a), x0 + 11 + 10.5 * math.cos(a),
                   22 + 10.5 * math.sin(a), sw=THIN)
        s.line(x0 + 11, 22, x0 + 11, 14.5, sw=THK)
        s.text(x0 + 11, 11.2, sym, size=2.6, anchor="middle", weight="bold")
        s.text(x0 + 24, 18, t, size=3.0, weight="bold")
        s.text(x0, 39, n, size=2.0)
    return s.svg()


def fig_updi():
    W, H = 180, 54
    s = Svg(W, H)
    s.text(3, 5, "FLASHING THE ATTINY (SerialUPDI): A PLAIN USB-SERIAL ADAPTER + ONE 4.7 kΩ RESISTOR", size=2.5,
           weight="bold")
    # adapter
    s.rect(6, 14, 34, 24, sw=MED, fill="#fff", r=1.5)
    s.rect(1, 21, 5, 8, sw=MED, fill="#fff")
    s.text(21, 19, "USB-SERIAL\n(3.3 V logic)", size=2.0, anchor="middle", weight="bold")
    for n, y in (("TX", 25), ("RX", 29), ("GND", 34)):
        s.text(37, y + 0.7, n, size=1.9, anchor="end")
        s.circle(40, y, 0.7, sw=MED, fill="#000")
    s.rect(140, 14, 10, 24, sw=MED, fill="#fff")
    for n, y in (("1  3V3 (leave open)", 19), ("2  UPDI", 25), ("3  GND", 34)):
        s.circle(145, y, 1, sw=MED, fill="#000")
        s.text(152, y + 0.7, n, size=2.0)
    s.text(145, 11, "J10 on the board", size=2.0, anchor="middle", weight="bold")
    s.line(40, 25, 64, 25, sw=MED)
    s.rect(64, 23.5, 14, 3, sw=MED, fill="#fff")
    s.text(71, 22, "4.7 kΩ", size=2.0, anchor="middle")
    s.line(78, 25, 144, 25, sw=MED)
    s.path("M40,29 L92,29 L92,25", sw=MED)
    s.circle(92, 25, 0.7, sw=0, fill="#000")
    s.text(92, 22, "UPDI", size=1.9, anchor="middle")
    s.line(40, 34, 144, 34, sw=MED)
    s.text(6, 44, "TX goes through the resistor and meets RX; that junction is the UPDI wire. Ground to ground.\nThe board is powered from the bench supply (the ATtiny runs on the Nucleo's 3.3 V), so pin 1 stays empty.",
           size=2.05)
    return s.svg()


def fig_run_lead():
    W, H = 88, 50
    s = Svg(W, H)
    s.text(3, 5, "RUN SWITCH LEAD (J9)", size=2.5, weight="bold")
    s.rect(8, 16, 10, 12, sw=MED, fill="#fff", r=0.8)
    s.rect(10, 13.8, 6, 2.2, sw=MED, fill="#fff")
    s.text(13, 33, "J9 plug\n43025-0200", size=1.9, anchor="middle")
    s.text(9.5, 22.5, "1", size=2.0)
    s.text(14.5, 22.5, "2", size=2.0)
    s.path("M11,28 L11,40 L46,40", sw=MED)
    s.path("M15,28 L15,36 L46,36", sw=MED)
    # toggle
    s.circle(48, 36, 1, sw=MED, fill="#fff")
    s.circle(48, 40, 1, sw=MED, fill="#fff")
    s.line(49, 40, 58, 33, sw=THK)
    s.circle(60, 40, 1, sw=MED, fill="#fff")
    s.path("M49,36 L60,36 L60,39", sw=MED, dash="1 0.6") if False else None
    s.rect(44, 30, 22, 14, sw=THIN, dash="1 0.7", r=1)
    s.text(55, 28.5, "dash toggle (SPST)", size=1.9, anchor="middle")
    s.text(22, 34.4, "pin 2 = VRUN (to the relay coils)", size=1.8)
    s.text(22, 45, "pin 1 = 12 V feed from the board", size=1.8)
    s.text(70, 37, "OFF =\nstock\nalways", size=2.0, weight="bold")
    return s.svg()


def fig_how_it_works():
    """Railway points analogy: the relay is a track switch that rests on the stock line."""
    W, H = 180, 70
    s = Svg(W, H)
    s.text(3, 5, "THINK OF EACH RELAY AS A RAILWAY SWITCH", size=2.6, weight="bold")
    def track(x0, y0, x1, y1, sw=MED, dash=None):
        s.line(x0, y0 - 1.1, x1, y1 - 1.1, sw=sw, dash=dash)
        s.line(x0, y0 + 1.1, x1, y1 + 1.1, sw=sw, dash=dash)
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L / 3)
        for i in range(n + 1):
            t = i / max(n, 1)
            xx, yy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            s.line(xx, yy - 2.2, xx, yy + 2.2, sw=THIN)
    for col, (title, state) in enumerate((("RELAY OFF (power off, fault, RUN off)", 0), ("RELAY ON (all three say yes)", 1))):
        ox = 4 + col * 90
        s.text(ox, 13, title, size=2.3, weight="bold")
        # valve station at left
        s.rect(ox, 30, 14, 10, sw=MED, fill="#fff")
        s.text(ox + 7, 36.4, "VALVE", size=2.0, anchor="middle", weight="bold")
        track(ox + 14, 35, ox + 34, 35, sw=THK)
        # branches
        track(ox + 34, 35, ox + 60, 24, sw=THK if state == 0 else THIN, dash=None if state == 0 else "1.2 1")
        track(ox + 34, 35, ox + 60, 46, sw=THK if state == 1 else THIN, dash=None if state == 1 else "1.2 1")
        s.rect(ox + 60, 19, 24, 10, sw=MED, fill="#000" if state == 0 else "#fff")
        s.text(ox + 72, 25.2, "STOCK ECU", size=2.0, anchor="middle", weight="bold", fill="#fff" if state == 0 else "#000")
        s.rect(ox + 60, 41, 24, 10, sw=MED, fill="#000" if state == 1 else "#fff")
        s.text(ox + 72, 47.2, "THIS BOARD", size=2.0, anchor="middle", weight="bold", fill="#fff" if state == 1 else "#000")
        s.circle(ox + 34, 35, 1.8, sw=MED, fill="#fff")
        s.text(ox + 34, 32, "points", size=1.8, anchor="middle")
    s.text(3, 60, "The switch is spring-loaded toward the stock ECU. It takes power to hold it the other way, and that power has to\npass the RUN switch, the main computer AND the watchdog chip. Lose any one (or all power) and the spring snaps it back.",
           size=2.15)
    return s.svg()


# ------------------------------------------------------------ in the truck
def fig_truck_connect():
    """What plugs into what in the truck (shadow mode). Schematic, not to scale: the truck's three plugs go
    into J1, the board's tails go into the stock ECU (which stays in), the RUN lead stays out, a laptop
    logs from J7 through a 3.3 V USB-serial adapter."""
    W, H = 180, 104
    s = Svg(W, H)
    rows = [("E5", 30), ("E6", 46), ("E8", 62)]
    # truck harness
    s.text(2, 8, "TRUCK HARNESS", size=2.6, weight="bold")
    s.text(2, 11.6, "nothing cut", size=2.1)
    for name, y in rows:
        for k in range(6):
            s.line(2, y - 3.5 + k * 1.4, 14, y - 3.5 + k * 1.4, sw=THIN)
        s.rect(14, y - 6, 16, 12, sw=MED, fill="#fff", r=0.8)
        s.text(22, y + 1.2, name, size=3.2, anchor="middle", weight="bold")
        s.line(30, y, 47.5, y, sw=THK, arrow="end")
    s.bubble(38.5, 22, 2)
    s.text(38.5, 17.2, "into J1", size=2.1, anchor="middle")
    # JUNKR board
    s.rect(48, 14, 66, 62, sw=THK, fill="#fff", r=1.2)
    s.text(81, 20.5, "JUNKR BOARD", size=2.8, anchor="middle", weight="bold")
    s.text(81, 24, "in its tray, beside the stock ECU", size=2.0, anchor="middle")
    s.rect(48, 23.5, 5, 45, sw=MED, fill="#000")
    s.text(50.5, 74, "J1", size=2.4, anchor="middle", weight="bold")
    for name, y in rows:
        s.text(56, y + 1, name, size=2.0)
        s.path("M61,%s L104,%s" % (y, y), sw=THIN, dash="1.2 0.8")
    s.text(81, 37.8, "straight through", size=1.9, anchor="middle", italic=True)
    s.rect(64, 49, 34, 10, sw=MED, fill="#fff", r=0.6)
    s.text(81, 53, "K1, K2 relays on E5-11, E5-12", size=1.9, anchor="middle")
    s.text(81, 56.8, "off = stock ECU drives", size=1.9, anchor="middle", weight="bold")
    for name, y in rows:
        s.rect(104, y - 2.4, 10, 4.8, sw=MED, fill="#fff")
    s.text(109, 70.5, "J2 J3 J4\ntail pads", size=1.9, anchor="middle")
    # tails
    for name, y in rows:
        s.path("M114,%s C124,%s 126,%s 134,%s" % (y - 1, y - 1, y - 1, y - 1), sw=MED)
        s.path("M114,%s C124,%s 126,%s 134,%s" % (y + 1, y + 1, y + 1, y + 1), sw=MED)
        s.rect(134, y - 5, 12, 10, sw=MED, fill="#fff", r=0.8)
        s.text(140, y + 1, name, size=2.6, anchor="middle", weight="bold")
    s.text(124, 18, "TAILS", size=2.4, anchor="middle", weight="bold")
    s.bubble(124, 24, 3)
    # stock ECU
    s.rect(148, 14, 30, 62, sw=THK, fill="#fff", r=1.2)
    s.text(163, 20.5, "STOCK ECU", size=2.8, anchor="middle", weight="bold")
    s.text(163, 24, "stays in, always", size=2.0, anchor="middle")
    for name, y in rows:
        s.rect(146, y - 5.5, 3.2, 11, sw=MED, fill="#000")
    s.bubble(163, 34, 1)
    s.text(163, 40, "unplug the\ntruck's plugs\nfrom here", size=1.9, anchor="middle")
    # J9 RUN, J7 log
    s.rect(64, 76, 8, 4, sw=MED, fill="#fff")
    s.text(70, 85, "J9", size=2.2, weight="bold")
    s.path("M68,80 L68,94", sw=MED, dash="1.4 1")
    s.rect(58, 94, 20, 8, sw=MED, dash="1.4 1", r=0.8)
    s.text(68, 99, "RUN switch", size=2.1, anchor="middle")
    s.text(80, 97.5, "leave unplugged\nuntil the takeover page", size=1.9)
    s.rect(96, 76, 12, 4, sw=MED, fill="#fff")
    s.text(98, 85, "J7", size=2.2, anchor="end", weight="bold")
    s.path("M102,80 L102,88 L120,88", sw=MED)
    s.rect(120, 85, 16, 6, sw=MED, fill="#fff", r=0.6)
    s.text(128, 89, "USB-serial", size=1.9, anchor="middle")
    s.line(136, 88, 146, 88, sw=MED)
    s.rect(146, 82, 22, 12, sw=MED, fill="#fff", r=0.8)
    s.rect(144, 94, 26, 1.6, sw=MED, fill="#fff", r=0.6)
    s.text(157, 89.5, "laptop", size=2.2, anchor="middle")
    s.bubble(113, 95, 4)
    s.text(116, 96, "logs", size=2.0)
    return s.svg()


def fig_j7_log():
    """J7 seen from above (board coordinates from the KiCad file: pins 1-6 on the row nearer the harness
    edge, pin 1 at the left), and the three wires to a 3.3 V USB-serial adapter."""
    W, H = 88, 46
    s = Svg(W, H)
    s.text(2, 5, "J7 FROM ABOVE: 3 WIRES TO THE ADAPTER", size=2.3, weight="bold")
    s.line(2, 9, 46, 9, sw=MED, dash="2 1")
    s.text(24, 7.6, "harness edge of the board", size=1.8, anchor="middle")
    x0, y0, p = 6, 14, 6.0
    s.rect(x0 - 3, y0 - 3, 6 * p, 2 * p, sw=MED, fill="#fff", r=0.8)
    pads = {n: (x0 + (n - 1) * p, y0) if n <= 6 else (x0 + (n - 7) * p, y0 + p) for n in range(1, 13)}
    use = {4: "GND", 9: "TX", 10: "RX"}
    for n, (x, y) in pads.items():
        s.rect(x - 1.7, y - 1.7, 3.4, 3.4, sw=THIN, fill="#000" if n in use else "#fff", r=0.4)
        s.text(x, y + 0.7, str(n), size=1.6, anchor="middle", fill="#fff" if n in use else "#000")
    # wires
    s.path("M%s,%s L%s,30 L52,30" % (pads[9][0], pads[9][1] + 1.7, pads[9][0]), sw=MED)
    s.path("M%s,%s L%s,34 L52,34" % (pads[10][0], pads[10][1] + 1.7, pads[10][0]), sw=MED)
    s.path("M%s,%s L%s,11.5 L44,11.5 L44,38 L52,38" % (pads[4][0], pads[4][1] - 1.7, pads[4][0]), sw=MED)
    s.rect(52, 27, 22, 14, sw=MED, fill="#fff", r=0.8)
    s.text(55, 31, "RX", size=2.0)
    s.text(55, 35, "TX", size=2.0)
    s.text(55, 39, "GND", size=2.0)
    s.text(63, 25, "adapter, 3.3 V", size=1.9, anchor="middle")
    s.line(74, 34, 82, 34, sw=MED)
    s.text(84, 35, "USB", size=1.9)
    s.text(2, 44.5, "pin 9 = board sends the log, pin 10 = board reads t / s, pin 4 = ground", size=1.8)
    return s.svg()
