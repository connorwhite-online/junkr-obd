"""Part identification and orientation illustrations."""
import math

from svg import MED, THIN, THK, XTHK, Svg
from ill_solder import FR4, SOLDER, _iron_tip


# ------------------------------------------------------------ part drawings
def to220(s, x, y, k=1.0, label=None, mark=None, front=True):
    """TO-220 front view, (x,y) = top-left of tab. ~10 x 30."""
    def P(a, b):
        return x + a * k, y + b * k
    # tab with hole
    s.poly([P(0, 0), P(10, 0), P(10, 6.2), P(0, 6.2)], sw=MED, fill="#fff")
    s.circle(*P(5, 2.8), 1.8 * k, sw=MED)
    s.poly([P(0, 6.2), P(10, 6.2), P(10, 15.5), P(0, 15.5)], sw=MED, fill="#fff" if front else "url(#hatchx)")
    for i, a in enumerate((2.46, 5, 7.54)):
        s.poly([P(a - 0.45, 15.5), P(a + 0.45, 15.5), P(a + 0.45, 18), P(a + 0.3, 18.2), P(a + 0.3, 29),
                P(a - 0.3, 29), P(a - 0.3, 18.2), P(a - 0.45, 18)], sw=THIN * 1.3, fill="#fff")
    if mark:
        s.text(*P(5, 10.4), mark, size=1.45 * k, anchor="middle", weight="bold")
    if label:
        s.text(*P(5, 12.8), label, size=1.2 * k, anchor="middle")


def radial_cap(s, x, y, d=8, h=11.5, k=1.0, lead=8):
    """Electrolytic, side view. (x,y) top-left of can."""
    W = d * k
    s.rect(x, y, W, h * k, sw=MED, fill="#fff", r=0.8 * k)
    s.line(x, y + 1.2 * k, x + W, y + 1.2 * k, sw=THIN)
    s.line(x, y + (h - 1.2) * k, x + W, y + (h - 1.2) * k, sw=THIN)
    # stripe (negative) on the right
    s.rect(x + W * 0.66, y + 1.4 * k, W * 0.26, (h - 2.8) * k, sw=0, fill="#000")
    for i in range(3):
        s.text(x + W * 0.79, y + (3.6 + i * 2.9) * k, "–", size=2.2 * k, anchor="middle", fill="#fff", weight="bold")
    # leads
    lx1, lx2 = x + W * 0.28, x + W * 0.72
    s.line(lx1, y + h * k, lx1, y + (h + lead + 2.5) * k, sw=MED)
    s.line(lx2, y + h * k, lx2, y + (h + lead) * k, sw=MED)
    return lx1, lx2


def relay(s, x, y, k=1.0, top=True):
    """G2RL-2 top view (29 x 12.7), coil end at the top."""
    W, L = 12.7 * k, 29 * k
    s.rect(x, y, W, L, sw=MED, fill="#fff", r=0.6 * k)
    s.text(x + W / 2, y + L * 0.45, "OMRON", size=1.6 * k, anchor="middle", weight="bold", rot=90)
    s.text(x + W * 0.72, y + L * 0.45, "G2RL-2", size=1.4 * k, anchor="middle", rot=90)


def micro_fit(s, x, y, n_cols, rows=2, k=1.0, side=False):
    """Micro-Fit vertical header, top view: rows x n_cols cavities on 3 mm pitch."""
    W = (n_cols * 3 + 1.9) * k
    H = (rows * 3 + 3.6) * k
    s.rect(x, y, W, H, sw=MED, fill="#fff", r=0.4 * k)
    for r in range(rows):
        for c in range(n_cols):
            cx = x + (2.45 + c * 3) * k
            cy = y + (2.2 + r * 3) * k
            # micro-fit cavities: alternating square / D shape
            if (c + r) % 2 == 0:
                s.rect(cx - 1.1 * k, cy - 1.1 * k, 2.2 * k, 2.2 * k, sw=THIN)
            else:
                s.path("M%s,%s l%s,0 l0,%s l-%s,%s l-%s,0 z" % (cx - 1.1 * k, cy - 1.1 * k, 2.2 * k, 1.4 * k,
                                                             0.8 * k, 0.8 * k, 1.4 * k), sw=THIN)
    # latch ramp
    s.rect(x + W / 2 - 1.8 * k, y + H, 3.6 * k, 1.4 * k, sw=MED, fill="#fff")
    return W, H


def j1_header(s, x, y, w=118, k=1.0):
    """Toyota-style 64-way header seen from the mating side: three sockets."""
    H = 17 * k
    s.rect(x, y, w * k, H, sw=MED, fill="#fff", r=0.8)
    q = w / 118.0
    segs = [(2 * q, 34 * q), (38 * q, 26 * q), (66 * q, 50 * q)]
    for a, ln in segs:
        s.rect(x + a * k, y + 2.5 * k, ln * k, H - 5 * k, sw=MED, fill="url(#hatchw)", r=0.6)
        n = int(ln / 3.1)
        for r in (0, 1):
            for c in range(n):
                s.rect(x + (a + 1.6 + c * 3.0 + r * 1.5) * k, y + (5.2 + r * 4.6) * k, 1.0 * k, 2.2 * k, sw=0,
                       fill="#000")


def nucleo(s, x, y, w=60, h=31, k=1.0):
    """Nucleo-144 top view (long axis along x)."""
    s.rect(x, y, w * k, h * k, sw=MED, fill="#fff", r=1)
    # ST-LINK section and break line
    s.line(x + 13 * k, y, x + 13 * k, y + h * k, sw=THIN, dash="1 0.6")
    s.rect(x - 1.5 * k, y + h * 0.35 * k, 3 * k, 4 * k, sw=MED, fill="#fff")
    # morpho rows
    for r in (2.2, h - 4.4):
        s.rect(x + 3 * k, y + r * k, (w - 6) * k, 2.2 * k, sw=THIN, fill="url(#dotsl)")
    # MCU
    s.rect(x + 30 * k, y + 10 * k, 11 * k, 11 * k, sw=MED, fill="url(#hatchw)")
    s.text(x + 35.5 * k, y + 16.4 * k, "STM32", size=1.5 * k, anchor="middle", weight="bold")
    s.rect(x + (w - 6) * k, y + 9 * k, 7 * k, 8 * k, sw=MED, fill="#fff")


def housing(s, x, y, n_top, w=36, k=1.0, label=""):
    H = 12 * k
    s.rect(x, y, w * k, H, sw=MED, fill="#fff", r=1)
    s.rect(x + w * k / 2 - 4 * k, y - 2.2 * k, 8 * k, 2.2 * k, sw=MED, fill="#fff")  # latch
    for r in (0, 1):
        for c in range(n_top):
            s.rect(x + (2 + c * (w - 4) / n_top + r * 0.8) * k, y + (2.5 + r * 4.2) * k, 1.6 * k, 2.6 * k, sw=THIN)
    if label:
        s.text(x + w * k / 2, y + H + 3.2, label, size=2.2, anchor="middle", weight="bold")


def receptacle(s, x, y, L=16, big=False, k=1.0):
    """Open-barrel receptacle, side view, (x,y) = front-left. Contact box, lance, wings."""
    h = (2.6 if big else 2.0) * k
    bx = 7 * k
    s.rect(x, y - h, bx, h, sw=MED, fill="#fff")
    s.poly([(x + 2 * k, y - h), (x + 4.6 * k, y - h - 1.1 * k), (x + 4.8 * k, y - h)], sw=THIN, fill="#fff")
    s.line(x + bx, y - h * 0.3, x + bx + 2 * k, y - h * 0.3, sw=MED)
    s.rect(x + bx + 2 * k, y - h * 0.9, 3.4 * k, h * 0.9, sw=MED, fill="#fff")
    s.rect(x + bx + 5.9 * k, y - h * 1.15, 3.6 * k, h * 1.15, sw=MED, fill="#fff")
    s.line(x, y + 0.3 * k, x + bx + 10 * k, y + 0.3 * k, sw=THIN)


# ------------------------------------------------------------ figures
def fig_parts_plate():
    """Every part you solder or crimp, with its board name."""
    W, H = 180, 214
    s = Svg(W, H)
    cells = []

    def cell(col, row, wspan=1, hspan=1):
        cw, ch = 60, 42.6
        return col * cw, row * ch + 1, cw * wspan, ch * hspan

    def frame(x0, y0, w, h, ref, name, qty):
        s.rect(x0 + 0.5, y0 + 0.5, w - 1, h - 1, sw=THIN)
        s.text(x0 + 2.5, y0 + 5, ref, size=3.0, weight="bold")
        s.text(x0 + w - 2.5, y0 + 5, qty, size=2.4, anchor="end")
        s.text(x0 + 2.5, y0 + h - 3.2, name, size=2.0)

    # 1 U1
    x0, y0, w, h = cell(0, 0)
    frame(x0, y0, w, h, "U1", "LM2592HVS-5.0  buck regulator\nTO-263-5 (flat, surface mount)", "x1")
    bx, by = x0 + 20, y0 + 10
    s.rect(bx, by, 18, 16, sw=THK, fill="#fff")
    s.rect(bx + 18, by + 1.5, 5, 13, sw=MED, fill="#fff")
    for i in range(5):
        if i == 2:
            s.rect(bx - 2.5, by + 2 + i * 3, 2.5, 1.1, sw=MED, fill="#fff")
            continue
        s.rect(bx - 9, by + 2 + i * 3, 9, 1.1, sw=MED, fill="#fff")
    s.text(bx + 9, by + 8, "LM2592", size=1.9, anchor="middle", weight="bold")
    s.text(bx + 9, by + 11, "HVS-5.0", size=1.7, anchor="middle")
    s.text(bx + 26, by + 9, "tab =\npin 3", size=1.8)
    # 2 C1 C3
    x0, y0, w, h = cell(1, 0)
    frame(x0, y0, w, h, "C1, C3", "C1 47 µF 63 V (EEU-FC1J470)\nC3 220 µF 25 V (EEU-FR1E221)", "x1 each")
    radial_cap(s, x0 + 14, y0 + 9, k=1.0, lead=6)
    radial_cap(s, x0 + 32, y0 + 9, k=1.0, lead=6)
    s.text(x0 + 18, y0 + 34.5, "C1", size=2.0, anchor="middle")
    s.text(x0 + 36, y0 + 34.5, "C3", size=2.0, anchor="middle")
    s.text(x0 + 46, y0 + 16, "stripe\n= minus", size=1.8)
    # 3 transistors
    x0, y0, w, h = cell(2, 0)
    frame(x0, y0, w, h, "Q4, Q5, Q7", "Q4, Q7  IRL540N  (N-channel)\nQ5  IRF9540N  (P-channel!)", "x3")
    for i, (m, lab) in enumerate((("IRL540N", "Q4"), ("IRF9540N", "Q5"), ("IRL540N", "Q7"))):
        to220(s, x0 + 8 + i * 16, y0 + 7, k=0.9, mark=m[:6], label=m[6:])
        s.text(x0 + 12.5 + i * 16, y0 + 35.5, lab, size=1.9, anchor="middle")
    # 4 relays
    x0, y0, w, h = cell(0, 1)
    frame(x0, y0, w, h, "K1, K2", "Omron G2RL-2 DC12 relay\n(two changeover contacts)", "x2")
    s.rect(x0 + 10, y0 + 9, 34, 13, sw=MED, fill="#fff", r=0.6)
    s.text(x0 + 27, y0 + 15, "OMRON  G2RL-2", size=2.1, anchor="middle", weight="bold")
    s.text(x0 + 27, y0 + 18.6, "12VDC", size=1.8, anchor="middle")
    for px in (12, 19.5, 24.5, 29.5, 34.5, 41.5):
        pass
    # pins underneath (side view)
    for px in (11, 18.5, 26, 31, 36):
        s.line(x0 + px + 1, y0 + 22, x0 + px + 1, y0 + 26, sw=MED)
    s.text(x0 + 46, y0 + 17, "8 pins\nbelow", size=1.8)
    # 5 Micro-Fit headers
    x0, y0, w, h = cell(1, 1)
    frame(x0, y0, w, h, "J7, J8, J9", "Molex Micro-Fit 3.0 vertical headers\n43045-1212 / -0412 / -0212", "x1 each")
    micro_fit(s, x0 + 4, y0 + 10, 6, k=1.0)
    micro_fit(s, x0 + 28, y0 + 10, 2, k=1.0)
    micro_fit(s, x0 + 42, y0 + 10, 1, k=1.0)
    s.text(x0 + 14, y0 + 27, "J7 2x6", size=1.9, anchor="middle")
    s.text(x0 + 32, y0 + 27, "J8 2x2", size=1.9, anchor="middle")
    s.text(x0 + 45, y0 + 27, "J9 2x1", size=1.9, anchor="middle")
    # 6 J10
    x0, y0, w, h = cell(2, 1)
    frame(x0, y0, w, h, "J10", "1x3 pin header, 2.54 mm\n(UPDI programming)", "x1")
    s.rect(x0 + 20, y0 + 16, 7.6, 2.5, sw=MED, fill="#000")
    for i in range(3):
        s.line(x0 + 21.3 + i * 2.54, y0 + 9, x0 + 21.3 + i * 2.54, y0 + 16, sw=MED)
        s.line(x0 + 21.3 + i * 2.54, y0 + 18.5, x0 + 21.3 + i * 2.54, y0 + 22, sw=MED)
    # 7 J1
    x0, y0, w, h = cell(0, 2, 2)
    frame(x0, y0, w, h, "J1", "TE 176122-6 64-way harness header (Ballenger CONN-100747). Same part as the\nstock ECU's own header: the truck's E5, E6, E8 plugs click into it.", "x1")
    j1_header(s, x0 + 2, y0 + 10, w=112, k=1.0)
    s.text(x0 + 2 + 18, y0 + 31.5, "E8 (22)", size=2.0, anchor="middle")
    s.text(x0 + 2 + 51, y0 + 31.5, "E6 (16)", size=2.0, anchor="middle")
    s.text(x0 + 2 + 91, y0 + 31.5, "E5 (26)", size=2.0, anchor="middle")
    # 8 Nucleo
    x0, y0, w, h = cell(2, 2)
    frame(x0, y0, w, h, "U2", "NUCLEO-H753ZI (or -H743ZI2)\nengine computer board", "x1")
    nucleo(s, x0 + 6, y0 + 8, w=46, h=24, k=1.0)
    # 9 housings
    x0, y0, w, h = cell(0, 3, 2)
    frame(x0, y0, w, h, "TAIL PLUGS", "TE housings: 174516-6 (E5, 26-way), 174514-6 (E6, 16-way), 174515-6 (E8, 22-way).\nThese plug into the stock ECU. -6 = the grey key that matches the truck.", "x1 each")
    housing(s, x0 + 4, y0 + 11, 11, w=36, label="E8  174515-6")
    housing(s, x0 + 46, y0 + 11, 8, w=26, label="E6  174514-6")
    housing(s, x0 + 78, y0 + 11, 13, w=38, label="E5  174516-6")
    # 10 terminals
    x0, y0, w, h = cell(2, 3)
    frame(x0, y0, w, h, "TERMINALS", "173716-1 small (22 AWG) x55\n173631-6 big (18 AWG) x20", "")
    receptacle(s, x0 + 8, y0 + 16, big=False, k=1.5)
    receptacle(s, x0 + 8, y0 + 28, big=True, k=1.5)
    s.text(x0 + 33, y0 + 15, "small", size=2.0)
    s.text(x0 + 33, y0 + 27, "big", size=2.0)
    # 11 J9 plug
    x0, y0, w, h = cell(0, 4)
    frame(x0, y0, w, h, "J9 PLUG", "Molex 43025-0200 plug +\n43030-0007 crimps (RUN switch lead)", "x1 + 4")
    s.rect(x0 + 18, y0 + 11, 10, 12, sw=MED, fill="#fff", r=0.6)
    s.rect(x0 + 20.5, y0 + 14, 2.2, 2.2, sw=THIN)
    s.rect(x0 + 23.6, y0 + 14, 2.2, 2.2, sw=THIN)
    s.rect(x0 + 21, y0 + 8.8, 4, 2.2, sw=MED, fill="#fff")
    s.line(x0 + 21.5, y0 + 23, x0 + 19, y0 + 33, sw=MED)
    s.line(x0 + 24.5, y0 + 23, x0 + 27, y0 + 33, sw=MED)
    # 12 wire, sleeve
    x0, y0, w, h = cell(1, 4)
    frame(x0, y0, w, h, "WIRE (buy)", "22 AWG + 18 AWG stranded, about 12 m\nand 3 m. Braided sleeve, heat-shrink.", "")
    for i, wd in enumerate((1.6, 1.6, 2.2, 2.2)):
        s.path("M%s,%s c10,-6 20,6 34,0" % (x0 + 10, y0 + 12 + i * 4), sw=wd)
        s.path("M%s,%s c10,-6 20,6 34,0" % (x0 + 10, y0 + 12 + i * 4), sw=wd - 0.6, dash=None) if False else None
    # 13 RUN switch
    x0, y0, w, h = cell(2, 4)
    frame(x0, y0, w, h, "RUN SWITCH (buy)", "any 12 V toggle, 1 A or more,\nON-OFF (SPST)", "x1")
    s.rect(x0 + 22, y0 + 18, 14, 9, sw=MED, fill="#fff", r=1)
    s.rect(x0 + 26, y0 + 14, 6, 4, sw=MED, fill="#fff")
    s.line(x0 + 29, y0 + 14, x0 + 33, y0 + 7, sw=XTHK)
    s.line(x0 + 26, y0 + 27, x0 + 26, y0 + 32, sw=MED)
    s.line(x0 + 32, y0 + 27, x0 + 32, y0 + 32, sw=MED)
    return s.svg()


def fig_cap_polarity():
    W, H = 88, 52
    s = Svg(W, H)
    lx1, lx2 = radial_cap(s, 10, 8, d=10, h=14, k=1.0, lead=10)
    s.leader(lx1, 33, 26, 40)
    s.text(27, 41, "long lead = +", size=2.2, weight="bold")
    s.leader(10 + 7.9, 15, 26, 4)
    s.text(27, 5, "stripe with – marks = MINUS", size=2.2, weight="bold")
    # footprint
    ox, oy = 58, 20
    s.circle(ox + 10, oy + 10, 10, sw=MED)
    s.path("M%s,%s A10,10 0 0 1 %s,%s Z" % (ox + 14, oy + 0.85, ox + 14, oy + 19.15), sw=0, fill="url(#hatch)")
    s.rect(ox + 3.2, oy + 8.2, 3.6, 3.6, sw=MED, fill="#000")
    s.circle(ox + 15, oy + 10, 1.8, sw=MED, fill="#000")
    s.text(ox + 1, oy + 4, "+", size=4, weight="bold")
    s.text(ox + 10, oy - 3, "ON THE BOARD", size=2.2, anchor="middle", weight="bold")
    s.text(ox + 10, oy + 26, "square pad and '+' = plus.\nShaded half = the stripe side.", size=2.0, anchor="middle")
    return s.svg()


def fig_to220_orient():
    W, H = 180, 66
    s = Svg(W, H)
    # A front view with pin names
    to220(s, 10, 8, k=1.3, mark="IRL540N")
    for i, n in enumerate(("G", "D", "S")):
        s.text(10 + (2.46 + i * 2.54) * 1.3, 8 + 31 * 1.3 + 2.6, n, size=2.4, anchor="middle", weight="bold")
    s.text(4, 4, "A  PRINTED FACE TOWARD YOU", size=2.4, weight="bold")
    s.text(28, 18, "G = gate\nD = drain (also the tab)\nS = source", size=2.2)
    # B footprint top view
    ox = 70
    s.text(ox, 4, "B  ON THE BOARD (TOP VIEW)", size=2.4, weight="bold")
    s.rect(ox + 2, 14, 32, 14, sw=MED)
    s.rect(ox + 2, 14, 32, 4, sw=0, fill="url(#hatch)")
    s.line(ox + 2, 18, ox + 34, 18, sw=THK)
    for i in range(3):
        if i == 0:
            s.rect(ox + 8 - 1.5, 22 - 1.5, 3, 3, sw=MED, fill="#000")
        else:
            s.circle(ox + 8 + i * 10, 22, 1.5, sw=MED, fill="#000")
    s.text(ox + 18, 34, "thick line / hatched band = METAL TAB side.\nThe tab faces UP the board, toward the relays.\nSquare pad = pin 1 = G.", size=2.1, anchor="middle")
    # C caution look alikes
    ox = 128
    s.text(ox, 4, "C  LOOK-ALIKES", size=2.4, weight="bold")
    to220(s, ox + 2, 9, k=0.95, mark="IRL540N")
    to220(s, ox + 18, 9, k=0.95, mark="IRF9540N")
    s.text(ox + 6.7, 41, "Q4, Q7", size=2.0, anchor="middle", weight="bold")
    s.text(ox + 22.7, 41, "Q5 ONLY", size=2.0, anchor="middle", weight="bold")
    s.text(ox, 47, "Same body, opposite job. Read\nthe print before each one goes in.\nA swap here will not work and can\nburn the part on first power-up.", size=2.05)
    return s.svg()


def fig_relay_orient():
    W, H = 88, 62
    s = Svg(W, H)
    # bottom view pin pattern from the footprint (A1 at 0,0; A2 7.5,0; NC 15, COM 20, NO 25)
    ox, oy, k = 11, 9, 1.45
    s.text(4, 4, "PIN PATTERN (TOP VIEW, THROUGH THE PART)", size=2.2, weight="bold")
    s.rect(ox - 2.6 * k, oy - 2.4 * k, 12.7 * k, 29 * k, sw=MED, dash="1 0.7", r=1)
    pins = [("A1", 0, 0, True), ("A2", 7.5, 0, False), ("12", 0, 15, False), ("22", 7.5, 15, False),
            ("11", 0, 20, False), ("21", 7.5, 20, False), ("14", 0, 25, False), ("24", 7.5, 25, False)]
    for n, px, py, sq in pins:
        X, Y = ox + px * k, oy + py * k
        if sq:
            s.rect(X - 1.3, Y - 1.3, 2.6, 2.6, sw=MED, fill="#000")
        else:
            s.circle(X, Y, 1.3, sw=MED, fill="#000")
        s.text(X + (-3.2 if px == 0 else 3.2), Y + 0.8, n, size=1.9, anchor="end" if px == 0 else "start")
    s.text(ox + 3.75 * k, oy + 2.5, "COIL", size=1.9, anchor="middle")
    s.text(ox + 3.75 * k, oy + 15 * k + 0.7, "NC", size=1.8, anchor="middle")
    s.text(ox + 3.75 * k, oy + 20 * k + 0.7, "COM", size=1.8, anchor="middle")
    s.text(ox + 3.75 * k, oy + 25 * k + 0.7, "NO", size=1.8, anchor="middle")
    s.text(34, 14, "The two coil pins sit alone\nat one end, a gap, then six\ncontact pins in pairs.", size=2.2)
    s.text(34, 28, "It only drops in one way.\nIf it won't, turn it end for\nend. Never bend a pin to fit.", size=2.2)
    s.text(34, 43, "Coil end goes toward the\nharness edge (J1). Seat it\nflat, tack two corner pins,\ncheck, then solder all 8.", size=2.2, weight="bold")
    return s.svg()


def fig_microfit_orient():
    W, H = 88, 44
    s = Svg(W, H)
    s.text(3, 4, "SIDE VIEW", size=2.2, weight="bold")
    s.rect(6, 22, 76, 3, sw=MED, fill=FR4)
    s.rect(14, 10, 22, 12, sw=MED, fill="#fff")
    s.rect(36, 12, 2.2, 6, sw=MED, fill="#fff")
    for x in (17, 20, 23, 26, 29, 32):
        s.line(x, 22, x, 28.5, sw=MED)
    for x in (16, 34):
        s.rect(x - 0.8, 22, 1.6, 4.2, sw=MED, fill="#fff")
    s.leader(34, 25.5, 44, 31)
    s.text(45, 32, "plastic pegs: only fit one way", size=2.1)
    s.leader(37.5, 14, 44, 12)
    s.text(45, 12.6, "latch ramp", size=2.1)
    s.text(3, 39, "Push it in until the base sits flat on the board (no gap).\nSolder one end pin, check it is flat, then the rest.", size=2.1)
    return s.svg()


def fig_jp2():
    W, H = 88, 50
    s = Svg(W, H)
    def block(ox, oy, pos, title):
        s.text(ox + 10, oy - 3, title, size=2.3, anchor="middle", weight="bold")
        names = ["STLK", "VIN", "E5V", "CHGR"]
        for r in range(4):
            for c in range(2):
                s.circle(ox + 6 + c * 5, oy + 3 + r * 5, 1.2, sw=MED, fill="#000")
            s.text(ox + 16, oy + 3.8 + r * 5, "%d-%d %s" % (2 * r + 1, 2 * r + 2, names[r]), size=2.0)
            s.text(ox + 1.5, oy + 3.8 + r * 5, str(2 * r + 1), size=1.6, anchor="end")
        r = pos
        s.rect(ox + 3.6, oy + 0.8 + r * 5, 9.8, 4.4, sw=XTHK, r=1.2)
    block(4, 10, 0, "AS DELIVERED")
    s.line(37, 20, 47, 20, sw=THK, arrow="end")
    block(50, 10, 2, "SET FOR THIS BOARD")
    s.text(3, 37, "JP2 is the Nucleo's power selector, a 2x4 pin block marked\nPWR / JP2. Pull the black jumper off 1-2 (STLK) and push it\non 5-6 (E5V). Check the silkscreen names on YOUR board.", size=2.1)
    return s.svg()


def fig_nucleo_seat():
    W, H = 180, 58
    s = Svg(W, H)
    s.text(3, 5, "A  SECTION THROUGH ONE MORPHO PIN", size=2.5, weight="bold")
    # carrier
    y = 32
    s.rect(6, y, 80, 4, sw=MED, fill=FR4)
    s.text(8, y + 8.5, "JUNKR carrier board", size=2.1)
    # kapton
    s.rect(6, y - 0.5, 80, 0.5, sw=0, fill="#000")
    s.leader(70, y - 0.3, 74, y - 7)
    s.text(74, y - 8, "Kapton tape", size=2.0, anchor="middle")
    # nucleo pcb
    s.rect(6, y - 4.5, 80, 1.6, sw=MED, fill="url(#hatchw)")
    s.text(8, y - 6, "Nucleo board", size=2.1)
    # header plastic + pin
    for cx in (40, 42.54):
        s.rect(cx - 0.32, y - 14, 0.64, 22.5, sw=MED, fill="#fff")
    s.rect(37.2, y - 11.5, 8.2, 2.5, sw=MED, fill="url(#hatchx)")
    s.text(47, y - 9.5, "morpho header (top)", size=2.0)
    # hole + fillets in carrier
    for cx in (40, 42.54):
        for sx in (-1, 1):
            seg = []
            for k in range(12):
                u = k / 11
                seg.append((cx + sx * (0.32 + 0.9 * u), y + 4 + 2.0 * (1 - u) ** 1.8))
            s.poly(seg + [(cx + sx * 1.22, y + 4), (cx + sx * 0.32, y + 4)], sw=0, fill=SOLDER)
            s.poly(seg, sw=THIN, close=False)
    s.dim(46, y + 4, 46, y + 8.5, "", off=-0.1, ext=False)
    s.text(48, y + 7.4, "pin must poke out\nat least 0.5 mm", size=2.0)
    # B soldering order
    ox = 98
    s.text(ox, 5, "B  ORDER: 4 CORNERS, CHECK FLAT, THEN ROWS", size=2.5, weight="bold")
    s.rect(ox, 10, 78, 34, sw=MED, r=1.2)
    for row, yy in enumerate((14, 16.5, 37.5, 40)):
        for c in range(35):
            s.circle(ox + 4 + c * 2.05, yy, 0.55, sw=THIN, fill="#fff")
    for i, (cx, cy) in enumerate(((ox + 4, 14), (ox + 4 + 34 * 2.05, 14), (ox + 4, 40), (ox + 4 + 34 * 2.05, 40))):
        s.circle(cx, cy, 0.9, sw=0, fill="#000")
        s.bubble(cx + (3 if i % 2 == 0 else -3), cy + (4 if i < 2 else -4), i + 1, r=1.9)
    s.text(ox + 39, 27.5, "then every other pin along each row,\ncome back for the gaps (spreads the heat)", size=2.0,
           anchor="middle")
    s.text(ox, 50, "Board turned over: these are the 140 pin ends you see on the solder side.", size=2.0, italic=True)
    return s.svg()


def fig_j1_seat():
    W, H = 180, 60
    s = Svg(W, H)
    s.text(3, 5, "A  SIDE VIEW AT THE HARNESS EDGE", size=2.5, weight="bold")
    y = 36
    s.rect(30, y, 56, 3.2, sw=MED, fill=FR4)
    s.line(30, y - 24, 30, y + 10, sw=THIN, dash="3 1 0.6 1")
    s.text(31, y + 9, "board edge", size=2.0)
    s.rect(29.5, y - 15, 26, 15, sw=THK, fill="#fff")
    s.rect(29.5, y - 13.5, 6, 12, sw=MED, fill="url(#hatchw)")
    s.text(14, y - 17, "truck plug\ngoes in here", size=2.0, anchor="middle")
    s.line(8, y - 7.5, 28, y - 7.5, sw=MED, arrow="end")
    for i, hy in enumerate((y - 4.5, y - 9.5)):
        bx = 46 + i * 4.5
        s.path("M%s,%s L%s,%s L%s,%s" % (36, hy, bx, hy, bx, y + 5.5), sw=MED)
    s.rect(40.5, y, 2.6, 5, sw=MED, fill="#fff")
    s.leader(41.8, y + 4, 34, y + 14)
    s.text(22, y + 17, "locating peg", size=2.0)
    s.text(60, y - 12, "body flat on the board,\nface in line with the edge", size=2.1)
    s.line(59, y - 11, 52, y - 2, sw=THIN, arrow="end")
    s.text(60, y + 9.5, "both rows of pins come\nthrough; solder from below", size=2.1)
    # B top view square check
    ox = 100
    s.text(ox, 5, "B  CHECK IT IS SQUARE BEFORE SOLDERING ROW 2", size=2.5, weight="bold")
    s.rect(ox + 2, 14, 74, 36, sw=XTHK)

    s.rect(ox + 8, 13.4, 60, 6.6, sw=THK, fill="#fff")
    s.text(ox + 38, 26, "front face parallel to the board edge", size=2.1, anchor="middle")
    for i, xx in enumerate((ox + 9.5, ox + 66.5)):
        s.circle(xx, 22, 0.9, sw=0, fill="#000")
        s.bubble(xx, 29, i + 1, r=1.9)
    s.text(ox + 38, 36, "Solder ONE end pin, then the far end pin.\nLook along the edge and from above.\nReheat one end to adjust. Then all 64.", size=2.0,
           anchor="middle")
    return s.svg()
