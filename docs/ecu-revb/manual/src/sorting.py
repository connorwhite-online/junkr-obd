"""One-page sorting sheet: the hand-fitted parts from the Mouser bag (plus Ballenger J1 and DigiKey E6),
grouped by the build guide's steps, each with a line drawing from the same 3D models as the guide.

    python3 sorting.py   -> ../JUNKR_ECU_revB_Sorting_Sheet.html + .pdf

Maker part numbers as on kicad/ecu_revb/fab/mouser_cart.csv; Mouser bag labels print them as Mfr. No.
"""
import base64
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fig3d  # noqa: E402
import fig3dk  # noqa: E402
from layout import BOX, CSS  # noqa: E402

OUT = os.path.join(HERE, "..")
NAME = "JUNKR_ECU_revB_Sorting_Sheet"


def thumb(job):
    png, meta = fig3d.shoot(job)
    return '<img src="data:image/png;base64,%s">' % base64.b64encode(png).decode()


def build():
    kp = fig3dk._kit_parts()
    iso = fig3dk._iso_parts
    K = lambda glb, view=(-0.55, -1.0, 0.6), px=700, dth=0.06: fig3dk.kjob(glb, view=list(view), px=px, dth=dth)
    # (step, title, page key text, [(picture job, ref, what, qty, maker number, bag label)])
    groups = [
        ("1", "Small headers", [
            (iso(["J7"]), "J7", "Micro-Fit 2x6", "1", "43045-1212", "Mouser"),
            (iso(["J8"]), "J8", "Micro-Fit 2x2", "1", "43045-0412", "Mouser"),
            (iso(["J9"]), "J9", "Micro-Fit 2x1", "1", "43045-0212", "Mouser"),
            (iso(["J10"]), "J10", "pin header 1x3", "1", "61300311121", "Mouser")]),
        ("2", "Harness header", [
            (iso(["J1", "J1PINS"], view=(-0.35, -1, 0.5)), "J1", "64-way header", "1", "TE 176122-6",
             "Ballenger box, CONN-100747")]),
        ("3", "Regulator", [
            (iso(["U1"], view=(-0.5, -1, 0.9)), "U1", "LM2592HVS-5.0", "1", "LM2592HVS-5.0/NOPB",
             "Mouser")]),
        ("4", "Capacitors", [
            (iso(["C1"]), "C1", "47 µF 63 V", "1", "EEU-FC1J470", "Mouser"),
            (iso(["C3"]), "C3", "220 µF 25 V", "1", "EEU-FR1E221", "Mouser")]),
        ("5", "Transistors", [
            (iso(["Q4"], view=(-0.3, -1, 0.35)), "Q4, Q7", "IRL540N", "2", "IRL540NPBF", "Mouser"),
            (iso(["Q5"], view=(-0.3, -1, 0.35)), "Q5", "IRF9540N", "1", "IRF9540NPBF", "Mouser")]),
        ("6", "Relays", [
            (iso(["K1"], view=(-0.6, -1, 0.5)), "K1, K2", "G2RL-2 12 V relay", "2", "G2RL-2 DC12",
             "Mouser")]),
        ("7-8", "Nucleo", [
            (iso(["U2"], view=(-0.5, -1, 0.9)), "U2", "NUCLEO-H753ZI", "1", "NUCLEO-H753ZI", "Mouser")]),
        ("9-12", "Tails", [
            (K(kp["E5"], (-0.35, -1.0, 0.45)), "J2", "E5 plug, 26-way", "1", "174516-6", "Mouser"),
            (K(kp["E6"], (-0.35, -1.0, 0.45)), "J3", "E6 plug, 16-way", "1", "174514-6", "DigiKey bag"),
            (K(kp["E8"], (-0.35, -1.0, 0.45)), "J4", "E8 plug, 22-way", "1", "174515-6", "Mouser"),
            (K(kp["term"], (-0.6, -1.0, 0.6), dth=0.03), "", "small terminal, 22 AWG", "55", "173716-1",
             "Mouser"),
            (K(kp["term"], (-0.6, -1.0, 0.6), dth=0.03), "", "big terminal, 18 AWG", "20", "173631-6",
             "Mouser")]),
        ("13", "RUN switch lead", [
            (K(kp["mfplug"], (-0.6, -1.0, 0.55)), "", "Micro-Fit 2-way plug", "1", "43025-0200", "Mouser"),
            (K(kp["term"], (-0.6, -1.0, 0.6), dth=0.03), "", "Micro-Fit crimps", "4", "43030-0007", "Mouser")]),
    ]

    def group(step, title, items):
        rows = "".join(
            '<tr><td class="th">%s</td><td><b>%s</b> %s<br><span class="pn">%s &nbsp;·&nbsp; %s</span></td>'
            '<td class="q">%sx</td><td>%s</td></tr>' % (thumb(j), ref, what, mk, bag, q, BOX)
            for j, ref, what, q, mk, bag in items)
        return ('<div class="grp"><div class="gh"><span class="gn">%s</span>%s</div><table>%s</table></div>'
                % (step, title, rows))
    cols = [groups[:6], groups[6:]]
    body = (
        '<div class="page"><div class="body full">'
        '<div style="display:flex;align-items:flex-end;justify-content:space-between;border-bottom:1.6pt solid #000;'
        'padding-bottom:2mm"><div><div style="font-size:22pt;font-weight:bold">Sort the bag</div>'
        '<div style="font-size:10pt;margin-top:1mm">About 100 pieces, but <b>79 are crimp terminals</b> for the '
        'tails and the RUN lead. You fit <b>17 parts</b>, a few per step.</div></div>'
        '<div style="font-size:8pt;text-align:right">JUNKR ECU rev B<br>goes with the build guide</div></div>'
        '<p style="margin:2.4mm 0 2mm 0">One cup or zip bag per step, labelled with the big number. Tick each line as '
        'it goes in. Each Mouser bag label shows the maker\'s part number (Mfr. No.), as printed here.</p>'
        '<div class="two">%s</div>'
        '<div class="note" style="margin-top:2mm"><b>Keep Q4/Q7 and Q5 in separate bags.</b> They look the same; '
        'only the print differs (IRL540N vs IRF9540N). Spare terminals and crimps are spares: 2 big ones become '
        'the bench power lead at Checkpoint 1.</div>'
        '<div class="note">Not in the bags: tail wire (22 and 18 AWG), braided sleeve, heat-shrink, the dash toggle '
        'switch, and the JLCPCB boards.</div>'
        '</div></div>') % "".join("<div>%s</div>" % "".join(group(*g) for g in c) for c in cols)
    css = CSS + r"""
.grp { border: 0.9pt solid #000; margin-bottom: 2.4mm; break-inside: avoid; }
.gh { font-weight: bold; font-size: 10.5pt; padding: 0.8mm 2mm; border-bottom: 0.6pt solid #000; display: flex; align-items: center; gap: 2.4mm; }
.gn { font-size: 17pt; line-height: 1; min-width: 9mm; }
.grp table { border-collapse: collapse; width: 100%; font-size: 8.4pt; }
.grp td { padding: 0.5mm 1.4mm; vertical-align: middle; border-top: 0.3pt solid #999; }
.grp tr:first-child td { border-top: 0; }
.grp td.th { width: 15mm; }
.grp td.th img { width: 14mm; height: 11mm; object-fit: contain; display: block; }
.grp td.q { font-weight: bold; font-size: 10pt; width: 9mm; text-align: right; }
.pn { font-size: 7.2pt; }
"""
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>JUNKR ECU rev B: sort the bag</title>'
            '<style>%s</style></head><body>%s</body></html>') % (css, body)


def main():
    hp = os.path.join(OUT, NAME + ".html")
    open(hp, "w").write(build())
    subprocess.run(["node", os.path.join(HERE, "check.js"), hp], check=True)
    subprocess.run(["node", os.path.join(HERE, "shot.js"), hp, os.path.join(OUT, NAME + ".pdf")], check=True)


if __name__ == "__main__":
    main()
