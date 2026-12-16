"""One-time setup for the 3D line-art figures.

    python3 la/setup.py          # LA_ROOT defaults to /home/user/la

Fetches the KiCad library STEP models the board uses (gitlab.com/kicad/libraries/kicad-packages3D),
converts them to GLB with cascadio, installs three.js for the renderer and builds board.glb.
Needs: pip install trimesh manifold3d shapely scipy cascadio pillow; Node + Playwright (Chromium).
"""
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("LA_ROOT", "/home/user/la")
MODELS = os.environ.get("LA_MODELS", os.path.join(ROOT, "models"))
BASE = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master/"

sys.path.insert(0, HERE)
os.makedirs(MODELS, exist_ok=True)
import scene  # noqa: E402
import cascadio  # noqa: E402

for lib, name in scene.MODEL_OF.items():
    step = os.path.join(MODELS, name + ".step")
    glb = os.path.join(MODELS, name + ".glb")
    if not os.path.exists(step):
        url = BASE + lib.split(":")[0] + ".3dshapes/" + name + ".step"
        print("fetch", url)
        urllib.request.urlretrieve(url, step)
    if not os.path.exists(glb):
        cascadio.step_to_glb(step, glb, 0.02, 0.1)
if not os.path.exists(os.path.join(ROOT, "node_modules", "three")):
    subprocess.run(["npm", "i", "three@0.170"], cwd=ROOT, check=True)
scene.build().export(os.path.join(ROOT, "board.glb"))
print("ok:", ROOT)
