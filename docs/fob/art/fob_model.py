"""JUNKR Key fob core: the electronics stack as CAD, for the enclosure and the drawings.

    /root/venv/bin/python fob_model.py      (needs build123d, trimesh)

Writes
  hardware/fob/core/junkr_fob_core.step     the stack, one named solid per part (import into any CAD)
  hardware/fob/core/junkr_fob_envelope.stl  one solid: the space the electronics need (design around this)
  $LA_ROOT/fob.glb                          every part + the printed shell, named nodes, for la/render.html

Core frame (mm): board centred on x/y, +x = USB-C end, z = 0 at the battery's underside.
Shell frame = core frame + (PCB_CX, 0, WALL); matches hardware/fob/fob_shell.scad variant B.

Sizes: perfboard, 6x6 tact switch and 402030 pouch are standard; the XIAO nRF52840 is
21 x 17.8 mm (Seeed) but its heights, shield, pad and antenna positions are drawn from
photos, so they are marked [MEASURE] in KZF-805.
"""
import os
import sys
import numpy as np
import trimesh
from build123d import (Box, Cylinder, Pos, Compound, Location, Axis, export_step, fillet, Rot)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROOT = os.environ.get("LA_ROOT", "/home/user/la")
CORE = os.path.join(REPO, "hardware", "fob", "core")
STL = os.path.join(REPO, "hardware", "fob", "stl")

# ---- numbers (keep in step with fob_shell.scad) ---------------------------------
P = 2.54
PCB_L, PCB_W, PCB_T = 21 * P, 8 * P, 1.6
BAT_L, BAT_W, BAT_T, PCM_L = 30.0, 20.0, 4.0, 3.0
UNDER = 1.0                                   # foam tape / cut switch legs
Z_PCB0 = BAT_T + UNDER                        # 5.0 board underside
Z_PCB1 = Z_PCB0 + PCB_T                       # 6.6 board top
XIAO_L, XIAO_W, XIAO_T = 21.0, 17.8, 1.0      # [MEASURE] board thickness
X_XIAO1 = PCB_L / 2                           # XIAO flush with the board's USB end
X_XIAO0 = X_XIAO1 - XIAO_L
USB_L, USB_W, USB_H, USB_OVER = 7.35, 8.94, 3.0, 1.2      # [MEASURE] height
SW = [(-1.27, "LOCK"), (-11.43, "UNLOCK"), (-21.59, "START")]
SW_BODY, SW_H, PLUNGER_D = 6.0, 4.3, 3.5
X_BAT1 = X_XIAO0 - 1.5                        # battery stops 1.5 mm short of the antenna end
X_BAT0 = X_BAT1 - BAT_L
WALL, GAP, SHELL_R = 1.8, 0.3, 4.0
SHELL_L = PCB_L + 2 * WALL + 2 * GAP + 13
PCB_CX = SHELL_L / 2 - WALL - GAP - PCB_L / 2
H_BOT = WALL + BAT_T + UNDER + PCB_T
H_TOP = WALL + SW_H + 0.9
BAT_PADS = [(20.32, 1.27), (20.32, -1.27)]    # XIAO underside BAT+ / BAT- [MEASURE], on perfboard holes


def bx(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def cy(x, y, z0, z1, d):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def parts():
    out = {}
    # perfboard with its hole grid
    pb = bx(-PCB_L / 2, PCB_L / 2, -PCB_W / 2, PCB_W / 2, Z_PCB0, Z_PCB1)
    for i in range(21):
        for j in range(8):
            pb -= cy(-PCB_L / 2 + P / 2 + i * P, -PCB_W / 2 + P / 2 + j * P, Z_PCB0 - 1, Z_PCB1 + 1, 1.0)
    out["perfboard"] = pb
    # XIAO nRF52840
    z0, z1 = Z_PCB1, Z_PCB1 + XIAO_T
    xp = bx(X_XIAO0, X_XIAO1, -XIAO_W / 2, XIAO_W / 2, z0, z1)
    for k in range(7):                       # castellated edge pads, 2.54 pitch
        x = X_XIAO1 - 3.0 - k * P
        for s in (-1, 1):
            xp -= cy(x, s * XIAO_W / 2, z0 - 1, z1 + 1, 1.0)
    out["xiao"] = xp
    out["xiao_can"] = bx(X_XIAO0 + 3.0, X_XIAO0 + 14.0, -5.5, 5.5, z1, z1 + 1.6)          # [MEASURE]
    ux1 = X_XIAO1 + USB_OVER
    usb = fillet(bx(ux1 - USB_L, ux1, -USB_W / 2, USB_W / 2, z1, z1 + USB_H).edges().filter_by(Axis.X), 1.3)
    usb -= fillet(bx(ux1 - 5.0, ux1 + 1, -4.1, 4.1, z1 + 0.6, z1 + USB_H - 0.6).edges().filter_by(Axis.X), 0.7)
    out["xiao_usb"] = usb
    out["xiao_ant"] = bx(X_XIAO0 + 0.6, X_XIAO0 + 2.2, -4.5, -1.3, z1, z1 + 0.9)          # chip antenna [MEASURE]
    out["xiao_led"] = bx(X_XIAO1 - 4.5, X_XIAO1 - 3.0, 5.3, 6.7, z1, z1 + 0.6)
    out["xiao_rst"] = bx(X_XIAO1 - 5.2, X_XIAO1 - 2.4, -7.2, -5.2, z1, z1 + 1.2)
    out["xiao_pads"] = Compound(children=[bx(x - 0.9, x + 0.9, y - 0.6, y + 0.6, Z_PCB1 - 0.02, Z_PCB1)
                                          for x, y in BAT_PADS])
    # tact switches
    for n, (x, name) in enumerate(SW, 1):
        body = bx(x - 3, x + 3, -3, 3, Z_PCB1, Z_PCB1 + 3.5)
        body += cy(x, 0, Z_PCB1 + 3.5, Z_PCB1 + SW_H, PLUNGER_D)
        for sx in (-2.25, 2.25):
            for sy in (-1, 1):
                body += bx(x + sx - 0.35, x + sx + 0.35, sy * 3.25 - 0.15, sy * 3.25 + 0.15, Z_PCB0 - 0.8, Z_PCB1 + 1.0)
                body += bx(x + sx - 0.35, x + sx + 0.35, sy * 3.0, sy * 3.25, Z_PCB1 + 0.6, Z_PCB1 + 1.0)
        out[f"sw{n}"] = body
    # battery: pouch + folded protection board, leads to the XIAO pads through the board
    pouch = fillet(bx(X_BAT0, X_BAT1 - PCM_L, -BAT_W / 2, BAT_W / 2, 0, BAT_T).edges().filter_by(Axis.Z), 1.5)
    out["battery"] = pouch
    out["battery_pcm"] = bx(X_BAT1 - PCM_L, X_BAT1, -BAT_W / 2 + 1, BAT_W / 2 - 1, 0.5, BAT_T - 0.5)
    out["foam"] = bx(X_BAT0 + 2, X_BAT1 - PCM_L - 1, -BAT_W / 2 + 1.5, BAT_W / 2 - 1.5, BAT_T, BAT_T + UNDER)
    # 40 mm wires soldered to the XIAO's BAT pads, down through the board; the battery's own leads
    # run along under the board and are joined to them (solder + heat-shrink) at z = 2
    out["wires"] = Compound(children=[cy(px, py, 1.4, Z_PCB1, 1.2) for px, py in BAT_PADS])
    out["bat_leads"] = Compound(children=[Pos((X_BAT1 + px) / 2, py, 2.0) * Rot(0, 90, 0) * Cylinder(0.6, px - X_BAT1)
                                          for px, py in BAT_PADS])
    out["heatshrink"] = Compound(children=[Pos(px - 3.0, py, 2.0) * Rot(0, 90, 0) * Cylinder(0.95, 6.0)
                                           for px, py in BAT_PADS])
    return out


def tess(shape, tol=0.02):
    v, f = shape.tessellate(tol, 0.2)
    return trimesh.Trimesh(np.array([[p.X, p.Y, p.Z] for p in v]), np.array(f), process=True)


def shell_meshes():
    """printed parts in the shell frame (fob B), from the STLs the scad writes."""
    R = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    bot = trimesh.load(os.path.join(STL, "fob_B_bottom.stl"))
    top = trimesh.load(os.path.join(STL, "fob_B_top.stl"))
    top.apply_transform(R)
    top.apply_translation([0, 0, H_BOT])
    out = {"shell_bottom": bot, "shell_top": top}
    for n, (x, _) in enumerate(SW, 1):
        cap = trimesh.load(os.path.join(STL, "fob_button_cap.stl"))
        cap.apply_transform(R)
        cap.apply_translation([PCB_CX + x, 0, H_BOT + H_TOP + 0.8])
        out[f"cap{n}"] = cap
    scr_x = PCB_CX - PCB_L / 2 - GAP - 3.2
    for n, y in enumerate((6.5, -6.5), 1):     # M2 x 6 countersunk, from the back
        head = trimesh.creation.cone(radius=1.9, height=1.3, sections=40)
        shank = trimesh.creation.cylinder(radius=1.0, height=6.0, sections=32)
        shank.apply_translation([0, 0, 3.0])
        scr = trimesh.util.concatenate([head, shank])
        scr.apply_translation([scr_x, y, 0])
        out[f"screw{n}"] = scr
    return out


def main():
    os.makedirs(CORE, exist_ok=True)
    ps = parts()
    for k, s in ps.items():
        s.label = k
    export_step(Compound(children=list(ps.values()), label="junkr_fob_core"), os.path.join(CORE, "junkr_fob_core.step"))
    meshes = {k: tess(s) for k, s in ps.items()}
    env = trimesh.util.concatenate(list(meshes.values())).convex_hull   # placeholder, replaced below
    # envelope: the bounding boxes of the three layers (battery layer, board, parts on top), unioned
    lay = [bx(X_BAT0, X_BAT1, -BAT_W / 2, BAT_W / 2, 0, Z_PCB0),
           bx(-PCB_L / 2, PCB_L / 2, -PCB_W / 2, PCB_W / 2, Z_PCB0, Z_PCB1),
           bx(-PCB_L / 2, X_XIAO1 + USB_OVER, -PCB_W / 2, PCB_W / 2, Z_PCB1, Z_PCB1 + SW_H)]
    env = tess(lay[0] + lay[1] + lay[2], 0.05)
    env.export(os.path.join(CORE, "junkr_fob_envelope.stl"))
    sc = trimesh.Scene()
    off = trimesh.transformations.translation_matrix([PCB_CX, 0, WALL])
    for k, m in meshes.items():
        m = m.copy(); m.apply_transform(off)
        m.export(os.path.join(ROOT, "fobparts", k + ".stl")) if os.path.isdir(os.path.join(ROOT, "fobparts")) else None
        sc.add_geometry(m, node_name=k, geom_name=k)
    for k, m in shell_meshes().items():
        sc.add_geometry(m, node_name=k, geom_name=k)
    sc.export(os.path.join(ROOT, "fob.glb"))
    b = env.bounds
    print("envelope (core frame) mm:", b.round(2).tolist(), "size", (b[1] - b[0]).round(2).tolist())
    print("shell:", round(SHELL_L, 2), "x", round(PCB_W + 2 * WALL + 2 * GAP, 2), "x", round(H_BOT + H_TOP, 2), "PCB_CX", round(PCB_CX, 2))


if __name__ == "__main__":
    main()
