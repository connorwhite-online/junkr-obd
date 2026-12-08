"""Load footprint geometry from the rev B board for the manual's drawings."""
import math, os, pickle, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..", "..", "..", "..", "kicad", "ecu_revb", "tools")
sys.path.insert(0, TOOLS)
from sexpr import parse, find, findall  # noqa
PCB = os.path.join(TOOLS, "..", "junkr_ecu_b.kicad_pcb")
CACHE = os.path.join(HERE, ".pcbgeo.pkl")


def _xy(e):
    return float(e[1]), float(e[2])


def load():
    if os.path.exists(CACHE) and os.path.getmtime(CACHE) > os.path.getmtime(PCB):
        return pickle.load(open(CACHE, "rb"))
    root = parse(open(PCB).read())[0]
    fps = {}
    for fp in findall(root, "footprint"):
        at = find(fp, "at")
        x, y = _xy(at)
        rot = float(at[3]) if len(at) > 3 else 0.0
        side = find(fp, "layer")[1]
        ref = None
        texts = []
        for t in findall(fp, "fp_text"):
            if t[1] == "reference":
                ref = str(t[2])
        val = [str(t[2]) for t in findall(fp, "fp_text") if t[1] == "value"]
        th = math.radians(-rot)
        def tr(px, py):
            return (x + px * math.cos(th) - py * math.sin(th), y + px * math.sin(th) + py * math.cos(th))
        geo = {"F.Fab": [], "F.SilkS": [], "F.CrtYd": [], "B.Fab": [], "B.SilkS": [], "B.CrtYd": []}
        for kind in ("fp_line", "fp_rect", "fp_circle", "fp_poly", "fp_arc"):
            for g in findall(fp, kind):
                lay = str(find(g, "layer")[1])
                if lay not in geo:
                    continue
                if kind == "fp_line":
                    geo[lay].append(("line", tr(*_xy(find(g, "start"))), tr(*_xy(find(g, "end")))))
                elif kind == "fp_rect":
                    (ax, ay), (bx, by) = _xy(find(g, "start")), _xy(find(g, "end"))
                    pts = [tr(ax, ay), tr(bx, ay), tr(bx, by), tr(ax, by)]
                    geo[lay].append(("poly", pts))
                elif kind == "fp_circle":
                    c = _xy(find(g, "center")); e = _xy(find(g, "end"))
                    geo[lay].append(("circle", tr(*c), math.hypot(e[0] - c[0], e[1] - c[1])))
                elif kind == "fp_poly":
                    pts = [tr(*_xy(p)) for p in findall(find(g, "pts"), "xy")]
                    geo[lay].append(("poly", pts))
                elif kind == "fp_arc":
                    geo[lay].append(("arc", tr(*_xy(find(g, "start"))), tr(*_xy(find(g, "mid"))), tr(*_xy(find(g, "end")))))
        pads = []
        for p in findall(fp, "pad"):
            pat = find(p, "at"); px, py = _xy(pat)
            prot = float(pat[3]) if len(pat) > 3 else rot
            sz = find(p, "size"); dr = find(p, "drill")
            pads.append(dict(num=str(p[1]), type=p[2], shape=p[3], xy=tr(px, py), rot=prot,
                             size=(float(sz[1]), float(sz[2])), drill=float(dr[1]) if dr and len(dr) > 1 and dr[1] != "oval" else (float(dr[2]) if dr else 0)))
        fps[ref] = dict(ref=ref, lib=str(fp[1]), xy=(x, y), rot=rot, side=str(side), value=val[0] if val else "", geo=geo, pads=pads)
    pickle.dump(fps, open(CACHE, "wb"))
    return fps

if __name__ == "__main__":
    f = load()
    for r in sorted(f, key=lambda r: (r.rstrip("0123456789"), int("0"+"".join(c for c in r if c.isdigit())))):
        d = f[r]
        if r[0] in "UJKQ" or r in ("C1", "C3", "L1"):
            print(r, d["lib"].split(":")[-1], "at", d["xy"], "rot", d["rot"], d["side"], "pads", len(d["pads"]))
