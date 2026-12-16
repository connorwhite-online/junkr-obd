"""Render line-art PNGs of the fob from $LA_ROOT/fob.glb with la/render.html (three.js in Chromium).

    from shots import shoot
    shoot("out.png", dir=[1,-1.4,1.1], width=2000, height=1400, styles={...}, offsets={...})
"""
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("LA_ROOT", "/home/user/la")

CORE = ["perfboard", "xiao", "xiao_can", "xiao_usb", "xiao_ant", "xiao_led", "xiao_rst", "xiao_pads",
        "sw1", "sw2", "sw3", "battery", "battery_pcm", "foam", "wires", "bat_leads", "heatshrink"]
SHELL = ["shell_bottom", "shell_top", "cap1", "cap2", "cap3", "screw1", "screw2"]
ALL = CORE + SHELL


def jobs_run(jobs):
    """jobs: list of dicts (out, dir, width, height, ...). Renders them in one browser session."""
    full = []
    for j in jobs:
        j = dict(j)
        j.setdefault("glb", "/fob.glb")
        j.setdefault("silhouette", 2.6)
        j.setdefault("creaseWidth", 1.4)
        j.setdefault("creaseDeg", 30)
        j.setdefault("depthThreshold", 0.25)
        j.setdefault("margin", 0.05)
        j["out"] = os.path.abspath(j["out"])
        full.append(j)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump(full, fh)
    subprocess.run(["node", os.path.join(HERE, "la", "render.js"), fh.name], check=True,
                   env=dict(os.environ, LA_ROOT=ROOT), stdout=subprocess.DEVNULL)
    return [json.load(open(j["out"] + ".json")) for j in full]


def hide(*keep):
    """styles dict that hides every part not in keep"""
    return {k: "hide" for k in ALL if k not in keep}


def arrows(png, anchors, pairs, width=5, dash=(18, 12), head=26):
    """Draw IKEA-style motion arrows on a rendered PNG: pairs of anchor names (from, to).
    Dashed shaft, solid head at 'to'."""
    from PIL import Image, ImageDraw
    import math
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    for a, b in pairs:
        (x0, y0), (x1, y1) = anchors[a], anchors[b]
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        t = 0.0
        while t < L - head:
            e = min(t + dash[0], L - head)
            d.line([(x0 + ux * t, y0 + uy * t), (x0 + ux * e, y0 + uy * e)], fill=(0, 0, 0), width=width)
            t += dash[0] + dash[1]
        px, py = -uy, ux
        tip = (x1, y1)
        bl = (x1 - ux * head * 1.6 + px * head * 0.6, y1 - uy * head * 1.6 + py * head * 0.6)
        br = (x1 - ux * head * 1.6 - px * head * 0.6, y1 - uy * head * 1.6 - py * head * 0.6)
        d.polygon([tip, bl, br], fill=(0, 0, 0))
    im.save(png)


def tile(paths, labels, out, width=900, pad=24, font_size=30):
    """Parts box for a step: thumbnails side by side, each with a label (e.g. '3x')."""
    from PIL import Image, ImageDraw, ImageFont
    ims = [Image.open(p).convert("RGB") for p in paths]
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
    except OSError:
        f = ImageFont.load_default()
    h = max(i.height for i in ims)
    W = sum(i.width for i in ims) + pad * (len(ims) + 1)
    canvas = Image.new("RGB", (W, h + font_size * 2 + pad), "white")
    x = pad
    d = ImageDraw.Draw(canvas)
    for im, lab in zip(ims, labels):
        canvas.paste(im, (x, (h - im.height) // 2))
        d.text((x + im.width // 2, h + pad // 2), lab, fill="black", font=f, anchor="ma")
        x += im.width + pad
    canvas = canvas.resize((width, int(canvas.height * width / canvas.width)), Image.LANCZOS)
    canvas.save(out)
