"""Build a dimensionally true 3D model of the rev B board for the line-art renderer.

Every footprint is placed from the KiCad PCB (position, rotation). Parts use the
KiCad library STEP models (fetched into la/models and converted with cascadio);
the few that KiCad has no model for (J1 TE 176122-6, the Micro-Fit headers, the
1812 PTC fuses, the Nucleo board) are built here from their footprint geometry
and datasheet sizes.

Frame: KiCad 3D, millimetres. X right, Y = -(pcb y), Z up. Board bottom z = 0,
top z = 1.6.

    python3 scene.py out.glb
"""
import os, sys, math, glob
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pcbgeo

MODELS = os.environ.get("LA_MODELS", "/home/user/la/models")
T = 1.6
BW, BH = 200.0, 140.0
G = pcbgeo.load()


def X(x, y):
    """pcb mm -> 3D xy"""
    return x, -y


def bx(x0, x1, y0, y1, z0, z1):
    """box from pcb-frame x/y ranges (y down) and z."""
    b = trimesh.creation.box(extents=[abs(x1 - x0), abs(y1 - y0), z1 - z0])
    b.apply_translation([(x0 + x1) / 2, -(y0 + y1) / 2, (z0 + z1) / 2])
    return b


def cyl(x, y, r, z0, z1, sec=40):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=sec)
    c.apply_translation([x, -y, (z0 + z1) / 2])
    return c


def model_mesh(name):
    f = os.path.join(MODELS, name + ".glb")
    sc = trimesh.load(f, force="scene")
    parts = []
    for node in sc.graph.nodes_geometry:
        W, gname = sc.graph[node]
        g = sc.geometry[gname].copy()
        g.apply_transform(W)
        parts.append(g)
    m = trimesh.util.concatenate(parts)
    m.apply_scale(1000.0)            # cascadio writes metres
    return m


EXTRA_ROT = {"Relay_DPDT_Omron_G2RL-2": -90.0}   # KiCad G2RL model is drawn 90 deg off the G2RL-2 footprint


def place(m, ref, extra=0.0):
    d = G[ref]
    th = math.radians(d["rot"] + extra)
    M = np.eye(4)
    M[:3, :3] = [[math.cos(th), -math.sin(th), 0], [math.sin(th), math.cos(th), 0], [0, 0, 1]]
    M[:3, 3] = [d["xy"][0], -d["xy"][1], T]
    m = m.copy()
    m.apply_transform(M)
    return m


MODEL_OF = {
    "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder": "C_0805_2012Metric",
    "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder": "C_1206_3216Metric",
    "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm": "CP_Radial_D8.0mm_P3.50mm",
    "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical": "PinHeader_1x03_P2.54mm_Vertical",
    "Diode_SMD:D_SMA": "D_SMA", "Diode_SMD:D_SMC": "D_SMC", "Diode_SMD:D_SOD-123": "D_SOD-123",
    "Inductor_SMD:L_Bourns_SRR1260": "L_Bourns_SRR1260",
    "LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder": "LED_0805_2012Metric",
    "Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm": "SOIC-20W_7.5x12.8mm_P1.27mm",
    "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm": "SOIC-8_3.9x4.9mm_P1.27mm",
    "Package_TO_SOT_SMD:SOT-23": "SOT-23", "Package_TO_SOT_SMD:SOT-23-5": "SOT-23-5",
    "Package_TO_SOT_SMD:TO-263-5_TabPin3": "TO-263-5_TabPin3",
    "Package_TO_SOT_THT:TO-220-3_Vertical": "TO-220-3_Vertical",
    "Relay_THT:Relay_DPDT_Omron_G2RL-2": "Relay_DPDT_Omron_G2RL-2",
    "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder": "R_0805_2012Metric",
    "Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder": "R_1206_3216Metric",
    "Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder": "R_2512_6332Metric",
}


def fab_bbox(ref, layer="F.Fab"):
    pts = []
    for e in G[ref]["geo"][layer]:
        if e[0] == "line":
            pts += [e[1], e[2]]
        elif e[0] == "poly":
            pts += list(e[1])
        elif e[0] == "circle":
            (cx, cy), r = e[1], e[2]
            pts += [(cx - r, cy - r), (cx + r, cy + r)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------ board + pads
def board():
    poly = sbox(0, 0, BW, BH)
    holes = []
    for ref, d in G.items():
        for p in d["pads"]:
            if p["drill"]:
                holes.append(Point(p["xy"]).buffer(p["drill"] / 2, 24))
    poly = poly.difference(unary_union(holes))
    # pcb y down -> mirror to 3D
    m = trimesh.creation.extrude_polygon(poly, T)
    m.apply_transform(np.diag([1, -1, 1, 1]))
    m.invert()
    return m


def pad_shape(p):
    (x, y), (w, h) = p["xy"], p["size"]
    if p["shape"] == "circle":
        s = Point(x, y).buffer(w / 2, 32)
    elif p["shape"] == "oval":
        r = min(w, h) / 2
        s = sbox(x - w / 2 + r, y - h / 2 + r, x + w / 2 - r, y + h / 2 - r).buffer(r, 16)
        s = s if s.area > 0 else Point(x, y).buffer(r, 32)
    else:
        rr = 0.25 * min(w, h) if p["shape"] == "roundrect" else 0
        s = sbox(x - w / 2 + rr, y - h / 2 + rr, x + w / 2 - rr, y + h / 2 - rr).buffer(rr, 6) if rr else sbox(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
        if p.get("rot"):
            from shapely import affinity
            s = affinity.rotate(s, -p["rot"], origin=(x, y))
    if p["drill"]:
        s = s.difference(Point(x, y).buffer(p["drill"] / 2, 24))
    return s


def pads(side="top"):
    shapes = []
    for ref, d in G.items():
        for p in d["pads"]:
            if p["type"] == "np_thru_hole":
                continue
            if side == "bottom" and p["type"] == "smd":
                continue
            if p["size"][0] <= 0:
                continue
            shapes.append(pad_shape(p))
    u = unary_union(shapes)
    geoms = list(u.geoms) if hasattr(u, "geoms") else [u]
    out = []
    for g in geoms:
        if g.is_empty or g.area < 0.01:
            continue
        m = trimesh.creation.extrude_polygon(g, 0.04)
        m.apply_transform(np.diag([1, -1, 1, 1]))
        m.invert()
        m.apply_translation([0, 0, T if side == "top" else -0.04])
        out.append(m)
    return trimesh.util.concatenate(out)


# ------------------------------------------------------------ procedural parts
def j1():
    """TE 176122-6, right angle. Mouth at the board edge (pcb y = -0.5), body to y = 18,
    contacts bend down at y = 20.5 (lower row) and y = 25 (upper row)."""
    d = G["J1"]
    pins = {int(p["num"]): p for p in d["pads"] if p["type"] == "thru_hole"}
    pegs = [p for p in d["pads"] if p["type"] == "np_thru_hole"]
    zt = T + 16.0
    body = bx(41.2, 159.0, -0.5, 18.0, T, zt)
    segs = [(1, 22, 11), (23, 38, 8), (39, 64, 13)]       # first pin, last pin, columns per row
    cuts, contacts = [], []
    for a, b, cols in segs:
        xs = [pins[n]["xy"][0] for n in range(a, a + cols)]
        x0, x1 = min(xs) - 2.6, max(xs) + 2.6
        cuts.append(bx(x0, x1, -1.0, 11.0, T + 2.2, zt - 2.2))
    body = body.difference(trimesh.util.concatenate(cuts))
    parts = [body]
    # latch ramps on the roof (lock side = upper row), one per plug, and key ribs
    for a, b, cols in segs:
        xs = [pins[n]["xy"][0] for n in range(a, a + cols)]
        xm = (min(xs) + max(xs)) / 2
        parts.append(bx(xm - 4.5, xm + 4.5, 1.0, 5.0, zt, zt + 1.4))
    # contacts: blade in the mouth, horizontal run out of the back, bend, down through board
    for n, p in pins.items():
        x, yb = p["xy"]
        upper = yb > 22.0
        zc = T + (10.2 if upper else 5.6)
        w = 0.64 if p["drill"] < 1.3 else 1.0
        contacts.append(bx(x - w / 2, x + w / 2, 1.0, yb + w / 2, zc - 0.32, zc + 0.32))
        contacts.append(bx(x - w / 2, x + w / 2, yb - w / 2, yb + w / 2, -3.0, zc + 0.32))
    for p in pegs:
        x, y = p["xy"]
        parts.append(cyl(x, y, p["drill"] / 2 - 0.1, -2.5, T + 0.1, 24))
    return trimesh.util.concatenate(parts), trimesh.util.concatenate(contacts)


def microfit(ref):
    x0, y0, x1, y1 = fab_bbox(ref)
    h = 9.4
    body = bx(x0, x1, y0, y1, T, T + h)
    pins = [p for p in G[ref]["pads"] if p["type"] == "thru_hole"]
    cav = []
    for p in pins:
        x, y = p["xy"]
        cav.append(bx(x - 1.25, x + 1.25, y - 1.25, y + 1.25, T + 1.5, T + h + 1))
    body = body.difference(trimesh.util.concatenate(cav))
    parts = [body]
    for p in pins:
        x, y = p["xy"]
        parts.append(bx(x - 0.32, x + 0.32, y - 0.32, y + 0.32, -3.0, T + h - 2.0))
    # latch ramp on the long side away from pin row 2
    wide_x = (x1 - x0) >= (y1 - y0)
    if wide_x:
        xm = (x0 + x1) / 2
        parts.append(bx(xm - 2.0, xm + 2.0, y1, y1 + 1.6, T + h - 4.0, T + h))
    else:
        ym = (y0 + y1) / 2
        parts.append(bx(x1, x1 + 1.6, ym - 2.0, ym + 2.0, T + h - 4.0, T + h))
    return trimesh.util.concatenate(parts)


def fuse(ref):
    x0, y0, x1, y1 = fab_bbox(ref)
    long_x = (x1 - x0) > (y1 - y0)
    body = bx(x0, x1, y0, y1, T, T + 1.5)
    caps = []
    if long_x:
        caps += [bx(x0, x0 + 0.6, y0, y1, T, T + 1.55), bx(x1 - 0.6, x1, y0, y1, T, T + 1.55)]
    else:
        caps += [bx(x0, x1, y0, y0 + 0.6, T, T + 1.55), bx(x0, x1, y1 - 0.6, y1, T, T + 1.55)]
    return trimesh.util.concatenate([body] + caps)


def nucleo():
    """NUCLEO-H753ZI (MB1364), 70 x 133.34 mm, lying flat on Kapton, ST-LINK end at the left."""
    pins = [p for p in G["U2"]["pads"] if p["type"] == "thru_hole"]
    xs = [p["xy"][0] for p in pins]
    ys = [p["xy"][1] for p in pins]
    # board: morpho rows sit 3.81 mm from... use the measured outline: 133.34 along x, 70 along y
    cxm = (min(xs) + max(xs)) / 2
    cym = (min(ys) + max(ys)) / 2
    bx0, bx1 = cxm - 133.34 / 2, cxm + 133.34 / 2
    by0, by1 = cym - 35.0, cym + 35.0
    z0 = T + 0.1
    z1 = z0 + 1.6
    parts = []
    pcb = bx(bx0, bx1, by0, by1, z0, z1)
    # mounting holes
    holes = [cyl(bx0 + hx, by0 + hy, 1.6, z0 - 1, z1 + 1) for hx, hy in ((3.8, 3.8), (3.8, 66.2), (129.5, 3.8), (129.5, 66.2))]
    pcb = pcb.difference(trimesh.util.concatenate(holes))
    parts.append(pcb)
    # morpho headers (male, pins up), one 2x35 strip per long edge
    rows = {}
    for p in pins:
        rows.setdefault(round(p["xy"][1], 1), []).append(p["xy"])
    ykeys = sorted(rows)
    groups = [ykeys[:2], ykeys[2:]] if len(ykeys) >= 4 else [ykeys]
    for gk in groups:
        allp = [q for k in gk for q in rows[k]]
        px = [q[0] for q in allp]
        py = [q[1] for q in allp]
        parts.append(bx(min(px) - 1.27, max(px) + 1.27, min(py) - 1.27, max(py) + 1.27, z1, z1 + 2.5))
        for (x, y) in allp:
            parts.append(bx(x - 0.32, x + 0.32, y - 0.32, y + 0.32, -3.0, z1 + 8.5))
    # STM32H753 LQFP144 (20 x 20), centre of the main section
    mx = bx0 + 133.34 * 0.58
    my = (by0 + by1) / 2
    parts.append(bx(mx - 10, mx + 10, my - 10, my + 10, z1, z1 + 1.4))
    for i in range(36):
        t = -8.75 + i * 0.5
        parts.append(bx(mx + t - 0.11, mx + t + 0.11, my - 11.0, my - 10.0, z1, z1 + 0.25))
        parts.append(bx(mx + t - 0.11, mx + t + 0.11, my + 10.0, my + 11.0, z1, z1 + 0.25))
        parts.append(bx(mx - 11.0, mx - 10.0, my + t - 0.11, my + t + 0.11, z1, z1 + 0.25))
        parts.append(bx(mx + 10.0, mx + 11.0, my + t - 0.11, my + t + 0.11, z1, z1 + 0.25))
    # ST-LINK section at the left end: STM32F723 (7 x 7), USB micro-B at the edge, LEDs
    sx = bx0 + 18
    parts.append(bx(sx - 3.5, sx + 3.5, my - 3.5, my + 3.5, z1, z1 + 1.0))
    parts.append(bx(bx0 - 1.0, bx0 + 5.0, my - 3.9, my + 3.9, z1, z1 + 2.9))        # USB micro-B
    parts.append(bx(bx0 + 26, bx0 + 27.2, by0 + 8, by1 - 8, z1, z1 + 0.05))         # break line
    # user USB (micro-AB) and RJ45 at the right end
    parts.append(bx(bx1 - 5.0, bx1 + 1.0, by0 + 10, by0 + 17.8, z1, z1 + 2.9))
    parts.append(bx(bx1 - 21.0, bx1 + 2.0, my - 2.0, my + 14.0, z1, z1 + 13.5))      # RJ45
    # two push buttons (user, reset) and JP2 jumper block near the ST-LINK end
    for (bxp, byp) in ((bx0 + 40, by1 - 12), (bx0 + 40, by1 - 22)):
        parts.append(bx(bxp - 3, bxp + 3, byp - 3, byp + 3, z1, z1 + 1.5))
        parts.append(cyl(bxp, byp, 1.75, z1 + 1.5, z1 + 3.5, 32))
    jx, jy = bx0 + 30, by0 + 12
    parts.append(bx(jx - 2.6, jx + 2.6, jy - 5.1, jy + 5.1, z1, z1 + 2.5))
    # crystal, regulators and a scatter of passives for scale
    parts.append(bx(mx + 16, mx + 19.2, my - 6, my - 3.5, z1, z1 + 0.8))
    rng = np.random.RandomState(4)
    for _ in range(60):
        px_ = rng.uniform(bx0 + 30, bx1 - 26)
        py_ = rng.uniform(by0 + 9, by1 - 9)
        if abs(px_ - mx) < 13 and abs(py_ - my) < 13:
            continue
        w, l = (1.0, 0.5) if rng.rand() < 0.5 else (0.5, 1.0)
        parts.append(bx(px_ - w, px_ + w, py_ - l, py_ + l, z1, z1 + 0.5))
    return trimesh.util.concatenate(parts)


def build():
    sc = trimesh.Scene()

    def add(name, m):
        m = m.copy()
        m.visual = trimesh.visual.ColorVisuals(m)
        sc.add_geometry(m, geom_name=name, node_name=name)

    add("BOARD", board())
    add("PADS_TOP", pads("top"))
    add("PADS_BOT", pads("bottom"))
    cache = {}
    for ref, d in G.items():
        lib = d["lib"]
        if lib in MODEL_OF:
            name = MODEL_OF[lib]
            if name not in cache:
                cache[name] = model_mesh(name)
            add(ref, place(cache[name], ref, EXTRA_ROT.get(name, 0.0)))
    hous, cont = j1()
    add("J1", hous)
    add("J1PINS", cont)
    for r in ("J7", "J8", "J9"):
        add(r, microfit(r))
    for r in ("F1", "F2", "F3"):
        if r in G:
            add(r, fuse(r))
    add("U2", nucleo())
    return sc


if __name__ == "__main__":
    sc = build()
    sc.export(sys.argv[1] if len(sys.argv) > 1 else "/tmp/board.glb")
    print("nodes:", len(sc.graph.nodes_geometry))
