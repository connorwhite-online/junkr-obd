"""Page furniture for the manual: Toyota repair-manual look, black and white.

Every page is a fixed Letter sheet. Content is written page by page, so the
build checks that nothing overflows (see build.py).
"""
from html import escape

DOC_NO = "JK-ECU-B-AM-01"
EDITION = "1st edition, December 2026"

# section code, title, tab position (0..n)
SECTIONS = [
    ("IN", "INTRODUCTION"),
    ("SF", "SAFETY"),
    ("TL", "TOOLS AND MATERIALS"),
    ("PK", "PARTS AND BOARD CHECK"),
    ("SS", "SOLDERING SCHOOL"),
    ("CR", "CRIMPING SCHOOL"),
    ("AS", "ASSEMBLY"),
    ("TT", "TESTS AND FIRST POWER"),
    ("FI", "FINAL INSPECTION"),
    ("TS", "TROUBLESHOOTING"),
    ("AP", "APPENDIX"),
]
SEC_TITLE = dict(SECTIONS)
SEC_IDX = {c: i for i, (c, _) in enumerate(SECTIONS)}

CSS = r"""
@page { size: 215.9mm 279.4mm; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; }
body { font-family: "Liberation Sans", Arial, Helvetica, sans-serif; color: #000; font-size: 8.6pt; line-height: 1.32; }
.page { width: 215.9mm; height: 279.4mm; position: relative; overflow: hidden; page-break-after: always; break-after: page; }
.page:last-child { page-break-after: auto; }
.hdr { position: absolute; left: 14mm; right: 14mm; top: 9mm; height: 13mm; border-bottom: 1.6pt solid #000; display: flex; align-items: flex-end; padding-bottom: 1.6mm; }
.hdr .l { width: 38mm; font-size: 6.8pt; line-height: 1.15; letter-spacing: 0.02em; }
.hdr .c { flex: 1; text-align: center; font-size: 12.5pt; font-weight: bold; letter-spacing: 0.06em; }
.hdr .r { width: 38mm; text-align: right; font-size: 15pt; font-weight: bold; letter-spacing: 0.04em; }
.sub { position: absolute; left: 14mm; right: 14mm; top: 22.8mm; font-size: 7pt; font-weight: bold; letter-spacing: 0.05em; padding-top: 0.6mm; border-top: 0.4pt solid #000; margin-top: 0.7mm;}
.body { position: absolute; left: 14mm; right: 14mm; top: 28.5mm; bottom: 17mm; overflow: hidden; }
.ftr { position: absolute; left: 14mm; right: 14mm; bottom: 9mm; height: 6mm; border-top: 0.5pt solid #000; font-size: 6.6pt; display: flex; justify-content: space-between; align-items: flex-end; }
.tab { position: absolute; right: 0; width: 7mm; height: 18mm; background: #000; color: #fff; font-weight: bold; font-size: 8.5pt; display: flex; align-items: center; justify-content: center; writing-mode: vertical-rl; letter-spacing: 0.12em; }
.tabs-ghost { position: absolute; right: 0; width: 2.2mm; border-left: 0.4pt solid #000; }

h2 { font-size: 10.5pt; margin: 0 0 1.6mm 0; letter-spacing: 0.04em; }
h3 { font-size: 9.2pt; margin: 2.4mm 0 1mm 0; letter-spacing: 0.03em; }
p { margin: 0 0 1.6mm 0; }
.step { display: flex; gap: 2mm; margin: 2.6mm 0 0.6mm 0; align-items: baseline; }
.step .n { font-weight: bold; font-size: 9.6pt; min-width: 6mm; }
.step .t { font-weight: bold; font-size: 9.4pt; letter-spacing: 0.03em; }
.ind { margin-left: 8mm; }
ol.subl { list-style: none; margin: 0.6mm 0 1.2mm 8mm; padding: 0; counter-reset: sub; }
ol.subl > li { counter-increment: sub; position: relative; padding-left: 6mm; margin-bottom: 0.9mm; }
ol.subl > li::before { content: "(" counter(sub, lower-alpha) ")"; position: absolute; left: 0; }
ul.dash { list-style: none; margin: 0.4mm 0 1.2mm 0; padding: 0; }
ul.dash > li { position: relative; padding-left: 4mm; margin-bottom: 0.7mm; }
ul.dash > li::before { content: "–"; position: absolute; left: 0.6mm; }
ul.box { list-style: none; margin: 0.4mm 0 1.2mm 0; padding: 0; }
ul.box > li { position: relative; padding-left: 5.4mm; margin-bottom: 1.0mm; }
ul.box > li::before { content: ""; position: absolute; left: 0.4mm; top: 0.5mm; width: 2.6mm; height: 2.6mm; border: 0.8pt solid #000; }

.hint { margin: 1.2mm 0 1.6mm 8mm; }
.hint b.k { letter-spacing: 0.04em; }
.notice { border: 0.9pt solid #000; padding: 1.4mm 2.4mm; margin: 1.8mm 0 2mm 8mm; }
.caution { border: 2.2pt solid #000; padding: 1.6mm 2.6mm 1.6mm 12mm; margin: 1.8mm 0 2.2mm 0; position: relative; }
.caution .tri { position: absolute; left: 2mm; top: 50%; transform: translateY(-50%); }
.k { font-weight: bold; }
.spec { border-collapse: collapse; margin: 1mm 0 2mm 8mm; font-size: 8.2pt; }
.spec td, .spec th { border: 0.6pt solid #000; padding: 0.8mm 2mm; text-align: left; vertical-align: top; }
.spec th { font-weight: bold; background: #fff; border-bottom: 1.2pt solid #000; }
table.grid { border-collapse: collapse; width: 100%; font-size: 7.6pt; margin: 1mm 0 2mm 0; }
table.grid td, table.grid th { border: 0.5pt solid #000; padding: 0.55mm 1.3mm; text-align: left; vertical-align: top; }
table.grid th { font-weight: bold; border-bottom: 1.2pt solid #000; }
table.grid.tight td, table.grid.tight th { padding: 0.25mm 1.1mm; font-size: 7.0pt; }
.fig { display: block; }
.figbox { margin: 1.4mm 0 4mm 0; position: relative; }
.figbox .fid { position: absolute; right: 0; bottom: -3.2mm; font-size: 5.8pt; letter-spacing: 0.05em; }
.figbox.center { margin-left: auto; margin-right: auto; }
.cap { font-size: 7.2pt; font-style: italic; margin-top: 0.6mm; }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; align-items: start; }
.two.wide-l { grid-template-columns: 1.25fr 1fr; }
.two.wide-r { grid-template-columns: 1fr 1.25fr; }
.cols2 { column-count: 2; column-gap: 7mm; }
.cols2 > * { break-inside: avoid; }
.small { font-size: 7.6pt; }
.tiny { font-size: 6.8pt; }
.cover { position: absolute; inset: 0; }
.rule { border-top: 0.8pt solid #000; margin: 2mm 0; }
.boxed { border: 0.6pt solid #000; padding: 2mm 2.6mm; margin: 1.6mm 0; }
.time { float: right; font-size: 7.4pt; font-weight: bold; border: 0.8pt solid #000; padding: 0.4mm 1.6mm; margin-left: 2mm; }
.toc td { padding: 0.9mm 1mm; font-size: 9pt; border-bottom: 0.4pt dotted #000; }
.toc td.code { font-weight: bold; width: 12mm; }
.toc td.pg { text-align: right; width: 18mm; }
.symbol { display: inline-block; border: 0.8pt solid #000; padding: 0 1.4mm; font-weight: bold; font-size: 7.6pt; }
.check { display: inline-block; width: 3mm; height: 3mm; border: 0.8pt solid #000; vertical-align: -0.5mm; margin-right: 1.2mm; }
.blank { display: inline-block; border-bottom: 0.6pt solid #000; min-width: 18mm; height: 3.6mm; vertical-align: -0.8mm; }
"""

TRI = ('<svg class="tri" width="7mm" height="6.3mm" viewBox="0 0 10 9"><path d="M5,0.4 L9.6,8.6 L0.4,8.6 Z" '
       'fill="#000"/><path d="M5,2.6 L5,5.9" stroke="#fff" stroke-width="1.1" stroke-linecap="round"/>'
       '<circle cx="5" cy="7.3" r="0.62" fill="#fff"/></svg>')


class Doc:
    def __init__(self):
        self.pages = []          # (sec, html)
        self.counters = {}
        self.figs = 0
        self.toc = []            # (sec, title, page label)

    def label(self, sec):
        return "%s-%d" % (sec, self.counters.get(sec, 0))

    def page(self, sec, sub, body, header=True):
        self.counters[sec] = self.counters.get(sec, 0) + 1
        lab = self.label(sec)
        if self.counters[sec] == 1:
            self.toc.append((sec, SEC_TITLE.get(sec, sec), lab))
        if not header:
            self.pages.append((sec, '<div class="page">%s</div>' % body))
            return lab
        i = SEC_IDX.get(sec, 0)
        top = 30 + i * 20.5
        tab = '<div class="tab" style="top:%smm">%s</div>' % (top, sec)
        ghost = '<div class="tabs-ghost" style="top:30mm;height:%smm"></div>' % (len(SECTIONS) * 20.5)
        html = ('<div class="page">'
                '<div class="hdr"><div class="l">JUNKR ECU (REV B)<br>ASSEMBLY MANUAL</div>'
                '<div class="c">%s</div><div class="r">%s</div></div>'
                '<div class="sub">%s</div>'
                '<div class="body">%s</div>'
                '<div class="ftr"><span>%s &nbsp;|&nbsp; %s</span><span>Relay-backed 1KZ-TE pump controller, KZJ95</span><span>%s</span></div>'
                '%s%s</div>') % (SEC_TITLE.get(sec, sec), lab, escape(sub.upper()), body, DOC_NO, EDITION, lab, ghost, tab)
        self.pages.append((sec, html))
        return lab

    def fig(self, svg, width="100%", fid=None, cap=None, center=False):
        self.figs += 1
        fid = fid or "JKB%04d" % self.figs
        svg = svg.replace('<svg class="fig"', '<svg class="fig" style="width:100%"', 1)
        st = 'style="width:%s"' % width
        c = '<div class="cap">%s</div>' % cap if cap else ""
        return '<div class="figbox%s" %s>%s<div class="fid">%s</div>%s</div>' % (
            " center" if center else "", st, svg, fid, c)

    def html(self):
        return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>JUNKR ECU rev B Assembly Manual</title>'
                '<style>%s</style></head><body>%s</body></html>') % (CSS, "".join(h for _, h in self.pages))


# ------------------------------------------------------------ text helpers
def step(n, title, body="", time=None):
    t = '<span class="time">%s</span>' % time if time else ""
    return '<div class="step"><span class="n">%s.</span><span class="t">%s</span></div>%s<div class="ind">%s</div>' % (
        n, title.upper(), t, body)


def subs(*items):
    return '<ol class="subl">%s</ol>' % "".join("<li>%s</li>" % i for i in items)


def dash(*items):
    return '<ul class="dash">%s</ul>' % "".join("<li>%s</li>" % i for i in items)


def boxes(*items):
    return '<ul class="box">%s</ul>' % "".join("<li>%s</li>" % i for i in items)


def hint(t):
    return '<div class="hint"><b class="k">HINT:</b> %s</div>' % t


def notice(t):
    return '<div class="notice"><b class="k">NOTICE:</b> %s</div>' % t


def caution(t, word="CAUTION"):
    return '<div class="caution">%s<b class="k">%s:</b> %s</div>' % (TRI, word, t)


def spec(rows, head=None):
    h = "<tr>%s</tr>" % "".join("<th>%s</th>" % c for c in head) if head else ""
    return '<table class="spec">%s%s</table>' % (h, "".join(
        "<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows))


def grid(rows, head, cls=""):
    h = "<tr>%s</tr>" % "".join("<th>%s</th>" % c for c in head)
    return '<table class="grid %s">%s%s</table>' % (cls, h, "".join(
        "<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows))


def two(a, b, cls=""):
    return '<div class="two %s"><div>%s</div><div>%s</div></div>' % (cls, a, b)
