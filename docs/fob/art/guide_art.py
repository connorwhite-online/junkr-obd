"""High-resolution line art for the fob build guide (replaces docpack's own step renders).

    /root/venv/bin/python fob_model.py && /root/venv/bin/python guide_art.py

Writes docs/fob/lite/out/{overview,finished}.png and steps/NN.png + NN-parts.png.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shots import jobs_run, hide, arrows, tile, CORE  # noqa: E402
import fob_model as F  # noqa: E402

OUT = os.path.join(HERE, "..", "lite", "out")
STEPS = os.path.join(OUT, "steps")
TMP = "/tmp/fobart"
os.makedirs(TMP, exist_ok=True)

XIAO = ["xiao", "xiao_can", "xiao_usb", "xiao_ant", "xiao_led", "xiao_rst"]
SW = ["sw1", "sw2", "sw3"]
BAT = ["battery", "battery_pcm", "foam", "bat_leads", "heatshrink"]
ISO = [1.0, -1.5, 1.05]
BIG = dict(width=1800, height=1350)
cx, wall, zt = F.PCB_CX, F.WALL, F.WALL + F.Z_PCB1        # board top in the shell frame


def st(new, dim=(), extra=None):
    s = hide(*new, *dim)
    for k in dim:
        s[k] = "dim"
    s.update(extra or {})
    return s


def off(names, v):
    return {k: v for k in names}


def thumb(name, parts, dirv=ISO, styles=None):
    return dict(out=os.path.join(TMP, name + ".png"), dir=dirv, width=600, height=460,
                styles=styles or hide(*parts), fit=parts, margin=0.08)


def main():
    os.makedirs(STEPS, exist_ok=True)
    for f in os.listdir(STEPS):
        os.remove(os.path.join(STEPS, f))
    up9 = [0, 0, 9]
    px, py = F.BAT_PADS[0]
    jobs, arr = [], {}

    # 1: wires on the XIAO's underside pads
    j = dict(out=os.path.join(STEPS, "01.png"), dir=[0.9, -1.3, -1.25], **BIG,
             styles=st(XIAO + ["xiao_pads", "wires"], extra={"xiao_pads": "solid"}),
             fit=XIAO + ["wires"])
    jobs.append(j)
    # 2: XIAO onto the perfboard, wires through two holes
    j = dict(out=os.path.join(STEPS, "02.png"), dir=ISO, **BIG,
             styles=st(["perfboard"] + XIAO + ["wires"]), offsets=off(XIAO + ["wires"], [0, 0, 14]),
             anchors={"a0": [cx + 16, -8.9, zt + 14], "a1": [cx + 16, -8.9, zt + 1.2]})
    jobs.append(j); arr["02"] = [("a0", "a1")]
    # 3: switches
    j = dict(out=os.path.join(STEPS, "03.png"), dir=ISO, **BIG,
             styles=st(SW, dim=["perfboard"] + XIAO + ["wires"]), offsets=off(SW, [0, 0, 12]),
             anchors={"a0": [cx - 11.43, -4.5, zt + 12 + 2], "a1": [cx - 11.43, -4.5, zt + 3.2]})
    jobs.append(j); arr["03"] = [("a0", "a1")]
    # 4: battery under the board (seen from below)
    j = dict(out=os.path.join(STEPS, "04.png"), dir=[1.0, -1.5, -0.75], **BIG,
             styles=st(BAT, dim=["perfboard"] + XIAO + SW + ["wires"], extra={"foam": "light"}),
             offsets=off(BAT, [0, 0, -12]),
             anchors={"a0": [cx - 12, -10, wall - 12 - 0.5], "a1": [cx - 12, -10, wall + 3.6]})
    jobs.append(j); arr["04"] = [("a0", "a1")]
    core = CORE[:]
    core.remove("xiao_pads")
    # 5: into the bottom shell
    j = dict(out=os.path.join(STEPS, "05.png"), dir=ISO, **BIG,
             styles=st(["shell_bottom"] + core, extra={**{k: "dim" for k in core}, "foam": "hide"}),
             offsets=off(core, [0, 0, 16]),
             anchors={"a0": [cx + 27, 0, zt + 16 + 4.5], "a1": [cx + 27, 0, zt + 5.5]})
    jobs.append(j); arr["05"] = [("a0", "a1")]
    # 6: caps, lid, screws
    j = dict(out=os.path.join(STEPS, "06.png"), dir=[1.0, -1.5, 0.75], **BIG,
             styles=st(["shell_top", "cap1", "cap2", "cap3", "screw1", "screw2"], dim=["shell_bottom"] + core,
                       extra={"foam": "hide"}),
             offsets={**off(["cap1", "cap2", "cap3"], [0, 0, 8]), "shell_top": [0, 0, 18],
                      "screw1": [0, 0, -9], "screw2": [0, 0, -9]},
             anchors={"a0": [cx + 30, 0, 15.4 + 18 + 4], "a1": [cx + 30, 0, 15.4 + 2],
                      "s0": [cx - F.PCB_L / 2 - 3.5, -6.5, -9 - 1], "s1": [cx - F.PCB_L / 2 - 3.5, -6.5, -1.5]})
    jobs.append(j); arr["06"] = [("a0", "a1"), ("s0", "s1")]
    # cover + done
    jobs.append(dict(out=os.path.join(OUT, "overview.png"), dir=[1.0, -1.6, 0.95], width=2000, height=1250,
                     styles=st(["shell_bottom", "shell_top", "cap1", "cap2", "cap3"]), margin=0.12))
    jobs.append(dict(out=os.path.join(OUT, "finished.png"), dir=[-1.0, -1.4, 1.1], width=2000, height=1250,
                     styles=st(["shell_bottom", "shell_top", "cap1", "cap2", "cap3"]), margin=0.12))
    # parts boxes
    th = [thumb("xiao", XIAO + ["xiao_pads"], [0.9, -1.3, -1.25], st(XIAO + ["xiao_pads"], extra={"xiao_pads": "solid"})),
          thumb("wires", ["wires"], [0.3, -1.0, 0.25]),
          thumb("perfboard", ["perfboard"]), thumb("sw", ["sw2"]),
          thumb("battery", BAT, [1.0, -1.5, 0.9], st(BAT, extra={"foam": "light"})),
          thumb("bottom", ["shell_bottom"]), thumb("lid", ["shell_top"], [1.0, -1.5, -0.9]),
          thumb("cap", ["cap1"], [1.0, -1.5, 0.6]), thumb("screw", ["screw1"], [1.0, -1.5, 0.35])]
    meta = jobs_run(jobs + th)
    for j, m in zip(jobs, meta):
        k = os.path.basename(j["out"])[:2]
        if k in arr:
            arrows(j["out"], m["anchors"], arr[k])
    T = lambda n: os.path.join(TMP, n + ".png")
    tile([T("xiao"), T("wires")], ["XIAO nRF52840", "2x wire 40 mm"], os.path.join(STEPS, "01-parts.png"))
    tile([T("perfboard")], ["perfboard 21 x 8 holes"], os.path.join(STEPS, "02-parts.png"))
    tile([T("sw")], ["3x tact switch 6 x 6 x 4.3"], os.path.join(STEPS, "03-parts.png"))
    tile([T("battery")], ["LiPo 402030 + foam tape"], os.path.join(STEPS, "04-parts.png"))
    tile([T("bottom")], ["bottom shell"], os.path.join(STEPS, "05-parts.png"))
    tile([T("cap"), T("lid"), T("screw")], ["3x cap", "lid", "2x M2 x 6"], os.path.join(STEPS, "06-parts.png"))
    print("ok")


if __name__ == "__main__":
    main()
