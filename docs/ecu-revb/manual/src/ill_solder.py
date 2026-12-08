"""Soldering technique illustrations (cross-sections and side views)."""
import math

from svg import MED, THIN, THK, XTHK, Svg

FR4 = "url(#hatchw)"
SOLDER = "url(#dots)"


# ---------------------------------------------------------------- helpers
def iron(s, tipx, tipy, ang=-40, L=46, label=False):
    """Soldering iron drawn so its tip touches (tipx, tipy). ang = degrees from +x (up-right negative)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)          # along the iron, from tip toward handle
    nx, ny = -uy, ux
    def P(t, n):
        return (tipx + ux * t + nx * n, tipy + uy * t + ny * n)
    # chisel tip
    s.poly([P(0, -0.35), P(0, 0.35), P(6, 1.2), P(6, -1.2)], sw=MED, fill="#fff")
    s.poly([P(6, -1.2), P(6, 1.2), P(16, 1.6), P(16, -1.6)], sw=MED, fill="#fff")
    s.poly([P(16, -2.4), P(16, 2.4), P(22, 2.4), P(22, -2.4)], sw=MED, fill="url(#hatchx)")
    s.poly([P(22, -3.6), P(22, 3.6), P(L, 3.6), P(L, -3.6)], sw=MED, fill="#fff")
    for t in range(25, int(L) - 2, 3):
        s.line(*P(t, -3.6), *P(t, 3.6), sw=THIN)
    if label:
        x, y = P(L * 0.7, -6)
        s.text(x, y, "IRON", size=2.4, anchor="middle")


def solder_wire(s, x, y, ang=-140, L=30, d=1.0):
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy * d / 2, ux * d / 2
    p = [(x + nx, y + ny), (x - nx, y - ny), (x + ux * L - nx, y + uy * L - ny), (x + ux * L + nx, y + uy * L + ny)]
    s.poly(p, sw=MED, fill="#fff")
    s.circle(x, y, d / 2, sw=MED, fill="#fff")


def board_xsec(s, x, y, w, t=4.0, hole=None, pad=3.2, cu=0.45):
    """PCB cross-section, top at y. hole=(cx, d) adds a plated hole with pads both sides.
    Returns (top_y, bottom_y)."""
    if hole:
        cx, d = hole
        s.rect(x, y, cx - d / 2 - x, t, sw=MED, fill=FR4)
        s.rect(cx + d / 2, y, x + w - cx - d / 2, t, sw=MED, fill=FR4)
        # plating + pads
        for sx in (-1, 1):
            edge = cx + sx * d / 2
            s.rect(min(edge, edge + sx * cu) , y - cu, cu, t + 2 * cu, sw=0, fill="#000")
            px0 = cx + sx * d / 2
            px1 = cx + sx * (d / 2 + pad)
            s.rect(min(px0, px1), y - cu, abs(px1 - px0), cu, sw=0, fill="#000")
            s.rect(min(px0, px1), y + t, abs(px1 - px0), cu, sw=0, fill="#000")
    else:
        s.rect(x, y, w, t, sw=MED, fill=FR4)
    return y, y + t


def lead(s, cx, y0, y1, w=1.0):
    s.rect(cx - w / 2, y0, w, y1 - y0, sw=MED, fill="#fff")


def fillet(s, cx, ytop, d_hole, pad, lead_w, h, shape="good", side="top", t=4.0, cu=0.45):
    """Solder on one side of a plated hole. shape: good, ball, little, cold, nowet, none."""
    sg = -1 if side == "top" else 1
    yb = ytop - cu if side == "top" else ytop + t + cu
    L = lead_w / 2
    R = d_hole / 2 + pad
    pts = []
    if shape == "good":
        for sx in (-1, 1):
            seg = []
            n = 14
            for i in range(n + 1):
                u = i / n
                xx = L + (R - L) * u
                yy = h * (1 - u) ** 1.8
                seg.append((cx + sx * xx, yb + sg * yy))
            pts.append(seg)
        for seg in pts:
            poly = seg + [(seg[-1][0], yb), (seg[0][0], yb)]
            s.poly(poly, sw=0, fill=SOLDER)
            s.poly(seg, sw=MED, close=False)
    elif shape == "ball":
        rr = R * 1.25
        cy = yb + sg * rr * 0.75
        s.raw('<g>')
        s.ellipse(cx, cy, rr, rr * 0.95, sw=MED, fill=SOLDER)
        s.raw('</g>')
        lead(s, cx, min(cy - rr, yb), max(cy + rr, yb), lead_w) if False else None
    elif shape == "little":
        for sx in (-1, 1):
            seg = [(cx + sx * L, yb + sg * h * 0.25), (cx + sx * (L + 0.8), yb + sg * 0.2), (cx + sx * (L + 1.2), yb)]
            s.poly(seg + [(cx + sx * L, yb)], sw=MED, fill=SOLDER)
    elif shape == "cold":
        # lumpy, sitting on the lead, not wetting the pad (contact angle > 90)
        for sx in (-1, 1):
            seg = [(cx + sx * L, yb + sg * h * 1.0), (cx + sx * (L + 1.3), yb + sg * h * 0.95),
                   (cx + sx * (L + 1.9), yb + sg * h * 0.45), (cx + sx * (L + 1.5), yb + sg * 0.05),
                   (cx + sx * L, yb)]
            s.poly(seg, sw=MED, fill="url(#grain)")
    elif shape == "nowet":
        # wets the pad, but a ring gap around the lead
        for sx in (-1, 1):
            seg = [(cx + sx * (L + 0.5), yb + sg * h * 0.55), (cx + sx * (L + 1.6), yb + sg * h * 0.45),
                   (cx + sx * R, yb)]
            s.poly(seg + [(cx + sx * (L + 0.5), yb)], sw=MED, fill=SOLDER)


def tht_joint(s, cx, y, kind="good", w=26, hole=1.6, pad=3.0, lead_w=1.0, t=4.0, barrel=1.0,
              lead_top=14, lead_bot=4.0, body=True):
    """Through-hole joint cross-section, board top at y. kind: good, ball, little, cold, nowet, bridge,
    lifted, none."""
    board_xsec(s, cx - w / 2, y, w, t=t, hole=(cx, hole), pad=pad)
    if kind == "lifted":
        # solder-side pad torn off the board on one side
        s.rect(cx + hole / 2, y + t, pad + 0.1, 0.5, sw=0, fill="#fff")
        s.poly([(cx + hole / 2 + 0.2, y + t + 0.45), (cx + hole / 2 + pad + 0.4, y + t + 2.2),
                (cx + hole / 2 + pad + 0.6, y + t + 1.75), (cx + hole / 2 + 0.4, y + t)], sw=0, fill="#000")
    # barrel fill
    if barrel > 0 and kind not in ("none",):
        fh = t * barrel
        s.rect(cx - hole / 2 + 0.45, y + t - fh, hole - 0.9, fh, sw=0, fill=SOLDER)
    lead(s, cx, y - lead_top, y + t + lead_bot, lead_w)
    if body:
        s.rect(cx - 4, y - lead_top - 5, 8, 5, sw=MED, fill="url(#hatchx)")
    k = kind
    if k in ("good", "bridge", "lifted"):
        fillet(s, cx, y, hole, pad, lead_w, 3.6, "good", "bottom", t=t)
        fillet(s, cx, y, hole, pad, lead_w, 1.2, "good", "top", t=t)
    elif k == "ball":
        rr = 3.6
        s.ellipse(cx, y + t + 0.45 + rr * 0.85, rr * 1.15, rr, sw=MED, fill=SOLDER)
        lead(s, cx, y + t, y + t + 0.45 + rr * 0.85 + rr * 0.3, lead_w)
    elif k in ("little", "cold", "nowet"):
        fillet(s, cx, y, hole, pad, lead_w, 3.6, k, "bottom", t=t)
    return y + t


# ---------------------------------------------------------------- figures
def fig_tht_sequence():
    """Five steps of a through-hole joint, seen in cross-section (board upside down: solder side up)."""
    W, H = 180, 72
    s = Svg(W, H)
    steps = [
        ("1", "HEAT PAD AND PIN\nTOGETHER", "1 s"),
        ("2", "FEED SOLDER INTO\nTHE JOINT, NOT THE IRON", "1-2 s"),
        ("3", "SOLDER FLOWS\nAROUND AND DOWN", "1 s"),
        ("4", "TAKE SOLDER\nAWAY FIRST", ""),
        ("5", "THEN THE IRON.\nDON'T MOVE IT: 3 s", ""),
    ]
    cw = W / 5
    for i, (n, cap, tsec) in enumerate(steps):
        cx = cw * i + cw / 2
        y = 44  # board top (here: the solder side is facing up, we draw solder side up)
        # draw the board as solder side up: board between y and y+4, lead sticking up
        s.rect(cx - 13, y, 26, 4, sw=MED, fill=FR4)
        s.rect(cx - 13, y + 4, 26, 0, sw=MED)
        # hole
        s.rect(cx - 0.8, y - 0.45, 1.6, 4.9, sw=0, fill="#fff")
        s.rect(cx - 0.8 - 0.45, y - 0.45, 0.45, 4.9, sw=0, fill="#000")
        s.rect(cx + 0.8, y - 0.45, 0.45, 4.9, sw=0, fill="#000")
        s.rect(cx - 4.0, y - 0.45, 3.2, 0.45, sw=0, fill="#000")
        s.rect(cx + 0.8, y - 0.45, 3.2, 0.45, sw=0, fill="#000")
        s.rect(cx - 4.0, y + 4, 3.2, 0.45, sw=0, fill="#000")
        s.rect(cx + 0.8, y + 4, 3.2, 0.45, sw=0, fill="#000")
        # part body below the board
        s.rect(cx - 5, y + 4.45, 10, 6, sw=MED, fill="url(#hatchx)")
        # lead up through
        s.rect(cx - 0.5, y - 5.5, 1.0, 10, sw=MED, fill="#fff")
        if i >= 1:
            # barrel filling
            frac = [0, 0.4, 1, 1, 1][i]
            s.rect(cx - 0.35, y + 4 - 4 * frac, 0.7 if False else 0, 0, sw=0)
            s.rect(cx - 0.8 + 0.05, y + 4 - 4 * frac, 0.25, 4 * frac, sw=0, fill=SOLDER)
            s.rect(cx + 0.55, y + 4 - 4 * frac, 0.25, 4 * frac, sw=0, fill=SOLDER)
        if i >= 2:
            fillet(s, cx, y + 0.45 - 4.45 + 4.45 - 4.45, 1.6, 3.2, 1.0, 3.6, "good", "top", t=4.0) if False else None
            # top-of-drawing fillet (solder side)
            for sx in (-1, 1):
                seg = []
                for k in range(15):
                    u = k / 14
                    xx = 0.5 + (4.0 - 0.5) * u
                    yy = 3.4 * (1 - u) ** 1.8
                    seg.append((cx + sx * xx, y - 0.45 - yy))
                s.poly(seg + [(cx + sx * 4.0, y - 0.45), (cx + sx * 0.5, y - 0.45)], sw=0, fill=SOLDER)
                s.poly(seg, sw=MED, close=False)
        elif i == 1:
            s.ellipse(cx + 1.6, y - 1.2, 1.3, 0.9, sw=MED, fill=SOLDER)
        # iron (from the left, touching pad and pin)
        if i <= 3:
            iron(s, cx - 1.1, y - 1.2, ang=-150 + 180 - 180, L=34)  # placeholder, replaced below
        # solder wire (from the right)
        if i in (1, 2):
            solder_wire(s, cx + 1.9, y - 1.6, ang=-35, L=20)
        if i == 3:
            solder_wire(s, cx + 6.5, y - 8.5, ang=-35, L=14)
            s.line(cx + 6, y - 7, cx + 10, y - 11, sw=THIN, arrow="end")
        if i == 4:
            s.line(cx - 7, y - 6, cx - 11, y - 12, sw=THIN, arrow="end")
        # captions
        s.bubble(cx - 10, 7, n, r=3)
        s.text(cx, 63, cap, size=2.5, anchor="middle", weight="bold")
        if tsec:
            s.text(cx + 12, 8, tsec, size=2.6, anchor="end", italic=True)
    # redo the irons properly (a clean pass so they sit on top)
    return s


def _iron_tip(s, x, y, ang, L=30):
    """Clean chisel tip + barrel pointing from (x,y) back along angle ang (deg, 0 = +x)."""
    a = math.radians(ang)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    def P(t, n):
        return (x + ux * t + nx * n, y + uy * t + ny * n)
    s.poly([P(0, -0.25), P(0, 0.5), P(5, 1.2), P(5, -1.0)], sw=MED, fill="#fff")
    s.poly([P(5, -1.0), P(5, 1.2), P(14, 1.5), P(14, -1.3)], sw=MED, fill="#fff")
    s.poly([P(14, -2.3), P(14, 2.5), P(19, 2.5), P(19, -2.3)], sw=MED, fill="url(#hatchx)")
    s.poly([P(19, -3.4), P(19, 3.6), P(L, 3.6), P(L, -3.4)], sw=MED, fill="#fff")
    for t in range(21, int(L) - 1, 3):
        s.line(*P(t, -3.4), *P(t, 3.6), sw=THIN)


def fig_tht_steps():
    """Five steps of a through-hole joint (clean version)."""
    W, H = 180, 70
    s = Svg(W, H)
    steps = [
        ("HEAT PAD AND PIN\nTOGETHER", "1 s"),
        ("FEED SOLDER WHERE\nPIN MEETS PAD", "1-2 s"),
        ("SOLDER FLOWS AROUND\nAND DOWN THE HOLE", "1 s"),
        ("PULL THE SOLDER\nAWAY FIRST", ""),
        ("THEN THE IRON. HOLD\nSTILL FOR 3 s", ""),
    ]
    cw = W / 5
    for i, (cap, tsec) in enumerate(steps):
        cx = cw * i + cw / 2
        y = 40
        if i:
            s.line(cw * i, 10, cw * i, 58, sw=THIN, dash="1 1")
        s.rect(cx - 13, y, 26, 4, sw=MED, fill=FR4)
        s.rect(cx - 1.25, y - 0.45, 2.5, 4.9, sw=0, fill="#fff")
        for sx in (-1, 1):
            s.rect(cx + (0.8 if sx > 0 else -1.25), y - 0.45, 0.45, 4.9, sw=0, fill="#000")
            s.rect(cx + (0.8 if sx > 0 else -4.0), y - 0.45, 3.2, 0.45, sw=0, fill="#000")
            s.rect(cx + (0.8 if sx > 0 else -4.0), y + 4, 3.2, 0.45, sw=0, fill="#000")
        s.rect(cx - 5, y + 4.45, 10, 5.5, sw=MED, fill="url(#hatchx)")
        frac = [0, 0.3, 1, 1, 1][i]
        if frac:
            s.rect(cx - 0.8, y + 4 - 4 * frac, 0.3, 4 * frac, sw=0, fill=SOLDER)
            s.rect(cx + 0.5, y + 4 - 4 * frac, 0.3, 4 * frac, sw=0, fill=SOLDER)
        s.rect(cx - 0.5, y - 6, 1.0, 10.5, sw=MED, fill="#fff")
        if i >= 2:
            for sx in (-1, 1):
                seg = []
                for k in range(15):
                    u = k / 14
                    seg.append((cx + sx * (0.5 + 3.5 * u), y - 0.45 - 3.4 * (1 - u) ** 1.8))
                s.poly(seg + [(cx + sx * 4.0, y - 0.45), (cx + sx * 0.5, y - 0.45)], sw=0, fill=SOLDER)
                s.poly(seg, sw=MED, close=False)
        if i == 1:
            s.ellipse(cx + 1.5, y - 1.0, 1.0, 0.6, sw=MED, fill=SOLDER)
        if i <= 3:
            _iron_tip(s, cx - 0.7, y - 0.9, -150, L=17)
        if i in (1, 2):
            solder_wire(s, cx + 1.6, y - 1.7, ang=-40, L=18)
        if i == 3:
            solder_wire(s, cx + 7, y - 9, ang=-40, L=12)
            s.line(cx + 5.5, y - 5.5, cx + 9.5, y - 10, sw=THIN, arrow="end")
        if i == 4:
            s.line(cx - 6, y - 4, cx - 10.5, y - 7, sw=MED, arrow="end")
            s.text(cx - 11, y - 9, "IRON OFF", size=2.0, anchor="middle")
        s.bubble(cx - 11, 8, i + 1, r=3)
        s.text(cx, 59, cap, size=2.35, anchor="middle", weight="bold")
        if tsec:
            s.text(cx + 13, 9, tsec, size=2.6, anchor="end", italic=True)
    s.text(1, 68, "Whole joint: 3 to 5 seconds. Big pins and ground pins: up to 8 s. If it is not done by 10 s, stop, let it cool, try again with more heat.",
           size=2.3, italic=True)
    return s.svg()


def fig_joint_chart():
    """Good joint and seven defects, Toyota OK / NG style."""
    W, H = 180, 120
    s = Svg(W, H)
    cells = [
        ("good", True, "GOOD", "Smooth, shiny, concave\n'volcano'. Pin outline visible.\nWets pad and pin."),
        ("little", False, "TOO LITTLE", "Pad not covered.\nAdd solder + flux, reheat."),
        ("ball", False, "TOO MUCH", "Ball hides the pin.\nWick some off."),
        ("cold", False, "COLD / DISTURBED", "Dull, grainy, lumpy.\nFlux + reheat until it flows."),
        ("nowet", False, "PIN NOT WETTED", "Ring gap at the pin.\nHeat the pin, not just the pad."),
        ("bridge", False, "BRIDGE", "Solder joins two pins.\nDrag it off, or wick."),
        ("lifted", False, "PAD LIFTED", "Too much heat or force.\nStop. Ask for help."),
        ("none", False, "HOLE EMPTY", "Solder only on top or none.\nReheat from the solder side."),
    ]
    cw, ch = W / 4, H / 2
    for i, (k, ok, title, note) in enumerate(cells):
        col, row = i % 4, i // 4
        x0, y0 = col * cw, row * ch
        s.rect(x0 + 0.5, y0 + 0.5, cw - 1, ch - 1, sw=THIN)
        cx = x0 + cw / 2
        y = y0 + 15
        K = 1.55
        s.group(cx - cx * K, (y0 + 13) - y * K, K)
        if k == "bridge":
            # two neighbours, bridged on the solder side
            for dx in (-5.5, 5.5):
                tht_joint(s, cx + dx, y, "good", w=11, hole=1.4, pad=2.2, lead_top=5, lead_bot=3.2, body=False)
            s.raw("")
            s.path("M%s,%s Q%s,%s %s,%s L%s,%s Q%s,%s %s,%s Z" % (
                cx - 5.5, y + 4.45 + 2.6, cx, y + 4.45 + 4.6, cx + 5.5, y + 4.45 + 2.6,
                cx + 5.5, y + 4.45, cx, y + 4.45 + 1.4, cx - 5.5, y + 4.45), sw=MED, fill=SOLDER)
            s.rect(cx - 11, y - 9, 22, 0.01, sw=0)
        elif k == "none":
            tht_joint(s, cx, y, "little", w=24, lead_top=6, lead_bot=3.5, barrel=0, body=False)
        else:
            tht_joint(s, cx, y, k, w=24, lead_top=6, lead_bot=3.5, barrel=1.0 if k in ("good", "lifted", "ball") else 0.3,
                      body=False)
        s.end()
        s.text(x0 + 3, y0 + 5.2, "SOLDER SIDE", size=1.7)
        s.line(x0 + 3, y0 + 6.3, x0 + 3, y0 + 9.5, sw=THIN, arrow="end")
        s.okng(x0 + cw - 6.5, y0 + 6.5, ok, size=2.9)
        s.text(cx, y0 + 39, title, size=2.6, anchor="middle", weight="bold")
        s.text(cx, y0 + 43, note, size=2.1, anchor="middle")
    return s.svg()


def fig_pth_fill():
    W, H = 88, 44
    s = Svg(W, H)
    cx, y = 30, 22
    tht_joint(s, cx, y, "good", w=40, hole=2.0, pad=4.0, lead_w=1.0, lead_top=12, lead_bot=6, body=True)
    s.text(cx - 20, y - 4, "COMPONENT\nSIDE", size=2.2, weight="bold")
    s.text(cx - 20, y + 10, "SOLDER\nSIDE", size=2.2, weight="bold")
    # labels
    s.leader(cx + 2.2, y - 1.2, 60, y - 9)
    s.text(61, y - 8.6, "small fillet on top:\nsolder came all the\nway through", size=2.2)
    s.leader(cx + 0.6, y + 2.2, 60, y + 2)
    s.text(61, y + 2.4, "hole filled at least\n3/4 of the way", size=2.2)
    s.leader(cx + 3.2, y + 5.4, 60, y + 12)
    s.text(61, y + 12.4, "concave fillet,\npad fully covered", size=2.2)
    s.dim(cx + 0.5, y + 4.45, cx + 0.5, y + 4.45 + 1.4, "", off=-0.1, ext=False) if False else None
    s.okng(6, 5, True)
    return s.svg()


def fig_heat():
    """Why ground pins are slow: heat escapes into the planes."""
    W, H = 180, 64
    s = Svg(W, H)
    for k, (cx, title, note, plane) in enumerate([
        (45, "SIGNAL PIN", "Pad joins a thin trace.\nHeat stays put: 2-3 s.", False),
        (135, "GROUND / POWER PIN", "Pad joins copper planes inside the board.\nThey pull heat away: use the big chisel tip,\n370-380 °C, and up to 8 s.", True)]):
        y = 22
        w = 70
        x0 = cx - w / 2
        t = 6
        s.rect(x0, y, w, t, sw=MED, fill=FR4)
        # inner layers
        for ly in (y + 2, y + 4):
            if plane:
                s.rect(x0, ly - 0.2, w / 2 - 1.2, 0.45, sw=0, fill="#000")
                s.rect(cx + 1.2, ly - 0.2, w / 2 - 1.2, 0.45, sw=0, fill="#000")
        # top/bottom
        s.rect(cx - 1.2 - 0.45, y - 0.45, 0.45, t + 0.9, sw=0, fill="#000")
        s.rect(cx + 1.2, y - 0.45, 0.45, t + 0.9, sw=0, fill="#000")
        s.rect(cx - 5, y - 0.45, 3.4, 0.45, sw=0, fill="#000")
        s.rect(cx + 1.6, y - 0.45, 3.4, 0.45, sw=0, fill="#000")
        s.rect(cx - 5, y + t, 3.4, 0.45, sw=0, fill="#000")
        s.rect(cx + 1.6, y + t, 3.4, 0.45, sw=0, fill="#000")
        if not plane:
            s.rect(cx + 5, y + t, 22, 0.45, sw=0, fill="#000")
        s.rect(cx - 0.55, y - 9, 1.1, t + 14, sw=MED, fill="#fff")
        _iron_tip(s, cx - 1.4, y + t + 1.6, 150, L=22)
        # heat arrows
        if plane:
            for ly in (y + 2.1, y + 4.1):
                s.line(cx + 4, ly, cx + 26, ly, sw=MED, arrow="end")
                s.line(cx - 4, ly, cx - 26, ly, sw=MED, arrow="end")
            s.text(cx + 15, y - 2.5, "HEAT", size=2.3, anchor="middle", weight="bold")
        else:
            s.arc_arrow(cx + 6.5, y + t + 3, 3.2, 200, 340, sw=THIN)
        s.text(cx, 6, title, size=3.0, anchor="middle", weight="bold")
        s.text(cx + 8, 49, note, size=2.4, anchor="middle")
        s.text(x0 + 1, y - 9.5, "4-LAYER BOARD, CUT AWAY", size=1.8)
    return s.svg()


def fig_trim():
    W, H = 88, 46
    s = Svg(W, H)
    y = 14
    cx = 26
    s.rect(4, y, 44, 4, sw=MED, fill=FR4)
    s.rect(cx - 4, y + 4, 8, 0.45, sw=0, fill="#000")
    s.rect(cx - 3, y - 0.45, 6, 0.45, sw=0, fill="#000")
    for sx in (-1, 1):
        seg = []
        for k in range(15):
            u = k / 14
            seg.append((cx + sx * (0.5 + 3.5 * u), y + 4.45 + 3.4 * (1 - u) ** 1.8))
        s.poly(seg + [(cx + sx * 4.0, y + 4.45), (cx + sx * 0.5, y + 4.45)], sw=0, fill=SOLDER)
        s.poly(seg, sw=MED, close=False)
    s.rect(cx - 0.5, y - 8, 1.0, 26, sw=MED, fill="#fff")
    cut = y + 9.6
    s.line(cx - 6, cut, cx + 6, cut, sw=MED, dash="1 0.7")
    s.dim(cx - 7, y + 4.45, cx - 7, cut, "", off=0.1, size=2.0)
    s.text(cx - 9, (y + 4.45 + cut) / 2 + 0.8, "1-1.5 mm", size=2.1, anchor="end", weight="bold")
    # cutter jaw from the right, flat face up toward the board
    s.poly([(cx + 0.6, cut - 0.2), (cx + 16, cut - 1.4), (cx + 16, cut + 3.4)], sw=MED, fill="#fff")
    s.text(cx + 17.5, cut + 0.4, "flat face of the\ncutter toward\nthe board", size=2.1)
    s.text(4, 40, "Hold the lead end so it can't fly. Wear glasses.", size=2.2, weight="bold")
    s.text(52, 8, "Board solder side up", size=2.0, italic=True)
    return s.svg()


def fig_wick():
    W, H = 88, 48
    s = Svg(W, H)
    y = 30
    s.rect(8, y, 60, 4, sw=MED, fill=FR4)
    for cx in (26, 46):
        s.rect(cx - 3.5, y - 0.45, 7, 0.45, sw=0, fill="#000")
        s.rect(cx - 0.5, y - 5, 1, 12, sw=MED, fill="#fff")
    # bridge blob
    s.path("M22.5,%s Q36,%s 49.5,%s Z" % (y - 0.45, y - 5.5, y - 0.45), sw=MED, fill=SOLDER)
    # wick braid
    s.rect(18, y - 7.5, 36, 2.2, sw=MED, fill="url(#hatchx)")
    _iron_tip(s, 36, y - 7.6, -60, L=20)
    s.text(4, 41, "1  Lay wick on the bridge.  2  Press the iron on top of the\nwick 2-3 s.  3  Lift both together.  Cut off the used end.",
           size=2.2)
    s.leader(20, y - 6.4, 10, y - 14)
    s.text(4, y - 15, "WICK", size=2.2, weight="bold")
    s.text(56, 8, "Add flux first.\nA fresh, flux-filled\nwick end pulls\nsolder up in\nseconds.", size=2.1)
    return s.svg()


def fig_tinning():
    W, H = 180, 44
    s = Svg(W, H)
    panels = [("BLACK, OXIDIZED TIP", "Solder will not stick.\nHeat won't flow into the joint.", "grain"),
              ("WIPE IN BRASS WOOL", "Push the tip into the brass\ncurls 2-3 times.", "brass"),
              ("TIN IT", "Melt a little fresh solder\nonto the tip. It should look\nlike a mirror.", "tin"),
              ("PARK IT TINNED", "Before it goes in the stand,\nadd a blob. Never store\na bare tip.", "park")]
    cw = W / 4
    for i, (t, n, kind) in enumerate(panels):
        x0 = cw * i
        if i:
            s.line(x0, 4, x0, 40, sw=THIN, dash="1 1")
        tipx, tipy = x0 + 10, 14
        _iron_tip(s, tipx, tipy, -20 + 180 + 180 - 180 + 0, L=30) if False else None
        # tip pointing left-down
        _iron_tip(s, tipx, tipy, -10, L=32)
        if kind == "grain":
            s.poly([(tipx, tipy - 0.6), (tipx + 5, tipy - 1.9), (tipx + 5, tipy + 0.8), (tipx, tipy + 0.6)], sw=0,
                   fill="url(#grain)")
        if kind == "brass":
            for k in range(7):
                s.path("M%s,%s q3,-4 6,0 t6,0" % (x0 + 3 + k * 2.5, 22 + (k % 2) * 1.5), sw=THIN)
            s.rect(x0 + 2, 21, 26, 6, sw=MED, r=1.5)
        if kind in ("tin", "park"):
            s.path("M%s,%s q2,-2.2 5.2,-1.6 l0,3.4 q-3,0.6 -5.2,-1.6 z" % (tipx, tipy - 0.1), sw=MED,
                   fill="#fff")
            if kind == "park":
                s.ellipse(tipx + 1.2, tipy + 1.2, 1.7, 1.4, sw=MED, fill=SOLDER)
            if kind == "tin":
                solder_wire(s, tipx + 2.5, tipy - 1.8, ang=-120, L=9)
        s.bubble(x0 + 4, 5, i + 1, r=2.6)
        s.text(x0 + cw / 2, 31.5, t, size=2.35, anchor="middle", weight="bold")
        s.text(x0 + cw / 2, 35.5, n, size=2.1, anchor="middle")
    return s.svg()


def fig_iron_parts():
    W, H = 180, 62
    s = Svg(W, H)
    _iron_tip(s, 12, 22, 0, L=96)
    s.line(108, 22, 150, 26, sw=MED)
    s.path("M150,26 q8,1 14,6", sw=MED)
    for (x, y, lx, ly, t) in [(14, 22, 14, 8, "TIP (the only part\nthat touches work)"),
                              (28, 23, 34, 8, "TIP NUT /\nHEATER"),
                              (70, 25.6, 70, 38, "GRIP: hold like a pen,\nnever above the black ring"),
                              (140, 25, 140, 38, "CABLE: keep it off\nthe hot tip")]:
        s.leader(x, y, lx, ly + (3 if ly < 20 else -3))
        s.text(lx, ly, t, size=2.3, anchor="middle")
    # tips
    s.text(4, 47, "TIPS FOR THIS BUILD", size=2.5, weight="bold")
    tips = [("D24 CHISEL 2.4 mm", "most pins: headers, relays,\nTO-220, Nucleo, tails", 2.4),
            ("D32 CHISEL 3.2 mm (or 'hoof')", "J1 big pins, ground pins,\nU1 tab", 3.2),
            ("CONICAL (B / fine)", "AVOID: too little heat\nfor this board", 0.6)]
    for i, (n, u, wdt) in enumerate(tips):
        x0 = 52 + i * 44
        y0 = 49
        s.poly([(x0, y0 - wdt / 2 * 0.6), (x0, y0 + wdt / 2 * 0.6), (x0 + 10, y0 + 2.2), (x0 + 22, y0 + 2.2),
                (x0 + 22, y0 - 2.2), (x0 + 10, y0 - 2.2)], sw=MED, fill="#fff")
        s.text(x0, y0 + 6.5, n, size=2.1, weight="bold")
        s.text(x0, y0 + 9.4, u, size=1.95)
    return s.svg()


def fig_to263():
    """Soldering U1 (TO-263-5): tack a lead, then flood the tab from the exposed copper."""
    W, H = 180, 70
    s = Svg(W, H)
    # left: top view of pad + part
    ox, oy = 8, 10
    s.text(ox, 6, "A  TOP VIEW", size=2.6, weight="bold")
    # big tab pad
    s.rect(ox + 30, oy + 4, 22, 26, sw=MED, fill="url(#hatchw)")
    # leads pads
    for k in range(5):
        y = oy + 8 + k * 4.25
        s.rect(ox + 2, y - 1.4, 11.5, 2.8, sw=MED, fill="url(#hatchw)" if k != 2 else "#fff")
    # part body
    s.rect(ox + 22, oy + 6, 24, 22, sw=THK, fill="#fff")
    s.rect(ox + 44, oy + 7, 6, 20, sw=MED, fill="#fff")  # tab visible
    for k in range(5):
        y = oy + 8 + k * 4.25
        if k == 2:
            continue
        s.rect(ox + 5, y - 0.6, 17, 1.2, sw=MED, fill="#fff")
    s.text(ox + 34, oy + 17.5, "U1", size=3.4, anchor="middle", weight="bold")
    s.circle(ox + 25, oy + 9, 0.9, sw=MED)
    s.text(ox, oy + 39, "Lead 3 (middle) and the tab are both\nground. Exposed tab copper to the\nright of the body = where you heat.",
           size=2.2)
    s.leader(ox + 6, oy + 8, ox - 2, oy + 2, dot=True)
    s.text(ox - 5, oy + 1, "1", size=2.2)
    s.leader(ox + 51, oy + 22, ox + 58, oy + 33)
    s.text(ox + 55, oy + 36, "exposed\ntab pad", size=2.1, anchor="middle")
    # right: side views of the two stages
    def stage(x0, label, stage_n):
        y = 40
        s.text(x0, 6, label, size=2.6, weight="bold")
        s.rect(x0, y, 80, 4, sw=MED, fill=FR4)
        s.rect(x0 + 2, y - 0.45, 12, 0.45, sw=0, fill="#000")
        s.rect(x0 + 24, y - 0.45, 40, 0.45, sw=0, fill="#000")
        # body
        s.rect(x0 + 26, y - 9.5, 26, 8, sw=THK, fill="#fff")
        s.rect(x0 + 26, y - 1.5, 32, 1.05, sw=MED, fill="url(#hatchx)")
        s.path("M%s,%s l-8,0 q-3,0 -4,4 l-4,0" % (x0 + 26, y - 6), sw=MED)
        if stage_n == 1:
            s.ellipse(x0 + 9, y - 1.6, 3, 1.4, sw=MED, fill=SOLDER)
            _iron_tip(s, x0 + 9, y - 3.0, -120, L=22)
            s.text(x0, y + 12, "Flux the pads. Hold the part down with tweezers,\nline it up, solder ONE outer lead.\nCheck alignment. Then the other four leads.",
                   size=2.2)
        else:
            s.path("M%s,%s L%s,%s Q%s,%s %s,%s Z" % (x0 + 58, y - 0.45, x0 + 64, y - 0.45, x0 + 61, y - 3.4,
                                                    x0 + 58, y - 1.5), sw=MED, fill=SOLDER)
            s.rect(x0 + 26, y - 0.45, 32, 0.95, sw=0, fill=SOLDER)
            _iron_tip(s, x0 + 62.5, y - 1.2, -55, L=22)
            solder_wire(s, x0 + 59, y - 2.2, ang=-145, L=15, d=1.2)
            s.line(x0 + 50, y + 1.9, x0 + 30, y + 1.9, sw=THIN, arrow="end")
            s.text(x0 + 30, y + 4.3, "solder runs under the tab", size=1.9)
            s.text(x0, y + 12, "Big chisel tip, 380-400 °C. Press it on the exposed\npad AND the tab edge. Feed 1 mm solder until it\nflows under the tab (8-15 s). Rest 1 min, then check.",
                   size=2.2)
    stage(64, "B  TACK ONE LEAD", 1)
    stage(64 + 0, "", 0) if False else None
    s2 = Svg(1, 1)
    stage(122 - 0, "", 2) if False else None
    return s.svg()


def fig_to263_full():
    W, H = 180, 112
    s = Svg(W, H)
    # A top view
    ox, oy = 4, 12
    s.text(ox, 6, "A  WHAT YOU ARE LOOKING AT (TOP VIEW)", size=2.6, weight="bold")
    s.rect(ox + 30, oy + 4, 22, 26, sw=MED, fill="url(#hatchw)")
    for k in range(5):
        y = oy + 8 + k * 4.25
        s.rect(ox + 2, y - 1.4, 11.5, 2.8, sw=MED, fill="url(#hatchw)")
    s.rect(ox + 21, oy + 6, 23, 22, sw=THK, fill="#fff")
    s.rect(ox + 44, oy + 7.5, 5.5, 19, sw=MED, fill="#fff")
    for k in range(5):
        y = oy + 8 + k * 4.25
        s.rect(ox + 5, y - 0.6, 16, 1.2, sw=MED, fill="#fff")
    s.text(ox + 32.5, oy + 16, "U1", size=3.6, anchor="middle", weight="bold")
    s.text(ox + 32.5, oy + 20.5, "LM2592HV", size=2.0, anchor="middle")
    s.text(ox + 1, oy + 9, "1", size=2.0, anchor="end")
    s.text(ox + 1, oy + 9 + 4 * 4.25, "5", size=2.0, anchor="end")
    s.leader(ox + 50, oy + 27, ox + 60, oy + 31)
    s.text(ox + 61, oy + 31.6, "exposed tab pad:\nheat here", size=2.2)
    s.text(ox, oy + 42, "Five leads, 1.7 mm apart, on five small pads. Lead 3 (middle)\nand the metal tab are both ground: the tab is soldered too.\nThe board's text says LM2596HVS-5.0: fit the LM2592HVS-5.0.",
           size=2.2)
    # B, C side views
    def stage(x0, y0, label, n):
        y = y0 + 22
        s.text(x0, y0, label, size=2.6, weight="bold")
        s.rect(x0, y, 80, 4, sw=MED, fill=FR4)
        s.rect(x0 + 2, y - 0.45, 13, 0.45, sw=0, fill="#000")
        s.rect(x0 + 26, y - 0.45, 44, 0.45, sw=0, fill="#000")
        s.rect(x0 + 28, y - 9.5, 28, 8, sw=THK, fill="#fff")
        s.rect(x0 + 28, y - 1.5, 34, 1.05, sw=MED, fill="url(#hatchx)")
        s.path("M%s,%s l-9,0 q-3,0 -4,4.6 l-6,0" % (x0 + 28, y - 6), sw=MED)
        if n == 1:
            s.ellipse(x0 + 9.5, y - 1.3, 3.2, 1.2, sw=MED, fill=SOLDER)
            _iron_tip(s, x0 + 9, y - 2.6, -115, L=19)
            s.line(x0 + 42, y - 17, x0 + 42, y - 10.5, sw=MED, arrow="end")
            s.text(x0 + 44, y - 15, "hold down (tweezers)", size=2.0)
        else:
            s.path("M%s,%s L%s,%s Q%s,%s %s,%s Z" % (x0 + 62, y - 0.45, x0 + 69.5, y - 0.45, x0 + 64.5, y - 3.6,
                                                    x0 + 62, y - 1.5), sw=MED, fill=SOLDER)
            s.rect(x0 + 28, y - 0.45, 34, 0.95, sw=0, fill=SOLDER)
            _iron_tip(s, x0 + 66, y - 1.5, -55, L=18)
            solder_wire(s, x0 + 62.5, y - 2.4, ang=-140, L=14, d=1.2)
            s.line(x0 + 56, y + 6.5, x0 + 34, y + 6.5, sw=THIN, arrow="end")
            s.text(x0 + 45, y + 9.5, "solder runs under the tab", size=2.0, anchor="middle")
    stage(94, 6, "B  TACK ONE OUTER LEAD", 1)
    s.text(94, 36, "Flux all pads. Hold U1 down, line it up, touch\nONE outer lead. Check it is square, then solder\nthe other four small leads.", size=2.2)
    stage(94, 52, "C  FLOOD THE TAB", 2)
    s.text(94, 90, "Big chisel, 380-400 °C. Press the tip on the\nexposed pad and the tab edge at once. Feed\n1 mm solder until it runs under (8-15 s). Stop at 20 s,\nlet it cool 1 minute, try again.", size=2.2)
    s.text(ox, 76, "HOT AIR (if you have it)", size=2.5, weight="bold")
    s.text(ox, 80.5, "Easier: tin the tab pad lightly, flux, set U1 on it,\nheat from above at 350-380 °C with a large nozzle\nuntil the tab sinks and solder shows on all sides.\nThen solder the five leads with the iron.", size=2.2)
    return s.svg()
