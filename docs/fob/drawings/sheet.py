"""Shared helpers for the A3 fob sheets (KZF-805, KZF-806): views placed at a scale on a
420 x 297 mm sheet, line-art renders, sections cut from the CAD meshes, dimensions."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle, Polygon as MPoly, Circle
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "art")
sys.path.insert(0, ART)
from shots import jobs_run  # noqa: E402

plt.rcParams["font.family"] = "DejaVu Sans"
K = "black"
TMP = "/tmp/fobart"
os.makedirs(TMP, exist_ok=True)


def sheet(code, title, sub):
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 420)
    ax.set_ylim(0, 297)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Rectangle((8, 8), 404, 281, fill=False, lw=1.6, ec=K))
    ax.text(14, 280, f"{code}  {title}", fontsize=15, fontweight="bold", va="center")
    ax.text(14, 273, sub, fontsize=9, va="center")
    # title block
    ax.add_patch(Rectangle((300, 8), 112, 18, fill=False, lw=1.2, ec=K))
    ax.text(304, 21, "JUNKR KEY  (Bluetooth build)", fontsize=8, fontweight="bold")
    ax.text(304, 15.5, f"{code}   rev A   2026-12-11   mm   A3", fontsize=7.5)
    ax.text(304, 10.5, "Sizes from datasheets; [MEASURE] = check on your part", fontsize=6.5)
    return fig, ax


class View:
    """model (u, v) mm -> sheet mm: sheet = origin + s * (u - u0, v - v0)."""

    def __init__(self, ax, ox, oy, s, u0=0.0, v0=0.0):
        self.ax, self.ox, self.oy, self.s, self.u0, self.v0 = ax, ox, oy, s, u0, v0

    def p(self, u, v):
        return self.ox + self.s * (u - self.u0), self.oy + self.s * (v - self.v0)

    def image(self, png, ext):
        """ext = (u_min, u_max, v_min, v_max) of the picture in model mm"""
        im = np.asarray(Image.open(png).convert("L"))
        x0, y0 = self.p(ext[0], ext[2])
        x1, y1 = self.p(ext[1], ext[3])
        self.ax.imshow(im, cmap="gray", vmin=0, vmax=255, extent=(x0, x1, y0, y1), interpolation="lanczos", zorder=1)

    def poly(self, pts, **kw):
        self.ax.add_patch(MPoly([self.p(*q) for q in pts], closed=True, **kw))

    def line(self, pts, **kw):
        xs, ys = zip(*[self.p(*q) for q in pts])
        self.ax.plot(xs, ys, **kw)

    def text(self, u, v, s, **kw):
        x, y = self.p(u, v)
        self.ax.text(x, y, s, **kw)

    def dim(self, a, b, off, text=None, fs=7.5, horiz=None):
        """linear dimension between model points a and b, offset `off` sheet-mm perpendicular."""
        (x0, y0), (x1, y1) = self.p(*a), self.p(*b)
        if horiz is None:
            horiz = abs(x1 - x0) >= abs(y1 - y0)
        ax = self.ax
        if horiz:
            y = y0 + off if off else y0
            yy = (y0 + off, y1 + off) if False else (y, y)
            ax.plot([x0, x0], [y0, y], color=K, lw=0.5)
            ax.plot([x1, x1], [y1, y], color=K, lw=0.5)
            ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", lw=0.7, color=K,
                                                               shrinkA=0, shrinkB=0, mutation_scale=7))
            t = text if text is not None else f"{abs(b[0] - a[0]):.2f}".rstrip("0").rstrip(".")
            ax.text((x0 + x1) / 2, y + (1.2 if off >= 0 else -1.2), t, ha="center",
                    va="bottom" if off >= 0 else "top", fontsize=fs,
                    bbox=dict(fc="white", ec="none", pad=0.3))
        else:
            x = x0 + off
            ax.plot([x0, x], [y0, y0], color=K, lw=0.5)
            ax.plot([x1, x], [y1, y1], color=K, lw=0.5)
            ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", lw=0.7, color=K,
                                                               shrinkA=0, shrinkB=0, mutation_scale=7))
            t = text if text is not None else f"{abs(b[1] - a[1]):.2f}".rstrip("0").rstrip(".")
            ax.text(x + (1.2 if off >= 0 else -1.2), (y0 + y1) / 2, t, ha="left" if off >= 0 else "right",
                    va="center", fontsize=fs, bbox=dict(fc="white", ec="none", pad=0.3))

    def leader(self, u, v, tx, ty, s, fs=7.5, ha="left"):
        x, y = self.p(u, v)
        self.ax.plot([x, tx], [y, ty], color=K, lw=0.6)
        self.ax.add_patch(Circle((x, y), 0.6, color=K))
        self.ax.text(tx + (1 if ha == "left" else -1), ty, s, fontsize=fs, ha=ha, va="center")


def ortho(name, glb, dirv, up, centre, width_mm, height_mm, styles, px_per_mm=40, **kw):
    """Fixed-scale ortho render; returns png path. centre is the world point at the picture centre."""
    W = int(width_mm * px_per_mm)
    H = int(height_mm * px_per_mm)
    out = os.path.join(TMP, name + ".png")
    jobs_run([dict(glb=glb, out=out, dir=dirv, up=up, width=W, height=H, styles=styles,
                   frame=[*centre, width_mm], **kw)])
    return out


def section(meshes, origin, normal, to2d):
    """{name: trimesh} -> {name: [shapely polygons]} in the plane's 2D frame."""
    out = {}
    for k, m in meshes.items():
        s = m.section(plane_origin=origin, plane_normal=normal)
        if s is None:
            continue
        pl, _ = s.to_planar(to_2D=to2d, normal=normal, check=False)
        out[k] = list(pl.polygons_full)
    return out


def fill(view, polys, hatch=None, fc="white", lw=0.8, z=3):
    for P in polys:
        ext = list(P.exterior.coords)
        view.poly(ext, fc=fc, ec=K, lw=lw, hatch=hatch, zorder=z)
        for h in P.interiors:
            view.poly(list(h.coords), fc="white", ec=K, lw=lw * 0.8, zorder=z + 0.1)
