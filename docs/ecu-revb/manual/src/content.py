"""The build guide, page by page (IKEA style: the picture shows how, the words say only what it cannot)."""
import csv
import os

import board
import fig3d
import fig3dk
import ill_bench as IB
import ill_crimp as IC
import ill_parts as IP
from layout import BOX, DOC_NO, EDITION, Doc, done, grid, note, say, two, warn

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..", "..")

DONE_A = ["J10", "J7", "J8", "J9"]
DONE_B = DONE_A + ["J1"]
DONE_C = DONE_B + ["U1", "C1", "C3"]
DONE_D = DONE_C + ["Q4", "Q5", "Q7"]
DONE_E = DONE_D + ["K1", "K2"]

SMALL = "D24 tip · 340 °C"
BIG = "D32 tip · 370 °C"


def img(path, width="100%"):
    return '<img src="%s" style="width:%s;display:block">' % (path, width)


def pins_rows():
    path = os.path.join(REPO, "hardware", "ecu_interposer", "pinout_kzj95_at.csv")
    rows = list(csv.DictReader(open(path)))
    out = []
    for plug in ("E8", "E6", "E5"):
        bigs = {n for n, x, y, big in IC.plug_pins(plug) if big}
        for r in rows:
            if r["connector"] != plug:
                continue
            n = int(r["pin"])
            big = n in bigs
            via = ""
            if (plug, n) == ("E5", 11):
                via = "K1 NC + shunt R68"
            elif (plug, n) == ("E5", 12):
                via = "K2 NC"
            out.append((plug, n, r["name"] or "(none)", r["function"], r["wire"] or "-",
                        "18" if big else "20", "173631-6" if big else "173716-1", via))
    return out


def build(refs=None):
    d = Doc(refs)
    F = d.fig
    R = d.ref

    # ================================================================ cover
    hero = fig3d.hero(img_w=180).replace('<svg class="fig"', '<svg class="fig" style="width:100%"', 1)
    d.page("", (
        '<div style="position:absolute;left:12mm;right:12mm;top:16mm">'
        '<div style="font-size:11pt;letter-spacing:0.18em;font-weight:bold">JUNKR ECU &nbsp;·&nbsp; REV B</div>'
        '<div style="font-size:34pt;font-weight:bold;line-height:1.02;margin-top:3mm">Build guide</div>'
        '<div style="font-size:11pt;margin-top:2.4mm">Relay-backed fuel and timing controller for the KZJ95 1KZ-TE</div></div>'
        '<div style="position:absolute;left:12mm;right:12mm;top:70mm">%s</div>'
        '<div style="position:absolute;left:12mm;right:12mm;top:212mm;display:flex;gap:3mm;font-size:10pt">'
        '<span class="chip"><b>17</b> parts to fit</span><span class="chip"><b>64</b> tail wires</span>'
        '<span class="chip"><b>4</b> checkpoints</span><span class="chip">about <b>14 h</b></span>'
        '<span class="chip">no soldering experience needed</span></div>'
        '<div style="position:absolute;left:12mm;right:12mm;top:226mm;font-size:9.4pt;max-width:150mm">'
        'You fit the big parts by hand on the board JLCPCB assembled, add three tails that plug into the stock ECU, '
        'test it on the bench, then plug it in beside the stock ECU and take over the valves, parked, for the first time.</div>'
        '<div style="position:absolute;left:12mm;right:12mm;bottom:10mm;border-top:1pt solid #000;padding-top:2mm;'
        'display:flex;justify-content:space-between;font-size:8pt"><span>%s</span><span>%s</span>'
        '<span>Board junkr_ecu_b, 4 layers, 200 x 140 mm</span></div>') % (hero, DOC_NO, EDITION), header=False)

    # ================================================================ before you start
    d.page("Before you start", (
        two(
            '<h2>Safety</h2>' + say(
                "The iron tip is 350-400 °C and looks the same cold. It always goes back in its stand.",
                "Glasses on when you cut leads or wire.",
                "Fume fan on, blowing away from you.",
                "Solder has lead: no food at the bench, wash your hands after.",
                "IPA burns: board dry for 10 minutes before power or a hot iron.",
                "Touch grounded metal before you handle the board (static).",
                "Power only from a bench supply, current limit set as the page says. Never a car battery.",
                dots=True) +
            warn("The truck stays stock until every bench check has passed. The stock ECU never comes out.") +
            '<h2>How this guide works</h2>' + say(
                "Big number = one step. Do the steps in order.",
                "Numbered bubbles in a picture match the numbered lines under it.",
                "Bold parts in a board picture are the ones you fit now; grey ones are already done.",
                "Boxed checkpoints test the board. Never power it at any other time.",
                "Tick <span class=\"box\"></span> at the end of each step, and write the numbers in the Build Record (%s)." % R("record"),
                dots=True),
            '<h2>Order of work</h2>' + grid([
                ["", "Learn to solder and crimp on spare parts", R("solder1"), "2 h"],
                ["1", "Small headers J7, J8, J9, J10", R("s1"), "45 min"],
                ["2", "J1 harness header", R("s2"), "1.5 h"],
                ["3-4", "U1 regulator, C1 and C3", R("s3"), "1.5 h"],
                ["CP1", "<b>First power-up</b>", R("cp1"), "30 min"],
                ["5", "Q4, Q5, Q7 transistors", R("s5"), "30 min"],
                ["6", "K1, K2 relays", R("s6"), "30 min"],
                ["CP2", "<b>Stock path</b>", R("cp2"), "20 min"],
                ["7-8", "Nucleo", R("s7"), "2 h"],
                ["CP3", "<b>Full power</b>", R("cp3"), "15 min"],
                ["9-12", "Three tails, 64 wires", R("s9"), "4-6 h"],
                ["CP4", "<b>All 64 pins</b>", R("cp4"), "1 h"],
                ["13-14", "RUN lead, clean", R("s13"), "1 h"],
                ["", "Flash the two chips, bench check", R("flash"), "1 h"],
                ["15-17", "<b>In the truck</b>: plug in, shadow drives, first takeover", R("truck"), "days"],
            ], ["STEP", "WHAT", "PAGE", "TIME"]), cls="wide-r") +
        F(fig3d.view("top", ghost=(), done=board.HAND, callouts=[
            ("J1", "J1"), ("J4", "J4 E8 tail"), ("J3", "J3 E6 tail"), ("J2", "J2 E5 tail"), ("J7", "J7"),
            ("J8", "J8", "right"), ("J9", "J9 RUN", "right"), ("J10", "J10", "left"),
            ("K1", "K1", "right"), ("K2", "K2", "right"), ("Q4", "Q4", "right"), ("Q5", "Q5", "right"),
            ("Q7", "Q7", "right"), ("C1", "C1", "right"), ("C3", "C3", "right"), ("U1", "U1", "right"),
            ("U2", "U2 Nucleo", "left")], max_h=82), width="70%", center=True)),
        tag="Start", key="start")

    # ================================================================ tools
    d.page("Tools", (
        F(fig3dk.tl_tools_plate(), width="88%", center=True) +
        grid([
            ["Small pins: headers, relays, TO-220 legs, Nucleo, 20 AWG", "D24 chisel, 2.4 mm", "340 °C", "2-4 s"],
            ["Ground pins, J1, C1/C3 minus, 18 AWG", "D32 chisel, 3.2 mm", "370 °C", "4-8 s"],
            ["U1 metal tab", "D32 chisel", "380-400 °C", "8-15 s, then rest"],
        ], ["JOB", "TIP", "IRON", "PER JOINT"]) +
        note("Leaded 63/37 solder: 0.8 mm for small pins, 1.0 mm for big ones. Lead-free: add 20-30 °C.")),
        sub="Plus: 20 AWG and 18 AWG stranded wire, 10-13 mm braided sleeve, heat-shrink, Kapton tape, 99 % IPA, "
            "20 small and 10 big spare terminals for practice.", tag="Start", key="tools")

    # ================================================================ parts
    d.page("Parts", (
        F(fig3dk.pk_parts_plate(), width="92%", center=True) +
        note("The board's printed values are older than the parts you have. Fit these: U1 LM2592HVS-5.0 (printed "
             "LM2596HVS), C1 47 µF 63 V (printed 100u), C3 220 µF 25 V (printed 16V), U2 NUCLEO-H753ZI (printed "
             "H743ZI2). Same pins.")),
        sub="Check you have everything. JLCPCB sent 5 boards: 2 assembled (build one, keep one spare) and 3 bare for "
            "practice.", tag="Start", key="parts")

    # ================================================================ board check
    d.page("Check the board first", (
        F(fig3d.view("top", ghost=board.HAND, callouts=[
            ("U3", "U3"), ("U5", "U5"), ("U8", "U8"), ("U4", "U4", "right"), ("U6", "U6", "right"),
            ("U7", "U7", "right"), ("Q1", "Q1", "right"), ("Q2", "Q2", "right"), ("Q3", "Q3", "right"),
            ("Q6", "Q6", "right"), ("R68", "R68", "right"), ("D9", "D9", "right"), ("D19", "D19", "left")],
            margin=(30, 14, 30, 6), max_h=92)) +
        two(say("Every small part flat on its pads, shiny at both ends. None missing, standing on end, or across two pads.",
                "Pin-1 dot on each chip matches the board's dot: U3, U4, U5, U6, U7, U8, Q1, Q2, Q3, Q6.",
                "Diode bands on the same end as the bar in the printed symbol."),
            grid([["C1 square hole to C1 round hole", "rises to over 1 kΩ"],
                  ["C3 square hole to C3 round hole", "over 200 Ω"],
                  ["J10 square pad to J10 pad 3", "over 200 Ω"]], ["METER ON Ω", "OK"]) +
            warn("Under 10 Ω: a short. Stop and see %s." % R("ts"))) + done()),
        sub="Ten minutes with a magnifier and a meter before you add anything.", tag="Start", key="check")

    # ================================================================ soldering school
    d.page("Soldering 1: the iron", (
        F(fig3dk.ss_iron_parts()) +
        say("Heat the parts, not the solder. The pad and pin melt the solder themselves.",
                "Lay the flat of the chisel on pad and pin together. A point barely heats.",
                "Flux (inside the solder) cleans the metal and burns off in seconds. Stubborn joint? Add fresh flux.",
                dots=True) +
        F(fig3dk.ss_tinning()) +
        done("Fit the D24 tip cold, heat to 340 °C, wipe in the brass, tin both faces. Repeat before every pause.")),
        sub="Practise everything in this section on a bare board before the real one.", tag="Learn", key="solder1")

    d.page("Soldering 2: a joint in five moves", (
        F(fig3dk.ss_tht_steps()) +
        two(say("Iron touches pad and pin together. Count one second.",
                "Feed solder where pin meets pad, on the far side from the iron.",
                "Stop at a small cone: 2-4 mm of 0.8 mm solder.",
                "Solder away first.",
                "Then iron straight up. Do not move anything for 3 seconds."),
            F(fig3dk.ss_pth_fill()) + note("Solder showing on the top side means the hole filled."))),
        sub="Every part you fit goes through the board and is soldered from underneath.", tag="Learn", key="solder2")

    d.page("Soldering 3: good and bad joints", (
        F(fig3dk.ss_joint_chart()) +
        grid([
            ["Too little", "Flux, reheat, a little more solder."],
            ["Too much, ball", "Wick it off (next page), redo."],
            ["Cold, dull, lumpy", "Flux, reheat until it all goes shiny, hold still."],
            ["Pin not wetted", "Tip against the pin, flux, a little solder on the pin."],
            ["Bridge", "Flux, drag the clean tip out of the gap, or wick."],
            ["Hole empty", "Bigger tip, longer: it is a ground pin."],
            ["Pad lifted", "Stop heating. See %s." % R("ts")],
        ], ["NG", "FIX"])), sub="Look at every joint the moment you make it.", tag="Learn", key="joints")

    d.page("Soldering 4: ground pins, trimming, wick", (
        F(fig3dk.ss_heat()) +
        two(F(fig3dk.ss_trim()) + say("Cut 1-1.5 mm above the board, flat side of the cutters down. Not into the solder.",
                                     "Headers, relays and the Nucleo need no trimming.", dots=True),
            F(fig3dk.ss_wick()) + say("Wick on the solder, iron on the wick. Lift both together.",
                                     "Never pull a part out while a pin is still soldered.", dots=True))),
        sub="Pins joined to the copper planes inside the board soak up heat: bigger tip, more time.", tag="Learn")

    d.page("Practice", (
        grid([
            ["E1", "Ten header pins in a bare board", "Ten shiny cones, no bridges, solder shows on top", "20 min"],
            ["E2", "Five wires in C1/C3 minus holes or J1 holes (ground)", "Full fillets with the D32 tip at 370 °C", "20 min"],
            ["E3", "Make a bridge, a blob and a pin to remove; fix all three", "Fixed, no lifted pad", "30 min"],
            ["E4", "20 AWG and 18 AWG wire into tail pads, jacket 0.5-1 mm above the board", "Jacket not melted, wire does not pull out", "20 min"],
            ["E5", "A TO-263 part on the spare U1 footprint, if you have one", "Fillet along the tab", "30 min"],
            ["E6", "10 small and 5 big crimps (%s)" % R("crimp1"), "All pass inspection and the pull test", "40 min"],
            ["E7", "Load 3 crimped wires into a spare housing, then remove them", "Click in, do not back out", "15 min"],
        ], ["", "DO", "PASS WHEN", "TIME"]) +
        note("Use one of the three bare boards: its pads are the real board's pads. When a joint goes wrong, say out "
             "loud what went wrong. That is the lesson.") + done("All seven passed")),
        sub="Each exercise until it passes, then once more.", tag="Learn", key="practice")

    # ================================================================ crimping school
    d.page("Crimping 1: the terminal", (
        F(fig3dk.cr_anatomy()) + F(fig3dk.cr_strip()) +
        warn("Never solder the crimp end of a wire: it breaks behind the terminal from vibration.")),
        sub="Tail wires are crimped, not soldered, at the plug end. Small terminal 173716-1 takes 20 AWG (22 is too thin for its grip); big 173631-6 "
            "takes 18 AWG.", tag="Learn", key="crimp1")

    d.page("Crimping 2: crimp and inspect", (
        F(fig3dk.cr_crimp_steps()) +
        say("Smallest nest the wings fit without touching the sides.",
            "Wings up, contact box outside the tool. Wire in until the jacket meets the conductor wings.",
            "Squeeze fully, until the ratchet lets go.") +
        F(fig3dk.cr_inspect())),
        sub="Inspect every crimp against these pictures.", tag="Learn", key="crimp2")

    d.page("Crimping 3: pull, load, remove", (
        two(F(fig3dk.cr_pull()), say("Pull test every crimp. If it comes off here, it would have in the truck.",
                                     "Removed terminals are scrap: the lance is weak.", dots=True)) +
        F(fig3dk.cr_housing_load()) +
        two(F(fig3dk.cr_extract()),
            note("A housing with a locking bar: leave it open until every terminal is in, then push it home. It will "
                 "not close over a half-seated terminal."))),
        tag="Learn", key="crimp3")

    # ================================================================ assembly
    d.page("Small headers", (
        F(fig3d.view("top", new=DONE_A, callouts=[
            ("J10", "J10 1x3", "left"), ("J7", "J7 2x6", "right"), ("J8", "J8 2x2", "right"), ("J9", "J9 2x1", "right")],
            max_h=88)) +
        two(F(fig3dk.as_microfit_side()),
            say("Fit from the top, turn the board over onto foam, solder from below.",
                "Solder one end pin. Check the part is flat. Then the far end pin, then the rest.",
                "Micro-Fit pegs only go in one way round. Do not solder the plastic pegs.",
                "21 joints: J10 3, J7 12, J8 4, J9 2. No bridges.") + done())),
        num=1, chips=["1x J7", "1x J8", "1x J9", "1x J10", SMALL, "45 min"], tag="Build", key="s1")

    d.page("J1 harness header", (
        F(fig3d.view("top", new=["J1"], done=DONE_A, callouts=[("J1", "J1 TE 176122-6", "left")], max_h=58)) +
        F(fig3dk.as_j1_seat(), width="86%", center=True) +
        say("Push it in dry: four pegs, 64 pins. Flat, front face in line with the board edge. A bent pin: "
            "straighten with tweezers, never force.",
            "Tack one pin at each end. Check flat and square again.",
            "Solder all 64 with 1.0 mm solder. Ground pins take up to 8 s. Rest a minute every 10 pins.",
            "No bridges. Do not trim.") + done()),
        num=2, chips=["1x J1", BIG, "1.5 h"], sub="The truck's plugs click into this. It must sit perfectly flat.",
        tag="Build", key="s2")

    d.page("U1 regulator", (
        F(fig3dk.as_u1()) +
        say("Flux all five pads.",
            "Place U1, tab on the big pad. Solder lead 1 only. All five leads centred? Then leads 2-5.",
            "Tip flat on the exposed tab pad, feed 1.0 mm solder at the edge. After 5-10 s it runs under. Fillet "
            "along the whole edge.") +
        warn("No more than 20 s of heat at a time. Let it cool a minute between tries.") + done()),
        num=3, chips=["1x U1", "D32 tip · 380-400 °C", "1 h"],
        sub="The only flat part. Its tab is ground and takes real heat.", tag="Build", key="s3")

    d.page("C1 and C3", (
        two(F(fig3dk.as_cap_polarity()),
            say("C1 = 47 µF 63 V. C3 = 220 µF 25 V. Read the can.",
                "Long lead (+) in the square pad. Stripe on the shaded half.",
                "Flat on the board. Solder, trim to 1-1.5 mm.") +
            warn("Backwards, it can pop when powered.")) +
        F(fig3d.view("top", new=["U1", "C1", "C3"], done=DONE_B, callouts=[
            ("U1", "U1", "right"), ("C1", "C1 47 µF", "right"), ("C3", "C3 220 µF", "right")], max_h=80)) +
        done("Done. Go straight to Checkpoint 1.")),
        num=4, chips=["1x C1", "1x C3", BIG, "20 min"], tag="Build", key="s4")

    d.page("First power-up", (
        two(F(IB.fig_meter()),
            '<h2>Power off</h2>' + grid([
                ["C1 + to C1 round", "rises to over 1 kΩ"],
                ["C3 + to C3 round", "over 200 Ω"],
                ["J10 pin 1 to pin 3", "over 200 Ω"]], ["Ω", "OK"]) +
            '<h2>Power on</h2>' + grid([
                ["Supply", "12.0 V, limit <b>0.10 A</b>"],
                ["Green LED D9", "on"],
                ["Current", "<b>under 40 mA</b>"],
                ["C3 + to round", "<b>4.85-5.15 V</b>"],
                ["U1, C1 after 1 min", "warm at most"]], ["CHECK", "OK"])) +
        F(IB.fig_bench_power()) +
        say("Bench lead: two spare big terminals on 30 cm of red and black 18 AWG.",
            "Red onto J1 tab E8-12, black onto E5-13, from outside the board edge. Beep each to its tail pad first.",
            "Supply hits its limit, or anything under 10 Ω: switch off, see %s." % R("ts")) +
        done("Write the current and the 5 V in the Build Record")),
        num="CHECKPOINT 1", cp=True, chips=["meter", "bench supply", "30 min"], tag="Check", key="cp1")

    d.page("Q4, Q5, Q7 transistors", (
        F(fig3dk.as_to220()) +
        two(F(fig3d.view("top", new=["Q4", "Q5", "Q7"], done=DONE_C, callouts=[
                ("Q4", "Q4 IRL540N", "right"), ("Q5", "Q5 IRF9540N", "right"), ("Q7", "Q7 IRL540N", "right")],
                max_h=78, crop=(100, 20, 200, 100), scale=1.6, margin=(14, 16, 46, 6))),
            say("Read the print. IRL540N in Q4 and Q7. IRF9540N in Q5 only.",
                "Metal tab toward the relays. Square pad = G.",
                "Body 2-4 mm above the board, square to it.",
                "Middle leg first, check upright, then the outer two. Trim.") + done())),
        num=5, chips=["2x IRL540N", "1x IRF9540N", SMALL, "30 min"], tag="Build", key="s5")

    d.page("K1, K2 relays", (
        two(F(fig3dk.as_relay_pins()),
            say("Coil pins at the J1 end. It only drops in one way.",
                "Flat on the board. Solder two diagonal corners, check, then all eight.",
                "Full fillets: these carry the valve current.",
                "16 joints, no bridges.") + done()) +
        F(fig3d.view("top", new=["K1", "K2"], done=DONE_D, callouts=[
            ("K1", "K1 (fuel, SPV)", "right"), ("K2", "K2 (timing, TCV)", "right")], max_h=84))),
        num=6, chips=["2x G2RL-2", SMALL, "30 min"],
        sub="At rest, the relays connect the valves to the stock ECU. Their joints must be perfect.", tag="Build", key="s6")

    d.page("The stock path", (
        '<h2>Power off, meter on beep</h2>' + grid([
            ["J1 tab E5-11", "tail pad E5-11", "<b>beep</b>"],
            ["J1 tab E5-12", "tail pad E5-12", "<b>beep</b>"],
            ["tail pad E5-11", "Q4 middle leg", "<b>silent</b>"],
            ["tail pad E5-12", "Q7 middle leg", "<b>silent</b>"],
            ["J1 tab E5-10", "tail pad E5-10", "<b>beep</b> (for comparison)"],
        ], ["PROBE 1", "PROBE 2", "OK"]) +
        '<h2>Power on, limit 0.10 A</h2>' + say("Current and 5 V as Checkpoint 1.", "No relay click.", dots=True) +
        warn("E5-11 or E5-12 silent: stop. Reflow the relay pins and R68 (%s). Everything after depends on this." % R("ts2")) +
        done("Passed. Record it.")),
        num="CHECKPOINT 2", cp=True, chips=["meter", "20 min"],
        sub="Proves the key fact: with no power, the valves are wired to the stock ECU, not to this board.",
        tag="Check", key="cp2")

    d.page("Nucleo: test it, then prepare", (
        say("Jumpers as delivered (JP2 on 1-2). USB into the ST-LINK port. Power LED on, a USB drive appears.",
            "Flash the firmware now (%s). No errors. Unplug." % R("flash")) +
        two(F(IP.fig_jp2()),
            say("Move JP2 to 5-6 (E5V). The Nucleo now runs from this board.", start=3) +
            note("From now on: 12 V on before USB, USB off before 12 V.")) +
        say("Kapton tape over the area inside the Nucleo outline, 2 mm short of the two rows of holes. No bubbles, no "
            "covered holes.", start=4) + done()),
        num=7, chips=["1x Nucleo", "Kapton", "30 min"],
        sub="140 joints, and it never comes off. Prove it works while it is loose.", tag="Build", key="s7")

    d.page("Nucleo: fit and solder", (
        F(fig3d.view("top", new=["U2"], done=DONE_E, callouts=[("U2", "ST-LINK USB at the left edge", "left")]),
          width="80%", center=True) +
        F(fig3dk.as_nucleo_section()) +
        say("Lower it flat onto the tape. Every pin pokes through at least 0.5 mm: 70 per row.",
            "Solder the four corners. Still flat? Then every other pin, then the gaps. Do not trim.",
            "140 joints. Check between every pair with a magnifier.") +
        warn("Pins do not come through: stop, do not force. Photograph it and see README [VERIFY] item 8.") + done()),
        num=8, chips=[SMALL, "1.5 h"], tag="Build", key="s8")

    d.page("Full power", (
        F(fig3d.view("bottom", new=["U2"], done=DONE_E, callouts=[("U2", "2 rows of 70", "left")], max_h=80)) +
        two('<h2>Power off</h2>' + grid([
                ["C3 + to round (5 V)", "over 50 Ω"],
                ["J10 pin 1 to 3 (3.3 V)", "over 50 Ω"],
                ["C1 + to round", "over 1 kΩ"]], ["Ω", "OK"]),
            '<h2>Power on, limit 0.30 A</h2>' + grid([
                ["LEDs", "green D9 and Nucleo power on"],
                ["Current", "<b>60-200 mA</b>"],
                ["5 V at C3", "<b>4.85-5.15 V</b>"],
                ["3.3 V at J10 pin 1", "<b>3.2-3.4 V</b>"],
                ["Relays", "no click"]], ["CHECK", "OK"])) +
        note("Yellow D19 may do anything until the ATtiny is flashed.") + done("Passed. Electronics done.")),
        num="CHECKPOINT 3", cp=True, chips=["meter", "bench supply", "15 min"], tag="Check", key="cp3")

    # ---- tails
    d.page("Tails: measure, cut, crimp", (
        F(IC.fig_tail_route()) +
        F(fig3dk.as_wire_prep()) +
        grid([
            ["E8 (J4)", "22", "6 (cavities 1, 2, 11, 12, 13, 22)", "16", "174515-6"],
            ["E6 (J3)", "16", "-", "16", "174514-6"],
            ["E5 (J2)", "26", "10 (1, 2, 11, 12, 13, 14, 15, 24, 25, 26)", "16", "174516-6"],
            ["<b>Total</b>", "<b>64</b>", "<b>16</b> 18 AWG, 173631-6", "<b>48</b> 20 AWG, 173716-1", ""],
        ], ["PLUG", "WIRES", "BIG", "SMALL", "HOUSING"], cls="tight") +
        say("Length: hold the tray where it mounts, measure tray to stock ECU plug face = L. Cut all 64 to "
            "<b>L + 80 mm</b>, at least 150 mm. Not measuring? 250 mm fits.",
            "Crimp one end, inspect, pull test. Strip 4 mm on the other end and tin it thinly.")),
        num=9, chips=["64 wires", "16 big", "48 small", "1.5 h"],
        sub="Cavity N of each plug goes to tail pad N of the same plug. Fill all 64, even unused ones.",
        tag="Build", key="s9")

    d.page("Tails: find cavity 1", (
        F(IC.fig_housing_faces()) +
        F(IC.fig_cavity_test(), width="78%", center=True) +
        say("Load ONE wire into cavity 1 (wire-side view). It clicks.",
            "Click the plug onto its part of J1, board unpowered.",
            "Beep the wire's free end to tail pad 1. It beeps: the plug is the right way up. Unplug and carry on.")),
        num=10, chips=["meter", "10 min per plug"],
        sub="Lock on top, mating face: cavity 1 upper left. From the wire side it is upper right.",
        tag="Build", key="s10")

    d.page("Tails: load and solder", (
        F(fig3d.tail_map("top")) +
        two(say("Click the next wire into cavity N. Tug it.",
                "Free end into tail pad N from the top, jacket 0.5-1 mm above the board.",
                "Turn over, solder. Then the next wire.",
                "Row 1, then row 2. One plug at a time: E8, E6, E5.",
                "Plug full: push the locking bar home."),
            F(fig3dk.as_tail_solder())) +
        note("Big cavity, big terminal, big pad, 18 AWG. A wrong-size wire in a pad means the count slipped: stop and "
             "check the last few.")),
        num=11, chips=["D24 for 20 AWG", "D32 for 18 AWG", "3 h"], tag="Build", key="s11")

    d.page("Tails: sleeve and label", (
        say("Brush the tail joints with IPA. Trim strand ends longer than 1.5 mm.",
            "Braided sleeve on each tail, plug end to 15 mm from the board. Heat-shrink both ends, heat gun away from "
            "board and plug.",
            "Labels near each plug: E5, E6, E8. On E5, near the board: SPV E5-11, TCV E5-12.") +
        warn("Hold plugs by the body. Never pull a tail by its wires or hang the board from them.") + done() +
        '<div style="height:6mm"></div>' +
        '<div style="border:2.2pt solid #000;padding:3mm">'
        '<div style="font-size:15pt;font-weight:bold;margin-bottom:2mm">CHECKPOINT 4: all 64 pins</div>' +
        F(fig3d.tail_map("bottom"), width="92%", center=True) +
        say("Unpowered, plugs free. Beep tail pad N to cavity N from the mating face (thin probe or a needle). "
            "All 64 beep: tick them in the pin table (%s)." % R("pins"),
            "Each cavity to its neighbours: silent. Expected: E5-13, E5-14, E5-26 (ground) beep each other.",
            "Power on, 0.30 A limit: current as Checkpoint 3, no click.") +
        done("Passed. Record it.") + '</div>'),
        num=12, chips=["sleeve", "heat-shrink", "meter", "1.5 h"], tag="Build", key="cp4")

    d.page("RUN switch lead", (
        two(F(IB.fig_run_lead()),
            say("Two 20 AWG wires, dash length + 30 cm.",
                "Micro-Fit crimps (43030-0007) on one end, into the 2-way plug. It clicks one way.",
                "Other ends soldered to the toggle, heat-shrink over each.",
                "Beep across the plug: ON beeps, OFF silent.") +
            warn("Label it RUN and do NOT plug it into J9. It stays out for the first installs.") + done()) +
        note("The switch feeds both relay coils. OFF, unplugged or cut all mean the same: stock.")),
        num=13, chips=["1x toggle", "1x 2-way plug", "4x crimps", "30 min"], tag="Build", key="s13")

    d.page("Clean", (
        say("Unpowered, USB out. Glasses on, window open, no hot iron near.",
            "Scrub the solder side with IPA and a brush, a small area at a time: J1, tail pads, Nucleo rows.",
            "Top side: around the rows of small resistors in the middle, and the relays.",
            "Dab dry. Wait 10 minutes.",
            "Last look at every joint. Shake the board over white paper: no balls, no clippings.") +
        warn("Brush around the relays, Micro-Fit headers and J1. Do not pour IPA into them.") + done()),
        num=14, chips=["IPA", "brush", "30 min"], sub="Flux next to the sensor inputs reads as a sensor error.",
        tag="Build", key="s14")

    # ================================================================ software
    d.page("Flash the two chips", (
        '<h2>A. STM32 (on the Nucleo)</h2>' + say(
            "On your computer: <code>pip install platformio</code>, clone junkr-obd, open a terminal in it.",
            "12 V on (0.30 A limit), then USB. Loose Nucleo: USB only.",
            "<code>pio run -e ecu-b -t upload</code>. No ST-LINK found? Drag "
            "<code>.pio/build/ecu-b/firmware.bin</code> onto the Nucleo's USB drive.") +
        note("Target nucleo_h743zi runs unchanged on the H753ZI. At start it holds both relays off, listens only "
             "(shadow mode) and resets itself if it ever hangs.") +
        '<h2>B. ATtiny watchdog (J10)</h2>' +
        two(F(IB.fig_updi()),
            say("USB-serial adapter, 3.3 V logic. 4.7 kΩ between its TX and RX. RX to J10 pin 2, GND to pin 3. "
                "Pin 1 free.",
                "<code>pio run -e ecu-safety-b</code> and once <code>pip install pymcuprog</code>.",
                "Board on 12 V. <code>pymcuprog ping -t uart -u PORT -d attiny1616</code> answers with an ID.",
                "<code>pymcuprog write -t uart -u PORT -d attiny1616 -f .pio/build/ecu-safety-b/firmware.hex "
                "--erase --verify</code>",
                "Yellow D19 steady after a second = the watchdog sees the STM32.", start=4), cls="wide-l") +
        note("Both chips always from the same repository version.") + done()),
        chips=["computer", "USB-serial 3.3 V", "4.7 kΩ", "30 min"], tag="Test", key="flash")

    d.page("Bench check", (
        grid([
            ["1", "J9 empty. 12 V, then USB", "Green and yellow steady, current as Checkpoint 3"],
            ["", "<code>junkrlog.py capture PORT bench.jlog</code>, type <b>t</b> + Enter", "No click: takeover refused, waiting: rpm, sync, ..."],
            ["2", "Power off. RUN lead into J9, switch OFF. Power on", "J9 pin 2 to ground: 0 V. No click"],
            ["3", "Switch ON", "J9 pin 2: just under 12 V. Still no click"],
            ["4", "Switch OFF, power off", "<b>Unplug the RUN lead and store it</b>"],
        ], ["", "DO", "OK"]) +
        warn("A relay clicks at any time: the safety chain is wrong. Not near the truck. See %s." % R("ts2")) +
        note("Not tested here: drivers, sensor inputs, hand-over timing. Those come next, with dummy loads and a scope, "
             "in the order in docs/ecu-revb/FIRMWARE.md and the README [VERIFY] list.") +
        '<h2>Final inspection</h2>' + grid([
            [BOX, "17 parts, right way round: U1 lead 1, C1/C3 stripes, Q5 = IRF9540N, relay coils at J1"],
            [BOX, "About 330 joints pass the chart (%s)" % R("joints")],
            [BOX, "No solder balls, clippings or tape scraps on or under the board"],
            [BOX, "JP2 on 5-6"],
            [BOX, "Checkpoints 1-4 and the bench check recorded"],
            [BOX, "Tails sleeved, labelled, plugs locked"],
            [BOX, "RUN lead tested, stored, not in J9"],
        ], ["OK", "ITEM"]) +
        note("Store it in an anti-static bag with this guide and the Build Record.")),
        chips=["20 min"], sub="Proves the safety chain on the bench. Nothing here can pull in a relay, and that is the point.",
        tag="Test", key="bench")

    # ================================================================ in the truck
    d.page("In the truck: plug it in", (
        warn("The stock ECU stays in the truck for good. Relays off = the stock ECU drives. You never take it out.") +
        F(IB.fig_truck_connect()) +
        say("Battery negative off. Glovebox out: the stock ECU is behind it, passenger side, plugs facing down.",
            "Press each latch, unplug E5, E6, E8 from the stock ECU and plug them into J1. Each fits one place only.",
            "Tails into the stock ECU, same places. Fix the tray so no tail is tight.",
            "Battery on, key on, engine off: dash lamps and glow as always; green and yellow LEDs on.",
            "Then the USB cable from the Nucleo's ST-LINK port to the laptop. RUN lead stays out of J9.", start=1) +
        note("The ST-LINK port is Micro-B: a USB-C to Micro-B cable suits most laptops. The same cable flashes "
             "the STM32 and records the log. Key on before you plug it in, unplug it before key off. Run the "
             "laptop on its battery, not a car inverter.")),
        num=15, chips=["USB-C to Micro-B cable", "laptop", "30 min"],
        sub="Shadow mode: the board listens and logs, the stock ECU drives everything.", tag="Truck", key="truck")

    d.page("Shadow drives: listen and log", (
        say("Laptop: <code>pip install pyserial</code>, then <code>python3 tools/junkrlog.py capture PORT drive1.jlog</code>. "
            "PORT is the Nucleo (/dev/tty.usbmodem... on a Mac, COM5 or similar on Windows). A status line "
            "appears every second.",
            "Start and drive as normal: 5 minutes of warm idle, town, a steady cruise. It must feel exactly stock.",
            "Ctrl-C to stop. <code>junkrlog.py info drive1.jlog</code> lists events; "
            "<code>junkrlog.py csv drive1.jlog</code> makes spreadsheets.") +
        '<h2>What the logs must show</h2>' + grid([
            ["Engine sync", "<code>f_synced</code>, <code>sync_losses</code>", "synced whenever it runs; losses stay at 0"],
            ["Our plan matches stock", "<code>q</code> and <code>stock_q</code>, <code>agree_run</code>",
             "close at idle and at a steady cruise; <code>agree_run</code> keeps climbing"],
            ["Timing valve", "<code>stock_tcv_duty</code>", "steady and in range, never stuck at 0 or 100 %"],
            ["Faults", "<code>junkrlog.py info</code>", "no <code>dtc</code>, no <code>tiny_trip</code>"],
        ], ["CHECK", "LOOK AT", "OK"]) +
        note("Two checks need a scope, not a log: the stock spill-valve current and the relay switching times. Do "
             "them, and the rest of the [VERIFY] lists in docs/ecu-revb/FIRMWARE.md and README.md, before the next "
             "page.") +
        warn("Anything feels different from stock: pull over, engine off, and go back to stock (below).") +
        '<h2>The way back to stock, any time</h2>' +
        say("Truck plugs off J1 and back into the stock ECU.", "Tails out of the stock ECU.",
            "That is the truck exactly as it was.", dots=True) + done("Several drives logged, all checks OK")),
        num=16, chips=["laptop", "a few drives"],
        sub="The RUN lead is still out, so the relays cannot pull in. The board only learns.", tag="Truck", key="shadow")

    d.page("First takeover, parked", (
        warn("Parked only: handbrake on, in P, wheels chocked, nobody in front. Keep a hand on the RUN switch.") +
        say("Engine warm and idling, recording running. RUN switch OFF, then plug the RUN lead into J9.",
            "RUN ON, then type <b>t</b> + Enter. The status line says what takeover is waiting for: 10 s running, "
            "a steady idle, our plan agreeing with stock.",
            "K2 clicks (timing), then K1 half a second later (fuel). Status: driving. The idle stays steady.",
            "After a minute, RUN OFF. Both relays drop and the stock ECU drives. The idle barely moves.",
            "Again with <b>t</b>, then <b>s</b> + Enter instead of the switch. Stop the engine: an automatic hand-back "
            "stays latched until it stops.") +
        grid([
            ["Idle", "within ±60 rpm the whole time, no stall"],
            ["Hand-backs in the log", "only the ones you caused: <code>user</code>, <code>run_switch</code>"],
            ["Stock ECU", "no new check-engine light afterwards"],
        ], ["CHECK", "OK"]) +
        note("Driving with takeover comes only after every [VERIFY] item is ticked. That is not in this guide.") +
        '<h2>If anything seems wrong</h2>' +
        say("RUN OFF.", "Engine off.", "Back to stock (%s) and read the log on the bench." % R("shadow"), dots=True) +
        done()),
        num=17, chips=["RUN lead", "laptop", "a helper", "30 min"],
        sub="The first time the board drives the valves. The stock ECU is one switch away.", tag="Truck", key="takeover")

    # ================================================================ troubleshooting
    d.page("If something is wrong", (
        grid([
            ["Under 10 Ω on a rail", "Bridge, part backwards, factory short", "Check every joint since the last good test. Wick the newest part's joints until the short goes."],
            ["Supply hits its limit", "Short; C1, C3 or U1 backwards", "Off at once. Check polarity, repeat the Ω checks."],
            ["No green LED, ~0 mA", "Bench lead on wrong tabs, or reversed (no harm)", "Beep leads to pads E8-12, E5-13."],
            ["No 5 V, current normal", "U1 tab or lead not soldered", "Reflow U1. VIN at C1 + about 11.4 V."],
            ["5 V over 5.3 V or wobbling", "Wrong U1 or C3; tab not soldered", "Check markings, reflow."],
            ["U1 hot within a minute", "Short on 5 V", "Off. Ω 5 V to ground. Look at the Nucleo rows."],
            ["No 3.3 V with the Nucleo", "JP2 not on 5-6; Nucleo power pin", "Check JP2, reflow corners and power pins."],
            ["Pad lifted", "Too much heat or force", "Stop. Pad attached on one side: solder gently. Gone: wire to the next point on the same net; ask before powering."],
            ["Solder will not flow", "Ground pin, dirty tip, flux gone", "D32 tip, 370-380 °C, fresh flux, more time."],
            ["Part in the wrong place", "", "Wick every hole clear, then lift it. Never pull soldered pins."],
        ], ["SYMPTOM", "LIKELY", "FIX"])),
        sub="Power, soldering and parts.", tag="Help", key="ts")

    d.page("If something is wrong (2)", (
        grid([
            ["E5-11 or E5-12 silent at CP2", "Relay pins or R68", "Reflow. Beep J1 E5-11 to R68, K1 pin 11 (COM), pin 12 (NC)."],
            ["A relay clicks on the bench", "Bridge near Q1-Q3 or on the Nucleo rows; wrong firmware", "Off. Unplug J9 (alone must stop it). Inspect, reflash both chips."],
            ["STM32 upload fails", "E5V with no 12 V; driver", "12 V first, then USB. Or drag-and-drop firmware.bin."],
            ["pymcuprog ping fails", "No power; TX/RX swapped; no resistor; 5 V adapter", "Check resistor, RX to J10 pin 2, GND to pin 3."],
            ["Yellow LED blinks", "No heartbeat from the STM32", "Reflash the STM32. Check Nucleo pins near PE2."],
            ["Terminal will not click in", "Upside down, wings open, bent", "Turn it over. Still no: cut, new crimp."],
            ["Terminal backs out", "Lance flat (removed once)", "Cut off, new terminal."],
            ["A cavity silent at CP4", "Bad crimp, wrong pad, joint", "Beep the wire at the board end, then the terminal end."],
            ["Two cavities beep each other", "Two wires in a pad; bridge", "Look at the tail pads. E5-13, 14, 26 is expected."],
            ["Plug will not go on", "Bar half closed; terminal not seated", "Open the bar, push every terminal home, close."],
        ], ["SYMPTOM", "LIKELY", "FIX"])),
        sub="Relays, chips, tails and crimps.", tag="Help", key="ts2")

    # ================================================================ appendix
    rows = pins_rows()

    def ptable(rr):
        return grid([[p, str(n), nm, fn, w, g, t, via, BOX] for p, n, nm, fn, w, g, t, via in rr],
                    ["PLUG", "PIN", "NAME", "FUNCTION", "WIRE", "AWG", "TERMINAL", "VIA", "CP4"], cls="tight")
    d.page("Every tail wire: E8 and E6", (
        ptable([r for r in rows if r[0] in ("E8", "E6")]) +
        note("Cavity N goes to tail pad N goes to J1 pin N. All straight through except E5-11 and E5-12 (relay NC "
             "contacts at rest). WIRE = the truck's own colour (EWD269F): B black, W white, R red, G green, L blue, "
             "Y yellow, BR brown, GR grey, LG light green, P pink, O orange, V violet; X-Y = stripe.")),
        tag="Reference", key="pins")
    d.page("Every tail wire: E5", (
        ptable([r for r in rows if r[0] == "E5"]) +
        note("Unused pins still get a wire: 1:1 means nothing can be missed.")), tag="Reference")

    def rec(items):
        return grid([[a, '<span class="blank"></span>', BOX] for a in items], ["ITEM", "VALUE", "OK"], cls="tight")
    d.page("Build record", (
        '<p>Board: <span class="blank" style="min-width:50mm"></span> &nbsp; Builder: '
        '<span class="blank" style="min-width:40mm"></span> &nbsp; Started: <span class="blank"></span></p>'
        + two(rec(["Board check: VIN Ω", "Board check: 5 V Ω", "Board check: 3.3 V Ω", "Practice E1-E7",
                   "Step 1", "Step 2", "Steps 3-4", "CP1 current (mA)", "CP1 5 V (V)", "Step 5", "Step 6",
                   "CP2 E5-11 beep", "CP2 E5-12 beep", "CP2 Q4 drain silent", "CP2 Q7 drain silent"]),
              rec(["Nucleo flashed loose", "JP2 on 5-6", "Steps 7-8", "CP3 current (mA)", "CP3 5 V (V)",
                   "CP3 3.3 V (V)", "Cavity 1 checked E8 / E6 / E5", "Steps 9-12 (64 wires)", "CP4 64 of 64",
                   "CP4 no neighbour shorts", "Step 13 RUN lead", "Step 14 clean", "STM32 firmware commit",
                   "ATtiny firmware commit", "Bench check, RUN lead stored"])) +
        '<p class="small">Notes, problems, fixes:</p><div style="border:0.6pt solid #000;height:56mm"></div>'),
        tag="Reference", key="record")

    return d
