"""Figures rendered from the 3D board model as black-and-white line art.

la/scene.py builds the model (KiCad STEP parts placed from the PCB), la/render.html
turns it into line art (silhouettes, creases, part boundaries, hatching), and this
module places the picture in an SVG with callouts, insertion lines and pad marks.
Renders are cached by job, so rebuilding the manual is fast.
"""
import os, sys, json, hashlib, subprocess, base64, io, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LA = os.path.join(HERE, "la")
ROOT = os.environ.get("LA_ROOT", "/home/user/la")
GLB = os.path.join(ROOT, "board.glb")
CACHE = os.path.join(ROOT, "cache")
os.makedirs(CACHE, exist_ok=True)

from svg import Svg, THIN, MED, THK, XTHK, tw
import pcbgeo
import board as B

G = pcbgeo.load()
T = 1.6
HAND = list(B.HAND)
FACTORY = [r for r in G if r not in HAND and not r.startswith(("H", "J2", "J3", "J4"))]


def _glb_ver(path):
    return str(int(os.path.getmtime(path))) if os.path.exists(path) else "0"


def shoot(job):
    """Render one job (dict, see render.html). Returns (png bytes, meta)."""
    job = dict(job)
    gl = os.path.join(ROOT, job.get("glb", "/board.glb").lstrip("/"))
    key = hashlib.sha1((json.dumps(job, sort_keys=True) + _glb_ver(gl) +
                        _glb_ver(os.path.join(LA, "render.html"))).encode()).hexdigest()[:16]
    out = os.path.join(CACHE, key + ".png")
    if not os.path.exists(out) or not os.path.exists(out + ".json"):
        job["out"] = out
        jf = os.path.join(CACHE, key + ".job.json")
        json.dump([job], open(jf, "w"))
        subprocess.run(["node", os.path.join(LA, "render.js"), jf], check=True, stdout=subprocess.DEVNULL,
                       env=dict(os.environ, LA_ROOT=ROOT))
        _shrink(out)
    return open(out, "rb").read(), json.load(open(out + ".json"))


def _shrink(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    # trim nothing; just store as 8-bit grey, optimised
    im.save(path, optimize=True)


_BOUNDS = None


def bounds():
    """per-node z range and xy bbox from the GLB (3D frame)."""
    global _BOUNDS
    if _BOUNDS is None:
        pk = os.path.join(CACHE, "bounds_%s.pkl" % _glb_ver(GLB))
        if os.path.exists(pk):
            _BOUNDS = pickle.load(open(pk, "rb"))
        else:
            import trimesh
            sc = trimesh.load(GLB, force="scene")
            _BOUNDS = {}
            for node in sc.graph.nodes_geometry:
                W, g = sc.graph[node]
                m = sc.geometry[g].copy()
                m.apply_transform(W)
                _BOUNDS[node] = m.bounds.tolist()
            pickle.dump(_BOUNDS, open(pk, "wb"))
    return _BOUNDS


def p3(x, y, z=T):
    """pcb mm -> 3D point"""
    return [x, -y, z]


# ------------------------------------------------------------------ composition
def compose(png, meta, px_w, px_h, img_w, callouts=(), margin=(0, 4, 0, 2), lines=(), dots=(), title=None,
            size=3.4, extra=None):
    """Place the render in an SVG of width img_w + margins (mm).
    callouts: (anchor_name, text[, 'left'|'right'|'top'|'bottom'])
    lines: (anchor_a, anchor_b, style) drawn on top ('chain' dashed, 'arrow').
    dots: (anchor, 'fill'|'ring', r_mm)."""
    ml, mt, mr, mb = margin
    k = img_w / px_w
    # widen side margins to fit callout labels
    need = {"left": 0.0, "right": 0.0}
    for c in callouts:
        p = meta["anchors"].get(c[0])
        if p is None:
            continue
        side = c[2] if len(c) > 2 else ("left" if p[0] * k < img_w / 2 else "right")
        wid = max(tw(l, size) for l in c[1].split("\n")) + 1.8 + 5.0
        need[side] = max(need[side], wid)
    ml, mr = max(ml, need["left"]), max(mr, need["right"])
    img_h = px_h * k
    W, H = ml + img_w + mr, mt + img_h + mb
    s = Svg(W, H)
    b64 = base64.b64encode(png).decode()
    s.raw('<image x="%.3f" y="%.3f" width="%.3f" height="%.3f" href="data:image/png;base64,%s"/>' % (ml, mt, img_w, img_h, b64))
    A = {n: (ml + p[0] * k, mt + p[1] * k) for n, p in meta["anchors"].items()}
    for a, b, st in lines:
        if a in A and b in A:
            (x1, y1), (x2, y2) = A[a], A[b]
            if st == "chain":
                s.line(x1, y1, x2, y2, sw=THIN, dash="2.2 0.7 0.4 0.7")
            elif st == "arrow":
                s.line(x1, y1, x2, y2, sw=MED, arrow="end")
            else:
                s.line(x1, y1, x2, y2, sw=THIN)
    for a, kind, r in dots:
        if a in A:
            x, y = A[a]
            s.circle(x, y, r, sw=0.25, fill="#000" if kind == "fill" else "#fff")
    if title:
        s.text(ml, 3.2, title, size=2.6, weight="bold")
    # callouts in side columns
    left, right = [], []
    for c in callouts:
        name, txt = c[0], c[1]
        if name not in A:
            continue
        x, y = A[name]
        side = c[2] if len(c) > 2 else ("left" if x < ml + img_w / 2 else "right")
        (left if side == "left" else right).append([y, x, txt])
    for lst, side in ((left, "left"), (right, "right")):
        lst.sort()
        last = -1e9
        gap = size * 1.25
        for it in lst:
            nl = it[2].count("\n") + 1
            y = max(it[0], last + gap * 0.5 + 1.0)
            last = y + (nl - 1) * gap + gap * 0.5
            it.append(y)
        over = (lst[-1][3] + (lst[-1][2].count("\n")) * gap if lst else 0) - (H - 2)
        if over > 0:
            for it in lst:
                it[3] -= over
        for Y, X, txt, ly in lst:
            if side == "left":
                lx = 1.0
                wid = max(tw(l, size) for l in txt.split("\n")) + 1.8
                s.label(lx, ly, txt, size=size, anchor="start", box=True)
                s.leader(X, Y, lx + wid, ly - size * 0.35)
            else:
                lx = W - 1.0
                wid = max(tw(l, size) for l in txt.split("\n")) + 1.8
                s.label(lx, ly, txt, size=size, anchor="end", box=True)
                s.leader(X, Y, lx - wid, ly - size * 0.35)
    if extra:
        extra(s, A, k, ml, mt)
    return s


# ------------------------------------------------------------------ board states
def board_job(new=(), done=(), view="iso", fit=None, fit_box=None, explode=None, px=(2200, 1500), dim_factory=True,
              extra_styles=None, show=None, margin=0.03, anchors=None, nucleo_ghost=False):
    """Job for a board picture at a build step.
    new: parts fitted in this step (hatched, raised if explode).  done: fitted earlier.
    Other hand parts are left off. view: iso | top | bottom | iso_back | iso_low."""
    styles = {r: ("dim" if dim_factory else "normal") for r in FACTORY}
    for r in HAND:
        styles[r] = "hide"
    for r in done:
        styles[r] = "normal"
    for r in new:
        styles[r] = "hatch"
    if "J1" in styles:
        styles["J1PINS"] = styles["J1"]
    if show:
        styles.update(show)
    if extra_styles:
        styles.update(extra_styles)
    dirs = {"iso": ([-0.5, -1.0, 0.85], [0, 0, 1]), "top": ([0, 0, 1], [0, 1, 0]), "bottom": ([0, 0, -1], [0, 1, 0]),
            "iso_back": ([0.45, 1.0, 0.8], [0, 0, 1]), "iso_low": ([-0.55, -1.0, 0.45], [0, 0, 1]),
            "iso_bottom": ([-0.5, -1.0, -0.85], [0, 0, 1]), "iso_r": ([0.6, -1.0, 0.8], [0, 0, 1])}
    d, up = dirs[view]
    job = {"glb": "/board.glb", "width": px[0], "height": px[1], "dir": d, "up": up, "styles": styles,
           "default": "normal", "margin": margin, "anchors": dict(anchors or {}), "autoHeight": True}
    if fit:
        job["fit"] = list(fit)
    if fit_box:
        job["fitBox"] = list(fit_box)
        job["clip"] = [fit_box[0], fit_box[1], fit_box[3], fit_box[4]]
    if explode:
        job["offsets"] = {r: [0, 0, explode] for r in new}
        if "J1" in new:
            job["offsets"]["J1PINS"] = [0, 0, explode]
    return job


def pad_anchors(ref, z=T, prefix=None, nums=None):
    out = {}
    for p in G[ref]["pads"]:
        if p["type"] == "np_thru_hole" or not p["drill"]:
            continue
        if nums and p["num"] not in nums:
            continue
        out["%s:%s" % (prefix or ref, p["num"] + ("" if z == T else "@%g" % z))] = p3(p["xy"][0], p["xy"][1], z)
    return out


def insertion(job, ref, dz):
    """Chain lines from each hole up to the raised part's pin ends."""
    bz = bounds().get(ref, [[0, 0, T - 3], [0, 0, 0]])[0][2]
    tip = bz + dz
    lines = []
    for p in G[ref]["pads"]:
        if not p["drill"] or p["type"] == "np_thru_hole":
            continue
        a = "%s:h%s" % (ref, p["num"])
        b = "%s:t%s" % (ref, p["num"])
        job["anchors"][a] = p3(p["xy"][0], p["xy"][1], T)
        job["anchors"][b] = p3(p["xy"][0], p["xy"][1], tip)
        lines.append((a, b, "chain"))
    return lines


def ref_box(refs, pad=4.0, z=(-4, 25)):
    xs, ys = [], []
    for r in refs:
        for p in G[r]["pads"]:
            xs.append(p["xy"][0]); ys.append(p["xy"][1])
        for lay in ("F.CrtYd",):
            for e in G[r]["geo"][lay]:
                if e[0] == "line":
                    for q in (e[1], e[2]):
                        xs.append(q[0]); ys.append(q[1])
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    return [x0, -y1, z[0], x1, -y0, z[1]]


def figure(job, img_w=150, callouts=(), lines=(), dots=(), margin=(0, 2, 0, 1), title=None, size=3.4, extra=None,
           max_h=None):
    png, meta = shoot(job)
    if max_h:
        ih = meta.get("height", job["height"]) * img_w / meta.get("width", job["width"])
        if ih > max_h:
            img_w = img_w * max_h / ih
    return compose(png, meta, meta.get("width", job["width"]), meta.get("height", job["height"]), img_w, callouts, margin, lines, dots, title, size, extra).svg()


# ------------------------------------------------------------------ drop-in replacements for board.view / tail_map
LIFT = {"J1": 22, "U2": 26, "U1": 9, "C1": 18, "C3": 18, "Q4": 22, "Q5": 22, "Q7": 22, "K1": 20, "K2": 20,
        "J7": 16, "J8": 16, "J9": 16, "J10": 14}


def pads_centroid(ref):
    ps = [p["xy"] for p in G[ref]["pads"] if p["type"] != "np_thru_hole"]
    return sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)


def view(side="top", new=(), done=(), ghost=None, callouts=(), crop=None, margin=None, scale=None, img_w=170, max_h=95,
         full=False, view_dir=None, explode=True, **kw):
    new, done = list(new), list(done)
    callouts = list(callouts)
    anchors = {}
    for c in callouts:
        r = c[0]
        if side == "bottom":
            x, y = pads_centroid(r)
            anchors[r] = p3(x, y, -0.2)
        else:
            anchors[r] = r
    if side == "top" and not new:
        job = board_job(new=(), done=done, view="top", px=(2400, 1700), anchors=anchors,
                        dim_factory=bool(done))
        return figure(job, img_w=img_w, callouts=callouts, size=3.0)
    if side == "top":
        big = full or any(r in ("J1", "U2") for r in new)
        fb = None if big else ref_box(new, pad=16)
        dz = max(LIFT.get(r, 16) for r in new) if explode else 0
        job = board_job(new=new, done=done, view=view_dir or "iso", fit_box=fb, explode=dz or None,
                        px=(2200, 1500), anchors=anchors)
        lines = []
        if dz:
            for r in new:
                lines += insertion(job, r, dz)
        return figure(job, img_w=img_w, callouts=callouts, lines=lines, size=3.0, max_h=max_h)
    # bottom: solder side, mirrored as you see it in the holder
    fb = None if (full or "U2" in new) else ref_box(new, pad=8)
    job = board_job(new=(), done=done + new, view="bottom", fit_box=fb, px=(2200, 1500), anchors=anchors)
    dots = []
    for r in new:
        for p in G[r]["pads"]:
            if p["type"] == "thru_hole":
                a = "%s:b%s" % (r, p["num"])
                job["anchors"][a] = p3(p["xy"][0], p["xy"][1], -0.1)
                dots.append((a, "fill", 0.55))
    return figure(job, img_w=img_w, callouts=callouts, dots=dots, size=3.0, max_h=max_h)


def tail_map(side="top", mark=None, numbers=True, img_w=176):
    """J1 and the three tail pad rows, orthographic, every pin numbered."""
    PL = {"J2": "E5", "J3": "E6", "J4": "E8"}
    fb = [40, -39, -5, 160, 1, 30]
    done = ["J1", "J7", "J8", "J9", "J10", "U1", "C1", "C3", "Q4", "Q5", "Q7", "K1", "K2"]
    job = board_job(new=(), done=done, view="top" if side == "top" else "bottom", fit_box=fb, px=(2600, 1100),
                    anchors={}, margin=0.02)
    labels = []
    for ref, plug in PL.items():
        for p in G[ref]["pads"]:
            a = "%s:%s" % (plug, p["num"])
            job["anchors"][a] = p3(p["xy"][0], p["xy"][1], T + 0.1 if side == "top" else -0.1)
            labels.append((a, p["num"], p["drill"] >= 1.4))
        xs = [p["xy"][0] for p in G[ref]["pads"]]
        job["anchors"][plug] = p3((min(xs) + max(xs)) / 2, 36.5, T if side == "top" else 0)

    def extra(s, A, k, ml, mt):
        for a, n, big in labels:
            if a not in A:
                continue
            x, y = A[a]
            s.circle(x, y, 1.25 if big else 0.95, sw=0.3 if big else 0.2, fill="#fff")
            s.text(x, y + 0.55, n, size=1.45 if len(n) < 2 else 1.25, anchor="middle", weight="bold" if big else "normal")
        for plug in PL.values():
            if plug in A:
                x, y = A[plug]
                s.text(x, y + 1.0, "%s TAIL PADS" % plug, size=2.6, anchor="middle", weight="bold")
    return figure(job, img_w=img_w, extra=extra, margin=(0, 2, 0, 7))


def hero(img_w=180, view_dir="iso"):
    styles_done = [r for r in HAND]
    job = board_job(new=(), done=styles_done, view=view_dir, px=(2600, 1800), dim_factory=False, margin=0.02)
    return figure(job, img_w=img_w)
