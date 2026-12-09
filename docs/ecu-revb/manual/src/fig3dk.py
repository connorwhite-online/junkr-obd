"""Hand-skill figures (soldering, crimping, tools) rendered from the 3D kit models in la/kit.py.

Each picture is a real 3D scene drawn as hidden-line art by la/render.html: section cuts
are hatched (FR4 45 deg, metal the other way, copper solid, solder grey), tools are drawn
whole. Panels are laid out in rows with numbered steps, OK / NG tags and leader callouts.
"""
import base64
import math
import numpy as np
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "la"))
import kit as K  # noqa: E402
import fig3d  # noqa: E402
from svg import MED, THIN, THK, Svg, tw  # noqa: E402

SEC = {"cap_fr4": "sec", "cap_cu": "solid", "cap_lead*": "secr", "cap_solder*": "grey", "cap_bridge": "grey",
       "cap_wire*": "secr", "cap_ins*": "sec", "cap_term*": "secx", "cap_housing*": "sec", "cap_padlift": "solid"}
VIEW = {"sec": [-0.32, -1.0, 0.42], "iso": [-0.55, -1.0, 0.75], "front": [0, -1, 0], "top": [0, 0, 1],
        "iso_r": [0.55, -1.0, 0.75], "low": [-0.45, -1.0, 0.3]}


def kjob(glb, view="sec", px=1300, styles=None, fit=None, fit_box=None, anchors=None, margin=0.05, up=(0, 0, 1),
         hatch=None, dth=0.04, crease=30, default="normal", frame=None, aspect=0.7):
    st = dict(SEC)
    st.update(styles or {})
    job = {"glb": glb, "width": px, "height": int(px * 0.7), "dir": VIEW.get(view, view) if isinstance(view, str) else view,
           "up": list(up), "styles": st, "default": default, "margin": margin, "autoHeight": True,
           "depthThreshold": dth, "dthPx": 3, "creaseDeg": crease, "anchors": dict(anchors or {}),
           "hatchSpacing": hatch or max(6.0, px / 170.0)}
    if fit:
        job["fit"] = list(fit)
    if frame:
        job["frame"] = list(frame)
        job["height"] = int(px * aspect)
        job["autoHeight"] = False
    if fit_box:
        job["fitBox"] = list(fit_box)
    return job


class Panel:
    def __init__(self, job, tags=(), title=None, num=None, note=None, ok=None, lines=(), extra=None, img_h=None,
                 scale=None, head=None):
        self.job, self.tags, self.title, self.num, self.note, self.ok = job, tags, title, num, note, ok
        self.lines, self.extra, self.img_h, self.scale, self.head = lines, extra, img_h, scale, head


def _text_w(t, size):
    return max(tw(l, size) for l in t.split("\n"))


def draw_panel(s, P, x0, y0, cw, img_h, cap_h, head_h, size=2.2):
    png, meta = fig3d.shoot(P.job)
    pw, ph = meta["width"], meta["height"]
    ih = P.img_h or img_h
    k = min((cw - 2) / pw, ih / ph)
    if P.scale:
        k = min(k, P.scale * meta["mmPerPx"] if False else k)
    w, h = pw * k, ph * k
    ix = x0 + (cw - w) / 2
    iy = y0 + head_h + (ih - h) / 2
    s.raw('<image x="%.3f" y="%.3f" width="%.3f" height="%.3f" href="data:image/png;base64,%s"/>' % (
        ix, iy, w, h, base64.b64encode(png).decode()))
    A = {n: (ix + p[0] * k, iy + p[1] * k) for n, p in meta["anchors"].items()}

    def pt(a):
        if isinstance(a, str):
            return A.get(a)
        if isinstance(a, tuple) and len(a) == 3:          # (anchor, dx, dy)
            b = A.get(a[0])
            return (b[0] + a[1], b[1] + a[2]) if b else None
        return (x0 + a[0], y0 + a[1])                     # cell coords
    for ln in P.lines:
        kind, a, b = ln[0], pt(ln[1]), pt(ln[2])
        if a is None or b is None:
            continue
        if kind == "arrow":
            s.line(a[0], a[1], b[0], b[1], sw=MED, arrow="end")
        elif kind == "thick":
            s.line(a[0], a[1], b[0], b[1], sw=THK, arrow="end")
        elif kind == "chain":
            s.line(a[0], a[1], b[0], b[1], sw=THIN, dash="2.2 0.7 0.4 0.7")
        elif kind == "dash":
            s.line(a[0], a[1], b[0], b[1], sw=THIN, dash="1 0.7")
        elif kind == "dim":
            s.dim(a[0], a[1], b[0], b[1], ln[3] if len(ln) > 3 else "", off=ln[4] if len(ln) > 4 else 2.5, size=size)
        else:
            s.line(a[0], a[1], b[0], b[1], sw=THIN)
    for t in P.tags:
        a = A.get(t[0])
        if a is None:
            continue
        txt, dx, dy = t[1], t[2], t[3]
        lx, ly = a[0] + dx, a[1] + dy
        tw = _text_w(txt, size)
        nl = txt.count("\n") + 1
        anchor = "start" if dx >= 0 else "end"
        # keep inside the cell
        if anchor == "start" and lx + tw > x0 + cw - 0.5:
            lx = x0 + cw - 0.5 - tw
        if anchor == "end" and lx - tw < x0 + 0.5:
            lx = x0 + 0.5 + tw
        top = ly - size * 0.8
        s.text(lx, ly, txt, size=size, anchor=anchor)
        # leader to the label's nearest edge, at the first line
        ex = lx - 0.6 if anchor == "start" else lx + 0.6
        ey = ly - size * 0.35 if dy <= 0 or nl == 1 else top
        if abs(dx) < 1.0:
            ex = lx + (tw / 2 if anchor == "start" else -tw / 2)
            ey = ly + 0.8 if dy < 0 else top - 0.4
            if dy < 0:
                ey = ly + (nl - 1) * size * 1.18 + 0.8
        s.leader(a[0], a[1], ex, ey)
    if P.extra:
        P.extra(s, A, k, (x0, y0, cw))
    # header
    hx = x0 + 1.0
    if P.num is not None:
        s.bubble(x0 + 3.2, y0 + 3.4, P.num, r=2.5)
        hx = x0 + 7.0
    if P.head:
        s.text(hx, y0 + 4.4, P.head, size=2.4, weight="bold")
    if P.ok is not None:
        s.okng(x0 + cw - 5.5, y0 + 4.4, P.ok, size=2.7)
    # caption
    cy = y0 + head_h + ih + 3.4
    if P.title:
        s.text(x0 + cw / 2, cy, P.title, size=2.45, anchor="middle", weight="bold")
        cy += 2.45 * 1.18 * (P.title.count("\n") + 1) + 0.2
    if P.note:
        s.text(x0 + cw / 2, cy, P.note, size=2.1, anchor="middle")


def grid(panels, W=180, cols=None, img_h=40, cap_h=None, head_h=7, sep=True, foot=None, size=2.2, rows_h=None):
    cols = cols or len(panels)
    rows = (len(panels) + cols - 1) // cols
    cw = W / cols
    if cap_h is None:
        nl = max([(p.title or "").count("\n") + 1 + (p.note or "").count("\n") + 1 + (0 if p.note else -1)
                  if p.title else (0 if not p.note else (p.note or "").count("\n") + 1) for p in panels] + [0])
        cap_h = 2 + nl * 2.7
    rh = head_h + img_h + cap_h + 1
    H = rows * rh + (6 if foot else 0)
    s = Svg(W, H)
    for i, P in enumerate(panels):
        c, r = i % cols, i // cols
        x0, y0 = c * cw, r * rh
        if sep and c:
            s.line(x0, y0 + 2, x0, y0 + rh - 2, sw=THIN, dash="1 1")
        if sep and r and c == 0:
            s.line(1, y0, W - 1, y0, sw=THIN, dash="1 1")
        draw_panel(s, P, x0, y0, cw, img_h, cap_h, head_h, size=size)
    if foot:
        s.text(1, H - 2, foot, size=2.2, italic=True)
    return s.svg()


# ================================================================== soldering school
TOPZ = K.TOP


def _a(x, z, y=0.0):
    return [x, y, z]


def ss_tht_steps():
    """SS-03: five steps of a through-hole joint, whole (not cut), iron and solder wire to scale."""
    ip, idr = _a(-0.62, TOPZ + 0.1, 0.12), [-0.8, 0.35, 0.55]
    wdir = [0.8, -0.25, 0.55]
    st = [
        ("HEAT PAD AND PIN\nTOGETHER", "1 s", None, True, None),
        ("FEED SOLDER WHERE\nPIN MEETS PAD", "1-2 s", "small", True, _a(0.42, TOPZ + 0.3, -0.35)),
        ("IT FLOWS AROUND\nAND DOWN THE HOLE", "1 s", "good", True, _a(0.52, TOPZ + 0.55, -0.4)),
        ("PULL THE SOLDER\nAWAY FIRST", "", "good", True, _a(2.2, TOPZ + 1.8, -0.7)),
        ("THEN LIFT THE IRON.\nHOLD STILL 3 s", "", "good", False, None),
    ]
    panels = []
    for i, (cap, tsec, kind, iron, wire) in enumerate(st):
        name = "ss03_%d" % i
        ex = {}
        if iron:
            ex["iron"] = K.iron_at(ip, idr, "d24")
        else:
            ex["iron"] = K.iron_at([ip[0] + 3.2 * idr[0], ip[1] + 3.2 * idr[1], ip[2] + 3.2 * idr[2]], idr, "d24")
        if wire:
            ex["wire"] = K.wire_at(wire, wdir, length=12, r=0.4)
        g = K.scene(name, K.board(w=8, d=4.5, cut=False), K.lead(z0=-1.2, cut=False),
                    K.joint(kind, cut=False) if kind else {}, **ex)
        job = kjob(g, px=1100, frame=[0.0, 0, 1.0, 12.5], aspect=0.8, view=[-0.3, -1.0, 0.7],
                   styles={"solder": "light", "iron": "normal"},
                   anchors={"lift": [-2.4, 2.0, TOPZ + 2.6], "w0": [2.0, -0.6, TOPZ + 1.6]})
        lines = []
        if i == 3:
            lines = [("thick", ("w0", 2.0, -1.0), ("w0", 6.0, -5.0))]
        if i == 4:
            lines = [("thick", ("lift", 0.0, 0.0), ("lift", -4.0, -4.5))]
        panels.append(Panel(job, num=i + 1, head=None, title=cap, lines=lines,
                            extra=(lambda t: (lambda s, A, k, c: s.text(c[0] + c[2] - 1.5, c[1] + 4.6, t, size=2.6,
                                                                         anchor="end", italic=True)))(tsec)))
    return grid(panels, W=180, img_h=34, foot="Whole joint: 3 to 5 seconds. Big pins and ground pins: up to 8 s. "
                                               "Not done by 10 s? Stop, let it cool, try again with more heat.")


SEC_FRAME = [0.0, 0, 0.9, 7.6]


def _sec_job(g, anchors=None, frame=None, px=1000, aspect=0.75, styles=None, view="sec"):
    return kjob(g, view=view, px=px, frame=frame or SEC_FRAME, aspect=aspect, anchors=anchors, styles=styles,
                hatch=px / 95.0)


def ss_joint_chart():
    """SS-05: the good joint and seven faults, each cut in half through the hole."""
    cells = [
        ("good", True, "GOOD", "Smooth, shiny, concave\n'volcano'. Pin outline\nvisible. Hole full."),
        ("little", False, "TOO LITTLE", "Pad not covered, hole\nhalf empty. Add solder\nand flux, reheat."),
        ("much", False, "TOO MUCH", "A ball hides the pin.\nWick some off."),
        ("cold", False, "COLD / DISTURBED", "Dull, grainy, lumpy.\nFlux and reheat until\nit flows."),
        ("nowet", False, "PIN NOT WETTED", "Solder sits on the pin,\nnot the pad (or the\nreverse). Heat both."),
        ("bridge", False, "BRIDGE", "Solder joins two pins.\nDrag it off, or wick."),
        ("lifted", False, "PAD LIFTED", "Too much heat or force.\nStop. Ask for help."),
        ("empty", False, "HOLE EMPTY", "Solder only on top.\nReheat until it\nruns down the hole."),
    ]
    panels = []
    for k, ok, t, n in cells:
        name = "ss05_" + k
        st = {"solder*": "light", "bridge": "light"}
        if k == "bridge":
            g = K.bridge_scene(name, cut=True)
            fr = [0.0, 0, 0.9, 9.0]
        elif k == "lifted":
            g = K.lifted_scene(name, cut=True)
            fr = None
        else:
            g = K.scene(name, K.board(w=6, d=3.5, cut=True), K.lead(z0=-1.6, cut=True), K.joint(k, cut=True))
            fr = None
            if k == "cold":
                st = {"solder": "stip"}
        panels.append(Panel(_sec_job(g, frame=fr, styles=st), title=t, note=n, ok=ok,
                            extra=_solder_side_tag))
    return grid(panels, W=180, cols=4, img_h=30, head_h=6)


def _solder_side_tag(s, A, k, c):
    x0, y0, cw = c
    s.text(x0 + 1.2, y0 + 4.2, "SOLDER SIDE UP, CUT IN HALF", size=1.6)


def ss_pth_fill():
    """SS-04: one good joint cut in half, labelled."""
    g = K.scene("ss04", K.board(w=7, d=4, cut=True), K.lead(z0=-2.2, z1=K.TOP + 2.4, cut=True), K.joint("good", cut=True))
    T = K.TOP
    job = _sec_job(g, frame=[-0.3, 0, 0.75, 9.6], px=1300, aspect=0.78, styles={"solder": "light"},
                   anchors={"fil": [0.75, -0.04, T + 0.3], "barrel": [0.44, -0.04, 0.8], "bot": [0.55, -0.04, -0.2],
                            "cu": [-1.2, -0.04, T + 0.0], "fr4": [-2.6, -0.04, 0.6], "lead": [0, -0.04, T + 2.0],
                            "cs": [-2.8, 0.0, -0.05], "ss": [-2.0, 2.5, T]})
    png, meta = fig3d.shoot(job)
    callouts = [("lead", "pin outline\nstill visible", "right"), ("fil", "concave fillet,\npad covered", "right"),
                ("barrel", "hole at least\n3/4 full", "right"),
                ("bot", "small fillet\nunderneath", "right"),
                ("ss", "SOLDER SIDE", "left"), ("cu", "copper pad,\nplated hole", "left"), ("fr4", "board (FR4)", "left"),
                ("cs", "COMPONENT\nSIDE", "left")]

    def extra(s, A, k, ml, mt):
        s.okng(ml + 4, 4, True, size=3.0)
    sv = fig3d.compose(png, meta, meta["width"], meta["height"], 46, callouts=callouts, margin=(0, 1, 0, 1),
                       size=2.3, extra=extra)
    return sv.svg()


def ss_heat():
    """SS-06: signal pin vs ground pin, cut through a 4-layer board, iron on the joint."""
    T = K.TOP
    ip, idr = [-0.62, 0.35, T + 0.1], [-0.8, 0.35, 0.55]
    panels = []
    for k, (title, note, planes) in enumerate([
            ("SIGNAL PIN", "The pad joins one thin trace.\nThe heat stays put: 2-3 s.", ()),
            ("GROUND / POWER PIN", "The barrel joins copper planes inside the\nboard. They pull the heat away: big chisel\ntip, 370-380 °C, up to 8 s.", (0.5, 1.1))]):
        g = K.scene("ss06_%d" % k, K.board(w=11, d=3.5, cut=True, planes=planes,
                                            trace=None if planes else (0.9, 5.5, 0.5)),
                    K.lead(z0=-1.6, cut=True), K.joint("good", cut=True), iron=K.iron_at(ip, idr, "d32"))
        anchors = {"p%d" % i: [x, -0.05, z] for i, (x, z) in enumerate([(1.4, 0.5), (4.6, 0.5), (1.4, 1.1), (4.6, 1.1),
                                                                         (-1.4, 0.5), (-4.6, 0.5), (-1.4, 1.1), (-4.6, 1.1)])}
        anchors["tr"] = [2.5, 0, T + 0.05]
        anchors["pl"] = [3.5, -0.05, 1.1]
        lines = []
        tags = []
        if planes:
            for i in range(0, 8, 2):
                lines.append(("thick", "p%d" % i, "p%d" % (i + 1)))
            tags = [("pl", "inner copper planes", 2, -9)]
        else:
            tags = [("tr", "thin trace", 4, -10)]
        job = _sec_job(g, frame=[0.0, 0, 1.2, 12.5], px=1400, aspect=0.5, anchors=anchors, styles={"solder": "light"})
        panels.append(Panel(job, title=title, note=note, lines=lines, tags=tags,
                            extra=lambda s, A, k, c: s.text(c[0] + 1.2, c[1] + 4.2, "4-LAYER BOARD, CUT IN HALF", size=1.8)))
    return grid(panels, W=180, cols=2, img_h=36, head_h=5)


def ss_trim():
    """SS-07: trimming the lead with flush cutters, 1-1.5 mm above the fillet."""
    T = K.TOP
    cut_z = T + 1.15 + 1.25
    tm = K.trimesh
    jaw = []
    for sg in (1, -1):        # flush-cutter jaws closed on the lead; flat (flush) faces down toward the board
        pts = [[-1.2, 0.0, 0.0], [-1.2, 0.7, 0.0], [-1.2, 0.7, 0.45], [-1.2, 0.2, 0.45],
               [12, 0.0, 0.0], [12, 4.2, 0.0], [12, 4.2, 3.0], [12, 1.4, 3.0]]
        m = tm.Trimesh(pts).convex_hull
        m.apply_translation([0, 0.33, 0])
        if sg < 0:
            m.apply_transform(tm.transformations.reflection_matrix([0, 0, 0], [0, 1, 0]))
            m.invert()
        jaw.append(m)
    cutter = tm.util.concatenate(jaw)
    cutter.apply_transform(tm.transformations.rotation_matrix(math.radians(28), [0, 0, 1]))
    cutter.apply_translation([0, 0, cut_z])
    g = K.scene("ss07", K.board(w=7, d=5, cut=False), K.lead(z0=-1.2, z1=T + 6.0, cut=False), K.joint("good", cut=False),
                cutter=cutter)
    job = kjob(g, view=[-0.3, -1.0, 0.32], px=1200, frame=[1.8, 0, 3.0, 12.5], aspect=0.75,
               styles={"solder": "light", "cutter": "normal"},
               anchors={"c0": [-0.9, -0.5, T + 1.15], "c1": [-0.9, -0.5, cut_z], "jaw": [5.5, 1.5, cut_z],
                        "stub": [0, 0, T + 4.5]})
    return grid([Panel(job, lines=[("dim", "c0", "c1", "", 3.0)],
                       tags=[("jaw", "flat face of the\ncutter toward\nthe board", 8, 8), ("stub", "hold the end:\nit flies", -9, -2),
                             ("c0", "1-1.5 mm", -7, 3)])],
                W=88, img_h=44, head_h=1, sep=False,
                foot="Board solder side up. Wear glasses.")


def ss_wick():
    """SS-08: wick laid on a bridge, iron pressing on top."""
    T = K.TOP
    ir = K.iron_at([0.2, 0, T + 1.37], [-0.55, 0.45, 0.7], "d32", roll=90)
    g = K.bridge_scene("ss08", cut=False, wick=True, iron=ir)
    job = kjob(g, view=[-0.35, -1.0, 0.6], px=1200, frame=[0.0, 0, 1.6, 12.5], aspect=0.75,
               styles={"wick": "secx", "solder*": "light", "bridge": "light"},
               anchors={"wk": [-3.6, -0.9, T + 1.35], "br": [0.9, -0.55, T + 0.4], "end": [3.0, 0, T + 1.15]})
    return grid([Panel(job, tags=[("wk", "WICK: copper braid\nfull of flux", -3, 9), ("br", "bridge", 9, 5)],
                       lines=[("thick", ("end", 4.5, -2.5), ("end", 4.5, -9.0))])],
                W=88, img_h=40, head_h=1, sep=False,
                foot="1 Lay wick on the bridge. 2 Press the iron on it 2-3 s. 3 Lift both together.")


def ss_iron_parts():
    """SS-01: the iron, named, and the three tip shapes."""
    g = K.iron_scene("d24")
    job = kjob(g, view=[0.2, -1.0, 0.5], px=2400, up=(0, 0, 1),
               anchors={"tip": [1.0, 0, 0.6], "sleeve": [36, 0, -3.4], "nut": [58, 0, 6.0], "ring": [67, 0, -7.6],
                        "grip": [95, 0, 7.9], "cable": [195, 0, -2.0]}, dth=0.3)
    main = Panel(job, tags=[("tip", "TIP: the only part\nthat touches the work", 3, -9),
                            ("nut", "TIP NUT: holds the tip.\nUnscrew only when cold", 0.2, -9),
                            ("sleeve", "HEATER SLEEVE:\n400 °C", -2, 8),
                            ("ring", "FINGER GUARD: hold\nbehind it, never in front", 3, 8),
                            ("grip", "GRIP: hold like a pen", 4, -8),
                            ("cable", "CABLE: keep it off\nthe hot tip", -2, 7)])
    tips = []
    for kind, t, n in (("d24", "D24 CHISEL, 2.4 mm", "most pins: headers, relays,\nTO-220, Nucleo, tails"),
                       ("d32", "D32 CHISEL, 3.2 mm", "J1 big pins, ground pins,\nU1 tab"),
                       ("b", "CONICAL (B, fine point)", "AVOID: too little heat\nfor this board")):
        parts = K.tip_parts(kind, length=12.0, sleeve=False)
        for m in parts.values():
            m.apply_transform(K.trimesh.geometry.align_vectors([0, 0, 1], [1, 0, 0]))
        gg = K.save("tip_" + kind, parts)
        jb = kjob(gg, view=[0.35, -1.0, 0.6], px=1000, up=(0, 0, 1), frame=[5.5, 0, 0, 14.0], aspect=0.36, dth=0.1)
        tips.append(Panel(jb, title=t, note=n))
    return grid([main], W=180, img_h=26, head_h=11, sep=False, cap_h=7) + grid(tips, W=180, img_h=18, head_h=1)


def ss_tinning():
    """SS-02: tip care, four panels around the real chisel tip."""
    import numpy as np
    tm = K.trimesh
    d = [0.75, 0.0, 0.66]
    panels = []
    spec = [("BLACK, OXIDIZED TIP", "Solder will not stick.\nHeat will not flow.", "ox"),
            ("WIPE IN BRASS CURLS", "Push the tip into the\ncurls 2-3 times.", "brass"),
            ("TIN IT", "Melt fresh solder onto both\nflats until they shine.", "tin"),
            ("PARK IT TINNED", "Leave a blob on before it\ngoes in the stand.", "park")]
    for i, (t, n, kind) in enumerate(spec):
        parts = K.tip_at([0, 0, 0], d, "d24", length=16.0, coat=0.12 if kind in ("tin", "park") else 0.0)
        st = {"tipend": "dark" if kind == "ox" else "normal", "coat": "light", "blob": "light", "wire": "normal",
              "curl*": "normal", "cup": "normal"}
        if kind == "brass":
            rng = np.random.RandomState(4)
            curls = []
            for j in range(26):
                c0 = rng.uniform(-5, 5, 3) * [1, 1, 0.35]
                ax = rng.randn(3)
                tor = tm.creation.torus(major_radius=rng.uniform(1.5, 3.0), minor_radius=0.12, major_sections=40, minor_sections=6)
                tor.apply_transform(tm.geometry.align_vectors([0, 0, 1], ax))
                tor.apply_translation(c0 + [0, 0, -1.2])
                curls.append(tor)
            parts["curl"] = tm.util.concatenate(curls)
            cup = K.revolve([(7.2, -5.0), (7.6, -5.0), (7.6, 1.0), (7.2, 1.0), (7.2, -4.6), (0, -4.6), (0, -5.0)])
            parts["cup"] = cup
        if kind == "tin":
            parts["wire"] = K.wire_at([0.42, -0.3, 1.3], [0.55, -0.7, 0.45], length=14, r=0.4)
        if kind == "park":
            b = tm.creation.icosphere(3, 1.0)
            b.apply_scale([1.0, 1.25, 0.85])
            b.apply_translation([-0.1, 0, 0.15])
            parts["blob"] = b
        g = K.save("ss02_" + kind, parts)
        fr = [3.0, 0, 1.2, 15.0] if kind == "brass" else [2.2, 0, 2.0, 11.0]
        job = kjob(g, view=[-0.25, -1.0, 0.3], px=1000, frame=fr, aspect=0.62, styles=st, dth=0.1, hatch=9)
        panels.append(Panel(job, num=i + 1, title=t, note=n))
    return grid(panels, W=180, img_h=27, head_h=5)


# ================================================================== crimping
TV = [-0.55, -1.0, 0.55]


def _term_job(g, anchors=None, view=TV, px=1400, frame=None, aspect=0.4, styles=None):
    st = {"wstrands": "normal", "wjacket": "normal"}
    st.update(styles or {})
    return kjob(g, view=view, px=px, anchors=anchors, styles=st, dth=0.03, frame=frame, aspect=aspect, hatch=px / 110)


def cr_anatomy():
    p, st = K.receptacle(False)
    g = K.save("cr01", p)
    bh = st["bh"]
    job = _term_job(g, anchors={"box": [3.0, -st["bw"] / 2, 0.9], "lance": [st["bl"] * 0.7, 0, bh + 0.5],
                                "cw": [(st["c0"] + st["c1"]) / 2, -1.1, 1.6], "iw": [(st["i0"] + st["i1"]) / 2, -1.3, 2.2],
                                "pin": [-0.2, 0, bh / 2], "pin2": [-4.5, 0, bh / 2]},
                    frame=[8.0, 0, 1.2, 20.0], aspect=0.42)
    return grid([Panel(job, tags=[("box", "CONTACT BOX: grips the ECU's pin", 4, 14),
                                  ("lance", "LOCKING LANCE: clicks\nbehind a shoulder in the plug", -8, -14),
                                  ("cw", "CONDUCTOR WINGS:\nfolded into the copper", -6, -17),
                                  ("iw", "INSULATION WINGS:\nhold the jacket", 8, 14)],
                       lines=[("thick", "pin2", "pin")],
                       extra=lambda s, A, k, c: s.text(A["pin2"][0] - 2, A["pin2"][1] + 5, "ECU pin enters", size=2.2))],
                W=180, img_h=50, head_h=8, sep=False, cap_h=4,
                foot="TE 173716-1 receptacle, about 8 times life size. Toyota's 0.64 mm pins fit this one; the wide pins take 173631-6 (same shape, bigger).")


def cr_strip():
    p, st = K.receptacle(False)
    d = K.TERM[False]
    strip = st["c1"] - st["c0"] + 0.5
    w = K.wire(st["c0"] - 0.4, st["c0"] + 16, d["ri"], d["rc"], strip, y=-3.5, z=d["rc"] + d["t"])
    p["wjacket"], p["wstrands"] = w["jacket"], w["strands"]
    g = K.save("cr02a", p)
    yA = -3.5 - d["ri"]
    ja = _term_job(g, anchors={"a": [st["c0"] - 0.4, yA, 0.0], "b": [st["c0"] - 0.4 + strip, yA, 0.0],
                               "c0": [st["c0"], -st["bw"] / 2 - 0.3, 0], "c1": [st["c1"], -st["bw"] / 2 - 0.3, 0]},
                   view=[-0.3, -1.0, 0.75], frame=[st["c0"] + 3.5, -2.0, 0.5, 17.0], aspect=0.55)
    b = K.wire(0, 16, d["ri"], d["rc"], 4.0, tinned=True)
    gb = K.save("cr02b", {"wjacket": b["jacket"], "tin": b["strands"]})
    jb = _term_job(gb, anchors={"a": [0, -d["ri"], 0], "b": [4.0, -d["ri"], 0]}, view=[-0.3, -1.0, 0.75],
                   frame=[7.0, 0, 0, 17.0], aspect=0.55, styles={"tin": "light"})
    A = Panel(ja, head="A  CRIMP END: STRIP TO MATCH THE WINGS", tags=[("a", "3.5 mm bare (4 mm big)", -2, 7)], lines=[("dim", "a", "b", "", 2.5),
                                                                     ("dash", "c0", ("a", 0, 0)), ("dash", "c1", ("b", 0, 0))],
              note="Bare copper as long as the conductor wings,\nplus a hair. Twist lightly. Never tin this end.")
    B = Panel(jb, head="B  BOARD END", lines=[("dim", "a", "b", "4 mm", -6.0)],
              note="Strip 4 mm, twist, tin thinly so it slides\ninto the hole.")
    return grid([A, B], W=180, cols=2, img_h=30, head_h=7)


def cr_crimp_steps():
    d = K.TERM[False]
    panels = []
    caps = ["PUT THE TERMINAL IN THE\nNEST, WINGS UP", "SLIDE THE WIRE IN TO THE\nSTOP, JACKET UNDER THE\nREAR WINGS",
            "SQUEEZE ALL THE WAY UNTIL\nTHE RATCHET LETS GO", "CHECK IT (NEXT FIGURE)\nAND PULL-TEST IT"]
    for i, cap_ in enumerate(caps):
        if i < 3:
            p, st = K.receptacle(False, crimped=(i == 2))
            p.update(K.die_parts(False, gap=(4.5 if i < 2 else 0.0), x0=st["c0"] - 0.1, x1=st["c1"] + 0.1))
            if i >= 1:
                w = K.wire(st["c0"] - 0.4, st["c0"] + 14, d["ri"], d["rc"], st["c1"] - st["c0"] + 0.5, z=d["rc"] + d["t"])
                p["wjacket"], p["wstrands"] = w["jacket"], w["strands"]
            view, fr = [-1.0, -0.42, 0.3], [st["c0"], 0, 1.8, 16.0]
        else:
            p, st = K.crimped_terminal(False, "ok", wire_len=14)
            view, fr = TV, [st["c0"] + 1, 0, 1.0, 16.0]
        g = K.save("cr03_%d" % i, p)
        job = _term_job(g, view=view, px=1000, frame=fr, aspect=0.9, styles={"anvil": "normal", "punch": "normal"},
                        anchors={"pu": [st["c0"], 0, 7.5]})
        lines = [("thick", ("pu", 0, -7), ("pu", 0, 0))] if i == 2 else []
        panels.append(Panel(job, num=i + 1, title=cap_, lines=lines))
    return grid(panels, W=180, img_h=36, head_h=6,
                foot="The dies seen from the front of the tool. Use the nest that matches the wings; test on a spare terminal first.")


def cr_inspect():
    cells = [("ok", True, "GOOD", "Strands just show in front.\nJacket held by rear wings."),
             ("short", False, "STRIPPED TOO SHORT", "Jacket under the conductor\nwings: no metal contact."),
             ("long", False, "STRIPPED TOO LONG", "Bare copper past the rear\nwings."),
             ("loose", False, "STRAY STRANDS", "Strands outside the wings.\nCut it off, redo."),
             ("open", False, "WINGS NOT CLOSED", "Wrong nest or not squeezed\nfully. Redo with a new one."),
             ("bent", False, "TERMINAL BENT", "Won't seat in the plug.\nThrow it away.")]
    panels = []
    for k, ok, t, n in cells:
        p, st = K.crimped_terminal(False, k, wire_len=13)
        g = K.save("cr04_" + k, p)
        panels.append(Panel(_term_job(g, px=1100, frame=[st["c0"] + 2.6, 0, 1.0, 13.0], aspect=0.45),
                            title=t, note=n, ok=ok))
    return grid(panels, W=180, cols=3, img_h=22, head_h=6)


def cr_pull():
    p, st = K.crimped_terminal(False, "ok", wire_len=18)
    g = K.save("cr05", p)
    job = _term_job(g, px=1100, frame=[st["c0"] + 2, 0, 0.9, 30.0], aspect=0.32,
                    anchors={"box": [2.0, 0, 1.9], "w": [st["c0"] + 16, 0, 1.0]})
    return grid([Panel(job, tags=[("box", "hold the contact box\n(pliers, or the tool)", 0.5, 8)],
                       lines=[("thick", ("w", 2, 0), ("w", 14, 0))],
                       extra=lambda s, A, k, c: s.text(A["w"][0] + 8, A["w"][1] - 2.5, "pull firmly", size=2.2,
                                                       anchor="middle", weight="bold"))],
                W=88, img_h=16, head_h=2, sep=False, cap_h=8,
                foot="As hard as a stuck phone charger. If it slides out, redo it.")


def _cavity_job(name, xoff, pick=False, px=1300):
    hs, sh = K.cavity_section(False)
    p, st = K.crimped_terminal(False, "ok", wire_len=16)
    for m in p.values():
        m.apply_translation([0.8 + xoff, 0, 0])
    p.update(hs)
    if pick:
        pk = K.cyl(0.22, 0, 14)
        K.along(pk, [-12.0, 0.0, st["bh"] + 0.55], [1, 0, -0.035])
        p["pick"] = pk
    g = K.save(name, p)
    return _term_job(g, view=[-0.25, -1.0, 0.35], px=px, frame=[9.0, 0, 0.9, 26.0], aspect=0.3,
                     anchors={"sh": [sh, 0, st["bh"] + 0.9], "mf": [0, 0, -1.4], "ws": [K.TERM[False]["bl"] + 9, 0, -1.4],
                              "push": [0.8 + xoff + st["c0"] + 10, 0, 1.0], "pk": [-3, 0, st["bh"] + 0.45]}), st


def cr_housing_load():
    j1, st = _cavity_job("cr06a", 6.0)
    j2, _ = _cavity_job("cr06b", 0.0)
    A = Panel(j1, num=1, head="PUSH IT IN", lines=[("thick", ("push", 14, 0), ("push", 4, 0))],
              tags=[("mf", "MATING FACE (goes onto the ECU)", 0.3, 4), ("ws", "WIRE SIDE", -0.3, 4)],
              note="Push by the wire, close to the terminal, straight in.")
    B = Panel(j2, num=2, head="CLICK", lines=[("thick", ("push", 4, 0), ("push", 14, 0))],
              tags=[("sh", "the lance springs up behind the shoulder", 10, -9)],
              note="Then tug back gently: it must not move.")
    return grid([A, B], W=180, cols=2, img_h=26, head_h=8, cap_h=9,
                foot="Cut away through the middle of one cavity. Won't click with light force? It is upside down: pull it out, turn it over. Never force it.")


def cr_extract():
    j, st = _cavity_job("cr07", 0.0, pick=True, px=1100)
    return grid([Panel(j, tags=[("pk", "thin pick (straightened paper clip)\npresses the lance down", 0.3, 13)],
                       lines=[("thick", ("push", 4, 0), ("push", 14, 0))])],
                W=88, img_h=22, head_h=2, sep=False, cap_h=12,
                foot="1 Pick in from the mating face, press the lance. 2 Pull the wire out gently.")


# ================================================================== parts identification
def _iso_parts(refs, view=(-0.55, -1.0, 0.6), px=900, anchors=None, offsets=None):
    st = {"*": "hide"}
    for r in refs:
        st[r] = "normal"
    job = {"glb": "/board.glb", "width": px, "height": px, "dir": list(view), "up": [0, 0, 1], "styles": st,
           "default": "hide", "margin": 0.06, "anchors": dict(anchors or {}), "autoHeight": True, "fit": list(refs),
           "depthThreshold": 0.15, "dthPx": 3, "creaseDeg": 30}
    if offsets:
        job["offsets"] = offsets
    return job


def _kit_parts():
    tm = K.trimesh
    out = {}
    # tail plug housings, mating face toward the viewer
    for plug in ("E8", "E6", "E5"):
        parts, xs, rows_z, kinds, dims = K.housing(plug)
        out[plug] = K.save("pk_" + plug, parts)
    # terminals: small and big
    p1, _ = K.receptacle(False)
    p2, _ = K.receptacle(True)
    for m in p2.values():
        m.apply_translation([3.0, 8.0, 0])
    pp = {k + "_s": v for k, v in p1.items()}
    pp.update({k + "_b": v for k, v in p2.items()})
    out["term"] = K.save("pk_term", pp)
    # Molex Micro-Fit 2-way plug (43025-0200) with its latch
    body = K.box(-3.2, 3.2, 0, 9.6, 0, 6.6)
    for x in (-1.5, 1.5):
        body = body.difference(K.box(x - 1.1, x + 1.1, -1, 11, 1.8, 4.6))
    latch = tm.util.concatenate([K.box(-1.6, 1.6, 2.0, 8.5, 6.6, 7.3), K.box(-1.6, 1.6, 7.6, 8.5, 6.6, 8.6)])
    w = []
    for x in (-1.5, 1.5):
        w.append(K.tube_x(0.8, 0, 18, y=0, z=0).apply_transform(tm.transformations.rotation_matrix(-math.pi / 2, [0, 0, 1])).apply_translation([x, 9.6, 3.2]))
    out["mfplug"] = K.save("pk_mfplug", {"plug": tm.util.concatenate([body, latch]), "wires": tm.util.concatenate(w)})
    # toggle switch: body, threaded bushing, nut, bat lever, two lugs
    sw = {"body": K.box(-6, 6, -6.5, 6.5, -13, 0), "bush": K.cyl(3.0, 0, 9, sec=48),
          "nut": K.revolve([(3.0, 2.0), (5.5, 2.0), (5.5, 4.5), (3.0, 4.5)], sec=6),
          "bat": K.revolve([(0, 0), (1.6, 0), (1.0, 14), (0, 14)], sec=32).apply_transform(
              tm.transformations.rotation_matrix(math.radians(20), [1, 0, 0])).apply_translation([0, 0, 8]),
          "lugs": tm.util.concatenate([K.box(x - 1.2, x + 1.2, -0.2, 0.2, -20, -13) for x in (-3, 3)])}
    out["switch"] = K.save("pk_switch", sw)
    # wire: two hanks, stripped ends
    ws = {}
    for i, (ri, rc) in enumerate(((0.8, 0.38), (1.1, 0.62))):
        wr = K.wire(0, 34, ri, rc, 4.0, y=i * 4.0)
        ws["jacket%d" % i], ws["strands%d" % i] = wr["jacket"], wr["strands"]
    out["wire"] = K.save("pk_wire", ws)
    return out


def pk_parts_plate():
    kp = _kit_parts()
    W, cw, ch = 180, 60, 41.6
    H = ch * 5 + 2
    s = Svg(W, H)

    def cell(col, row, ref, qty, name, job, labels=(), wspan=1, img_pad=(7, 7)):
        x0, y0, w, h = col * cw, row * ch + 1, cw * wspan, ch
        s.rect(x0 + 0.5, y0 + 0.5, w - 1, h - 1, sw=THIN)
        s.text(x0 + 2.5, y0 + 5, ref, size=3.0, weight="bold")
        s.text(x0 + w - 2.5, y0 + 5.4, qty, size=3.6, anchor="end", weight="bold")
        s.text(x0 + 2.5, y0 + h - 4.6, name, size=2.0)
        png, meta = fig3d.shoot(job)
        aw, ah = w - 8, h - img_pad[0] - img_pad[1] - 2
        k = min(aw / meta["width"], ah / meta["height"])
        iw, ih = meta["width"] * k, meta["height"] * k
        ix, iy = x0 + (w - iw) / 2, y0 + img_pad[0] + (ah - ih) / 2
        s.raw('<image x="%.3f" y="%.3f" width="%.3f" height="%.3f" href="data:image/png;base64,%s"/>' % (
            ix, iy, iw, ih, base64.b64encode(png).decode()))
        for a, t, dx, dy in labels:
            if a in meta["anchors"]:
                px, py = meta["anchors"][a]
                s.text(ix + px * k + dx, iy + py * k + dy, t, size=2.1, anchor="middle", weight="bold")

    b = fig3d.bounds()

    def top(r, dz=2.0):
        (x0, y0, z0), (x1, y1, z1) = b[r]
        return [(x0 + x1) / 2, (y0 + y1) / 2, z1 + dz]

    def low(r):
        (x0, y0, z0), (x1, y1, z1) = b[r]
        return [(x0 + x1) / 2, y0, z0]
    cell(0, 0, "U1", "1x", "LM2592HVS-5.0 buck regulator\nTO-263-5 (flat, surface mount)",
         _iso_parts(["U1"], view=(-0.5, -1, 0.9)))
    cell(1, 0, "C1, C3", "1x each", "C1 47 µF 63 V, C3 220 µF 25 V\nstripe = minus lead",
         _iso_parts(["C1", "C3"], anchors={"C1": top("C1", 3), "C3": top("C3", 3)}), labels=[("C1", "C1", 0, -1), ("C3", "C3", 0, -1)])
    cell(2, 0, "Q4, Q5, Q7", "3x", "Q4, Q7 IRL540N (N-channel)\nQ5 IRF9540N (P-channel)",
         _iso_parts(["Q4", "Q5", "Q7"], view=(-0.3, -1, 0.35), anchors={r: top(r, 1) for r in ("Q4", "Q5", "Q7")}),
         labels=[(r, r, 0, -1) for r in ("Q4", "Q5", "Q7")])
    cell(0, 1, "K1, K2", "2x", "Omron G2RL-2 DC12 relay\n(two changeover contacts)", _iso_parts(["K1"], view=(-0.6, -1, 0.5)))
    cell(1, 1, "J7, J8, J9", "1x each", "Molex Micro-Fit 3.0 vertical headers\n43045-1212 / -0412 / -0212",
         _iso_parts(["J7", "J8", "J9"], view=(-0.4, -1, 0.75), anchors={r: top(r, 1) for r in ("J7", "J8", "J9")}),
         labels=[(r, r, 0, -1.5) for r in ("J7", "J8", "J9")])
    cell(2, 1, "J10", "1x", "1x3 pin header, 2.54 mm\n(UPDI programming)", _iso_parts(["J10"], view=(-0.6, -1, 0.5)))
    cell(0, 2, "J1", "1x", "TE 176122-6 64-way harness header (Ballenger CONN-100747). Same part as the\nstock ECU's own header: the truck's E5, E6, E8 plugs click into it.",
         _iso_parts(["J1", "J1PINS"], view=(-0.35, -1, 0.5)), wspan=2)
    cell(2, 2, "U2", "1x", "NUCLEO-H753ZI (or -H743ZI2)\nengine computer board", _iso_parts(["U2"], view=(-0.5, -1, 0.9)))
    cell(0, 3, "TAIL PLUGS", "1x each", "TE housings: 174516-6 (E5, 26-way), 174514-6 (E6, 16-way), 174515-6 (E8,\n22-way). These plug into the stock ECU. -6 = the grey key that matches the truck.",
         kjob(kp["E5"], view=[-0.35, -1.0, 0.45], px=1200, dth=0.1), wspan=2)
    cell(2, 3, "TERMINALS", "", "173716-1 small (22 AWG) 55x\n173631-6 big (18 AWG) 20x",
         kjob(kp["term"], view=[-0.6, -1.0, 0.6], px=1000, dth=0.03))
    cell(0, 4, "J9 PLUG", "1x + 4x", "Molex 43025-0200 plug +\n43030-0007 crimps (RUN switch lead)",
         kjob(kp["mfplug"], view=[-0.6, -1.0, 0.55], px=900, dth=0.05))
    cell(1, 4, "WIRE (buy)", "", "22 AWG + 18 AWG stranded, about 12 m\nand 3 m. Braided sleeve, heat-shrink.",
         kjob(kp["wire"], view=[-0.3, -1.0, 0.7], px=1000, dth=0.03))
    cell(2, 4, "RUN SWITCH (buy)", "1x", "any 12 V toggle, 1 A or more,\nON-OFF (SPST)",
         kjob(kp["switch"], view=[-0.6, -1.0, 0.4], px=900, dth=0.1))
    return s.svg()


# ================================================================== orientation close-ups from the board model
def bview(show, view, box=None, anchors=None, px=1200, others="hide", up=(0, 0, 1), margin=0.05, extras=None,
          styles=None, frame=None, aspect=0.7):
    st = {"*": others, "BOARD": "normal", "PADS_TOP": "normal", "PADS_BOT": "normal"}
    for r in show:
        st[r] = "normal"
    st.update(styles or {})
    job = {"glb": "/board.glb", "width": px, "height": int(px * aspect), "dir": list(view), "up": list(up), "styles": st,
           "default": others, "margin": margin, "anchors": dict(anchors or {}), "autoHeight": frame is None,
           "depthThreshold": 0.15, "dthPx": 3, "creaseDeg": 30}
    if box:
        job["fitBox"] = list(box)
        job["clip"] = [box[0], box[1], box[3], box[4]]
    if frame:
        job["frame"] = list(frame)
    if extras:
        job["extras"] = extras
    return job


def P3(x, y, z=1.6):
    return [x, -y, z]


def as_microfit_side():
    """AS-02: J7 seen from the harness edge, board in elevation."""
    job = bview(["J7"], [0.45, 1, 0.3], box=[165.5, -16, -4, 191.5, 1, 14], px=1200,
                anchors={"base": P3(178, 5.0, 1.7), "pin": P3(183, 6, -2.6), "top": P3(180, 7.5, 9.5)})
    return grid([Panel(job, tags=[("base", "base flat on the board: no gap", 14, -8),
                                  ("pin", "pins through, solder below.\nPlastic pegs only fit one way.", 8, 6)])],
                W=88, img_h=30, head_h=5, sep=False, cap_h=9,
                foot="Push it in until the base sits flat. Solder one end pin, check, then the rest.")


def as_j1_seat():
    """AS-05: J1 at the harness edge, side elevation and top view."""
    A = bview(["J1", "J1PINS"], [-1, -0.12, 0.2], box=[40, -30, -4, 50, 2, 21], px=1100, up=(0, 0, 1),
              anchors={"face": [41, 0.2, 10], "edge": [41, 0.0, 0.8], "peg": [44.4, -14.8, -1.8],
                       "body": [41, -9, 16], "pins": [41, -22, -2.5], "plug": [41, 6, 9]})
    B = bview(["J1", "J1PINS"], [0, 0, 1], box=[38, -30, -4, 162, 3, 21], px=1600, up=(0, 1, 0),
              anchors={"e1": [41.5, 0.3, 19], "e2": [158.5, 0.3, 19], "l": [100, 2.5, 19]})

    def ex(s, Aa, k, c):
        for n, lab in (("e1", "1"), ("e2", "2")):
            if n in Aa:
                s.bubble(Aa[n][0], Aa[n][1] - 3.2, lab, r=2.0)
        if "l" in Aa:
            s.line(Aa["e1"][0] - 3, Aa["l"][1], Aa["e2"][0] + 3, Aa["l"][1], sw=MED, dash="2 1")
            s.text((Aa["e1"][0] + Aa["e2"][0]) / 2, Aa["l"][1] - 1.5, "board edge: the front face runs parallel to it",
                   size=2.1, anchor="middle")
    pa = Panel(A, head="A  SIDE VIEW AT THE HARNESS EDGE",
               tags=[("face", "front face in line\nwith the board edge", -10, 6), ("body", "body flat on the board", 12, -4),
                     ("peg", "locating peg", -10, 6), ("pins", "both rows of pins come\nthrough: solder from below", 8, 4),
                     ("plug", "truck plug goes in here", -6, -6)])
    pb = Panel(B, head="B  CHECK IT IS SQUARE BEFORE SOLDERING ROW 2", extra=ex,
               note="Solder ONE end pin (1), then the far end pin (2). Look along the edge and from above.\n"
                    "Reheat one end to adjust. Then all 64.")
    return grid([pa], W=180, img_h=40, head_h=7, sep=False, cap_h=8) + grid([pb], W=180, img_h=26, head_h=11, sep=False)


def as_to220():
    """AS-12: Q4 printed face, the three legs, and how it stands on the board."""
    A = bview(["Q4"], [0, -1, 0.05], box=[149, -76, -9, 162, -68, 21], px=900, others="hide",
              styles={"BOARD": "hide", "PADS_TOP": "hide", "PADS_BOT": "hide"},
              anchors={"g": P3(153.0, 73.0, -7), "d": P3(155.54, 73.0, -7), "s": P3(158.08, 73.0, -7),
                       "tab": P3(155.5, 71.5, 17), "body": P3(155.5, 73.0, 8)})

    def exA(s, Aa, k, c):
        for n, t in (("g", "G"), ("d", "D"), ("s", "S")):
            s.text(Aa[n][0], Aa[n][1] + 3.0, t, size=2.6, anchor="middle", weight="bold")
    B = bview(["Q4", "Q5", "Q7", "K1"], [-0.55, -1, 0.75], box=[146, -82, -9, 166, -60, 22], px=1100, others="dim",
              anchors={"tab": P3(155.5, 71.2, 16), "relay": P3(156, 62, 17), "p1": P3(153.0, 73.0, 1.7)})
    pa = Panel(A, head="A  PRINTED FACE TOWARD YOU", extra=exA,
               tags=[("tab", "metal tab = drain", 6, -2), ("body", "print here:\nIRL540N or IRF9540N", 9, 1)],
               note="G = gate, D = drain (also the tab), S = source.")
    pb = Panel(B, head="B  ON THE BOARD",
               tags=[("tab", "metal tab faces the relays", 8, -6), ("p1", "square pad = pin 1 = G", -6, 9)],
               note="Q4, Q7 IRL540N. Q5 IRF9540N. Same body, opposite job:\nread the print before each one goes in.")
    return grid([pa, pb], W=180, cols=2, img_h=40, head_h=7)


def as_relay_pins():
    """AS-14: K1 seen from below, every pin named."""
    anchors = {}
    for p in fig3d.G["K1"]["pads"]:
        anchors["p" + p["num"]] = P3(p["xy"][0], p["xy"][1], -3.4)
    job = bview(["K1"], [-0.3, -0.35, -1], box=[148, -67, -5, 165, -33, 20], px=900, up=(0, 1, 0),
                styles={"BOARD": "hide", "PADS_TOP": "hide", "PADS_BOT": "hide"}, anchors=anchors)
    names = {"A1": "coil", "A2": "coil", "11": "COM", "21": "COM", "12": "NC", "22": "NC", "14": "NO", "24": "NO"}

    def ex(s, Aa, k, c):
        for n, t in names.items():
            a = Aa.get("p" + n)
            if a:
                right = n in ("A1", "11", "12", "14")
                s.text(a[0] + (5.5 if right else -3.0), a[1] + 0.8, "%s %s" % (n, t), size=2.0,
                       anchor="start" if right else "end")
    return grid([Panel(job, extra=ex, head="PINS, SEEN FROM BELOW",
                       note="Two coil pins alone at one end, a gap, then\nsix contact pins in pairs. It only drops\nin one way: never bend a pin to fit.\nCoil end toward the harness edge (J1).")],
                W=88, img_h=52, head_h=7, sep=False)



def _extra(name, parts):
    return {"glb": K.save(name, parts), "name": name}


def as_u1():
    """AS-07: U1 (TO-263-5) from above, tacking one lead, flooding the tab."""
    leads = {"l%d" % (i + 1): P3(152.0, 120.6 + 1.7 * i, 1.75) for i in range(5)}
    A = bview(["U1"], [0, 0, 1], box=[147, -131, -2, 168, -116, 8], px=1100, up=(0, 1, 0), others="dim",
              anchors=dict(leads, tab=P3(165.2, 124, 1.7), body=P3(158, 124, 6)))

    def exA(s, Aa, k, c):
        for i in range(5):
            a = Aa["l%d" % (i + 1)]
            s.text(a[0] - 3.2, a[1] + 0.9, str(i + 1), size=2.3, anchor="end", weight="bold")
    T = 1.75
    ir1 = K.iron_at(P3(151.0, 120.6, T + 0.35), [-0.75, 0.35, 0.6], "d24")
    w1 = K.wire_at(P3(151.6, 119.3, T + 0.4), [-0.3, 0.8, 0.5], length=16, r=0.4)
    B = bview(["U1"], [-0.5, -1, 0.9], box=[143, -132, -2, 170, -114, 12], px=1100, others="dim",
              extras=[_extra("as07_b", {"iron": ir1, "wire": w1})], anchors={"l1": P3(152.0, 120.6, T)})
    ir2 = K.iron_at(P3(165.4, 124.0, T + 0.5), [0.8, 0.0, 0.6], "d32", roll=90)
    w2 = K.wire_at(P3(164.6, 126.6, T + 0.4), [0.2, -0.85, 0.5], length=16, r=0.5)
    C = bview(["U1"], [-0.5, -1, 0.9], box=[146, -132, -2, 176, -114, 12], px=1100, others="dim",
              extras=[_extra("as07_c", {"iron": ir2, "wire": w2})], anchors={"tab": P3(164.6, 122.4, T)})
    pa = Panel(A, head="A  FROM ABOVE", extra=exA,
               tags=[("tab", "tab pad: heat here", -2, 13)],
               note="Five leads, 1.7 mm apart. Lead 3 and the\nmetal tab are both ground. Fit LM2592HVS-5.0\n(the board's print says LM2596HVS-5.0).")
    pb = Panel(B, head="B  TACK ONE OUTER LEAD", tags=[("l1", "lead 1", -6, 7)],
               note="Flux all pads. Hold U1 down, line it up,\ntouch ONE outer lead. Check it is square,\nthen solder the other four.")
    pc = Panel(C, head="C  FLOOD THE TAB", tags=[("tab", "solder runs under the tab", -16, 12)],
               note="Big chisel, 380-400 °C, flat on the pad and the\ntab edge. Feed 1 mm solder until it runs under\n(8-15 s). Stop at 20 s, cool 1 minute, retry.")
    return grid([pa, pb, pc], W=180, cols=3, img_h=36, head_h=7)



def as_cap_polarity():
    """AS-08: an electrolytic can: stripe, long lead, and the footprint it goes into."""
    tm = K.trimesh
    D, Hc = 8.0, 11.5
    can = K.revolve([(0, 0.4), (D / 2 - 0.3, 0.4), (D / 2, 0.8), (D / 2, Hc - 0.8), (D / 2 - 0.25, Hc - 0.5),
                     (D / 2 - 0.25, Hc), (0, Hc)], sec=96)
    # minus stripe: a band of the sleeve, about 70 degrees wide, on the -x side
    a0, a1 = math.radians(150), math.radians(220)
    stripe = K.revolve([(D / 2 + 0.01, 1.0), (D / 2 + 0.06, 1.0), (D / 2 + 0.06, Hc - 1.0), (D / 2 + 0.01, Hc - 1.0)],
                       angle=a1 - a0, sec=24, start=a0)
    marks = []
    for z in np.linspace(2.2, Hc - 2.2, 4):
        m = K.box(-0.5, 0.5, -0.12, 0.12, z - 0.12, z + 0.12)
        m.apply_translation([-(D / 2 + 0.08), 0, 0])
        m.apply_transform(tm.transformations.rotation_matrix(math.radians(5), [0, 0, 1]))
        marks.append(m)
    vent = tm.util.concatenate([K.box(-2.5, 2.5, -0.1, 0.1, Hc - 0.05, Hc + 0.02),
                                K.box(-0.1, 0.1, -2.5, 2.5, Hc - 0.05, Hc + 0.02)])
    plus = K.cyl(0.3, -18.0, 0.4, x=1.75, sec=24)
    minus = K.cyl(0.3, -14.5, 0.4, x=-1.75, sec=24)
    g = K.save("as08", {"can": can, "stripe": stripe, "marks": tm.util.concatenate(marks), "vent": vent,
                        "lplus": plus, "lminus": minus})
    job = kjob(g, view=[-0.85, -1.0, 0.35], px=900, dth=0.05, styles={"stripe": "dark", "marks": "light"},
               anchors={"st": [-D / 2 * 0.8, -D / 2 * 0.6, 7.0], "lp": [1.75, 0, -17.0], "lm": [-1.75, 0, -13.5]})
    return grid([Panel(job, tags=[("st", "stripe with - marks = MINUS", 3, -9), ("lm", "short lead = -", -5, 4),
                                  ("lp", "long lead = +", 6, 3)],
                       note="On the board: long lead into the square pad,\nmarked +. The stripe faces the shaded half.")],
                W=88, img_h=58, head_h=4, sep=False, cap_h=10)


def as_tail_solder():
    """AS-25: a tail wire in its pad, cut in half."""
    tm = K.trimesh
    T = K.TOP
    p = K.board(w=9, d=4, drill=1.3, pad=2.4, cut=True)
    rc, ri = 0.38, 0.8
    gap = 0.8
    jacket = K.revolve([(rc, T + gap), (ri, T + gap), (ri, T + 9), (rc, T + 9), (rc, T + gap)])
    jacket = jacket.intersection(K.box(-5, 5, 0, 5, -5, 15))
    core = K.revolve([(0, -0.6), (rc, -0.6), (rc, T + gap + 0.5), (0, T + gap + 0.5), (0, -0.6)])
    core = core.intersection(K.box(-5, 5, 0, 5, -5, 15))
    # fillet on the solder side (bottom) and solder up the barrel
    rb = 1.3 / 2 - 0.06
    sp = [(rc, -K.CU - 0.9), (rc, T), (rb, T), (rb, -K.CU), (1.2, -K.CU)] + \
         [(rc + (1.2 - rc) * (1 - t) ** 2.2, -K.CU - 0.9 * t) for t in np.linspace(0.05, 0.97, 12)]
    sol = K.revolve(list(reversed(sp + [sp[0]])))
    sol = sol.intersection(K.box(-5, 5, 0, 5, -5, 15))
    caps = []
    for sg in (1, -1):
        caps.append(K.cap(K.Polygon([(sg * a, b) for a, b in sp]).buffer(0)))
    p.update({"jacket": jacket, "lead": core, "solder": sol, "cap_solder": caps,
              "cap_jacket": [K.cap(K.sbox(sg * rc, T + gap, sg * ri, T + 9) if sg > 0 else K.sbox(-ri, T + gap, -rc, T + 9)) for sg in (1, -1)],
              "cap_lead": K.cap(K.sbox(-rc, -0.6, rc, T + gap + 0.5))})
    g = K.save("as25", p)
    job = _sec_job(g, frame=[0.0, 0, 3.0, 12.0], px=1100, aspect=1.0, styles={"solder": "light", "cap_jacket": "sec", "jacket": "normal"},
                   anchors={"gap": [ri, -0.05, T + gap / 2], "j": [-ri, -0.05, T + 6], "f": [1.0, -0.05, -0.4],
                            "top": [-4.2, 0, T], "bot": [-4.2, 0, -0.1]})
    return grid([Panel(job, tags=[("gap", "0.5-1 mm gap: the jacket\nmust not melt into the joint", 4, -8),
                                  ("j", "insulation (jacket)", -4, -4), ("f", "solder from the bottom:\na fillet like any pin", 4, 8)],
                       head="TAIL WIRE IN ITS PAD, CUT IN HALF")],
                W=88, img_h=46, head_h=6, sep=False)


def as_wire_prep():
    """AS-21: one tail wire, cut and stripped, to scale in its thickness (length shortened)."""
    tm = K.trimesh
    ri, rc = 0.8, 0.38
    L = 60.0
    w = K.wire(0, L - 4, ri, rc, 3.5)
    b = K.tube_x(rc, L - 4, L + 0.2, sec=24)
    lab1 = K.tube_x(ri + 0.35, 6, 12, sec=48)
    lab2 = K.tube_x(ri + 0.35, L - 14, L - 8, sec=48)
    g = K.save("as21", {"jacket": w["jacket"], "strands": w["strands"], "tin": b, "lab1": lab1, "lab2": lab2})
    job = kjob(g, view=[-0.15, -1.0, 0.35], px=1600, dth=0.03, styles={"tin": "light", "lab*": "hatch"},
               anchors={"a": [0, -1.5, 0], "b": [L + 0.2, -1.5, 0], "t": [1.5, 0, ri], "e": [L - 2, 0, ri],
                        "l1": [9, 0, ri + 0.35], "l2": [L - 11, 0, ri + 0.35]})
    return grid([Panel(job, lines=[("dim", "a", "b", "cut length L + 80 mm, at least 150 mm (all 64 the same; see the NOTICE)", 5)],
                       tags=[("t", "TERMINAL END\nstrip 3.5 / 4 mm to fit", 2, -6), ("e", "BOARD END\nstrip 4 mm, tin", -2, -6),
                             ("l1", "label", 3, -5), ("l2", "label", -3, -5)])],
                W=180, img_h=12, head_h=9, sep=False, cap_h=10)



def as_nucleo_section():
    """AS-18 A: one pair of morpho pins through the Nucleo and the carrier board, cut in half."""
    tm = K.trimesh
    xs = (-1.27, 1.27)
    T = K.FR4_T
    p = K.board(w=12, d=4, drill=1.0, pad=1.7, holes=xs, cut=True)
    up = 2.0                     # Nucleo bottom face height (Kapton + header stand-off)
    nb = K.board(w=12, d=4, drill=1.0, pad=1.7, holes=xs, cut=True)
    for kk, v in nb.items():
        for m in (v if isinstance(v, list) else [v]):
            m.apply_translation([0, 0, up])
    p.update({("cap_n_" + kk[4:] if kk.startswith("cap_") else "n_" + kk): v for kk, v in nb.items()})
    kap = K.box(-6, 6, 0, 4, K.TOP + 0.02, K.TOP + 0.12)
    for x in xs:
        kap = kap.difference(K.cyl(0.9, -1, 5, x=x))
    p["kapton"] = kap
    p["cap_kapton"] = K.cap(K.sbox(-6, K.TOP + 0.02, -1.27 - 0.9, K.TOP + 0.12).union(K.sbox(-0.37, K.TOP + 0.02, 0.37, K.TOP + 0.12)).union(K.sbox(1.27 + 0.9, K.TOP + 0.02, 6, K.TOP + 0.12)))
    z_h0 = up + K.TOP
    hdr = K.box(-2.54, 2.54, 0, 1.27, z_h0, z_h0 + 2.5)
    for x in xs:
        hdr = hdr.difference(K.box(x - 0.33, x + 0.33, -1, 1, z_h0 - 1, z_h0 + 4))
    p["header"] = hdr
    p["cap_header"] = K.cap(K.sbox(-2.54, z_h0, 2.54, z_h0 + 2.5).difference(K.sbox(-1.6, z_h0 - 1, -0.94, z_h0 + 4)).difference(K.sbox(0.94, z_h0 - 1, 1.6, z_h0 + 4)))
    for i, x in enumerate(xs):
        pin = K.box(x - 0.32, x + 0.32, 0, 0.32, -0.9, z_h0 + 2.5 + 3.0)
        p["lead%d" % i] = pin
        p["cap_lead%d" % i] = K.cap(K.sbox(x - 0.32, -0.9, x + 0.32, z_h0 + 5.5))
        j = K.joint("good", x=x, r_lead=0.32, r_pad=0.85, cut=True, name="solderb%d" % i)
        for kk, v in j.items():
            for m in (v if isinstance(v, list) else [v]):
                m.apply_transform(tm.transformations.reflection_matrix([0, 0, T / 2], [0, 0, 1]))
                m.invert()
        p.update(j)
    g = K.save("as18", p)
    job = _sec_job(g, frame=[0.0, 0, 2.6, 13.0], px=1200, aspect=0.75,
                   styles={"cap_kapton": "solid", "kapton": "normal", "cap_header": "secx", "cap_n_fr4": "sec",
                           "cap_n_cu": "solid", "solder*": "light"},
                   anchors={"nb": [4.5, -0.05, up + 0.8], "cb": [4.5, -0.05, 0.8], "kp": [3.5, -0.05, K.TOP + 0.07],
                            "hd": [-2.2, -0.05, z_h0 + 1.5], "tip": [1.27, -0.05, -0.9], "sol": [2.0, -0.05, -0.3]})
    pa = Panel(job, head="A  SECTION THROUGH TWO MORPHO PINS",
               tags=[("nb", "Nucleo board", 6, -3), ("cb", "JUNKR carrier board", 6, 5), ("kp", "Kapton tape", 8, -1),
                     ("hd", "morpho header", -4, -4), ("sol", "pin pokes out at least\n0.5 mm; solder from below", 6, 7)])
    # B: the solder side under the Nucleo, the four corner pins first
    pads = [p for p in fig3d.G["U2"]["pads"] if p["drill"]]
    xs = sorted(set(round(p["xy"][0], 2) for p in pads))
    ys = sorted(set(round(p["xy"][1], 2) for p in pads))
    corners = {"c1": (xs[0], ys[0]), "c2": (xs[-1], ys[0]), "c3": (xs[0], ys[-1]), "c4": (xs[-1], ys[-1])}
    anchors = {n: P3(x, y, -0.2) for n, (x, y) in corners.items()}
    (bx0, by0, _), (bx1, by1, _) = fig3d.bounds()["U2"]
    B = bview(["U2"], [0, 0, -1], box=[bx0 - 2, by0 - 2, -4, bx1 + 2, by1 + 2, 20], px=1300, up=(0, 1, 0), others="dim",
              anchors=anchors)

    def exB(s, Aa, kk, c):
        for i, n in enumerate(("c1", "c2", "c3", "c4")):
            if n in Aa:
                s.circle(Aa[n][0], Aa[n][1], 1.1, sw=0, fill="#000")
                s.bubble(Aa[n][0] + (3.2 if Aa[n][0] < c[0] + c[2] / 2 else -3.2), Aa[n][1], i + 1, r=1.9)
    pb = Panel(B, head="B  ORDER: 4 CORNERS, CHECK FLAT, THEN ROWS", extra=exB,
               note="Board turned over: the 140 pin ends. Corners first,\nthen every other pin along each row, then the gaps.")
    return grid([pa, pb], W=180, cols=2, img_h=50, head_h=6)


# ================================================================== tools plate
def tl_tools_plate():
    import tools as TT
    g = TT.build()
    spec = [
        ("station", "SOLDERING STATION", "temperature-controlled, 60 W+,\nwith stand (not a plug-in iron)", [-0.6, -1, 0.6], {}),
        ("solder_spool", "SOLDER", "0.8 mm and 1.0 mm, rosin core.\n63/37 leaded is easiest to learn", [-0.4, -1, 0.5], {}),
        ("flux_pen", "FLUX PEN / PASTE", "no-clean or rosin.\nFlux is the secret ingredient", [-0.3, -1, 0.6], {}),
        ("wick", "DESOLDER WICK", "2.0-2.5 mm wide,\nflux-filled", [-0.4, -1, 0.9], {"braid": "secx", "tail": "secx"}),
        ("tweezers", "TWEEZERS", "straight, fine tips\n(hold U1, place parts)", [-0.3, -1, 1.2], {}),
        ("cutters", "FLUSH CUTTERS", "small, flat-faced:\ntrim leads and wire", [-0.3, -0.6, 1.2], {}),
        ("stripper", "WIRE STRIPPER", "gauge-hole or self-adjusting,\n22 and 18 AWG", [-0.3, -0.7, 1.2], {}),
        ("crimper", "CRIMPER", "open-barrel (F-type) ratchet\nor plier, fine nests", [-0.3, -0.9, 1.0], {}),
        ("meter", "MULTIMETER", "with beep (continuity),\ndiode and DC volts", [-0.4, -0.8, 1.2], {"screen": "light"}),
        ("psu", "BENCH SUPPLY", "0-15 V+, adjustable\nCURRENT LIMIT (required)", [-0.5, -1, 0.5], {"disp*": "light"}),
        ("ipa", "IPA + BRUSH", "99 % isopropyl alcohol,\nstiff acid/ESD brush", [-0.4, -1, 0.4], {"label": "light"}),
        ("kapton", "KAPTON TAPE", "heat-proof polyimide,\n25-50 mm wide", [-0.4, -1, 0.8], {"roll": "light"}),
        ("holder", "PCB HOLDER", "holds the board solder\nside up, hands free", [-0.5, -1, 0.6], {"board": "hatch"}),
        ("glasses", "SAFETY GLASSES", "always, when trimming\nleads or cutting wire", [-0.6, -1, 0.35], {}),
        ("fan", "FUME FAN", "carbon filter fan or\nan open window + fan", [-0.5, -1, 0.4], {"filter": "secx"}),
        ("brass", "BRASS TIP CLEANER", "brass curls, not a wet\nsponge (gentler on tips)", [-0.3, -1, 0.9], {}),
        ("sleeves", "SLEEVE / SHRINK", "for tails and the\nRUN switch lead", [-0.3, -1, 0.7], {"braid": "secx"}),
    ]
    panels = [Panel(kjob(g[n], view=v, px=800, dth=0.4, styles=st), num=i + 1, title=t, note=no)
              for i, (n, t, no, v, st) in enumerate(spec)]
    out = grid(panels[:16], W=180, cols=4, img_h=24, head_h=5)
    # last row: sleeves + the list of extras
    s = Svg(180, 44)
    draw_panel(s, panels[16], 0, 0, 45, 24, 8, 5)
    s.line(45, 2, 45, 42, sw=THIN, dash="1 1")
    s.text(49, 7, "ALSO HANDY", size=2.4, weight="bold")
    s.text(49, 12, "- Magnifier or phone camera (inspect every joint)\n- Hot-air station (optional, makes U1 easy)\n"
                   "- Paint pen / fine marker (mark cavity 1, label wires)\n- Masking tape, small rubber bands, blu-tack (hold parts)\n"
                   "- Spare scrap board to practise on (you have 3 bare spares)\n- USB cable for the Nucleo, USB-serial adapter for the ATtiny",
           size=2.1)
    return out + s.svg()
