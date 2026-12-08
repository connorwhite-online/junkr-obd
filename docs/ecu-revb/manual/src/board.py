"""Board views of the rev B carrier, drawn from the real KiCad layout.

top view    : as you look at the component side (J1 along the top edge)
bottom view : the board turned over left-to-right (mirror in x), as you
              hold it to solder the through-hole pins
"""
import math

import pcbgeo
from svg import MED, THIN, THK, XTHK, Svg

G = pcbgeo.load()
BW, BH = 200.0, 140.0
HOLES = [(4, 4), (196, 4), (4, 136), (196, 136)]  # placeholder, replaced below

# Hand-fitted parts (everything else came fitted from JLCPCB)
HAND = ["J1", "J2", "J3", "J4", "J7", "J8", "J9", "J10", "U1", "C1", "C3",
        "Q4", "Q5", "Q7", "K1", "K2", "U2"]


def mounting_holes():
    out = []
    for r, d in G.items():
        if r and r.startswith("H"):
            out.append(d["xy"])
    return out


def _shapes(d, layers=("F.Fab",)):
    for lay in layers:
        for e in d["geo"].get(lay, []):
            yield e


def _bbox(d, layer="F.Fab"):
    xs, ys = [], []
    for e in _shapes(d, (layer,)):
        if e[0] in ("line", "arc"):
            pts = e[1:]
        elif e[0] == "poly":
            pts = e[1]
        else:
            (cx, cy), r = e[1], e[2]
            pts = [(cx - r, cy - r), (cx + r, cy + r)]
        for x, y in pts:
            xs.append(x)
            ys.append(y)
    if not xs:
        for p in d["pads"]:
            xs.append(p["xy"][0])
            ys.append(p["xy"][1])
    return min(xs), min(ys), max(xs), max(ys)


def bbox(ref):
    d = G[ref]
    if ref in ("J2", "J3", "J4"):
        xs = [p["xy"][0] for p in d["pads"]]
        ys = [p["xy"][1] for p in d["pads"]]
        return min(xs) - 1.6, min(ys) - 1.6, max(xs) + 1.6, max(ys) + 1.6
    return _bbox(d)


def center(ref):
    x0, y0, x1, y1 = bbox(ref)
    return (x0 + x1) / 2, (y0 + y1) / 2


_CLIP = 0


class BoardView:
    """One drawing of the board (or a crop of it)."""

    def __init__(self, side="top", crop=None, margin=(30, 14, 30, 14), scale=1.0):
        self.side = side
        self.crop = crop or (0, 0, BW, BH)
        cx0, cy0, cx1, cy1 = self.crop
        self.ml, self.mt, self.mr, self.mb = margin
        self.s = scale
        self.W = (cx1 - cx0) * scale + self.ml + self.mr
        self.H = (cy1 - cy0) * scale + self.mt + self.mb
        self.svg = Svg(self.W, self.H)
        global _CLIP
        _CLIP += 1
        self.cid = _CLIP
        self.svg.raw('<clipPath id="bc%d"><rect x="%s" y="%s" width="%s" height="%s"/></clipPath>' % (
            self.cid, self.ml - 0.01, self.mt - 0.01, (cx1 - cx0) * scale + 0.02, (cy1 - cy0) * scale + 0.02))

    # board mm -> canvas
    def P(self, x, y):
        cx0, cy0, cx1, cy1 = self.crop
        if self.side == "bottom":
            x = BW - x
            cx0b = BW - cx1
            return self.ml + (x - cx0b) * self.s, self.mt + (y - cy0) * self.s
        return self.ml + (x - cx0) * self.s, self.mt + (y - cy0) * self.s

    def inside(self, x, y, pad=0):
        cx0, cy0, cx1, cy1 = self.crop
        return cx0 - pad <= x <= cx1 + pad and cy0 - pad <= y <= cy1 + pad

    # ---------------------------------------------------------------------
    def outline(self, holes=True):
        s = self.svg
        cx0, cy0, cx1, cy1 = self.crop
        x0, y0 = self.P(0, 0)
        x1, y1 = self.P(BW, BH)
        x0, x1 = min(x0, x1), max(x0, x1)
        clip = 'clip-path="url(#bc%d)"' % (self.cid)
        s.raw('<g %s>' % clip)
        s.rect(x0, y0, x1 - x0, y1 - y0, sw=XTHK, fill="#fff")
        if holes:
            for (hx, hy) in mounting_holes():
                X, Y = self.P(hx, hy)
                s.circle(X, Y, 1.6 * self.s, sw=MED)
                s.circle(X, Y, 3.0 * self.s, sw=THIN, dash="0.6 0.6")
        s.raw('</g>')
        # crop break lines
        full = self.crop == (0, 0, BW, BH)
        if not full:
            X0, Y0 = self.P(cx0, cy0)
            X1, Y1 = self.P(cx1, cy1)
            X0, X1 = min(X0, X1), max(X0, X1)
            s.rect(X0, Y0, X1 - X0, Y1 - Y0, sw=THIN, dash="2.5 0.8 0.5 0.8")

    def part(self, ref, style="bg"):
        """style: bg (thin), done (medium), new (thick + hatch), ghost (dashed), focus (thick, no hatch)."""
        if ref not in G:
            return
        d = G[ref]
        s = self.svg
        x0, y0, x1, y1 = bbox(ref)
        if not (self.inside(x0, y0, 5) or self.inside(x1, y1, 5)):
            return
        sw = {"bg": THIN * 0.8, "done": MED * 0.8, "new": THK, "ghost": THIN, "focus": THK}[style]
        dash = "0.8 0.6" if style == "ghost" else None
        clip = 'clip-path="url(#bc%d)"' % (self.cid)
        s.raw('<g %s>' % clip)
        if ref in ("J2", "J3", "J4"):
            # tail pads: draw pad rings, big pads double ring
            for p in d["pads"]:
                X, Y = self.P(*p["xy"])
                r = p["size"][0] / 2 * self.s
                fill = "url(#hatch)" if style == "new" else "#fff"
                s.circle(X, Y, r, sw=sw if style != "bg" else THIN, fill=fill)
                if p["drill"] >= 1.4:
                    s.circle(X, Y, r * 0.45, sw=THIN, fill="#000" if style == "new" else "none")
            s.raw("</g>")
            return
        bx0, by0 = self.P(x0, y0)
        bx1, by1 = self.P(x1, y1)
        bx0, bx1 = min(bx0, bx1), max(bx0, bx1)
        if style == "new":
            s.rect(bx0, by0, bx1 - bx0, by1 - by0, sw=0, fill="url(#hatch)")
        elif style in ("done", "focus"):
            s.rect(bx0, by0, bx1 - bx0, by1 - by0, sw=0, fill="#fff")
        for e in _shapes(d):
            if e[0] == "line":
                a, b = self.P(*e[1]), self.P(*e[2])
                s.line(a[0], a[1], b[0], b[1], sw=sw, dash=dash)
            elif e[0] == "poly":
                s.poly([self.P(*p) for p in e[1]], sw=sw, dash=dash)
            elif e[0] == "circle":
                c = self.P(*e[1])
                s.circle(c[0], c[1], e[2] * self.s, sw=sw, dash=dash,
                         fill="url(#hatch)" if style == "new" else "none")
            elif e[0] == "arc":
                a, m, b = (self.P(*p) for p in e[1:])
                s.poly([a, m, b], sw=sw, close=False, dash=dash)
        if style in ("new", "focus", "done") and ref not in ("U2", "J1"):
            # pads on top for through-hole parts, so the pin pattern reads
            for p in d["pads"]:
                if p["type"] != "thru_hole" or not p["num"]:
                    continue
                X, Y = self.P(*p["xy"])
                s.circle(X, Y, max(0.45, p["size"][0] / 2.4) * self.s, sw=THIN, fill="#fff")
        s.raw("</g>")

    def smd_background(self):
        for ref in G:
            if ref and ref not in HAND and not ref.startswith("H"):
                self.part(ref, "bg")

    def pads(self, refs, filled=True, numbers=False, size=1.6, only=None, ring=False):
        """Through-hole pads of refs, as seen from this side. filled = solder here."""
        s = self.svg
        for ref in refs:
            for p in G[ref]["pads"]:
                if p["type"] != "thru_hole" or not p["num"]:
                    continue
                if only and p["num"] not in only:
                    continue
                if not self.inside(*p["xy"]):
                    continue
                X, Y = self.P(*p["xy"])
                r = max(p["size"][0], p["size"][1]) / 2 * self.s
                if p["shape"] == "rect" or p["shape"] == "roundrect":
                    s.rect(X - r, Y - r, 2 * r, 2 * r, sw=THIN, fill="#000" if filled else "#fff")
                else:
                    s.circle(X, Y, r, sw=THIN, fill="#000" if filled else "#fff")
                if ring:
                    s.circle(X, Y, r * 0.45, sw=0, fill="#fff")
                if numbers:
                    s.text(X, Y - r - 0.5, p["num"], size=size, anchor="middle")

    def label_side(self):
        s = self.svg
        t = "COMPONENT SIDE (TOP)" if self.side == "top" else "SOLDER SIDE (BOTTOM): BOARD TURNED OVER LEFT-TO-RIGHT"
        s.text(self.ml, self.mt - 9, t, size=4.0, weight="bold")
        X0, Y0 = self.P(0, 0)
        X1, _ = self.P(BW, 0)
        s.text((X0 + X1) / 2, Y0 - 2.4, "HARNESS EDGE", size=3.4, anchor="middle")

    def edge_tags(self):
        """Name the edges so the reader can orient the board."""
        s = self.svg
        X0, Y0 = self.P(0, 0)
        X1, Y1 = self.P(BW, BH)
        xm = (X0 + X1) / 2
        if self.crop == (0, 0, BW, BH):
            s.text(xm, Y0 - 2.2, "▲  HARNESS EDGE (J1: TRUCK PLUGS CLICK IN HERE)", size=2.4, anchor="middle",
                   weight="bold")

    def callouts(self, items, side_pref=None, size=4.0, box=True):
        """items: list of (ref or (x,y), text). Labels go to the side margins, stacked."""
        s = self.svg
        left, right = [], []
        cx0, cy0, cx1, cy1 = self.crop
        midx = self.ml + (cx1 - cx0) * self.s / 2
        for it in items:
            tgt, txt = it[0], it[1]
            pref = it[2] if len(it) > 2 else side_pref
            if isinstance(tgt, str):
                x, y = center(tgt)
            else:
                x, y = tgt
            X, Y = self.P(x, y)
            side = pref or ("left" if X < midx else "right")
            (left if side == "left" else right).append([Y, X, txt])
        for lst, side in ((left, "left"), (right, "right")):
            lst.sort()
            gap = size * 1.18
            # spread
            ys = []
            for Y, X, txt in lst:
                nl = txt.count("\n") + 1
                ys.append(Y)
            pos = []
            last = -1e9
            for (Y, X, txt) in lst:
                nl = txt.count("\n") + 1
                y = max(Y, last + gap * 0.6 + 1.4)
                pos.append(y)
                last = y + (nl - 1) * gap + gap * 0.6
            # if we ran off the bottom, push up
            over = (pos[-1] if pos else 0) - (self.H - 3)
            if over > 0:
                pos = [p - over for p in pos]
            for (Y, X, txt), ly in zip(lst, pos):
                if side == "left":
                    lx = self.ml - 3
                    s.leader(X, Y, lx + 1.2, ly - size * 0.35)
                    s.label(lx, ly, txt, size=size, anchor="end", box=box)
                else:
                    lx = self.W - self.mr + 3
                    s.leader(X, Y, lx - 1.2, ly - size * 0.35)
                    s.label(lx, ly, txt, size=size, anchor="start", box=box)

    def render(self):
        return self.svg.svg()


def view(side="top", new=(), done=(), ghost=None, callouts=(), crop=None, margin=(56, 16, 56, 8), scale=1.0,
         bottom_pads=None, title=True, smd=True, focus=(), extra=None):
    if callouts:
        # widen a side margin if its callout labels would not fit
        t = BoardView(side, crop=crop, margin=margin, scale=scale)
        cx0, cy0, cx1, cy1 = t.crop
        midx = t.ml + (cx1 - cx0) * t.s / 2
        need = {"left": 0, "right": 0}
        for it in callouts:
            tgt = it[0]
            x, y = center(tgt) if isinstance(tgt, str) else tgt
            sd = it[2] if len(it) > 2 else ("left" if t.P(x, y)[0] < midx else "right")
            w = max(len(l) for l in str(it[1]).split("\n")) * 4.0 * 0.56 + 1.8 + 5
            need[sd] = max(need[sd], w)
        margin = (max(margin[0], need["left"]), margin[1], max(margin[2], need["right"]), margin[3])
    v = BoardView(side, crop=crop, margin=margin, scale=scale)
    v.outline()
    if side == "top":
        if smd:
            v.smd_background()
        for r in HAND:
            if r in new or r in focus:
                continue
            if r in done:
                v.part(r, "done")
            elif ghost is None or r in ghost:
                v.part(r, "ghost")
        for r in focus:
            v.part(r, "focus")
        for r in new:
            v.part(r, "new")
    else:
        # bottom: every hand part's through-hole pads, open; the step's pads filled
        allp = [r for r in HAND if r not in ("U1",)]
        v.pads([r for r in allp if r not in (bottom_pads or new)], filled=False)
        v.pads([r for r in done if r not in (bottom_pads or new)], filled=False, ring=True)
        v.pads(list(bottom_pads or new), filled=True)
    if extra:
        extra(v)
    if title:
        v.label_side()
    if callouts:
        v.callouts(list(callouts))
    return v.render()


def tail_map(side="top", crop=(44, 13, 157, 38.5), scale=1.55, mark=None, numbers=True):
    """Zoom on J1 + the three tail pad rows with every pin number.
    mark: {(plug, pin): text} to highlight."""
    PL = {"J2": "E5", "J3": "E6", "J4": "E8"}
    v = BoardView(side, crop=crop, margin=(6, 14, 6, 10), scale=scale)
    v.outline(holes=False)
    s = v.svg
    # J1 pins (both rows) as small open circles
    for p in G["J1"]["pads"]:
        if not p["num"]:
            continue
        X, Y = v.P(*p["xy"])
        s.circle(X, Y, 0.55 * scale, sw=THIN, fill="#fff")
    X0, Y0 = v.P(crop[0] + 2, 17.2)
    s.text((v.P(44, 0)[0] + v.P(157, 0)[0]) / 2, v.P(0, 15.6)[1], "J1 pins (harness header)", size=2.6, anchor="middle")
    for ref, plug in PL.items():
        xs = []
        for p in G[ref]["pads"]:
            X, Y = v.P(*p["xy"])
            xs.append(X)
            big = p["drill"] >= 1.4
            n = int(p["num"])
            hl = mark and (plug, n) in mark
            r = (1.15 if big else 0.95) * scale
            s.circle(X, Y, r, sw=THK if big else MED, fill="#000" if hl else "#fff")
            if numbers:
                row1 = p["xy"][1] < 29
                s.text(X, Y + (-r - 0.7 if row1 else r + 2.3), str(n), size=1.9, anchor="middle",
                       weight="bold" if big else "normal")
        s.text((min(xs) + max(xs)) / 2, v.P(0, 37.4)[1], "%s  (%s)" % (plug, ref), size=2.8, anchor="middle",
               weight="bold")
    t = "TAIL PADS, TOP VIEW" if side == "top" else "TAIL PADS FROM BELOW (SOLDER SIDE, BOARD TURNED OVER)"
    s.text(6, 6, t, size=2.8, weight="bold")
    return s.svg()
