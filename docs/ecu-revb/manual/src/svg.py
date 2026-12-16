"""Tiny SVG kit for black-and-white repair-manual line art.

Every drawing is in millimetres of its own canvas. Line weights follow the
manual's convention:
    THIN 0.18  hidden / background parts, dimension lines
    MED  0.35  ordinary outlines
    THK  0.7   the part you are working on, board edges
Meaning is carried by weight, dash and fill (hatch, dots, solid), never colour.
"""
import math
from html import escape

THIN, MED, THK, XTHK = 0.18, 0.35, 0.7, 1.1
FONT = "Liberation Sans, Arial, Helvetica, sans-serif"


def f(v):
    s = "%.3f" % v
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


DEFS = """
<defs>
 <pattern id="hatch" patternUnits="userSpaceOnUse" width="1.2" height="1.2" patternTransform="rotate(45)">
  <line x1="0" y1="0" x2="0" y2="1.2" stroke="#000" stroke-width="0.22"/></pattern>
 <pattern id="hatchw" patternUnits="userSpaceOnUse" width="2.2" height="2.2" patternTransform="rotate(45)">
  <line x1="0" y1="0" x2="0" y2="2.2" stroke="#000" stroke-width="0.18"/></pattern>
 <pattern id="hatchx" patternUnits="userSpaceOnUse" width="1.4" height="1.4" patternTransform="rotate(45)">
  <line x1="0" y1="0" x2="0" y2="1.4" stroke="#000" stroke-width="0.2"/>
  <line x1="0" y1="0" x2="1.4" y2="0" stroke="#000" stroke-width="0.2"/></pattern>
 <pattern id="hatchr" patternUnits="userSpaceOnUse" width="1.2" height="1.2" patternTransform="rotate(-45)">
  <line x1="0" y1="0" x2="0" y2="1.2" stroke="#000" stroke-width="0.22"/></pattern>
 <pattern id="dots" patternUnits="userSpaceOnUse" width="1.1" height="1.1">
  <circle cx="0.55" cy="0.55" r="0.16" fill="#000"/></pattern>
 <pattern id="dotsl" patternUnits="userSpaceOnUse" width="1.6" height="1.6">
  <circle cx="0.8" cy="0.8" r="0.13" fill="#000"/></pattern>
 <pattern id="grain" patternUnits="userSpaceOnUse" width="2" height="2">
  <circle cx="0.4" cy="0.5" r="0.18" fill="#000"/><circle cx="1.4" cy="1.5" r="0.12" fill="#000"/>
  <circle cx="1.5" cy="0.4" r="0.1" fill="#000"/></pattern>
 <marker id="ah" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="3.4" markerHeight="3.4" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
  <path d="M0,1.2 L10,5 L0,8.8 z" fill="#000"/></marker>
 <marker id="ahs" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="2.6" markerHeight="2.6" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
  <path d="M0,1.5 L10,5 L0,8.5 z" fill="#000"/></marker>
 <marker id="dot" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="1.6" markerHeight="1.6" markerUnits="userSpaceOnUse">
  <circle cx="5" cy="5" r="4.5" fill="#000"/></marker>
 <marker id="ahb" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
  <path d="M0,0.5 L10,5 L0,9.5 z" fill="#000"/></marker>
</defs>
"""


def tw(t, size):
    """approximate width of a line of Liberation Sans text"""
    w = 0.0
    for ch in t:
        w += 0.68 if ch.isupper() or ch in "MW@%" else (0.3 if ch in "il.,:;'|!()[] " else 0.53)
    return w * size


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.items = []

    # ---- primitives -------------------------------------------------------
    def raw(self, s):
        self.items.append(s)
        return self

    @staticmethod
    def _st(sw=MED, dash=None, fill="none", cap="round", join="round", extra=""):
        s = 'stroke="#000" stroke-width="%s" fill="%s" stroke-linecap="%s" stroke-linejoin="%s"' % (
            f(sw), fill, cap, join)
        if dash:
            s += ' stroke-dasharray="%s"' % dash
        if sw == 0:
            s = 'stroke="none" fill="%s"' % fill
        return s + extra

    def line(self, x1, y1, x2, y2, sw=MED, dash=None, arrow=None, cap="round"):
        m = ""
        if arrow:
            ends = {"end": ' marker-end="url(#%s)"', "start": ' marker-start="url(#%s)"',
                    "both": ' marker-start="url(#%s)" marker-end="url(#%s)"'}
            kind = arrow if arrow in ends else "end"
            mk = "ahs" if sw <= THIN + 0.01 else "ah"
            m = ends[kind].replace("%s", mk)
        return self.raw('<line x1="%s" y1="%s" x2="%s" y2="%s" %s%s/>' % (
            f(x1), f(y1), f(x2), f(y2), self._st(sw, dash, cap=cap), m))

    def poly(self, pts, sw=MED, fill="none", close=True, dash=None, arrow=None):
        tag = "polygon" if close else "polyline"
        m = ' marker-end="url(#%s)"' % ("ahs" if sw <= THIN + 0.01 else "ah") if arrow else ""
        return self.raw('<%s points="%s" %s%s/>' % (
            tag, " ".join("%s,%s" % (f(x), f(y)) for x, y in pts), self._st(sw, dash, fill), m))

    def rect(self, x, y, w, h, sw=MED, fill="none", r=0, dash=None):
        return self.raw('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" %s/>' % (
            f(x), f(y), f(w), f(h), f(r), self._st(sw, dash, fill)))

    def circle(self, cx, cy, r, sw=MED, fill="none", dash=None):
        return self.raw('<circle cx="%s" cy="%s" r="%s" %s/>' % (f(cx), f(cy), f(r), self._st(sw, dash, fill)))

    def ellipse(self, cx, cy, rx, ry, sw=MED, fill="none", dash=None):
        return self.raw('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" %s/>' % (
            f(cx), f(cy), f(rx), f(ry), self._st(sw, dash, fill)))

    def path(self, d, sw=MED, fill="none", dash=None, arrow=None):
        m = ' marker-end="url(#%s)"' % ("ahs" if sw <= THIN + 0.01 else "ah") if arrow else ""
        return self.raw('<path d="%s" %s%s/>' % (d, self._st(sw, dash, fill), m))

    def text(self, x, y, s, size=3.0, anchor="start", weight="normal", italic=False, rot=0, fill="#000",
             family=None, spacing=None):
        tr = ' transform="rotate(%s %s %s)"' % (f(rot), f(x), f(y)) if rot else ""
        st = ' font-style="italic"' if italic else ""
        ls = ' letter-spacing="%s"' % f(spacing) if spacing is not None else ""
        lines = str(s).split("\n")
        out = []
        for i, ln in enumerate(lines):
            out.append('<text x="%s" y="%s" font-family="%s" font-size="%s" text-anchor="%s" font-weight="%s" fill="%s"%s%s%s>%s</text>' % (
                f(x), f(y + i * size * 1.18), family or FONT, f(size), anchor, weight, fill, st, ls, tr, escape(ln)))
        return self.raw("".join(out))

    # ---- manual furniture -------------------------------------------------
    def bubble(self, x, y, n, r=2.3, size=None, inv=False):
        """Circled callout number. inv = white on black."""
        self.circle(x, y, r, sw=MED if not inv else 0, fill="#000" if inv else "#fff")
        if not inv:
            self.circle(x, y, r, sw=MED)
        return self.text(x, y + (size or r * 1.05) * 0.36, str(n), size=size or r * 1.05, anchor="middle",
                         weight="bold", fill="#fff" if inv else "#000")

    def leader(self, x1, y1, x2, y2, sw=THIN, dot=True):
        """Leader from a part (x1,y1, small dot) to a label point (x2,y2)."""
        self.line(x1, y1, x2, y2, sw=sw)
        if dot:
            self.circle(x1, y1, 0.45, sw=0, fill="#000")
        return self

    def label(self, x, y, s, size=2.6, anchor="start", box=False, weight="normal", pad=0.9):
        if box:
            lines = str(s).split("\n")
            wid = max(tw(l, size) for l in lines) + 2 * pad
            hgt = len(lines) * size * 1.18 + pad * 1.2
            x0 = x if anchor == "start" else (x - wid if anchor == "end" else x - wid / 2)
            self.rect(x0, y - size - pad * 0.4, wid, hgt, sw=THIN, fill="#fff")
            tx = x0 + pad if anchor == "start" else (x0 + wid - pad if anchor == "end" else x0 + wid / 2)
            return self.text(tx, y, s, size=size, anchor=anchor, weight=weight)
        return self.text(x, y, s, size=size, anchor=anchor, weight=weight)

    def dim(self, x1, y1, x2, y2, txt, off=3.0, size=2.4, ext=True):
        """Dimension line between two points, offset to the left of the direction."""
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        a1 = (x1 + nx * off, y1 + ny * off)
        a2 = (x2 + nx * off, y2 + ny * off)
        if ext:
            self.line(x1 + nx * 0.6, y1 + ny * 0.6, a1[0] + nx * 1.0, a1[1] + ny * 1.0, sw=THIN)
            self.line(x2 + nx * 0.6, y2 + ny * 0.6, a2[0] + nx * 1.0, a2[1] + ny * 1.0, sw=THIN)
        self.line(a1[0], a1[1], a2[0], a2[1], sw=THIN, arrow="both")
        mx, my = (a1[0] + a2[0]) / 2 + nx * 1.4, (a1[1] + a2[1]) / 2 + ny * 1.4
        ang = math.degrees(math.atan2(dy, dx))
        if ang > 90 or ang < -90:
            ang += 180
        return self.text(mx, my + size * 0.35, txt, size=size, anchor="middle", rot=ang if abs(ang) > 1 else 0)

    def okng(self, x, y, ok, size=3.4):
        """Toyota-style OK / NG tag."""
        w = size * 2.1
        if ok:
            self.rect(x - w / 2, y - size * 0.95, w, size * 1.3, sw=MED, fill="#fff", r=size * 0.6)
            return self.text(x, y, "OK", size=size, anchor="middle", weight="bold")
        self.rect(x - w / 2, y - size * 0.95, w, size * 1.3, sw=0, fill="#000", r=size * 0.6)
        return self.text(x, y, "NG", size=size, anchor="middle", weight="bold", fill="#fff")

    def arc_arrow(self, cx, cy, r, a0, a1, sw=MED):
        p0 = (cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0)))
        p1 = (cx + r * math.cos(math.radians(a1)), cy + r * math.sin(math.radians(a1)))
        large = 1 if abs(a1 - a0) > 180 else 0
        sweep = 1 if a1 > a0 else 0
        return self.path("M%s,%s A%s,%s 0 %d %d %s,%s" % (f(p0[0]), f(p0[1]), f(r), f(r), large, sweep,
                                                            f(p1[0]), f(p1[1])), sw=sw, arrow=True)

    def group(self, tx=0, ty=0, k=1.0):
        self.items.append('<g transform="translate(%s %s) scale(%s)">' % (f(tx), f(ty), f(k)))
        return self

    def end(self):
        self.items.append('</g>')
        return self

    def svg(self, width=None, cls="fig"):
        wattr = ' style="width:%s"' % width if width else ""
        return ('<svg class="%s" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s"%s>%s%s</svg>' % (
            cls, f(self.w), f(self.h), wattr, DEFS, "".join(self.items)))
