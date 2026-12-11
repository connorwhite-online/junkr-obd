"""Build the fob guide and the one shareable PDF.

    /root/venv/bin/python make_manifest.py && /root/venv/bin/python ../art/guide_art.py
    LOADPATH=/path/to/loadpath /root/venv/bin/python make_guide.py

out/: Loadpath docpack (BOM, wiring, guide.html/pdf) with our own step line art (guide_art.py).
JUNKR-Key-Build-and-Install.pdf: guide cover, KZF-804 install, KZF-805 fob stack, KZF-806 enclosure, KZF-807 thin flip-key fob
concept, then the rest of the guide (steps, wiring, BOM).
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("LOADPATH", "/home/user/connorwhite-online/loadpath"))
from loadpath import docpack  # noqa: E402
from pypdf import PdfReader, PdfWriter  # noqa: E402

OUT = os.path.join(HERE, "out")
DRAW = os.path.join(HERE, "..", "drawings")

for stale in ("closeups", "hero.png"):
    p = os.path.join(OUT, stale)
    if os.path.isdir(p):
        shutil.rmtree(p)
    elif os.path.exists(p):
        os.remove(p)
m = docpack.load(os.path.join(HERE, "junkr_key_lite.docs.json"))
wrote = docpack.write_all(m, OUT, render=False, pdf=False)
print("warnings:", wrote["warnings"])
pdf = docpack.guide_pdf(wrote["guide.html"])
g = PdfReader(pdf)
w = PdfWriter()
w.add_page(g.pages[0])
for f in ("KZF-804_install.pdf", "KZF-805_fob_stack.pdf", "KZF-806_sandwich_concept.pdf", "KZF-807_fob_v2_pebble.pdf"):
    for pg in PdfReader(os.path.join(DRAW, f)).pages:
        w.add_page(pg)
for pg in g.pages[1:]:
    w.add_page(pg)
dst = os.path.join(HERE, "JUNKR-Key-Build-and-Install.pdf")
with open(dst, "wb") as fh:
    w.write(fh)
print("pages:", len(w.pages), dst)
