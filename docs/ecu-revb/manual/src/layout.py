"""Page furniture for the manual: IKEA-style build guide, black and white.

Pictures carry the instructions; words are short lines that say what the
picture cannot (a number, a temperature, a warning). Every page is a fixed
Letter sheet and the build checks that nothing overflows (see build.py).

Page references are resolved in two passes: content.build() runs once to
learn which page each key landed on, then again with those numbers.
"""
from html import escape

DOC_NO = "JK-ECU-B-AM-02"
EDITION = "2nd edition, December 2026"

CSS = r"""
@page { size: 215.9mm 279.4mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Liberation Sans", Arial, Helvetica, sans-serif; color: #000; font-size: 9.4pt; line-height: 1.3; }
.page { width: 215.9mm; height: 279.4mm; position: relative; overflow: hidden; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; }
.top { position: absolute; left: 12mm; right: 12mm; top: 10mm; height: 22mm; display: flex; align-items: flex-start; gap: 4mm; }
.num { font-size: 46pt; font-weight: bold; line-height: 0.9; letter-spacing: -0.02em; min-width: 16mm; }
.num.cp { font-size: 15pt; border: 2.2pt solid #000; padding: 1.4mm 2.2mm; line-height: 1; margin-top: 1mm; min-width: 0; }
.ttl { flex: 1; padding-top: 1mm; }
.ttl .t { font-size: 14pt; font-weight: bold; letter-spacing: 0.01em; }
.ttl .s { font-size: 9pt; margin-top: 0.8mm; }
.chips { display: flex; flex-wrap: wrap; gap: 1.6mm; justify-content: flex-end; max-width: 92mm; padding-top: 1mm; }
.chip { border: 0.9pt solid #000; border-radius: 1.6mm; padding: 0.7mm 2mm; font-size: 8.4pt; white-space: nowrap; }
.chip b { font-size: 9.4pt; }
.chip.inv { background: #000; color: #fff; }
.body { position: absolute; left: 12mm; right: 12mm; top: 34mm; bottom: 16mm; overflow: hidden; }
.body.full { top: 12mm; }
.ftr { position: absolute; left: 12mm; right: 12mm; bottom: 7mm; height: 6mm; display: flex; justify-content: space-between; align-items: flex-end; font-size: 6.8pt; }
.ftr .pg { font-size: 12pt; font-weight: bold; }

h2 { font-size: 11pt; margin: 2mm 0 1.4mm 0; }
h3 { font-size: 9.6pt; margin: 2.4mm 0 1mm 0; }
p { margin: 0 0 1.6mm 0; }
.say { list-style: none; margin: 1.6mm 0 2mm 0; padding: 0; }
.say > li { position: relative; padding-left: 7.4mm; margin-bottom: 1.4mm; min-height: 5mm; }
.say > li > .b { position: absolute; left: 0; top: -0.3mm; width: 5mm; height: 5mm; border-radius: 50%; border: 0.9pt solid #000;
  font-size: 8pt; font-weight: bold; display: flex; align-items: center; justify-content: center; }
.say > li > .b.dot { width: 1.8mm; height: 1.8mm; background: #000; left: 1.6mm; top: 1.4mm; border: 0; }
.warn { border: 1.8pt solid #000; padding: 1.6mm 2.4mm 1.6mm 11mm; margin: 2mm 0; position: relative; font-weight: bold; }
.warn svg { position: absolute; left: 2mm; top: 50%; transform: translateY(-50%); }
.note { border-left: 1.6pt solid #000; padding: 0.4mm 0 0.4mm 2.6mm; margin: 2mm 0; }
.done { margin-top: 2.6mm; font-weight: bold; font-size: 9.6pt; }
.box { display: inline-block; width: 3.4mm; height: 3.4mm; border: 0.9pt solid #000; vertical-align: -0.6mm; margin-right: 1.4mm; }
.blank { display: inline-block; border-bottom: 0.6pt solid #000; min-width: 18mm; height: 3.6mm; vertical-align: -0.8mm; }
table.grid { border-collapse: collapse; width: 100%; font-size: 8.4pt; margin: 1mm 0 2mm 0; }
table.grid td, table.grid th { border: 0.5pt solid #000; padding: 0.7mm 1.6mm; text-align: left; vertical-align: top; }
table.grid th { font-weight: bold; border-bottom: 1.4pt solid #000; font-size: 7.6pt; letter-spacing: 0.03em; }
table.grid.tight td, table.grid.tight th { padding: 0.3mm 1.2mm; font-size: 7.2pt; }
table.grid td.big { font-size: 10pt; font-weight: bold; }
.figbox { margin: 1mm 0 2mm 0; }
.figbox.center { margin-left: auto; margin-right: auto; }
.fig { display: block; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; align-items: start; }
.two.wide-l { grid-template-columns: 1.35fr 1fr; }
.two.wide-r { grid-template-columns: 1fr 1.35fr; }
.small { font-size: 8pt; }
code, .mono { font-family: "Liberation Mono", monospace; font-size: 8.4pt; }
.cols2 { column-count: 2; column-gap: 7mm; }
.cols2 > * { break-inside: avoid; }
"""

TRI = ('<svg width="6.4mm" height="5.8mm" viewBox="0 0 10 9"><path d="M5,0.4 L9.6,8.6 L0.4,8.6 Z" '
       'fill="#000"/><path d="M5,2.6 L5,5.9" stroke="#fff" stroke-width="1.1" stroke-linecap="round"/>'
       '<circle cx="5" cy="7.3" r="0.62" fill="#fff"/></svg>')


class Doc:
    def __init__(self, refs=None):
        self.pages = []
        self.keys = {}            # key -> page number (this pass)
        self.refs = refs or {}    # key -> page number (previous pass)
        self.figs = 0

    def ref(self, key):
        n = self.refs.get(key)
        return "page %s" % n if n else "page ?"

    def page(self, title, body, num=None, sub=None, chips=(), tag="", key=None, header=True, cp=False):
        n = len(self.pages) + 1
        if key:
            self.keys[key] = n
        if not header:
            self.pages.append('<div class="page">%s</div>' % body)
            return n
        numh = ""
        if num is not None:
            numh = '<div class="num%s">%s</div>' % (" cp" if cp else "", num)
        ch = "".join('<span class="chip%s">%s</span>' % (" inv" if c.startswith("!") else "", c.lstrip("!"))
                     for c in chips)
        top = ('<div class="top">%s<div class="ttl"><div class="t">%s</div>%s</div><div class="chips">%s</div></div>' % (
            numh, escape(title), '<div class="s">%s</div>' % sub if sub else "", ch))
        ftr = ('<div class="ftr"><span>%s</span><span class="pg">%d</span><span>JUNKR ECU rev B &nbsp;|&nbsp; %s</span></div>'
               % (escape(tag.upper()), n, DOC_NO))
        self.pages.append('<div class="page">%s<div class="body">%s</div>%s</div>' % (top, body, ftr))
        return n

    def fig(self, svg, width="100%", center=False, **_):
        self.figs += 1
        svg = svg.replace('<svg class="fig"', '<svg class="fig" style="width:100%"', 1)
        return '<div class="figbox%s" style="width:%s">%s</div>' % (" center" if center else "", width, svg)

    def html(self):
        return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>JUNKR ECU rev B Build Guide</title>'
                '<style>%s</style></head><body>%s</body></html>') % (CSS, "".join(self.pages))


# ------------------------------------------------------------ text helpers
def say(*items, start=1, dots=False):
    """Short numbered lines; the numbers match the bubbles in the picture above."""
    out = []
    for i, t in enumerate(items):
        b = '<span class="b dot"></span>' if dots else '<span class="b">%d</span>' % (start + i)
        out.append("<li>%s%s</li>" % (b, t))
    return '<ul class="say">%s</ul>' % "".join(out)


def warn(t):
    return '<div class="warn">%s%s</div>' % (TRI, t)


def note(t):
    return '<div class="note">%s</div>' % t


def done(t="Done"):
    return '<div class="done"><span class="box"></span>%s</div>' % t


def grid(rows, head, cls=""):
    h = "<tr>%s</tr>" % "".join("<th>%s</th>" % c for c in head)
    return '<table class="grid %s">%s%s</table>' % (cls, h, "".join(
        "<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows))


def two(a, b, cls=""):
    return '<div class="two %s"><div>%s</div><div>%s</div></div>' % (cls, a, b)


BOX = '<span class="box"></span>'
