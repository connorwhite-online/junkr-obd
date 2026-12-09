"""Procedural 3D models for the manual's hand-skill drawings: soldered joints in
section, the iron, solder, wick, terminals, crimp dies, plug housings and tools.

Sizes are from datasheets and the board (1.6 mm FR4, 35 um copper drawn 0.1 mm so it
shows, J1 pin pitch 3.0/3.5 mm, TE 040/070 receptacles). Everything is in mm, Z up.
A section is the half-model with y >= 0 plus flat "cap" meshes on the y = 0 plane,
which the renderer hatches.

Each scene is written to LA_ROOT/kit/<name>.glb with one node per named part.
"""
import os, math
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union

ROOT = os.environ.get("LA_ROOT", "/home/user/la")
OUT = os.path.join(ROOT, "kit")
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ primitives
def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def cyl(r, z0, z1, x=0.0, y=0.0, sec=64):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=sec)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c


def tube_x(r, x0, x1, y=0.0, z=0.0, sec=48):
    c = trimesh.creation.cylinder(radius=r, height=x1 - x0, sections=sec)
    c.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    c.apply_translation([(x0 + x1) / 2, y, z])
    return c


def revolve(profile, angle=2 * math.pi, sec=96, start=0.0):
    """profile: [(r, z)] closed or open polyline in the r-z half plane. Revolves about Z.
    angle pi keeps the half with y >= 0 (start=0 -> from +x through +y to -x)."""
    pts = np.array(profile, float)
    m = trimesh.creation.revolve(pts, angle=angle, sections=sec)
    if start:
        m.apply_transform(trimesh.transformations.rotation_matrix(start, [0, 0, 1]))
    return m


def cap(poly, y=0.0):
    """flat section face (shapely polygon in x-z) on the plane y, facing -y."""
    polys = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    polys = [p for p in polys if p.area > 1e-6]
    m = trimesh.util.concatenate([trimesh.creation.extrude_polygon(p, 0.02) for p in polys])
    # polygon x,y -> world x,z ; extrusion along world -y
    M = np.array([[1, 0, 0, 0], [0, 0, -1, y + 0.0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
    m.apply_transform(M)
    m.apply_translation([0, -0.03, 0])
    return m


def profile_poly(profile):
    """r-z profile (r >= 0) -> both halves in x-z, as a shapely polygon (for the cap)."""
    p = [(r, z) for r, z in profile]
    q = [(-r, z) for r, z in reversed(profile)]
    return Polygon(p + q).buffer(0)


def half_profile_poly(profile, sign=1):
    return Polygon([(sign * r, z) for r, z in profile] + [(0, profile[-1][1]), (0, profile[0][1])]).buffer(0)


def save(name, parts):
    sc = trimesh.Scene()
    for nm, m in parts.items():
        if m is None:
            continue
        if isinstance(m, (list, tuple)):
            m = trimesh.util.concatenate([q for q in m if q is not None])
        m = m.copy()
        m.visual = trimesh.visual.ColorVisuals(m)
        sc.add_geometry(m, geom_name=nm, node_name=nm)
    path = os.path.join(OUT, name + ".glb")
    sc.export(path)
    return "/kit/%s.glb" % name


# ------------------------------------------------------------------ board with plated holes (whole or cut)
FR4_T = 1.6
CU = 0.07          # drawn copper thickness (real 0.035, doubled so it shows)
TOP = FR4_T + CU


def halve(m, cut):
    """keep y >= 0 when cut"""
    if not cut or m is None:
        return m
    if isinstance(m, list):
        return [halve(q, cut) for q in m]
    return m.intersection(box(-500, 500, 0, 500, -500, 500))


def _ring_profile(r_in, r_out, z0, z1):
    return [(r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1), (r_in, z0)]


def board(w=8.0, d=6.0, drill=1.0, pad=2.0, holes=(0.0,), planes=(), trace=None, cut=True, y0=None, top_pad=True):
    """FR4 with plated holes at x in holes. Solder side up (z = FR4_T).
    planes: z of inner copper planes joined to every barrel. trace: (x0, x1, width) on the top side.
    Returns parts dict (3D + caps when cut)."""
    p = {}
    ya = 0.0 if cut else -d
    slab = box(-w / 2, w / 2, ya if y0 is None else y0, d, 0, FR4_T)
    for hx in holes:
        slab = slab.difference(cyl(drill / 2, -1, FR4_T + 1, x=hx))
    if cut:
        slab = halve(slab, True)
    p["fr4"] = slab
    cu = []
    rb = drill / 2 - 0.06
    for hx in holes:
        prof = [(rb, -CU), (pad / 2, -CU), (pad / 2, 0), (drill / 2, 0), (drill / 2, FR4_T), (pad / 2, FR4_T),
                (pad / 2, TOP), (rb, TOP), (rb, -CU)]
        if not top_pad:
            prof = [(rb, -CU), (pad / 2, -CU), (pad / 2, 0), (drill / 2, 0), (drill / 2, FR4_T - 0.25),
                    (rb, FR4_T - 0.25), (rb, -CU)]
        m = revolve(prof, angle=math.pi if cut else 2 * math.pi)
        m.apply_translation([hx, 0, 0])
        cu.append(m)
    for zc in planes:
        pl = box(-w / 2, w / 2, ya, d, zc - CU / 2, zc + CU / 2)
        for hx in holes:
            pl = pl.difference(cyl(drill / 2 - 0.01, -1, 3, x=hx))
        cu.append(halve(pl, cut))
    if trace:
        x0, x1, tw = trace
        t = box(x0, x1, -tw / 2, tw / 2, FR4_T, TOP)
        cu.append(halve(t, cut))
    p["cu"] = cu
    if cut:
        sl = sbox(-w / 2, 0, w / 2, FR4_T)
        for hx in holes:
            sl = sl.difference(sbox(hx - drill / 2, -1, hx + drill / 2, FR4_T + 1))
        p["cap_fr4"] = cap(sl)
        cc = []
        for hx in holes:
            for sg in (1, -1):
                cc.append(cap(Polygon([(hx + sg * r, z) for r, z in prof[:-1]]).buffer(0)))
        for zc in planes:
            pl = sbox(-w / 2, zc - CU / 2, w / 2, zc + CU / 2)
            for hx in holes:
                pl = pl.difference(sbox(hx - drill / 2, -1, hx + drill / 2, 3))
            cc.append(cap(pl))
        if trace:
            x0, x1, tw = trace
            cc.append(cap(sbox(x0, FR4_T, x1, TOP)))
        p["cap_cu"] = cc
    return p


def lead(x=0.0, r=0.32, z0=-4.0, z1=TOP + 2.0, square=False, cut=True, name="lead"):
    if square:
        m = box(x - r, x + r, -r, r, z0, z1)
    else:
        m = revolve([(0, z0), (r, z0), (r, z1 - r * 0.4), (r * 0.6, z1), (0, z1)], angle=2 * math.pi, sec=48)
        m.apply_translation([x, 0, 0])
    p = {name: halve(m, cut)}
    if cut:
        p["cap_" + name] = cap(sbox(x - r, z0, x + r, z1 - (0 if square else r * 0.4)))
    return p


def fillet_profile(kind, r_lead=0.32, r_pad=1.0, top=TOP, drill=1.0):
    """outer contour (r, z) of the solder from the pad up the lead, and how far it fills the barrel."""
    rb = drill / 2 - 0.06
    curve = lambda r0, h, ex, n=16: [(r_lead + (r0 - r_lead) * (1 - t) ** ex, top + h * t) for t in np.linspace(0, 1, n)]
    if kind == "good":
        outer, fill_to = curve(r_pad, 1.15, 2.4), -CU
    elif kind == "small":                      # step 2: solder just starting to flow
        outer, fill_to = curve(r_pad * 0.62, 0.35, 1.5), FR4_T * 0.7
    elif kind == "little":
        outer, fill_to = curve(r_pad * 0.72, 0.4, 1.4), FR4_T * 0.55
    elif kind == "much":
        outer = [(r_pad, top)] + [(r_lead + 0.05 + 1.12 * math.sin(a), top + 1.05 * (1 - math.cos(a)) + 0.05)
                                  for a in np.linspace(0.45, math.pi * 0.93, 18)] + [(r_lead, top + 2.2)]
        fill_to = -CU
    elif kind == "cold":
        rng = np.random.RandomState(5)
        outer = [(r_pad * 0.97, top)] + [(r_lead + (r_pad - r_lead) * (1 - t) ** 0.8 * (1 + 0.12 * rng.randn()) + 0.05,
                                           top + 0.95 * t) for t in np.linspace(0.08, 1, 12)]
        fill_to = FR4_T * 0.45
    elif kind == "nowet":
        outer = [(r_lead + 0.02, top + 0.35)] + [(r_lead + 0.55 * math.sin(a), top + 0.35 + 0.55 * (1 - math.cos(a)))
                                                  for a in np.linspace(0.2, math.pi * 0.95, 14)] + [(r_lead, top + 1.45)]
        fill_to = None
    elif kind == "empty":
        outer, fill_to = curve(r_pad, 0.9, 2.0), FR4_T - 0.15
    else:
        raise ValueError(kind)
    return outer, fill_to, rb


def joint(kind, x=0.0, r_lead=0.32, r_pad=1.0, drill=1.0, cut=True, name="solder", lift=0.0, bottom=True):
    outer, fill_to, rb = fillet_profile(kind, r_lead, r_pad, TOP, drill)
    if fill_to is not None:
        prof = [(r_lead, fill_to), (rb, fill_to), (rb, TOP)] + outer
    else:
        prof = list(outer)
    prof = prof + [(r_lead, prof[-1][1]), prof[0]]
    m = revolve(prof, angle=2 * math.pi, sec=72)
    parts = [m]
    polys = [Polygon(prof[:-1]).buffer(0)]
    if kind in ("good", "much") and bottom:
        bprof = [(r_lead, -CU), (rb + 0.18, -CU), (r_lead + 0.12, -CU - 0.3), (r_lead, -CU - 0.36), (r_lead, -CU)]
        parts.append(revolve(bprof, angle=2 * math.pi, sec=72))
        polys.append(Polygon(bprof[:-1]).buffer(0))
    m = trimesh.util.concatenate(parts)
    m.apply_translation([x, 0, lift])
    p = {name: halve(m, cut)}
    if cut:
        cc = []
        for pl in polys:
            for sg in (1, -1):
                q = Polygon([(x + sg * a, b + lift) for a, b in pl.exterior.coords]).buffer(0)
                cc.append(cap(q))
        p["cap_" + name] = cc
    return p


def scene(name, *dicts, **extra):
    out = {}
    for d in dicts:
        out.update(d)
    out.update(extra)
    return save(name, out)


def joint_scene(name, kind, cut=True, w=6.0, d=3.5, **extra):
    return scene(name, board(w=w, d=d, cut=cut), lead(cut=cut), joint(kind, cut=cut) if kind else {}, **extra)


def bridge_scene(name, cut=False, wick=False, iron=None):
    xs = (-1.27, 1.27)
    p = [board(w=8.0, d=3.5, holes=xs, pad=1.7, cut=cut)]
    for i, x in enumerate(xs):
        p.append(lead(x=x, cut=cut, name="lead%d" % i))
        p.append(joint("good", x=x, r_pad=0.85, cut=cut, name="solder%d" % i))
    br = trimesh.creation.capsule(height=2.54, radius=0.62, count=[24, 24])
    br.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    br.apply_scale([1, 0.85, 0.9])
    br.apply_translation([0, 0, TOP + 0.3])
    br = br.difference(box(-5, 5, -5, 5, -5, TOP))
    ex = {"bridge": halve(br, cut)}
    if wick:
        wk = box(-4.5, 3.0, -1.0, 1.0, TOP + 0.95, TOP + 1.35)
        ex["wick"] = wk
    if iron:
        ex["iron"] = iron
    return scene(name, *p, **ex)


def lifted_scene(name, cut=True):
    """the top pad torn off the board, standing up on the solder; the hole below is empty."""
    p = board(w=6.0, d=3.5, cut=cut, top_pad=False)
    l = lead(z0=-1.6, cut=cut)
    outer, _, _ = fillet_profile("good")
    sp = [(0.32, TOP)] + outer[:-1] + [(0.32, outer[-1][1])]
    j = revolve(sp + [sp[0]], angle=2 * math.pi, sec=72)
    rp = [(0.5, FR4_T), (1.0, FR4_T), (1.0, TOP), (0.5, TOP), (0.5, FR4_T)]
    ring = revolve(rp, angle=2 * math.pi, sec=72)
    R = trimesh.transformations.rotation_matrix(math.radians(10), [0, 1, 0], point=[0, 0, FR4_T])
    T = trimesh.transformations.translation_matrix([0, 0, 0.3])
    M = T @ R
    out = {}
    for nm, m, prof in (("solder", j, sp), ("padlift", ring, rp)):
        m.apply_transform(M)
        out[nm] = halve(m, cut)
        if cut:
            cc = []
            for sg in (1, -1):
                c = cap(Polygon([(sg * a, b) for a, b in prof]).buffer(0))
                c.apply_transform(M)
                cc.append(c)
            out["cap_" + nm] = cc
    return scene(name, p, l, **out)


# ------------------------------------------------------------------ iron, solder wire, wick
def along(m, p, d):
    """move a mesh built along +z from the origin so it starts at p and runs along d."""
    d = np.array(d, float); d /= np.linalg.norm(d)
    m.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], d))
    m.apply_translation(p)
    return m


def tip_mesh(kind="d24", length=16.0, sleeve=True):
    """Hakko T18-style tip along +z, working end at the origin.
    d24 / d32: chisel 2.4 / 3.2 mm wide, edge along y.  b: conical 0.5 mm.  k: knife."""
    if kind == "b":
        r = 1.6
        prof = [(0, 0), (0.25, 0.05), (0.5, 1.0), (r, 7.5), (r, length), (0, length)]
        m = revolve(prof)
    else:
        w = {"d24": 2.4, "d32": 3.2, "d16": 1.6}[kind]
        r = 1.6 if kind != "d32" else 1.9
        e = 0.5 if kind != "d32" else 0.7
        L1 = 5.5
        v = np.array([[-e / 2, -w / 2, 0], [e / 2, -w / 2, 0], [e / 2, w / 2, 0], [-e / 2, w / 2, 0]] +
                     [[r * math.cos(a), r * math.sin(a), L1] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], float)
        wedge = trimesh.Trimesh(v).convex_hull
        wedge = wedge.intersection(cyl(w / 2 + 0.01, -1, L1 + 1, sec=64)) if w / 2 < r else wedge
        body = cyl(r, L1, length, sec=64)
        m = trimesh.util.concatenate([wedge, body])
    parts = [m]
    if sleeve:
        parts.append(cyl(2.6, length, length + 9, sec=64))
        parts.append(cyl(3.4, length + 9, length + 13, sec=64))
    return trimesh.util.concatenate(parts)


def tip_parts(kind="d24", length=16.0, coat=0.0, sleeve=True):
    """tip split into the working end (first 5.5 mm) and the rest, so they can be styled apart.
    coat > 0 returns a solder coat of that thickness over the working end too."""
    if kind == "b":
        r = 1.6
        end = revolve([(0, 0), (0.25, 0.05), (0.5, 1.0), (1.1, 5.5), (0, 5.5)])
        body = revolve([(0, 5.5), (1.1, 5.5), (r, 7.5), (r, length), (0, length)])
        out = {"tipend": end, "tipbody": body}
    else:
        w = {"d24": 2.4, "d32": 3.2, "d16": 1.6}[kind]
        r = 1.6 if kind != "d32" else 1.9
        e = 0.5 if kind != "d32" else 0.7
        L1 = 5.5

        def wedge(gr=0.0):
            v = np.array([[-e / 2 - gr, -w / 2 - gr, -gr], [e / 2 + gr, -w / 2 - gr, -gr], [e / 2 + gr, w / 2 + gr, -gr],
                          [-e / 2 - gr, w / 2 + gr, -gr]] +
                         [[(r + gr) * math.cos(a), (r + gr) * math.sin(a), L1 * (0.55 if gr else 1.0)]
                          for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)], float)
            m = trimesh.Trimesh(v).convex_hull
            if w / 2 < r:
                m = m.intersection(cyl(w / 2 + 0.01 + gr, -1, L1 + 1, sec=64))
            return m
        out = {"tipend": wedge(), "tipbody": cyl(r, L1, length, sec=64)}
        if coat:
            out["coat"] = wedge(coat)
    if sleeve:
        out["tipbody"] = trimesh.util.concatenate([out["tipbody"], cyl(2.6, length, length + 9, sec=64),
                                                   cyl(3.4, length + 9, length + 13, sec=64)])
    return out


def tip_at(p, d, kind="d24", length=16.0, roll=0.0, coat=0.0):
    out = tip_parts(kind, length, coat)
    for k, m in out.items():
        if roll:
            m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(roll), [0, 0, 1]))
        along(m, p, d)
    return out


def iron_at(p, d, kind="d24", length=16.0, roll=0.0):
    m = tip_mesh(kind, length)
    if roll:
        m.apply_transform(trimesh.transformations.rotation_matrix(math.radians(roll), [0, 0, 1]))
    return along(m, p, d)


def wire_at(p, d, length=14.0, r=0.4, bend=None):
    m = cyl(r, 0, length, sec=32)
    m = trimesh.util.concatenate([m, trimesh.creation.icosphere(2, r).apply_translation([0, 0, 0])])
    return along(m, p, d)


def iso_dir(az_deg, el_deg):
    a, e = math.radians(az_deg), math.radians(el_deg)
    return [math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]


# ------------------------------------------------------------------ TE receptacles and wire
def extrude_x(poly, x0, x1):
    """shapely polygon in the (y, z) plane, extruded from x0 to x1."""
    polys = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    ms = []
    for p in polys:
        m = trimesh.creation.extrude_polygon(p, x1 - x0)
        M = np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float)
        m.apply_transform(M)
        ms.append(m)
    return trimesh.util.concatenate(ms)


def u_profile(w, h, t, flare=0.0, curl=0.0):
    """open-barrel wing section: floor width w, wings h high, sheet t, wings lean out by flare."""
    pts = [(-w / 2 - flare, h), (-w / 2, t / 2 + 0.25), (-w / 2 + 0.3, t / 2), (w / 2 - 0.3, t / 2), (w / 2, t / 2 + 0.25),
           (w / 2 + flare, h)]
    return LineString(pts).buffer(t / 2, cap_style=2, join_style=2)


def b_crimp_profile(rc, t):
    """closed B-crimp section around a bundle of radius rc: two curls folded into the strands."""
    outer = Point(0, rc + t).buffer(rc + t, resolution=24)
    outer = outer.union(sbox(-rc - t, 0, rc + t, rc + t))
    notch = Polygon([(-0.35 * rc, 2 * rc + 2 * t + 0.1), (0, 1.45 * rc + t), (0.35 * rc, 2 * rc + 2 * t + 0.1)])
    sh = outer.difference(notch)
    inner = sh.buffer(-t)
    return sh.difference(inner), inner


TERM = {  # TE AMP 040 (173716-1) and 070 (173631-6) receptacles, approximate, mm
    False: dict(bw=1.9, bh=1.9, bl=7.2, tr=0.9, cw=3.0, gap=0.8, iw=3.2, hc=2.2, hi=3.0, t=0.2, rc=0.42, ri=0.85, strip=3.5),
    True: dict(bw=2.8, bh=2.6, bl=9.0, tr=1.2, cw=3.8, gap=1.0, iw=3.8, hc=2.8, hi=3.6, t=0.25, rc=0.62, ri=1.1, strip=4.0),
}


def receptacle(big=False, crimped=False, open_wings=False, bent=0.0):
    """Receptacle along +x, ECU pin enters at x = 0. Floor at z = 0, wings up. Returns (parts, stations)."""
    d = TERM[big]
    bw, bh, bl, t = d["bw"], d["bh"], d["bl"], d["t"]
    p = {}
    sq = sbox(-bw / 2, 0, bw / 2, bh).difference(sbox(-bw / 2 + t, t, bw / 2 - t, bh - t))
    boxm = extrude_x(sq, 0, bl)
    # entry lips at the mating end, lance bent up from the roof near the back of the box
    lx0, lx1 = bl * 0.45, bl * 0.85
    roof_cut = box(lx0, lx1, -bw * 0.22, bw * 0.22, bh - t - 0.05, bh + 0.05)
    boxm = boxm.difference(roof_cut)
    lance = box(0, lx1 - lx0, -bw * 0.2, bw * 0.2, 0, t)
    lance.apply_transform(trimesh.transformations.rotation_matrix(math.radians(-16), [0, 1, 0]))
    lance.apply_translation([lx0, 0, bh - t])
    p["tbox"] = trimesh.util.concatenate([boxm, lance])
    x = bl
    p["ttrans"] = extrude_x(sbox(-bw * 0.32, 0, bw * 0.32, t), x, x + d["tr"])
    x += d["tr"]
    c0, c1 = x, x + d["cw"]
    i0, i1 = c1 + d["gap"], c1 + d["gap"] + d["iw"]
    st = dict(c0=c0, c1=c1, i0=i0, i1=i1, end=i1 + 0.6, **d)
    if not crimped:
        fl = 0.55 if open_wings else 0.25
        p["tcond"] = extrude_x(u_profile(bw, d["hc"], t, flare=fl), c0, c1)
        p["tins"] = extrude_x(u_profile(bw * 1.1, d["hi"], t, flare=fl + 0.1), i0, i1)
        p["tfloor"] = extrude_x(sbox(-bw * 0.35, 0, bw * 0.35, t), c1, i0)
    else:
        shell, _ = b_crimp_profile(d["rc"], t)
        cm = extrude_x(shell, c0 + 0.25, c1 - 0.25)
        # bellmouths: short flared ends
        bm = [extrude_x(shell.buffer(0.08), c0, c0 + 0.25), extrude_x(shell.buffer(0.05), c1 - 0.25, c1)]
        p["tcond"] = trimesh.util.concatenate([cm] + bm)
        ri = d["ri"]
        ring = Point(0, ri + t).buffer(ri + t, resolution=24).difference(Point(0, ri + t).buffer(ri, resolution=24))
        ring = ring.union(sbox(-0.12, 2 * ri + t, 0.12, 2 * ri + 2 * t))       # wing overlap seam
        p["tins"] = extrude_x(ring, i0, i1)
        p["tfloor"] = extrude_x(sbox(-bw * 0.35, 0, bw * 0.35, t), c1, i0)
    p["tcarrier"] = extrude_x(sbox(-0.3, 0, 0.3, t), i1, i1 + 0.6)
    if bent:
        for k in p:
            p[k].apply_transform(trimesh.transformations.rotation_matrix(math.radians(bent), [0, 1, 0], point=[st["c0"], 0, 0]))
    return p, st


def wire(x0, x1, r_ins, r_cond, strip, z=0.0, y=0.0, strands=True, splay=0.0, tinned=False, n=7):
    """wire along +x: bare strands from x0 to x0 + strip, jacket from there to x1. Axis at (y, z)."""
    out = {"jacket": tube_x(r_ins, x0 + strip, x1, y, z)}
    if tinned or not strands:
        out["strands"] = tube_x(r_cond, x0, x0 + strip + 0.2, y, z, sec=24)
        return out
    rs = r_cond / 3.0
    pts = [(0, 0)] + [(2 * rs * math.cos(k * math.pi / 3), 2 * rs * math.sin(k * math.pi / 3)) for k in range(6)]
    if n > 7:
        rs = r_cond / 5.0
        pts = [(0, 0)] + [(2 * rs * math.cos(k * math.pi / 3), 2 * rs * math.sin(k * math.pi / 3)) for k in range(6)] + \
              [(4 * rs * math.cos(k * math.pi / 6), 4 * rs * math.sin(k * math.pi / 6)) for k in range(12)]
    ss = []
    for i, (dy, dz) in enumerate(pts):
        s = tube_x(rs * 0.95, x0, x0 + strip + 0.3, y + dy, z + dz, sec=10)
        if splay and i in (1, 4):
            s.apply_transform(trimesh.transformations.rotation_matrix(math.radians(splay * (1 if i == 1 else -1)),
                                                                      [0, 0, 1], point=[x0 + strip, y, z]))
        ss.append(s)
    out["strands"] = trimesh.util.concatenate(ss)
    return out


def crimped_terminal(big=False, case="ok", wire_len=24.0):
    """terminal plus wire for an inspection case: ok, short, long, loose, open, bent."""
    p, st = receptacle(big, crimped=(case != "open"), open_wings=(case == "open"), bent=(-7 if case == "bent" else 0))
    d = TERM[big]
    zc = d["t"] + d["rc"]
    strip = st["c1"] - st["c0"] + 0.5
    x0 = st["c0"] - 0.4
    if case == "short":
        x0 = st["c0"] + 1.4
        strip = st["c1"] - st["c0"] - 1.0
    if case == "long":
        x0 = st["c0"] - 0.4
        strip = st["i0"] - st["c0"] + 1.6
    w = wire(x0, x0 + wire_len, d["ri"], d["rc"], strip, z=zc if case != "open" else zc + 0.1,
             splay=(30 if case == "loose" else 0))
    if case != "open":
        # jacket under the insulation wings is squeezed to their inside
        pass
    p["wjacket"], p["wstrands"] = w["jacket"], w["strands"]
    return p, st


# ------------------------------------------------------------------ plug housings (TE 17451x-6)
PLUG_COLS = {
    "E8": ["B", "B"] + ["S"] * 8 + ["B"],
    "E6": ["S"] * 8,
    "E5": ["B", "B"] + ["S"] * 8 + ["B", "B", "B"],
}


def col_x(kinds):
    xs, x = [], 0.0
    for i, k in enumerate(kinds):
        if i:
            prev = kinds[i - 1]
            x += 3.5 if (k == "B" and prev == "B") else (3.0 if (k == "S" and prev == "S") else 3.1)
        xs.append(x)
    c = (xs[0] + xs[-1]) / 2
    return [v - c for v in xs]


def housing(plug, view="mating"):
    """Plug housing, mating face toward -y, wire side +y, lock on top (+z).
    Female numbering: from the mating face, lock up, cavity 1 at the upper LEFT
    as you look at the face (viewer at -y looking +y: left = -x)."""
    kinds = PLUG_COLS[plug]
    xs = col_x(kinds)
    W = (xs[-1] - xs[0]) + 7.0
    Hh = 12.0
    D = 26.0
    rows_z = [Hh / 2 + 2.3, Hh / 2 - 2.3]
    body = box(-W / 2, W / 2, 0, D, 0, Hh)
    cuts = []
    for r, z in enumerate(rows_z):
        for i, (x, k) in enumerate(zip(xs, kinds)):
            a = 1.05 if k == "B" else 0.75         # mating-face window half size
            cuts.append(box(x - a, x + a, -1, 6, z - a, z + a))
            w = 1.6 if k == "B" else 1.25          # wire-side cavity half size
            cuts.append(box(x - w, x + w, 5.5, D + 1, z - w, z + w))
    body = body.difference(trimesh.util.concatenate(cuts))
    # lock: cantilever arm on top, fixed at the wire end, press tab and catch at the front
    arm = box(-3.0, 3.0, 6.0, D - 3.0, Hh + 0.9, Hh + 1.9)
    post = box(-3.0, 3.0, D - 5.0, D - 3.0, Hh, Hh + 1.9)
    catch = box(-2.2, 2.2, 6.5, 9.0, Hh + 0.2, Hh + 0.9)
    tab = box(-3.6, 3.6, 4.0, 7.0, Hh + 1.9, Hh + 2.9)
    ribs = [box(x - 0.4, x + 0.4, 0, D, -0.6, 0) for x in (xs[0] - 1.5, xs[-1] + 1.5)]
    return {"housing": trimesh.util.concatenate([body, arm, post, catch, tab] + ribs)}, xs, rows_z, kinds, (W, Hh, D)


def housing_scene(plug):
    parts, xs, rows_z, kinds, dims = housing(plug)
    return save("housing_" + plug, parts), xs, rows_z, kinds, dims


# ------------------------------------------------------------------ one plug cavity, cut away
def cavity_section(big=False, L=None, cut=True):
    """A slice of a TE housing around one cavity, along +x, mating face at x = 0. The terminal box stops
    against the front wall; the lance springs up behind the shoulder at x = sh. Returns (parts, sh)."""
    d = TERM[big]
    bw, bh = d["bw"], d["bh"]
    L = L or d["bl"] + 9.0
    c = 0.12
    ow, oh = bw + 2.4, bh + 3.2
    z0 = -1.4
    sh = d["bl"] * 0.45 - 0.05          # shoulder x: the lance tip sits just behind it when home
    outer = sbox(-ow / 2, z0, ow / 2, z0 + oh)
    bore = sbox(-bw / 2 - c, -c, bw / 2 + c, bh + c)
    lance_room = sbox(-bw * 0.3, bh, bw * 0.3, bh + 0.9)
    pinhole = sbox(-0.45, 0.45, 0.45, bh - 0.45)
    parts = []
    parts.append(extrude_x(outer.difference(pinhole), 0, 0.8))                       # front wall
    parts.append(extrude_x(outer.difference(bore), 0.8, sh))                        # around the box
    parts.append(extrude_x(outer.difference(bore.union(lance_room)), sh, L))        # behind the shoulder
    m = trimesh.util.concatenate(parts)
    m = m.intersection(box(-50, 50, -50, 50, -50, 50))       # merge into one solid
    out = {"housing": halve(m, cut)}
    if cut:
        cs = [sbox(0, z0, 0.8, z0 + oh).difference(sbox(0, 0.45, 0.8, bh - 0.45)),
              sbox(0.8, z0, L, -c), sbox(0.8, bh + c, sh, z0 + oh), sbox(sh, bh + 0.9, L, z0 + oh)]
        out["cap_housing"] = [cap(q) for q in cs]
    return out, sh


# ------------------------------------------------------------------ crimper jaws (open-barrel B-crimp die)
def die_parts(big=False, gap=6.0, x0=-3.0, x1=14.0, nests=True):
    """Anvil (lower die, nest groove) and punch (upper die, B-shaped double arch), extruded along x.
    gap = height of the punch face above the floor of the nest."""
    d = TERM[big]
    bw, t, rc = d["bw"], d["t"], d["rc"]
    W = 13.0
    nest = Point(0, rc + t).buffer(bw / 2 + 0.05, resolution=24).intersection(sbox(-5, -1, 5, rc + t)).union(
        sbox(-bw / 2 - 0.05, rc + t, bw / 2 + 0.05, 9))
    an = sbox(-W / 2, -7, W / 2, 1.2).difference(nest)
    if nests:      # the neighbouring nests for other sizes
        for cx, ww in ((-4.4, 1.5), (4.6, 2.6)):
            an = an.difference(Point(cx, 0.8).buffer(ww / 2, resolution=16).union(sbox(cx - ww / 2, 0.8, cx + ww / 2, 3)))
    # punch: B profile (two arches meeting at a centre point) at the bottom of a block
    arch = Point(-rc * 0.55, rc).buffer(rc * 0.72, resolution=24).union(Point(rc * 0.55, rc).buffer(rc * 0.72, resolution=24))
    arch = arch.union(sbox(-rc * 1.27, 0, rc * 1.27, rc)).difference(
        Polygon([(-0.05, -0.1), (0.05, -0.1), (0.0, rc * 1.55)]).buffer(0.05))
    pu = sbox(-bw / 2 - 0.0, 0, bw / 2 + 0.0, 2.2).union(sbox(-W / 2, 2.2, W / 2, 9)).difference(arch.buffer(0.02))
    pu = shapely_translate(pu, 0, gap - 2.2 + 2 * rc + 2 * t)
    out = {"anvil": extrude_x(an, x0, x1), "punch": extrude_x(pu, x0, x1)}
    return out


def shapely_translate(g, dx, dy):
    import shapely.affinity as sa
    return sa.translate(g, dx, dy)


# ------------------------------------------------------------------ tools (simple, to scale)
def iron_pen(kind="d24"):
    """Hakko FX-888D style iron along +x, tip working end at the origin. Parts named for callouts."""
    p = {}
    t = tip_parts(kind, length=22.0, sleeve=False)
    p["tipend"], p["tipbody"] = t["tipend"], t["tipbody"]
    p["sleeve"] = revolve([(0, 21), (3.4, 21), (3.4, 52), (0, 52)])
    p["nut"] = revolve([(0, 52), (5.2, 52), (6.0, 54), (6.0, 62), (5.2, 64), (0, 64)], sec=12)
    p["ring"] = revolve([(0, 64), (7.6, 64), (7.6, 70), (0, 70)])
    grip = [revolve([(0, 70), (7.2, 70), (7.6, 74), (7.6, 112), (6.8, 118), (0, 118)])]
    for z in range(76, 112, 4):
        grip.append(revolve([(7.55, z), (7.9, z + 1), (7.9, z + 2), (7.55, z + 3), (0, z + 3), (0, z)], sec=64))
    p["grip"] = trimesh.util.concatenate(grip)
    p["body"] = revolve([(0, 118), (6.8, 118), (6.4, 150), (5.0, 160), (0, 160)])
    p["strain"] = revolve([(0, 160), (4.0, 160), (2.4, 182), (0, 182)])
    cab = []
    pts = [(0, 182 + i * 4, 0) for i in range(8)]
    p["cable"] = revolve([(0, 182), (2.0, 182), (2.0, 200), (0, 200)], sec=32)
    R = trimesh.geometry.align_vectors([0, 0, 1], [1, 0, 0])
    for k in p:
        p[k].apply_transform(R)
    return p


def iron_scene(kind="d24"):
    return save("iron_" + kind, iron_pen(kind))


if __name__ == "__main__":
    print(joint_scene("t_good", "good"))
