"""Crimping, housings and tail illustrations."""
import math

import pcbgeo
from svg import MED, THIN, THK, XTHK, Svg
from ill_solder import FR4, SOLDER, _iron_tip

G = pcbgeo.load()


def strands(s, x0, x1, y, h, n=5):
    for i in range(n):
        yy = y - h / 2 + h * (i + 0.5) / n
        s.line(x0, yy, x1, yy, sw=THIN)


def wire_side(s, x0, x1, y, d=2.0, strip=0):
    """Wire seen from the side, insulated from x0 to x1-strip, bare beyond. Returns nothing."""
    s.rect(x0, y - d / 2, x1 - x0 - strip, d, sw=MED, fill="#fff", r=0.3)
    if strip:
        s.rect(x1 - strip, y - d * 0.32, strip, d * 0.64, sw=THIN, fill="#fff")
        strands(s, x1 - strip, x1, y, d * 0.6, n=4)


def terminal_side(s, x, y, k=1.0, crimped=False, wire=False, cond_x=None, ins_ok=True, show_labels=False,
                  strip_long=False, strip_short=False):
    """Open-barrel receptacle side view. (x,y) = front bottom-left. Length ~22 k."""
    P = lambda a, b: (x + a * k, y + b * k)
    # contact box
    s.poly([P(0, 0), P(9, 0), P(9, -3), P(0, -3)], sw=MED, fill="#fff")
    s.line(*P(0.6, -1.5), *P(7, -1.5), sw=THIN, dash="0.6 0.5")
    # lance (spring tab sticking up)
    s.poly([P(3, -3), P(7.2, -4.4), P(7.4, -3)], sw=MED, fill="#fff")
    # transition
    s.poly([P(9, 0), P(11, 0), P(11, -1.2), P(9, -1.2)], sw=MED, fill="#fff")
    if wire:
        bare_end = 11.6 if not strip_short else 13.8
        bare_start = 16.0 if not strip_long else 18.2
        if strip_long:
            bare_start = 19.2
        s.rect(*P(bare_start, -2.6), (30 - bare_start) * k, 2.4 * k, sw=MED, fill="#fff", r=0.4)
        s.rect(*P(bare_end, -2.0), (bare_start - bare_end) * k, 1.2 * k, sw=THIN, fill="#fff")
        strands(s, x + bare_end * k, x + bare_start * k, y - 1.4 * k, 1.0 * k, n=3)
    # conductor wings
    if crimped:
        s.poly([P(11.6, 0), P(16, 0), P(16, -2.2), P(15.6, -2.5), P(12, -2.5), P(11.6, -2.2)], sw=MED,
               fill="url(#hatch)")
        s.line(*P(13.8, -2.5), *P(13.8, 0), sw=THIN)
        # bellmouth
        s.path("M%s,%s q-0.3,-0.2 -0.5,-0.5" % P(11.6, -2.2), sw=THIN)
    else:
        s.poly([P(11.6, 0), P(16, 0), P(16, -3.4), P(11.6, -3.4)], sw=MED, fill="#fff")
    # insulation wings
    if crimped:
        s.poly([P(17.4, 0), P(21, 0), P(21, -3.0), P(17.4, -3.0)], sw=MED, fill="url(#hatchw)")
    else:
        s.poly([P(17.4, 0), P(21, 0), P(21, -4.6), P(17.4, -4.6)], sw=MED, fill="#fff")
    s.poly([P(16, 0), P(17.4, 0), P(17.4, -0.9), P(16, -0.9)], sw=MED, fill="#fff")
    if show_labels:
        lab = [((4.5, 0), (2, 7), "CONTACT BOX\n(grips the ECU pin)"),
               ((6.2, -4.0), (8, -10), "LOCKING LANCE\n(clicks into the plug)"),
               ((13.8, -3.0), (17, -11), "CONDUCTOR WINGS\n(bite the copper)"),
               ((19.2, -4.0), (28, -9), "INSULATION WINGS\n(hold the jacket)")]
        for (a, b), (c, d), t in lab:
            s.leader(*P(a, b), *P(c, d))
            s.text(*P(c, d - 0.6 if d < 0 else d + 2.2), t, size=2.1 * min(1, 1.6 / k * 1.0) if False else 2.1,
                   anchor="middle")


def fig_terminal_anatomy():
    W, H = 180, 58
    s = Svg(W, H)
    x, y, k = 14, 40, 4.2
    terminal_side(s, x, y, k=k)
    s.text(4, 6, "RECEPTACLE TERMINAL, SIDE VIEW (about 6x size)", size=2.5, weight="bold")
    P = lambda a, b: (x + a * k, y + b * k)
    for (a, b), (lx, ly), t, anc in [((4.5, -1.5), (20, 50), "CONTACT BOX: grips the ECU's pin", "start"),
                                     ((6.2, -4.0), (40, 13), "LOCKING LANCE: clicks into the plug", "start"),
                                     ((13.8, -3.4), (88, 20), "CONDUCTOR WINGS: bite the copper", "start"),
                                     ((19.2, -4.6), (120, 13), "INSULATION WINGS: hold the jacket", "start")]:
        X, Y = P(a, b)
        s.leader(X, Y, lx, ly - 0.8)
        s.text(lx + 0.8, ly, t, size=2.3, anchor=anc)
    s.line(4, 34, 12, 34, sw=MED, arrow="end")
    s.text(4, 31.5, "ECU pin\nenters", size=2.0)
    return s.svg()


def fig_strip():
    W, H = 180, 50
    s = Svg(W, H)
    s.text(3, 5, "A  CRIMP END: STRIP TO MATCH THE TERMINAL", size=2.5, weight="bold")
    terminal_side(s, 6, 30, k=2.6, crimped=False)
    # wire laid alongside, below
    y = 37
    s.rect(6 + 11.6 * 2.6, y - 1.2, (16 - 11.6) * 2.6 + 0.4, 2.4, sw=THIN, fill="#fff")
    strands(s, 6 + 11.6 * 2.6, 6 + 16.2 * 2.6, y, 2.0, n=4)
    s.rect(6 + 16.2 * 2.6, y - 1.6, 32, 3.2, sw=MED, fill="#fff", r=0.5)
    for xx in (6 + 11.6 * 2.6, 6 + 16 * 2.6):
        s.line(xx, 27, xx, y - 1.4, sw=THIN, dash="0.8 0.6")
    s.text(6 + 13.8 * 2.6, 42.8, "bare copper = length of the conductor wings\n(about 3.5 mm small, 4 mm big)",
           size=2.0, anchor="middle")
    ox = 104
    s.text(ox, 5, "B  BOARD END", size=2.5, weight="bold")
    s.rect(ox + 4, 18, 40, 3.2, sw=MED, fill="#fff", r=0.5)
    s.rect(ox + 44, 18.6, 8, 2.0, sw=THIN, fill="#fff")
    strands(s, ox + 44, ox + 52, 19.6, 1.8, n=4)
    s.dim(ox + 44, 18, ox + 52, 18, "4 mm", off=3.0, size=2.1)
    s.text(ox + 4, 30, "Twist the strands lightly, tin them thinly\n(board end ONLY), so they slide into the hole.",
           size=2.1)
    s.text(ox + 4, 39, "Never tin the crimp end.", size=2.3, weight="bold")
    return s.svg()


def fig_crimp_steps():
    W, H = 180, 58
    s = Svg(W, H)
    caps = ["PUT THE TERMINAL IN THE\nNEST, WINGS UP", "SLIDE THE WIRE IN TO THE\nSTOP. JACKET UNDER THE\nREAR WINGS", "SQUEEZE ALL THE WAY UNTIL\nTHE RATCHET LETS GO", "CHECK IT (NEXT FIGURE)\nAND PULL-TEST IT"]
    cw = W / 4
    for i, cap in enumerate(caps):
        x0 = i * cw
        if i:
            s.line(x0, 3, x0, 52, sw=THIN, dash="1 1")
        s.bubble(x0 + 4, 5, i + 1, r=2.6)
        cx = x0 + cw / 2
        # die jaws (end view)
        if i < 3:
            jy = 22 if i < 2 else 25
            s.rect(cx - 11, jy + 6, 22, 7, sw=MED, fill="url(#hatchw)")
            s.path("M%s,%s q4,-5.5 8,0" % (cx - 4, jy + 6), sw=MED, fill="#fff")
            s.rect(cx - 11, 8 + (0 if i < 2 else 7), 22, 7, sw=MED, fill="url(#hatchw)")
            # upper die with B shape
            s.path("M%s,%s q2,3.5 4,0 q2,3.5 4,0" % (cx - 4, 15 + (0 if i < 2 else 7)), sw=MED, fill="#fff")
            if i < 2:
                s.path("M%s,%s l0,-5 M%s,%s l0,-5" % (cx - 3.2, jy + 5.2, cx + 3.2, jy + 5.2), sw=MED)
                s.path("M%s,%s q3.2,3.6 6.4,0" % (cx - 3.2, jy + 5.2), sw=MED)
            if i == 1:
                s.circle(cx, jy + 3, 1.6, sw=MED, fill="url(#dotsl)")
            if i == 2:
                s.path("M%s,%s q2,-3 4,0 q2,-3 4,0" % (cx - 4, jy + 4.6), sw=MED)
                s.line(cx + 13, 10, cx + 13, 16, sw=MED, arrow="end")
                s.line(cx + 13, 34, cx + 13, 28, sw=MED, arrow="end")
        else:
            terminal_side(s, x0 + 4, 26, k=1.75, crimped=True, wire=True)
        s.text(cx, 41, cap, size=2.05, anchor="middle", weight="bold")
    s.text(2, 56, "End views, looking into the tool. Use the nest that matches the wing width; test on a spare terminal first.",
           size=2.0, italic=True)
    return s.svg()


def fig_crimp_inspect():
    W, H = 180, 92
    s = Svg(W, H)
    cells = [
        ("ok", True, "GOOD", "Strands just show in front.\nJacket held by rear wings."),
        ("short", False, "STRIPPED TOO SHORT", "Jacket under the conductor\nwings: no metal contact."),
        ("long", False, "STRIPPED TOO LONG", "Bare copper past the rear\nwings, or strands into the box."),
        ("loose", False, "STRAY STRANDS", "Some strands outside the\nwings. Cut off, redo."),
        ("open", False, "WINGS NOT CLOSED", "Wrong nest or not squeezed\nfully. Redo with a new one."),
        ("bent", False, "TERMINAL BENT", "Won't seat in the plug.\nThrow it away."),
    ]
    cw, ch = W / 3, H / 2
    for i, (k, ok, t, n) in enumerate(cells):
        col, row = i % 3, i // 3
        x0, y0 = col * cw, row * ch
        s.rect(x0 + 0.5, y0 + 0.5, cw - 1, ch - 1, sw=THIN)
        s.okng(x0 + cw - 7, y0 + 5.5, ok, size=2.8)
        gx, gy, K = x0 + 4, y0 + 22, 1.9
        if k in ("ok", "loose", "bent"):
            if k == "bent":
                s.raw('<g transform="rotate(-6 %s %s)">' % (gx + 18, gy))
            terminal_side(s, gx, gy, k=K, crimped=True, wire=True)
            if k == "bent":
                s.raw("</g>")
            if k == "loose":
                for dy in (-1, 1):
                    s.path("M%s,%s q2,%s 4,%s" % (gx + 14 * K, gy - 1.4 * K, dy * 3, dy * 4.4), sw=THIN)
        elif k == "short":
            terminal_side(s, gx, gy, k=K, crimped=True, wire=True, strip_short=True)
            s.rect(gx + 13.3 * K, gy - 2.6 * K, 2.7 * K, 2.4 * K, sw=MED, fill="#fff")
            s.rect(gx + 11.6 * K, gy - 2.5 * K, 4.4 * K, 2.5 * K, sw=MED, fill="url(#hatch)")
        elif k == "long":
            terminal_side(s, gx, gy, k=K, crimped=True, wire=True, strip_long=True)
        elif k == "open":
            terminal_side(s, gx, gy, k=K, crimped=False, wire=True)
        s.text(x0 + cw / 2, y0 + 33, t, size=2.4, anchor="middle", weight="bold")
        s.text(x0 + cw / 2, y0 + 37, n, size=2.05, anchor="middle")
    return s.svg()


def fig_pull():
    W, H = 88, 36
    s = Svg(W, H)
    s.text(3, 5, "PULL TEST", size=2.5, weight="bold")
    # pliers holding terminal
    terminal_side(s, 22, 20, k=1.5, crimped=True, wire=True)
    s.poly([(4, 14), (24, 16.5), (24, 19), (4, 21)], sw=MED, fill="url(#hatchw)")
    s.text(5, 26, "pliers on the contact box\n(or hold it in the tool)", size=1.9)
    s.line(68, 18, 84, 18, sw=THK, arrow="end")
    s.text(76, 14, "pull firmly", size=2.1, anchor="middle", weight="bold")
    s.text(44, 31, "About as hard as you'd pull a stuck phone charger.\nIf it slides out, it was never good: redo it.", size=1.9,
           anchor="middle")
    return s.svg()


def fig_housing_load():
    W, H = 180, 54
    s = Svg(W, H)
    s.text(3, 5, "LOADING A TERMINAL INTO THE PLUG (CUTAWAY)", size=2.5, weight="bold")
    for i, (dx, state) in enumerate(((4, "push"), (94, "home"))):
        y = 30
        # housing cutaway
        s.rect(dx, y - 9, 46, 3, sw=MED, fill="url(#hatchw)")
        s.rect(dx, y + 1, 46, 3, sw=MED, fill="url(#hatchw)")
        # shoulder the lance catches on
        s.rect(dx + 24, y - 9, 2.2, 4.8, sw=MED, fill="url(#hatchw)")
        s.text(dx + 2, y + 9, "MATING FACE\n(goes onto the ECU)", size=1.9)
        s.text(dx + 44, y + 9, "WIRE SIDE", size=1.9, anchor="end")
        tx = dx + (30 if state == "push" else 10)
        terminal_side(s, tx, y + 0.8, k=1.6, crimped=True, wire=True)
        if state == "push":
            s.line(dx + 82, y - 0.5, dx + 74, y - 0.5, sw=THK, arrow="end")
            s.text(dx + 66, y - 6, "push by the wire, close\nto the terminal, straight in", size=1.9)
        else:
            s.text(dx + 52, y - 6, "CLICK: the lance springs up\nbehind the shoulder", size=1.9)
            s.line(dx + 74, y + 4.5, dx + 84, y + 4.5, sw=MED, arrow="end")
            s.text(dx + 60, y + 13, "then tug back gently:\nit must not move", size=1.9)
    s.text(3, 51, "If it will not click with light force, it is upside down: pull it out, turn it over. Never force it.",
           size=2.0, italic=True)
    return s.svg()


def fig_extract():
    W, H = 88, 40
    s = Svg(W, H)
    s.text(3, 5, "REMOVING A TERMINAL", size=2.5, weight="bold")
    y = 24
    s.rect(4, y - 9, 46, 3, sw=MED, fill="url(#hatchw)")
    s.rect(4, y + 1, 46, 3, sw=MED, fill="url(#hatchw)")
    s.rect(28, y - 9, 2.2, 4.8, sw=MED, fill="url(#hatchw)")
    terminal_side(s, 14, y + 0.8, k=1.6, crimped=True, wire=True)
    # pick from the mating face
    s.line(1, y - 4.6, 24, y - 4.0, sw=MED)
    s.poly([(24, y - 4.4), (25.5, y - 4.0), (24, y - 3.6)], sw=MED, fill="#000")
    s.text(3, y + 11, "1  From the mating face, slide a thin pick (a\nstraightened paper clip) over the lance and press it\ndown.  2  Pull the wire out gently from the back.",
           size=1.9)
    return s.svg()


# ----------------------------------------------------------- data driven
PLUGS = {"E5": "J2", "E6": "J3", "E8": "J4"}
HOUSING = {"E5": "174516-6", "E6": "174514-6", "E8": "174515-6"}


def plug_pins(plug):
    """[(pin, x, y, big)] relative to pin 1, from the tail footprint."""
    d = G[PLUGS[plug]]
    p1 = [p for p in d["pads"] if p["num"] == "1"][0]["xy"]
    out = []
    for p in d["pads"]:
        out.append((int(p["num"]), p["xy"][0] - p1[0], p["xy"][1] - p1[1], p["drill"] >= 1.4))
    return sorted(out)


def fig_housing_faces():
    W, H = 180, 100
    s = Svg(W, H)
    s.text(3, 5, "CAVITY NUMBERS, LOCK ON TOP (Toyota's rule, EWD269F p.5: female plugs are numbered from the upper left of the mating face)",
           size=2.2, weight="bold")
    k = 1.35
    for row, (title, mirror) in enumerate((("A  MATING FACE: the face that pushes onto the ECU (and onto J1)", False),
                                           ("B  WIRE SIDE: the side you push terminals into", True))):
        y0 = 16 + row * 38
        s.text(3, y0 - 4, title, size=2.4, weight="bold")
        x = 6
        for plug in ("E8", "E6", "E5"):
            pins = plug_pins(plug)
            span = max(p[1] for p in pins)
            Wd = (span + 6) * k
            ox, oy = x, y0 + 8
            s.rect(ox, oy - 4.6, Wd, 2.8 * k + 9.2, sw=MED, r=1.2)
            s.rect(ox + Wd / 2 - 5, oy - 7.4, 10, 2.8, sw=MED, fill="url(#hatchw)")
            s.text(ox + Wd / 2, oy - 8.4, "LOCK", size=1.7, anchor="middle")
            for n, px, py, big in pins:
                px = span - px if mirror else px
                X, Y = ox + (px + 3) * k, oy + py * k
                r = (1.25 if big else 1.0) * k
                s.circle(X, Y, r, sw=THK if big else MED, fill="#fff")
                if n == 1:
                    s.circle(X, Y, r + 0.9, sw=MED, fill="none")
                s.text(X, Y + 0.7, str(n), size=1.9 if n < 10 else 1.6, anchor="middle",
                       weight="bold" if big else "normal")
            s.text(ox + Wd / 2, oy + 2.8 * k + 8.2, "%s  (TE %s, %d-way)" % (plug, HOUSING[plug], len(pins)),
                   size=2.1, anchor="middle", weight="bold")
            x = ox + Wd + 7
    s.text(4, 93, "Heavy ring, bold number = big cavity: 18 AWG wire, big terminal 173631-6. Thin ring = small cavity: 22 AWG, 173716-1.",
           size=2.1)
    s.text(4, 97.5, "Cavity 1 is double-ringed. On E5 and E8 it is at the end of the top row that has TWO big cavities. View B is view A turned over.",
           size=2.1, weight="bold")
    return s.svg()


def fig_tail_route():
    W, H = 180, 60
    s = Svg(W, H)
    s.text(3, 5, "HOW THE TAILS RUN (SIDE VIEW, NOT TO SCALE)", size=2.5, weight="bold")
    y = 44
    # tray + board + lid
    s.rect(30, y, 110, 3, sw=MED, fill=FR4)
    s.poly([(26, y - 10), (26, y + 9), (144, y + 9), (144, y - 10)], sw=MED, close=False)
    s.rect(26, y - 13, 118, 2.5, sw=MED, fill="#fff")
    s.rect(70, y - 13, 12, 2.5, sw=0, fill="#fff")
    s.line(70, y - 13, 70, y - 10.5, sw=MED)
    s.line(82, y - 13, 82, y - 10.5, sw=MED)
    s.text(146, y - 11, "lid slot", size=2.0)
    s.line(145, y - 12, 83, y - 12, sw=THIN, arrow="end")
    # J1 at left edge
    s.rect(30, y - 7, 14, 7, sw=THK, fill="#fff")
    s.line(4, y - 3.5, 29, y - 3.5, sw=XTHK)
    s.text(4, y - 6, "truck harness plugs", size=2.0)
    s.text(37, y - 8.5, "J1", size=2.2, anchor="middle", weight="bold")
    # tails up through slot
    for i in range(4):
        xx = 72 + i * 2.6
        s.path("M%s,%s L%s,%s Q%s,%s %s,%s" % (xx, y, xx, y - 20, xx, y - 27 - i, xx + 20, y - 30 - i * 0.6),
               sw=MED)
    s.rect(96, y - 36, 22, 9, sw=MED, fill="url(#hatchw)")
    s.rect(118, y - 37, 14, 11, sw=THK, fill="#fff")
    s.text(125, y - 39.5, "tail plug", size=2.0, anchor="middle")
    s.rect(132, y - 39, 30, 15, sw=MED, fill="#fff")
    s.text(147, y - 30, "STOCK ECU", size=2.4, anchor="middle", weight="bold")
    s.text(100, y - 38.5, "braided sleeve", size=1.9)
    s.text(76, y + 7, "tail pads\n(J2, J3, J4)", size=2.0, anchor="middle")
    s.text(4, 18, "Wires go in from the TOP of the board,\nsolder on the bottom, stand straight up\nthrough the lid slots, then turn toward\nthe stock ECU.", size=2.1)
    return s.svg()


def fig_tail_solder():
    W, H = 88, 46
    s = Svg(W, H)
    s.text(3, 5, "TAIL WIRE IN ITS PAD (SECTION)", size=2.5, weight="bold")
    y = 32
    cx = 34
    s.rect(cx - 24, y, 48, 4, sw=MED, fill=FR4)
    s.rect(cx - 1.4, y - 0.45, 2.8, 4.9, sw=0, fill="#fff")
    for sx in (-1, 1):
        s.rect(cx + (0.95 if sx > 0 else -1.4), y - 0.45, 0.45, 4.9, sw=0, fill="#000")
        s.rect(cx + (0.95 if sx > 0 else -4.5), y - 0.45, 3.55, 0.45, sw=0, fill="#000")
        s.rect(cx + (0.95 if sx > 0 else -4.5), y + 4, 3.55, 0.45, sw=0, fill="#000")
    s.rect(cx - 0.75, y - 3, 1.5, 9.6, sw=MED, fill="#fff")
    strands(s, cx - 0.75, cx + 0.75, y + 1.5, 1, n=2) if False else None
    s.rect(cx - 1.4, y - 23, 2.8, 21.5, sw=MED, fill="#fff", r=0.4)
    for sx in (-1, 1):
        seg = []
        for k in range(15):
            u = k / 14
            seg.append((cx + sx * (0.75 + 3.6 * u), y + 4.45 + 2.8 * (1 - u) ** 1.8))
        s.poly(seg + [(cx + sx * 4.35, y + 4.45), (cx + sx * 0.75, y + 4.45)], sw=0, fill=SOLDER)
        s.poly(seg, sw=MED, close=False)
    s.dim(cx + 6, y - 1.5, cx + 6, y - 0.45, "", off=-0.2, ext=False)
    s.text(cx + 8, y - 4.5, "0.5-1 mm gap: the jacket\nmust not melt into the joint", size=1.9)
    s.text(cx + 8, y + 9, "solder from the bottom;\nfillet like any pin", size=1.9)
    s.text(cx - 22, y - 12, "insulation\n(jacket)", size=1.9)
    return s.svg()


def fig_wire_prep():
    W, H = 180, 34
    s = Svg(W, H)
    y = 16
    s.rect(14, y - 1.3, 130, 2.6, sw=MED, fill="#fff", r=0.6)
    s.rect(144, y - 0.8, 5, 1.6, sw=THIN, fill="#fff")
    s.rect(9, y - 0.8, 5, 1.6, sw=THIN, fill="#fff")
    strands(s, 144, 149, y, 1.4, n=3)
    strands(s, 9, 14, y, 1.4, n=3)
    s.rect(24, y - 2.0, 10, 4.0, sw=MED, fill="url(#hatchw)", r=0.5)
    s.rect(124, y - 2.0, 10, 4.0, sw=MED, fill="url(#hatchw)", r=0.5)
    s.text(29, y + 0.8, "E5-11", size=1.9, anchor="middle", weight="bold") if False else None
    s.dim(9, y, 149, y, "cut length L + 80 mm, at least 150 mm (all 64 the same; see the NOTICE)", off=-7, size=2.2)
    s.text(4, y - 4.5, "TERMINAL END\nstrip to fit (3.5 / 4 mm)", size=1.9)
    s.text(176, y - 4.5, "BOARD END\nstrip 4 mm", size=1.9, anchor="end")
    s.text(29, y + 6.4, "label", size=1.8, anchor="middle")
    s.text(129, y + 6.4, "label", size=1.8, anchor="middle")
    return s.svg()


def fig_cavity_test():
    W, H = 180, 66
    s = Svg(W, H)
    s.text(3, 5, "QUICK CHECK: ONE WIRE BEFORE YOU LOAD THE REST (board unpowered)", size=2.5, weight="bold")
    # board top view slice
    s.rect(8, 22, 112, 38, sw=XTHK)
    s.text(10, 58, "board (top), harness edge at the top", size=2.0)
    s.rect(18, 22, 92, 12, sw=THK, fill="#fff")
    s.text(64, 30, "J1", size=2.6, anchor="middle", weight="bold")
    # tail pads row
    for i in range(13):
        s.circle(60 + i * 3.4, 38, 1.0, sw=MED, fill="#fff")
        s.circle(61.7 + i * 3.4, 41, 1.0, sw=MED, fill="#fff")
    s.circle(60, 38, 1.0, sw=0, fill="#000")
    s.text(57.5, 38.8, "1", size=2.0, anchor="end", weight="bold")
    # plug pushed into J1 from outside (above)
    s.rect(70, 10, 40, 11, sw=THK, fill="url(#hatchw)")
    s.text(90, 9, "tail plug with ONE terminal in it, clicked onto J1", size=2.0, anchor="middle")
    s.path("M100,10 C100,2 128,2 132,12", sw=MED)
    s.circle(132.5, 12.5, 0.8, sw=MED, fill="#fff")
    # meter
    mx, my = 146, 22
    s.rect(mx, my, 26, 34, sw=MED, fill="#fff", r=2)
    s.rect(mx + 3, my + 3, 20, 8, sw=MED, fill="#fff")
    s.text(mx + 13, my + 9.2, "0.2 Ω", size=3.2, anchor="middle", weight="bold")
    s.circle(mx + 13, my + 20, 5, sw=MED)
    s.line(mx + 13, my + 20, mx + 9.5, my + 16.5, sw=MED)
    s.text(mx + 13, my + 30, "BEEP", size=2.6, anchor="middle", weight="bold")
    s.path("M%s,%s C%s,%s 140,10 133,13" % (mx + 6, my + 34, mx - 10, my + 40), sw=MED)
    s.path("M%s,%s C%s,%s 70,50 60.5,38.5" % (mx + 20, my + 34, mx + 10, my + 46), sw=MED)
    s.text(124, 63, "probe the bare tail pad 1 (not yet soldered)", size=2.0, anchor="middle")
    return s.svg()
