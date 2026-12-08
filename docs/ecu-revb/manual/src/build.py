"""Build the JUNKR ECU rev B assembly manual.

    python3 build.py            -> ../JUNKR_ECU_revB_Assembly_Manual.html + .pdf
    python3 build.py --check    -> also report pages whose body overflows
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content
from layout import SECTIONS

OUT = os.path.join(HERE, "..")
NAME = "JUNKR_ECU_revB_Assembly_Manual"


def toc_html(d):
    rows = "".join('<tr><td class="code">%s</td><td>%s</td><td class="pg">%s</td></tr>' % (s, t, p)
                   for s, t, p in d.toc)
    return '<table class="toc">%s</table>' % rows


def main():
    d = content.build()
    html = d.html().replace('<div id="toc"></div>', toc_html(d), 1)
    hp = os.path.join(OUT, NAME + ".html")
    open(hp, "w").write(html)
    print("pages:", len(d.pages), "figures:", d.figs)
    if "--check" in sys.argv:
        subprocess.run(["node", os.path.join(HERE, "check.js"), hp], check=True)
    subprocess.run(["node", os.path.join(HERE, "shot.js"), hp, os.path.join(OUT, NAME + ".pdf")], check=True)


if __name__ == "__main__":
    main()
