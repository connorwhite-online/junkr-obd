"""Bench tools for the tools plate, modelled to typical real sizes (mm). Simple solids, right proportions."""
import math

import numpy as np
import trimesh

from kit import box, cyl, revolve, tube_x, along, save, iron_pen, tip_parts, extrude_x
from shapely.geometry import Polygon, Point, LineString, box as sbox

R = trimesh.transformations.rotation_matrix
T = lambda m, *v: m.apply_translation(v) or m


def _hull(pts):
    return trimesh.Trimesh(np.array(pts, float)).convex_hull


def _rbox(x0, x1, y0, y1, z0, z1, r=2.0):
    """box with rounded vertical edges"""
    p = sbox(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, resolution=8)
    m = trimesh.creation.extrude_polygon(p, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def station():
    p = {}
    p["case"] = _rbox(0, 100, 0, 130, 0, 90, 4)
    p["display"] = box(20, 80, -0.6, 0, 52, 76)
    p["knob"] = T(cyl(9, 0, 8).apply_transform(R(math.pi / 2, [1, 0, 0])), 50, 0, 28)
    p["buttons"] = trimesh.util.concatenate([T(box(-5, 5, -2, 0, -3, 3), x, 0, 28) for x in (22, 78)])
    # stand to the right: base, coil holder cone, brass cup
    p["stand_base"] = _rbox(115, 205, 10, 120, 0, 10, 6)
    coil = revolve([(9, 0), (13, 0), (17, 70), (13, 70), (9, 0)], sec=48)
    coil.apply_transform(R(math.radians(-55), [0, 1, 0]))
    p["stand_coil"] = T(coil, 150, 70, 25)
    p["stand_cup"] = T(revolve([(0, 0), (16, 0), (16, 22), (14.5, 22), (14.5, 2), (0, 2)], sec=48), 130, 35, 10)
    p["stand_post"] = T(cyl(6, 0, 18), 150, 70, 8)
    ip = iron_pen("d24")
    for k, m in ip.items():
        m.apply_transform(R(math.radians(180 + 35), [0, 1, 0]))
        m.apply_transform(R(math.radians(90), [0, 0, 1]))
        m.apply_translation([153, 70 - 5, 34])
    p.update({"iron_" + k: v for k, v in ip.items()})
    p["cable"] = T(cyl(2.2, 0, 60).apply_transform(R(math.pi / 2, [0, 1, 0])), 100, 100, 20)
    return p


def solder_spool():
    p = {"spool": revolve([(6, -18), (30, -18), (30, -15), (22, -15), (22, 15), (30, 15), (30, 18), (6, 18), (6, -18)], sec=96)}
    p["coil"] = revolve([(22, -15), (26, -15), (26, 15), (22, 15), (22, -15)], sec=96)
    w = cyl(0.5, 0, 40, sec=16)
    along(w, [0, 26, 5], [0.9, 0.3, -0.3])
    p["wire"] = w
    for k in p:
        p[k].apply_transform(R(math.pi / 2, [1, 0, 0]))
    return p


def flux_pen():
    m = revolve([(0, 0), (1.0, 0), (3.5, 8), (5.5, 12), (5.5, 120), (0, 120)], sec=48)
    cap = revolve([(0, 125), (6.2, 125), (6.2, 165), (0, 165)], sec=48)
    clip = box(5.8, 7.0, -1.5, 1.5, 128, 160)
    p = {"pen": m, "cap": T(cap, 0, 20, -10), "clip": T(clip, 0, 20, -10)}
    for k in p:
        p[k].apply_transform(R(math.pi / 2, [0, 1, 0]))
    return p


def wick():
    p = {"bobbin": revolve([(5, 0), (18, 0), (18, 2), (8, 2), (8, 6), (18, 6), (18, 8), (5, 8), (5, 0)], sec=96)}
    p["braid"] = revolve([(8, 2), (11, 2), (11, 6), (8, 6), (8, 2)], sec=96)
    p["tail"] = T(box(0, 30, -1.25, 1.25, 0, 0.6), 10, -9, 2.5)
    p["tail"].apply_transform(R(math.radians(-20), [0, 0, 1]))
    return p


def tweezers():
    a = _hull([[0, -0.4, 0], [0, 0.4, 0], [0, -0.4, 0.5], [0, 0.4, 0.5], [110, -4.5, 0], [110, 4.5, 0], [110, -4.5, 1], [110, 4.5, 1]])
    b = a.copy()
    a.apply_transform(R(math.radians(2.2), [0, 0, 1]))
    b.apply_transform(R(math.radians(-2.2), [0, 0, 1]))
    a.apply_translation([0, 0.5, 0])
    b.apply_translation([0, -0.5, 0])
    return {"arm1": a, "arm2": b, "end": box(108, 118, -5.2, 5.2, 0, 1.2)}


def _handle(length=80, w=9, t=6):
    return _hull([[0, -w / 2, 0], [0, w / 2, 0], [0, -w / 2, t], [0, w / 2, t],
                  [length, -w / 2 - 2, 0], [length, w / 2 + 2, 0], [length, -w / 2 - 2, t], [length, w / 2 + 2, t]])


def cutters():
    p = {}
    for sg in (1, -1):
        jaw = _hull([[-20, 0, 2], [-20, sg * 1.0, 2], [-20, 0, 6], [0, 0, 0], [0, sg * 7, 0], [0, 0, 8], [0, sg * 7, 8]])
        h = _handle(85, 10, 8)
        h.apply_transform(R(math.radians(sg * 12), [0, 0, 1]))
        h.apply_translation([0, sg * 4, 0])
        p["jaw%d" % (sg > 0)] = jaw
        p["handle%d" % (sg > 0)] = h
    p["pivot"] = cyl(4, 0, 9.5, x=-2, sec=32)
    return p


def stripper():
    p = {}
    for sg, z in ((1, 0), (-1, 7)):
        blade = box(-48, 0, -4, 4, z, z + 6)
        for i, d in enumerate((1.0, 1.3, 1.6, 2.0, 2.6)):
            blade = blade.difference(cyl(d / 2, z - 1, z + 7, x=-44 + i * 6.5, y=0))
        h = _handle(95, 12, 6)
        h.apply_transform(R(math.radians(sg * 8), [0, 0, 1]))
        h.apply_translation([0, 0, z])
        p["blade%d" % (sg > 0)] = blade
        p["handle%d" % (sg > 0)] = h
    p["pivot"] = cyl(4, -0.5, 13.5, x=-2, sec=32)
    return p


def crimper():
    p = {}
    head = box(-40, 0, -12, 12, 0, 12)
    for i, w in enumerate((1.6, 2.0, 2.6, 3.4)):
        head = head.difference(box(-36 + i * 9, -36 + i * 9 + w + 1.2, -13, 13, 5.6, 6.4))
    p["head"] = head
    for sg in (1, -1):
        h = _handle(130, 16, 12)
        h.apply_transform(R(math.radians(sg * 10), [0, 0, 1]))
        h.apply_translation([0, 0, 0])
        p["handle%d" % (sg > 0)] = h
    p["ratchet"] = T(cyl(10, -1, 13, sec=48), 6, 0, 0)
    return p


def meter():
    p = {"case": _rbox(0, 80, 0, 160, 0, 40, 8), "screen": box(12, 68, 105, 148, 40, 40.8),
         "dial": T(cyl(22, 40, 46, sec=64), 40, 62, 0), "pointer": box(38, 42, 62, 82, 46, 48)}
    p["jacks"] = trimesh.util.concatenate([T(cyl(4, 40, 42, sec=24), x, 18, 0) for x in (16, 40, 64)])
    for x, k in ((16, "lead1"), (64, "lead2")):
        lead = cyl(2.0, 0, 70, sec=16)
        along(lead, [x, 18, 42], [0.15 if x > 40 else -0.15, -1, 0.15])
        p[k] = lead
    return p


def psu():
    p = {"case": _rbox(0, 120, 0, 150, 0, 60, 3), "disp1": box(12, 52, -0.6, 0, 34, 52), "disp2": box(66, 106, -0.6, 0, 34, 52)}
    p["knobs"] = trimesh.util.concatenate([T(cyl(7, 0, 9, sec=40).apply_transform(R(math.pi / 2, [1, 0, 0])), x, 0, 16) for x in (32, 86)])
    p["posts"] = trimesh.util.concatenate([T(cyl(3.5, 0, 9, sec=24).apply_transform(R(math.pi / 2, [1, 0, 0])), x, 0, 6) for x in (52, 66)])
    return p


def ipa():
    p = {"bottle": revolve([(0, 0), (30, 0), (32, 4), (32, 95), (16, 115), (12, 118), (12, 128), (0, 128)], sec=64),
         "label": revolve([(32.1, 25), (32.3, 25), (32.3, 75), (32.1, 75)], sec=64)}
    br = revolve([(0, 0), (4, 0), (4, 120), (0, 120)], sec=32)
    br = trimesh.util.concatenate([br, T(box(-6, 6, -3, 3, -18, 0), 0, 0, 0)])
    br.apply_transform(R(math.radians(12), [0, 1, 0]))
    p["brush"] = T(br, 55, 0, 20)
    return p


def kapton():
    return {"roll": revolve([(19, 0), (28, 0), (28, 25), (19, 25), (19, 0)], sec=96),
            "core": revolve([(16, 0), (19, 0), (19, 25), (16, 25), (16, 0)], sec=96),
            "tail": T(box(0, 30, 0, 0.3, 0, 25), 0, -28.2, 0)}


def holder():
    p = {"base": _rbox(0, 160, 0, 90, 0, 14, 6)}
    for x in (12, 140):
        p["post%d" % x] = box(x, x + 8, 40, 50, 14, 70)
        p["clamp%d" % x] = box(x - 2 if x < 50 else x - 10, x + 10 if x < 50 else x + 10, 38, 52, 55, 64)
    p["board"] = box(18, 142, 0, 1.6, -45, 45)
    p["board"].apply_transform(R(math.pi / 2, [1, 0, 0]))
    p["board"].apply_translation([0, 45, 60])
    return p


def glasses():
    p = {}
    for sg in (1, -1):
        lens = Point(sg * 30, 0).buffer(24, resolution=24)
        lens = Polygon([(sg * 30 + 26 * math.cos(a), 18 * math.sin(a) + (4 if math.sin(a) > 0 else 0)) for a in np.linspace(0, 2 * math.pi, 48)])
        m = trimesh.creation.extrude_polygon(lens, 2.0)
        m.apply_transform(R(math.pi / 2, [1, 0, 0]))
        p["lens%d" % (sg > 0)] = m
        arm = box(sg * 56 - 1, sg * 56 + 1, 0, 120, 8, 13)
        p["arm%d" % (sg > 0)] = arm
    p["bridge"] = box(-6, 6, -2, 0, 14, 20)
    return p


def fan():
    p = {}
    ring = cyl(65, 0, 40, sec=64)
    ring.apply_transform(R(-math.pi / 2, [1, 0, 0]))
    ring.apply_translation([75, 0, 75])
    p["frame"] = box(0, 150, 0, 40, 0, 150).difference(ring)
    blades = []
    for i in range(7):
        b = box(0, 55, -0.8, 0.8, -12, 12)
        b.apply_transform(R(math.radians(25), [1, 0, 0]))
        b.apply_transform(R(2 * math.pi * i / 7, [0, 1, 0]))
        blades.append(b)
    hub = cyl(18, -6, 6, sec=48)
    hub.apply_transform(R(-math.pi / 2, [1, 0, 0]))
    bl = trimesh.util.concatenate(blades + [hub])
    bl.apply_translation([75, 20, 75])
    p["blades"] = bl
    p["filter"] = box(5, 145, 40, 52, 5, 145)
    p["foot"] = box(20, 130, -10, 60, -8, 0)
    return p


def brass():
    rng = np.random.RandomState(4)
    curls = []
    for j in range(40):
        c0 = rng.uniform(-22, 22, 2)
        if np.hypot(*c0) > 24:
            continue
        tor = trimesh.creation.torus(major_radius=rng.uniform(5, 10), minor_radius=0.45, major_sections=36, minor_sections=6)
        tor.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], rng.randn(3)))
        tor.apply_translation([c0[0], c0[1], 30 + rng.uniform(-3, 4)])
        curls.append(tor)
    return {"cup": revolve([(0, 0), (32, 0), (32, 34), (30, 34), (30, 3), (0, 3)], sec=72),
            "curls": trimesh.util.concatenate(curls)}


def sleeves():
    p = {}
    for i, (r, L, z) in enumerate(((5, 120, 0), (2.5, 90, 14), (1.6, 90, 22))):
        t = tube_x(r, 0, L, y=0, z=z, sec=40)
        p["s%d" % i] = t
    # braid texture as a separate thin tube
    p["braid"] = tube_x(5.05, 0, 120, sec=40)
    return p


TOOLS = [station, solder_spool, flux_pen, wick, tweezers, cutters, stripper, crimper, meter, psu, ipa, kapton, holder,
         glasses, fan, brass, sleeves]


def build():
    return {f.__name__: save("tool_" + f.__name__, f()) for f in TOOLS}
