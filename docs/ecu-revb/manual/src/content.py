"""The manual, page by page."""
import csv
import os

import board
import ill_bench as IB
import ill_crimp as IC
import ill_parts as IP
import ill_solder as ISO
from layout import (DOC_NO, EDITION, Doc, boxes, caution, dash, grid, hint, notice, spec, step, subs, two)
from svg import MED, THIN, THK, Svg

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..", "..", "..")

DONE_A = ["J10", "J7", "J8", "J9"]
DONE_B = DONE_A + ["J1"]
DONE_C = DONE_B + ["U1", "C1", "C3"]
DONE_D = DONE_C + ["Q4", "Q5", "Q7"]
DONE_E = DONE_D + ["K1", "K2"]
DONE_F = DONE_E + ["U2"]
DONE_G = DONE_F + ["J2", "J3", "J4"]


def img(path, width="100%"):
    return '<img src="%s" style="width:%s;display:block">' % (path, width)


def legend_svg():
    s = Svg(180, 30)
    items = [("THK", "the part you are fitting now", "new"),
             ("MED", "already fitted by you", "done"),
             ("GHOST", "fitted in a later step", "ghost"),
             ("THIN", "factory-fitted small parts", "bg")]
    for i, (_, t, k) in enumerate(items):
        x = 2 + i * 44
        if k == "new":
            s.rect(x, 6, 12, 8, sw=0.7, fill="url(#hatch)")
        elif k == "done":
            s.rect(x, 6, 12, 8, sw=0.28)
        elif k == "ghost":
            s.rect(x, 6, 12, 8, sw=0.18, dash="0.8 0.6")
        else:
            s.rect(x + 3, 8, 6, 4, sw=0.14)
        s.text(x + 14, 11.4, t, size=2.3)
    s.circle(8, 23, 1.2, sw=0.18, fill="#000")
    s.text(12, 24, "pad to solder in this step (solder-side views)", size=2.3)
    s.circle(98, 23, 1.2, sw=0.18, fill="#fff")
    s.text(102, 24, "pad for another step: leave it alone", size=2.3)
    return s.svg()


def symbols_svg():
    s = Svg(180, 20)
    s.okng(10, 12, True)
    s.text(18, 12, "correct result", size=2.4)
    s.okng(58, 12, False)
    s.text(66, 12, "wrong result: redo it", size=2.4)
    s.bubble(112, 11, 1, r=2.6)
    s.text(117, 12, "order of work", size=2.4)
    s.line(146, 11, 158, 11, sw=0.35, arrow="end")
    s.text(160, 12, "move / push", size=2.4)
    return s.svg()


def cover_svg():
    v = board.BoardView("top", margin=(6, 6, 6, 6), scale=1.0)
    v.outline()
    v.smd_background()
    for r in board.HAND:
        v.part(r, "done")
    v.part("U2", "focus")
    for r in ("K1", "K2", "J1", "U1"):
        v.part(r, "focus")
    return v.render()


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
                        "18" if big else "22", "173631-6" if big else "173716-1", via))
    return out


def build():
    d = Doc()
    F = d.fig

    # ================================================================ COVER
    cover = ('<div class="cover">'
             '<div style="position:absolute;left:14mm;right:14mm;top:14mm;border-top:3pt solid #000;border-bottom:1pt solid #000;padding:4mm 0 3mm 0">'
             '<div style="font-size:10pt;letter-spacing:0.2em;font-weight:bold">JUNKR ECU &nbsp;·&nbsp; KZJ95 1KZ-TE</div>'
             '<div style="font-size:30pt;font-weight:bold;letter-spacing:0.02em;line-height:1.05;margin-top:3mm">REV B ECU<br>ASSEMBLY MANUAL</div>'
             '<div style="font-size:11pt;margin-top:3mm">Relay-backed fuel and timing controller: soldering, crimping, checks and first power</div>'
             '</div>'
             '<div style="position:absolute;left:14mm;right:14mm;top:84mm">%s</div>'
             '<div style="position:absolute;left:14mm;right:14mm;top:214mm;font-size:9pt">'
             '<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6mm">'
             '<div><b>FOR</b><br>The builder at the bench. No soldering experience needed: the Soldering School and Crimping School sections teach every skill before you use it on the real board.</div>'
             '<div><b>COVERS</b><br>The 17 parts you fit by hand on the JLCPCB-assembled board (the 151 small parts came fitted), the three tails to the stock ECU, the RUN switch lead, four checkpoints and flashing.</div>'
             '<div><b>DOES NOT COVER</b><br>Fitting in the truck, tuning or road testing. The truck stays stock until the bench checks in docs/ecu-revb/FIRMWARE.md are done.</div>'
             '</div></div>'
             '<div style="position:absolute;left:14mm;right:14mm;bottom:12mm;border-top:1pt solid #000;padding-top:2mm;display:flex;justify-content:space-between;font-size:8pt">'
             '<span>%s</span><span>%s</span><span>Board: junkr_ecu_b, 4 layers, 200 x 140 mm</span></div>'
             '</div>') % (cover_svg().replace('<svg class="fig"', '<svg class="fig" style="width:100%"'), DOC_NO, EDITION)
    d.page("COVER", "", cover, header=False)

    # ================================================================ IN
    d.page("IN", "Foreword", (
        '<h2>FOREWORD</h2>'
        '<p>This manual shows how to turn the JUNKR rev B circuit board into a working, bench-tested controller. It is '
        'written for someone who has never held a soldering iron. Every skill is taught first on scrap, then used on the '
        'real board, one step at a time, with a check after each group of parts.</p>'
        '<p>The board arrives from JLCPCB with its 151 small surface-mount parts already soldered. You fit the 17 bigger '
        'parts, make three wiring tails that plug into the stock ECU, and build the RUN switch lead. Expect about '
        '<b>12 to 16 hours</b> of bench time for a first build, spread over several sessions. Nothing here is fast, and '
        'nothing needs to be.</p>'
        '<h3>THE ONE RULE ABOVE ALL</h3>'
        '<div class="boxed"><b>The engine must never stall while driving.</b> This board is designed so that whenever '
        'anything is wrong, or unpowered, or switched off, the truck\'s own stock ECU drives the engine. Everything in this '
        'manual protects that: the relays rest on the stock ECU, the RUN switch lead is built last and left unplugged, and '
        'the first install is listen-only ("shadow mode"). Do not skip a checkpoint to save time.</div>'
        '<h3>HOW THIS MANUAL IS ORGANISED</h3>'
        '<p>Sections are marked by the black tab on the right edge of every page and by the code in the top corner '
        '(for example <b>AS-6</b> is page 6 of ASSEMBLY). Read IN, SF, TL and PK once. Do the exercises in SS and CR on '
        'scrap until they pass. Then work through AS from the first page to the last, in order, ticking each step.</p>'
        '<div id="toc"></div>'
        '<h3>WHERE THE NUMBERS COME FROM</h3>'
        '<p class="small">Board drawings in this manual are generated from the real board file '
        '(kicad/ecu_revb/junkr_ecu_b.kicad_pcb), so positions and pin numbers match the board in your hands. Part numbers '
        'are the ones ordered on 2026-12-07/08 (JLCPCB, Mouser, Ballenger, DigiKey). Pin names and Toyota wire colours are '
        'from the wiring manual EWD269F. Sources for every drawing are in docs/ecu-revb/manual/src.</p>'))

    d.page("IN", "How to use this manual", (
        '<h2>HOW TO READ A PAGE</h2>'
        '<p>Work is written as numbered steps. Each step has a bold title in capitals that says what to do, then '
        'lettered sub-steps (a), (b), (c) that say how. Do them in order. A time box such as '
        '<span class="symbol">20 min</span> is a typical first-timer time, not a target.</p>'
        '<h3>NOTES IN THE TEXT</h3>'
        + caution("Something that can hurt you, damage the board, or put the truck at risk. Read it before the step, "
                  "not after.") +
        notice("Something that can spoil a part or a joint if it is done wrong. Do what it says.") +
        hint("A trick that makes the step easier or the result better.") +
        '<h3>SYMBOLS IN THE DRAWINGS</h3>' + F(symbols_svg(), fid="JKB-IN-01") +
        '<h3>BOARD DRAWINGS</h3>'
        '<p>Every assembly step shows the board twice. The <b>top view</b> is the component side, with the harness edge '
        '(where the truck plugs click in) at the top. The <b>bottom view</b> is the board <b>turned over left-to-right</b>, '
        'the way it sits in the holder while you solder: everything is mirrored, so the left of the top view is now on the '
        'right. In both, the harness edge stays at the top.</p>'
        + F(legend_svg(), fid="JKB-IN-02") +
        '<h3>WORDS</h3>'
        '<p>Words like <i>pad</i>, <i>fillet</i>, <i>flux</i>, <i>crimp</i> or <i>NC contact</i> are explained the first '
        'time they are used and again in the Glossary (AP section). Part names such as <b>K1</b> or <b>C3</b> are the '
        '<i>reference designators</i> printed on the board next to each part.</p>'
        '<h3>WHEN SOMETHING GOES WRONG</h3>'
        '<p>Stop, switch the iron to standby, and look it up in TROUBLESHOOTING (TS). Almost every soldering mistake '
        'can be undone if you stop early. The ones that cannot are a lifted pad and a part fitted backwards and then '
        'powered: both are prevented by the checks before each power-up.</p>'))

    d.page("IN", "What you are building", (
        '<h2>WHAT THIS BOARD DOES, IN PLAIN WORDS</h2>'
        '<p>Your truck\'s diesel injection pump has two electric valves. The <b>spill valve (SPV)</b> decides how much fuel '
        'each squirt gets. The <b>timing control valve (TCV)</b> decides when it squirts. The stock ECU, the computer behind '
        'the glovebox, works both valves hundreds of times a second.</p>'
        '<p>This board sits between the truck\'s wiring and the stock ECU. Every wire passes straight through, so the stock '
        'ECU sees and does exactly what it always did. Only the two valve wires take a detour through two <b>relays</b> '
        '(K1 and K2): electrically worked switches. A relay with no power rests on its <b>NC</b> ("normally closed") side, '
        'which connects the valve to the stock ECU. Only when power holds it over to its <b>NO</b> side does this board '
        'drive the valve.</p>'
        + F(IB.fig_how_it_works(), fid="JKB-IN-03") +
        '<p>Power to hold the relays over has to pass through three switches in a row: <b>your RUN switch</b> on the dash, '
        '<b>the main computer</b> (an STM32 chip on the Nucleo board) and <b>the watchdog</b> (a small ATtiny chip that '
        'checks the main computer\'s work). Any one of them can let go, and the relays snap back to the stock ECU in about '
        '3 thousandths of a second. The engine keeps running.</p>'))

    d.page("IN", "The four states of the hand-over", (
        '<h2>THE FOUR STATES, ON ONE SHEET</h2>'
        '<p>This is drawing KZB-501 from the design package. You do not need it to build the board, but it shows the same '
        'idea as the railway switch with the real parts: the RUN switch, the two relays, the main computer and the '
        'watchdog. In every state except state 2 the valves are wired to the stock ECU.</p>'
        + F(img("../drawings/KZB-501_handover.png", "100%"), width="80%", fid="KZB-501", center=True,
            cap="Drawing KZB-501: the four states of the hand-over.")))

    d.page("IN", "Board map and build order", (
        '<h2>THE PARTS YOU FIT, AND WHERE</h2>'
        + F(board.view("top", ghost=(), done=board.HAND, callouts=[
            ("J1", "J1 harness header (64 pins)"), ("J4", "J4 E8 tail pads"), ("J3", "J3 E6 tail pads"),
            ("J2", "J2 E5 tail pads"), ("J7", "J7 AUX 2x6"), ("J8", "J8 dummy loads 2x2", "right"),
            ("J9", "J9 RUN switch 2x1", "right"), ("J10", "J10 UPDI 1x3", "left"),
            ("K1", "K1 relay, fuel (SPV)", "right"), ("K2", "K2 relay, timing (TCV)", "right"),
            ("Q4", "Q4 IRL540N", "right"), ("Q5", "Q5 IRF9540N", "right"), ("Q7", "Q7 IRL540N", "right"),
            ("C1", "C1 47 µF 63 V", "right"), ("C3", "C3 220 µF 25 V", "right"),
            ("U1", "U1 LM2592HVS-5.0", "right"), ("U2", "U2 NUCLEO-H753ZI", "left")]), fid="JKB-IN-04") +
        '<h3>BUILD ORDER</h3>'
        + grid([
            ["A", "J10, J7, J8, J9 small headers", "Warm-up: easy pins, nothing can be fitted backwards", "AS-2", "45 min"],
            ["B", "J1 harness header", "Needs a flat board; everything after it is taller", "AS-4", "1.5 h"],
            ["C", "U1, C1, C3 power supply", "So the 5 V supply can be tested on its own", "AS-6", "1.5 h"],
            ["", "<b>CHECKPOINT 1</b>: first power-up", "5 V present, no shorts, low current", "AS-8", "30 min"],
            ["D", "Q4, Q5, Q7 valve drivers", "", "AS-10", "30 min"],
            ["E", "K1, K2 relays", "", "AS-11", "30 min"],
            ["", "<b>CHECKPOINT 2</b>: the stock path", "Relays at rest connect the stock ECU", "AS-12", "20 min"],
            ["F", "U2 Nucleo (tested on USB first)", "Last big solder job; it is permanent", "AS-13", "2 h"],
            ["", "<b>CHECKPOINT 3</b>: full power", "3.3 V present, current normal", "AS-15", "15 min"],
            ["G", "Tails J2, J3, J4 (64 wires)", "The longest job: crimp, load, solder", "AS-16", "4-6 h"],
            ["", "<b>CHECKPOINT 4</b>: 64-pin continuity", "Every cavity reaches its pin", "AS-20", "1 h"],
            ["H", "RUN switch lead", "Built last, left unplugged", "AS-21", "30 min"],
            ["I", "Clean and inspect", "", "AS-22", "30 min"],
        ], ["STEP", "WHAT", "WHY HERE", "PAGE", "TIME"], cls="tight")))

    # ================================================================ SF
    d.page("SF", "Read before you switch anything on", (
        '<h2>SAFETY</h2>'
        + caution("<b>The iron tip is 350-400 °C.</b> It looks the same hot or cold. Always put it back in its stand, "
                  "never on the bench. Keep the cable away from the tip. If you burn yourself: cool water for 20 "
                  "minutes, then look at it.") +
        caution("<b>Eyes.</b> Wear safety glasses whenever you trim leads or cut wire: clipped leads fly. Solder can "
                "spit when it touches a wet sponge or a flux-filled joint.") +
        caution("<b>Fumes.</b> The smoke is flux, not lead. It irritates lungs and eyes. Use a fume fan blowing away "
                "from you or work by an open window. Do not lean over the joint.") +
        caution("<b>Lead.</b> 63/37 and 60/40 solder contain lead. Do not eat or drink at the bench. Wash your hands "
                "after every session. Keep children and pets away from the bench and the solder offcuts.") +
        caution("<b>Fire.</b> Isopropyl alcohol (IPA) burns easily. Close the bottle, and let the board dry completely "
                "(10 minutes) before any power or any hot iron near it.") +
        caution("<b>Static.</b> The Nucleo and the ATtiny can be damaged by a static spark you cannot feel. Touch a "
                "grounded metal object (or wear an ESD wrist strap) before handling the board. Store it in the "
                "anti-static bag it came in.") +
        caution("<b>Power.</b> On the bench, power the board only from a bench supply with its current limit set as "
                "the step says. Never connect it to a car battery or a battery charger on the bench: they can supply "
                "hundreds of amps into a mistake.") +
        caution("<b>The truck.</b> This manual ends on the bench. The truck stays stock until the bench checks in "
                "docs/ecu-revb/FIRMWARE.md are done. When the board does go in, it goes in with the RUN switch lead "
                "<b>unplugged</b> (shadow mode): the stock ECU drives everything and the relays cannot pull in.",
                word="WARNING") +
        '<h3>BEFORE EVERY SESSION</h3>' +
        boxes("Bench clear, dry, well lit. Board in its holder.", "Glasses on. Fume fan on.",
              "Iron tip clean and tinned (SS-1).", "Bench supply OFF and unplugged from the board.",
              "This manual open at the step you finished last time.")))

    # ================================================================ TL
    d.page("TL", "What you need on the bench", (
        '<h2>TOOLS</h2>' + F(IB.fig_tools_plate(), fid="JKB-TL-01")))

    d.page("TL", "Tool settings and materials", (
        '<h2>SETTINGS FOR THIS BOARD</h2>'
        + spec([
            ["Small pins (headers J7-J10, relay pins, TO-220 legs, Nucleo pins, tail wires 22 AWG)", "330-350 °C", "D24 chisel 2.4 mm", "2-4 s"],
            ["Big or ground pins (J1 big pins, relay coil/contacts if slow, tail wires 18 AWG, C1/C3 minus)", "370-380 °C", "D32 chisel 3.2 mm", "4-8 s"],
            ["U1 tab (TO-263) with the iron", "380-400 °C", "D32 chisel or hoof", "8-15 s, rest between tries"],
            ["U1 tab with hot air (optional)", "350-380 °C air", "large nozzle", "until the tab sinks"],
        ], head=["JOB", "IRON", "TIP", "TIME PER JOINT"]) +
        hint("Leaded solder melts at 183 °C, so 330 °C gives plenty of margin. If you use lead-free solder "
             "(melts at about 217 °C), add 20-30 °C to each setting and expect duller-looking joints.") +
        '<h3>MATERIALS</h3>'
        + grid([
            ["Solder, 0.8 mm", "63/37 (or 60/40) rosin core", "about 50 g", "small pins"],
            ["Solder, 1.0-1.2 mm", "same alloy", "about 50 g", "J1, U1 tab, ground pins, 18 AWG"],
            ["Flux", "no-clean or rosin pen, plus a tub of tacky flux", "1 each", "every joint, rework"],
            ["Desolder wick", "2.0-2.5 mm", "1 roll", "bridges, mistakes"],
            ["Hook-up wire, 22 AWG", "stranded, PVC or GXL, about 1.6-2.0 mm outside", "about 14 m (48 x 250 mm + practice)", "small tail wires"],
            ["Hook-up wire, 18 AWG", "stranded, PVC or GXL, about 2.0-2.6 mm outside", "about 5 m (16 x 250 mm + practice)", "big tail wires, bench lead"],
            ["Wire for the RUN lead", "22 AWG, two colours", "length to the dash + 30 cm", "J9 to the switch"],
            ["Braided sleeve", "PET, 10-13 mm", "1 m", "the three tails"],
            ["Heat-shrink", "assorted 3-12 mm", "1 pack", "sleeve ends, labels, RUN lead"],
            ["Kapton tape", "25-50 mm wide", "1 roll", "under the Nucleo"],
            ["Isopropyl alcohol", "99 %", "250 ml", "cleaning flux"],
            ["Spare terminals (practice)", "173716-1 and 173631-6, loose piece", "20 small + 10 big", "crimp practice"],
        ], ["ITEM", "SPEC", "QTY", "USED FOR"], cls="tight") +
        notice("The crimp terminals in the kit are counted for the board plus a few spares (55 small for 48 cavities, "
               "20 big for 16 cavities, 2 of the big spares become the bench power lead). Order extra terminals for "
               "practice: a crimp you learned on is a crimp you will not have to redo inside a plug.") +
        two('<h3>THE BENCH</h3><p>Lay the bench out so the iron is on your writing-hand side, the board is in front of '
            'you in a holder, and the fume fan pulls smoke away from your face. Keep the parts for the current step only '
            'in a labelled tray: one step\'s parts out at a time means a part can never land in the wrong place.</p>',
            F(IB.fig_workarea(), fid="JKB-TL-02"))))

    # ================================================================ PK
    d.page("PK", "Every part you will handle", (
        '<h2>PARTS IDENTIFICATION</h2>' + F(IP.fig_parts_plate(), fid="JKB-PK-01")))

    d.page("PK", "Inventory: tick every line before you start", (
        '<h2>HAND-FITTED PARTS FOR ONE BOARD</h2>'
        + grid([
            ["U2", "Nucleo board", "NUCLEO-H753ZI (or -H743ZI2)", "1", "Mouser", "<span class='check'></span>"],
            ["J1", "Harness header 64-way", "TE 176122-6 / Ballenger CONN-100747", "1", "Ballenger", "<span class='check'></span>"],
            ["K1, K2", "Relay DPDT 12 V", "Omron G2RL-2 DC12", "2", "Mouser", "<span class='check'></span>"],
            ["Q4, Q7", "N-MOSFET TO-220", "IRL540NPBF", "2", "Mouser", "<span class='check'></span>"],
            ["Q5", "P-MOSFET TO-220", "IRF9540NPBF", "1", "Mouser", "<span class='check'></span>"],
            ["U1", "5 V buck regulator TO-263-5", "LM2592HVS-5.0/NOPB", "1", "Mouser", "<span class='check'></span>"],
            ["C1", "47 µF 63 V electrolytic, 8 mm", "Panasonic EEU-FC1J470", "1", "Mouser", "<span class='check'></span>"],
            ["C3", "220 µF 25 V electrolytic, 8 mm", "Panasonic EEU-FR1E221", "1", "Mouser", "<span class='check'></span>"],
            ["J7", "Micro-Fit 2x6 vertical header", "Molex 43045-1212", "1", "Mouser", "<span class='check'></span>"],
            ["J8", "Micro-Fit 2x2 vertical header", "Molex 43045-0412", "1", "Mouser", "<span class='check'></span>"],
            ["J9", "Micro-Fit 2x1 vertical header", "Molex 43045-0212", "1", "Mouser", "<span class='check'></span>"],
            ["J9 mate", "Micro-Fit 2-way plug + crimps", "Molex 43025-0200 + 43030-0007 x4", "1 + 4", "Mouser", "<span class='check'></span>"],
            ["J10", "1x3 pin header 2.54 mm", "Würth 61300311121", "1", "Mouser", "<span class='check'></span>"],
            ["J2 tail", "E5 plug housing 26-way", "TE 174516-6", "1", "Mouser", "<span class='check'></span>"],
            ["J3 tail", "E6 plug housing 16-way", "TE 174514-6", "1", "DigiKey", "<span class='check'></span>"],
            ["J4 tail", "E8 plug housing 22-way", "TE 174515-6", "1", "Mouser", "<span class='check'></span>"],
            ["tails", "Small receptacle, 22 AWG", "TE 173716-1 (loose piece)", "55", "Mouser", "<span class='check'></span>"],
            ["tails", "Big receptacle, 18 AWG", "TE 173631-6 (loose piece)", "20", "Mouser", "<span class='check'></span>"],
        ], ["REF", "WHAT", "PART NUMBER", "QTY", "FROM", "OK"], cls="tight") +
        '<h3>YOU BUY THESE YOURSELF</h3>'
        + dash("22 AWG and 18 AWG stranded wire, braided sleeve, heat-shrink (TL-2).",
               "A dash RUN switch: any 12 V toggle rated 1 A or more, ON-OFF (SPST).",
               "Extra practice terminals (TL-2 NOTICE).",
               "A USB-serial adapter with 3.3 V logic and one 4.7 kΩ resistor, to flash the ATtiny (TT-2).") +
        '<h3>THE BOARDS</h3>'
        '<p>JLCPCB sent five boards. <b>Two</b> came with the 151 small parts already fitted: build one, keep the other '
        'as a spare. The other <b>three bare boards</b> are your practice boards for the Soldering School: their pads are '
        'the same as the real ones, so practice there is practice on exactly this board.</p>'
        + notice("The board's printed values for two parts are older than the parts you bought. Fit what this table "
                 "says: U1 is printed LM2596HVS-5.0 (fit the LM2592HVS-5.0, same pins), C1 is printed 100u 63V (fit "
                 "47 µF 63 V) and C3 220u 16V (fit 220 µF 25 V). U2 is printed NUCLEO-H743ZI2; the H753ZI is the same "
                 "board.")))

    d.page("PK", "Check the assembled board before you add anything", (
        '<h2>INCOMING INSPECTION</h2>'
        '<p>JLCPCB checks its work, but you are the last line. Ten minutes now can save a day later.</p>'
        + step(1, "Look at the whole board", subs(
            "Under good light, with a magnifier or your phone camera zoomed in, look along every row of small parts.",
            "Every part sits flat on its pads, with shiny solder at both ends. No part is missing, tilted on one end "
            "(a 'tombstone') or sitting across two pads.",
            "No solder balls or splashes between pins.")) +
        step(2, "Check pin 1 of each chip", subs(
            "Each chip has a dot or notch on its body marking pin 1. The board has a matching dot or triangle printed "
            "next to one corner.",
            "Check U3, U4, U5, U8 (8- and 20-pin chips), U6, U7 (5-pin) and Q1, Q2, Q3, Q6 (3-pin): the marks agree.",
            "Diodes D1-D8 and D14-D18 have a band (the cathode). It must be on the same end as the bar on the printed "
            "symbol.")) +
        F(board.view("top", ghost=board.HAND, callouts=[
            ("U3", "U3 LM2903", "left"), ("U5", "U5 ATtiny1616"), ("U8", "U8 SN65HVD230"),
            ("U4", "U4 INA240A1", "right"), ("U6", "U6 UCC27517", "right"), ("U7", "U7 UCC27517", "right"),
            ("Q1", "Q1 2N7002", "right"), ("Q2", "Q2 2N7002", "right"), ("Q3", "Q3 2N7002", "right"),
            ("Q6", "Q6 BSS123", "right"), ("R68", "R68 shunt 20 mΩ", "right"), ("D9", "D9 green LED", "right"),
            ("D19", "D19 yellow LED", "left")], margin=(56, 16, 56, 6)), fid="JKB-PK-02") +
        step(3, "Check the power rails are not shorted", subs(
            "Meter on <b>Ω</b> (resistance). Black probe on the round hole of C1's empty footprint (ground), red probe "
            "on the square hole of C1 (VIN). The reading climbs and ends above 1 kΩ.",
            "Red probe on the square hole of C3 (5 V). More than 200 Ω.",
            "Red probe on J10's square pad (3.3 V), black on J10's third pad (ground). More than 200 Ω.")) +
        notice("A reading under 10 Ω on any rail is a short. Do not continue. See TS-1.")))

    # ================================================================ SS
    d.page("SS", "Lesson 1: the iron", (
        '<h2>LESSON 1: KNOW YOUR IRON</h2>'
        '<p>Soldering joins metal with a lower-melting metal (solder). The iron does not "glue" with solder: it heats the '
        'two metal parts until they are hot enough to melt solder themselves. Solder then flows over them like water over '
        'clean glass and, when it cools, holds and connects them. <b>Heat the parts, not the solder.</b></p>'
        + F(ISO.fig_iron_parts(), fid="JKB-SS-01") +
        '<p><b>Flux</b> is the brown stuff inside the solder wire. When it melts it cleans the metal so solder can stick '
        '(called <b>wetting</b>). Flux burns off in a few seconds; that is why a joint you keep heating goes dull and '
        'lumpy. Adding a dab of fresh flux fixes most stubborn joints.</p>'
        '<h3>KEEP THE TIP TINNED</h3>'
        + F(ISO.fig_tinning(), fid="JKB-SS-02") +
        step(1, "Practice: tin the tip", subs(
            "Fit the 2.4 mm chisel tip with the station off and cold. Set 340 °C and wait for it to reach temperature.",
            "Wipe the tip in the brass curls, then feed 0.8 mm solder onto both flat faces of the chisel until they "
            "shine.",
            "Do this at the start, every few joints, and before every pause."), time="5 min") +
        hint("A chisel tip moves heat through its flat face. Lay the flat on the pad and the pin together, like the "
             "drawings show: a point touching a pad barely heats it.")))

    d.page("SS", "Lesson 2: a through-hole joint", (
        '<h2>LESSON 2: THE FIVE MOVES</h2>'
        '<p>Every part you fit is a <b>through-hole</b> part: its legs (leads or pins) go through holes in the board and '
        'are soldered on the other side, the <b>solder side</b>. Each hole is lined with copper (it is <b>plated</b>), '
        'so the solder runs up inside it and connects every copper layer of the board.</p>'
        + F(ISO.fig_tht_steps(), fid="JKB-SS-03") +
        step(1, "Hold the iron like a pen", subs(
            "Grip below the black ring, the way you hold a pencil. Rest your wrist or little finger on the bench.",
            "Hold the solder in the other hand with 5-8 cm sticking out.")) +
        step(2, "Heat both: pad and pin", subs(
            "Touch the flat of the tip against the pad <b>and</b> the pin at the same time.",
            "Count one second.")) +
        step(3, "Feed solder into the joint", subs(
            "Touch the solder where the pin meets the pad, on the side away from the iron. If the parts are hot, it "
            "melts at once and runs around the pin.",
            "Feed 2-4 mm of 0.8 mm solder for a small pin. Stop when the solder forms a small cone.")) +
        step(4, "Solder away, then iron away", subs(
            "Pull the solder wire away first.",
            "Then lift the iron straight up.",
            "Do not move the board or the part for 3 seconds while the solder freezes.")) +
        '<h3>WHAT IS ENOUGH?</h3>' + two(
            '<p>A good joint looks like a small volcano or a tent: shiny, smooth, with concave (inward-curving) sides, '
            'the pad completely covered and the shape of the pin still visible. On the component side a little solder '
            'shows around the pin: that means the hole filled.</p>'
            + hint("If solder balls up and will not flow, something is not hot enough or not clean. Add flux and "
                   "touch again; do not add more solder."),
            F(ISO.fig_pth_fill(), fid="JKB-SS-04"))))

    d.page("SS", "Lesson 3: judge your joints", (
        '<h2>LESSON 3: GOOD AND BAD JOINTS</h2>'
        '<p>Look at every joint the moment you make it, and again at the end of each step. Compare it with this chart. '
        'Fixing a bad joint takes seconds; finding it later, when the board does not work, can take hours.</p>'
        + F(ISO.fig_joint_chart(), fid="JKB-SS-05") +
        '<h3>FIXES</h3>' + grid([
            ["Too little", "Add a dab of flux, reheat pad and pin, feed a little more solder."],
            ["Too much / ball", "Put fresh wick on it with the iron (Lesson 4), then redo with less."],
            ["Cold or disturbed", "Add flux, reheat until the whole joint goes liquid and shiny, hold still."],
            ["Pin not wetted", "Put the tip against the pin itself, add flux, feed a little solder onto the pin."],
            ["Bridge", "Flux, then drag the clean tip away from the gap; or wick it (Lesson 4)."],
            ["Hole empty", "Heat from the solder side for longer (it is probably a ground pin), feed solder until it "
                           "shows on the component side."],
            ["Pad lifted", "Stop. Do not keep heating. See TS-1: it can usually be repaired with a wire."],
        ], ["DEFECT", "WHAT TO DO"])))

    d.page("SS", "Lesson 4: heat, trimming and fixing", (
        '<h2>LESSON 4: STUBBORN PINS, TRIMMING AND WICK</h2>'
        '<p>This board has four copper layers, and two of them are almost solid copper sheets (ground and power '
        '<b>planes</b>). A pin joined to a plane is like trying to boil water in a frying pan in the snow: the heat '
        'leaves as fast as you put it in.</p>'
        + F(ISO.fig_heat(), fid="JKB-SS-06") +
        two('<h3>TRIMMING LEADS</h3><p>After a joint has cooled, cut the extra lead with flush cutters just above the '
            'top of the fillet. Leave 1-1.5 mm. Cut with the flat face of the cutters toward the board so the stub is '
            'square. Do not cut into the solder: it cracks the joint.</p>'
            '<p>Headers (J1, J7-J10), the Nucleo pins and the relays do not need trimming: their pins are already the '
            'right length.</p>',
            F(ISO.fig_trim(), fid="JKB-SS-07")) +
        two('<h3>REMOVING SOLDER WITH WICK</h3><p>Desolder wick is a braid of fine copper soaked in flux. Heated on top '
            'of solder, it sucks the solder in like a sponge. Use it to clear bridges, take off too much solder, or empty '
            'a hole to remove a part.</p>'
            + notice("Never pull a part out while its pins are still soldered. Empty every hole first, or the plating "
                     "comes out with the pin."),
            F(ISO.fig_wick(), fid="JKB-SS-08"))))

    d.page("SS", "Practice exercises on a bare board", (
        '<h2>PRACTICE BEFORE THE REAL BOARD</h2>'
        '<p>Use one of the three <b>bare</b> spare boards, and spare header pins, resistor leads or offcuts of wire. '
        'Do each exercise until it passes. Then do it once more.</p>'
        + step("E1", "Ten small joints", subs(
            "Push a strip of 10 header pins (or 10 resistor leads) into the J7 or tail-pad holes of the spare board. Hold "
            "them with tape.",
            "Solder all ten with the five moves. Inspect each one against the chart (SS-3).",
            "<b>Pass</b>: ten shiny volcanoes, no bridges, solder showing on the top side of every hole."), time="20 min") +
        step("E2", "Five ground pins", subs(
            "Find holes that join a plane: the C1 and C3 round (minus) holes, the J1 holes, the big tail pads. Solder "
            "short wire offcuts into them.",
            "Feel the difference: they take longer. Switch to the 3.2 mm tip and 370 °C.",
            "<b>Pass</b>: full fillets, top-side solder showing, no lumpy (cold) joints."), time="20 min") +
        step("E3", "Fix three faults on purpose", subs(
            "Bridge two neighbouring pins with a blob of solder. Clear it with flux and a dragged tip.",
            "Make one joint with far too much solder. Wick it back to a good fillet.",
            "Remove a soldered pin completely using wick, so the hole is clear and you can see through it.",
            "<b>Pass</b>: all three fixed without lifting a pad."), time="30 min") +
        step("E4", "A wire into a pad", subs(
            "Strip 4 mm of 22 AWG wire, twist and thinly tin the end. Push it from the top into a small tail-pad hole "
            "until the jacket is 0.5-1 mm above the board. Solder it from the bottom.",
            "Repeat with 18 AWG in a big tail pad.",
            "<b>Pass</b>: the jacket did not melt into the joint, the joint is a full volcano, the wire does not move "
            "when pulled."), time="20 min") +
        step("E5", "A TO-263 tab (if you can spare one)", subs(
            "If you have a spare TO-263 part (or an old one), practise the U1 method (AS-6) on the spare board's U1 "
            "footprint.",
            "If you do not, read AS-6 twice before you start it."), time="30 min") +
        hint("Practice joints do not need to be pretty, they need to be understood. When one goes wrong, look at it "
             "and say out loud what went wrong. That is the lesson.")))

    # ================================================================ CR
    d.page("CR", "Lesson 5: the terminal", (
        '<h2>LESSON 5: HOW A CRIMP WORKS</h2>'
        '<p>The tail plugs do not use solder. Each wire gets a small metal <b>terminal</b> squeezed onto it (a '
        '<b>crimp</b>). Done right, the metal wings are pressed into the copper so hard that the joint is gas-tight, '
        'stronger than the wire, and immune to vibration. This is how every wire in the truck is made.</p>'
        + F(IC.fig_terminal_anatomy(), fid="JKB-CR-01") +
        '<p>There are two sizes. The <b>small</b> terminal (TE 173716-1) takes 22 AWG wire. The <b>big</b> one '
        '(TE 173631-6) takes 18 AWG and goes in the big cavities that carry power, ground, and the valve currents.</p>'
        + F(IC.fig_strip(), fid="JKB-CR-02") +
        notice("Never put solder on the crimp end of a wire. Solder makes the strands stiff and the crimp loose; the wire "
               "then breaks right behind the terminal from vibration.")))

    d.page("CR", "Lesson 6: crimp and inspect", (
        '<h2>LESSON 6: MAKE A CRIMP</h2>'
        + F(IC.fig_crimp_steps(), fid="JKB-CR-03") +
        step(1, "Pick the nest", subs(
            "An open-barrel crimper has several nests (shaped slots). Use the smallest one that the conductor wings "
            "fit into without touching the sides.",
            "Some crimpers do conductor and insulation wings in one squeeze, some in two nests. Follow the tool's own "
            "instructions.")) +
        step(2, "Crimp", subs(
            "Put the terminal in the nest, wings up, contact box out of the tool.",
            "Push the stripped wire in until the jacket touches the back of the conductor wings.",
            "Squeeze firmly and fully until the ratchet releases (or the jaws close).")) +
        '<h3>INSPECT EVERY CRIMP</h3>'
        + F(IC.fig_crimp_inspect(), fid="JKB-CR-04")))

    d.page("CR", "Lesson 7: test, load and remove", (
        two(F(IC.fig_pull(), fid="JKB-CR-05"),
            '<h2>LESSON 7: PULL, LOAD, REMOVE</h2>'
            '<p>Every crimp gets a pull test before it goes into a plug. A crimp that pulls off on the bench would have '
            'come off in the truck.</p>') +
        F(IC.fig_housing_load(), fid="JKB-CR-06") +
        two(F(IC.fig_extract(), fid="JKB-CR-07"),
            '<h3>PRACTICE</h3>' +
            step("E6", "Ten good crimps", subs(
                "Strip, crimp and inspect 10 small and 5 big practice terminals.",
                "Pull-test each one.",
                "<b>Pass</b>: 10 + 5 in a row that pass inspection and pull."), time="40 min") +
            step("E7", "Load and unload", subs(
                "Load three crimped practice wires into a corner of a tail housing until they click.",
                "Tug back: none moves.",
                "Remove all three with the pick. Throw those terminals away (a removed terminal's lance is "
                "weakened)."), time="15 min")) +
        notice("Some housings have a separate locking bar or slide (often on the side or the front). Leave it in its "
               "open position until every terminal is in, then push it home. It will not close if any terminal is "
               "only half in: that is its job.")))

    # ================================================================ AS
    d.page("AS", "Before you start", (
        '<h2>ASSEMBLY: GROUND RULES</h2>'
        + boxes("<b>One step at a time.</b> Only the current step's parts on the bench.",
                "<b>Check, place, check, solder one pin, check, solder the rest.</b> Most mistakes are caught between "
                "the first pin and the second.",
                "<b>Fit, flip, solder.</b> Parts go in from the top (component side). Turn the board over in the "
                "holder and solder from the bottom.",
                "<b>Hold parts down</b> while the board is upside down: masking tape, a rubber band, blu-tack, or a "
                "piece of foam under the board in the holder.",
                "<b>Inspect at the end of each step</b> with a magnifier, against SS-3.",
                "<b>Never power the board</b> except at a CHECKPOINT, the way it says.",
                "<b>Stop at the end of a step</b>, not in the middle, when you need a break.") +
        '<h3>HOW TO HOLD A PART FLAT FOR THE FIRST PIN</h3>'
        '<p>Put the part in. Turn the board over onto a flat piece of foam or a folded cloth so the part is pressed into '
        'the board by the board\'s own weight. Solder <b>one</b> pin at one end. Pick the board up and look along it: '
        'is the part flat and straight? If not, press it with a finger (it gets hot: use a folded cloth) while you '
        'reheat that one pin. When it is right, solder the pin at the far end, check again, then do the rest.</p>'
        + spec([["Small headers, relays, Nucleo", "flat on the board, no gap you can see"],
                ["TO-220 (Q4, Q5, Q7)", "upright, plastic body 2-4 mm above the board, square to it"],
                ["Electrolytics (C1, C3)", "flat on the board"],
                ["J1", "flat on the board, front face in line with the board edge"]],
               head=["PART", "STANDARD"]) +
        '<h3>RECORD AS YOU GO</h3>'
        '<p>The Build Record at the back (AP section) has a tick box for every step and a space for every measured '
        'value. Fill it in as you go. If something is wrong later, the record says where to look.</p>'))

    # ---- STEP A
    d.page("AS", "Step A: small headers J10, J7, J8, J9", (
        '<h2>STEP A: SMALL HEADERS</h2><span class="time">45 min</span>'
        + F(board.view("top", new=["J10", "J7", "J8", "J9"], callouts=[
            ("J10", "J10 UPDI 1x3 (no orientation)", "left"), ("J7", "J7 AUX 2x6", "right"),
            ("J8", "J8 2x2", "right"), ("J9", "J9 RUN 2x1", "right")]), fid="JKB-AS-01") +
        two(step(1, "Fit J10", subs(
                "Push the short ends of the 1x3 header into J10's three holes from the top. The long pins point up.",
                "Turn over, tape it, solder the middle pin. Check it stands straight up. Solder the other two.")) +
            step(2, "Fit J7, J8, J9 (Micro-Fit)", subs(
                "Each header has two small plastic pegs on its base. They only go into the board's two peg holes one "
                "way round: line the pegs up, push the header down until the base is flat.",
                "Solder one end pin, check it is flat, solder the far end pin, then the rest.",
                "Do not solder the pegs (they are plastic).")),
            F(IP.fig_microfit_orient(), fid="JKB-AS-02")) +
        hint("This is your warm-up: easy pins, no polarity to get wrong, no ground planes. Take your time and compare "
             "every joint with SS-3.")))

    d.page("AS", "Step A: solder side and inspection", (
        F(board.view("bottom", new=["J10", "J7", "J8", "J9"], callouts=[
            ("J10", "J10 (3 pins)", "right"), ("J7", "J7 (12 pins)", "left"), ("J8", "J8 (4)", "left"),
            ("J9", "J9 (2)", "left")]), fid="JKB-AS-03") +
        step(3, "Inspect", subs(
            "21 joints: J10 3, J7 12, J8 4, J9 2. Each is a full shiny volcano.",
            "No bridge between neighbouring pins (they are close on the Micro-Fit headers: look between every pair).",
            "From the top: every header is flat, with its pegs fully in.")) +
        '<div class="boxed"><span class="check"></span> STEP A complete. Record it in the Build Record.</div>'))

    # ---- STEP B
    d.page("AS", "Step B: J1 harness header", (
        '<h2>STEP B: J1 HARNESS HEADER</h2><span class="time">1.5 h</span>'
        '<p>J1 is the same 64-way header the stock ECU uses: the truck\'s E5, E6 and E8 plugs click into it. It takes the '
        'most strain of any part, so it must sit perfectly flat and square, with every pin fully soldered.</p>'
        + F(board.view("top", new=["J1"], done=DONE_A, callouts=[("J1", "J1 TE 176122-6", "left")]), fid="JKB-AS-04") +
        F(IP.fig_j1_seat(), fid="JKB-AS-05")))

    d.page("AS", "Step B: fit and solder J1", (
        step(1, "Dry fit", subs(
            "Without solder, push J1 into the board from the top: the locating pegs go into the four big holes and all "
            "64 pins into their holes. Press it home evenly. It is a firm push, not a hammer job.",
            "Look under the body at both ends and in the middle: no gap. Look along the harness edge: the front face is "
            "in line with the board edge.",
            "If a pin will not go in, take the header out and look: a bent pin can be straightened gently with "
            "tweezers. Never force it.")) +
        step(2, "Tack two end pins", subs(
            "Turn the board over in the holder (support the header from underneath so it cannot drop).",
            "With the 3.2 mm tip at 370 °C, solder one pin at the far left end of the rear row, then one at the far "
            "right end.",
            "Turn the board back over and check flat and square again. To adjust, reheat one tack and press.")) +
        step(3, "Solder all 64 pins", subs(
            "Work along one row, then the other. Use 1.0 mm solder.",
            "Ground and power pins (E5-13, E5-14, E5-26, E8-12 and some others) are joined to the planes and are slow. "
            "Give them up to 8 seconds; the solder must show around the pin on the top side.",
            "After every 10 pins, stop and let the header cool for a minute: the plastic is tough but not "
            "unlimited.")) +
        F(board.view("bottom", new=["J1"], done=DONE_A, callouts=[("J1", "J1: 64 pins, two rows", "left")],
                     crop=(36, 10, 164, 34), scale=1.35, margin=(40, 16, 20, 6)), fid="JKB-AS-06") +
        step(4, "Inspect", subs(
            "64 joints, each a full volcano. Look between every pair: no bridges.",
            "From the top, at the back of the header: you can see solder around each pin where it enters the board.",
            "Header flat, square, firm.")) +
        notice("Do not trim J1's pins and do not clean flux off yet: it is easier to clean the whole board once at "
               "STEP I.")))

    # ---- STEP C
    d.page("AS", "Step C: U1 regulator", (
        '<h2>STEP C: POWER SUPPLY: U1</h2><span class="time">1 h</span>'
        '<p>U1 turns 12 V into the 5 V that runs the board. It is the only flat (surface-mount) part you fit. Its '
        'metal tab is soldered to a big copper pad that is also ground, so it takes real heat. Read this page twice '
        'before you start.</p>'
        + F(ISO.fig_to263_full(), fid="JKB-AS-07") +
        step(1, "Prepare", subs(
            "Look at the pads: JLCPCB may have left a thin coat of solder on them. That is fine and helps.",
            "Flux all five pads generously.",
            "Check the part: five thin leads, 1 to 5 from the top as drawn. Lead 3 and the metal tab are both pin 3 (ground).")) +
        step(2, "Place and tack", subs(
            "Set U1 on its footprint, tab over the big pad, leads on the five small pads (lead 1 at the top, as drawn).",
            "Hold it down with tweezers. Solder lead 1 only. Check all five leads sit in the middle of their pads. "
            "If not, reheat lead 1 and nudge it.",
            "Solder leads 2, 3, 4, 5. Lead 3 is on ground: give it an extra second.")) +
        step(3, "Solder the tab", subs(
            "3.2 mm tip, 380-400 °C. Lay the flat of the tip on the exposed tab pad, touching the tab edge.",
            "Feed 1.0 mm solder into the corner. At first it just sits there; after 5-10 s it suddenly runs under the "
            "tab. Keep feeding a little until a smooth fillet runs along the whole tab edge.",
            "If nothing has happened after 20 s, stop, let it cool for a minute, add flux and try again. Or use hot "
            "air (see C in the drawing).")) +
        caution("Do not hold the iron on U1 for more than 20 s at a time. Let it cool to warm (about a minute) between "
                "tries. The chip survives a few tries; it does not survive a minute of non-stop heat.")))

    d.page("AS", "Step C: C1 and C3 capacitors", (
        '<h2>STEP C (CONTINUED): C1 AND C3</h2>'
        + two(F(IP.fig_cap_polarity(), fid="JKB-AS-08"),
              '<p>These are <b>electrolytic</b> capacitors: small tanks that smooth the power. They have a plus and a minus '
              'leg and must go in the right way round.</p>'
              + caution("An electrolytic fitted backwards can bulge, leak or pop when powered. Check twice: long lead "
                        "and the board's '+' on the same side; stripe on the shaded half.")) +
        F(board.view("top", new=["U1", "C1", "C3"], done=DONE_B, callouts=[
            ("U1", "U1 LM2592HVS-5.0", "right"), ("C1", "C1 47 µF 63 V (printed 100u 63V)", "right"),
            ("C3", "C3 220 µF 25 V (printed 220u 16V)", "right")]), fid="JKB-AS-09") +
        step(4, "Fit C1 and C3", subs(
            "C1 is 47 µF 63 V; C3 is 220 µF 25 V. Read the can: do not swap them.",
            "Long lead (+) into the square pad. The stripe faces the shaded half of the circle.",
            "Push them down flat, bend the leads out slightly underneath to hold them, solder, trim to 1-1.5 mm.",
            "The minus pads join the ground plane: use the 3.2 mm tip and give them time.")) +
        step(5, "Inspect", subs(
            "U1: five leads soldered, smooth fillet along the tab edge, part flat. C1, C3: right way round, flat, full "
            "fillets, leads trimmed.")) +
        '<div class="boxed"><span class="check"></span> STEP C complete. Go to CHECKPOINT 1 on the next page. Do not fit '
        'anything else first.</div>'))

    # ---- CHECKPOINT 1
    d.page("AS", "Checkpoint 1: first power-up", (
        '<h2>CHECKPOINT 1: FIRST POWER-UP</h2><span class="time">30 min</span>'
        '<p>The board now has its 5 V supply and nothing else you fitted can draw power. This is the safest moment to '
        'find a short.</p>'
        + F(IB.fig_meter(), fid="JKB-AS-10") +
        step(1, "Resistance checks, power OFF", spec([
            ["VIN to ground", "C1 square pad (+) to C1 round pad", "climbs, ends above 1 kΩ"],
            ["5 V to ground", "C3 square pad (+) to C3 round pad", "above 200 Ω"],
            ["3.3 V to ground", "J10 pin 1 (square) to J10 pin 3", "above 200 Ω"],
        ], head=["CHECK", "PROBES (on the solder side)", "STANDARD"]) + notice("Under 10 Ω anywhere: stop. TS-1.")) +
        step(2, "Make the bench power lead", subs(
            "Take two spare <b>big</b> terminals (173631-6). Crimp one onto 30 cm of red 18 AWG, one onto black. Pull-test.",
            "Put a crocodile clip or the supply's own plug on the other ends.",
            "Push the red terminal onto J1's E8-12 tab (+B) and the black onto E5-13 (E01 ground), from outside the "
            "board edge (next page).",
            "<b>Before any power:</b> meter on beep, red terminal to tail pad E8-12, black terminal to tail pad E5-13 "
            "(AS-18 shows the pad numbers). Both beep. If not, you are on the wrong tab.")) +
        step(3, "Power up", subs(
            "Supply OFF. Set 12.0 V and the current limit to <b>0.10 A</b>. Connect the leads.",
            "Switch on. Watch the current display, not the board.",
            "The green LED D9 lights.",
            "Current reading: <b>under 40 mA</b>. If the supply hits its 0.10 A limit (its CC light comes on, or the "
            "voltage collapses), switch off at once: TS-1.",
            "Meter on V⎓: black on C3 round pad, red on C3 square pad: <b>4.85 to 5.15 V</b>.",
            "After a minute, touch U1 and C1 with a fingertip: warm at most. Switch off.")) +
        '<p class="small">Write the current and the 5 V reading in the Build Record.</p>'))

    d.page("AS", "Checkpoint 1: the bench power lead", (
        F(IB.fig_bench_power(), fid="JKB-AS-11") +
        hint("Mark the two J1 tabs with a dot of paint pen on the header face. You will use them at every checkpoint.") +
        notice("The terminals are only pushed on, not locked. Do not pull the board around by the leads, and do not "
               "leave them on when you are soldering.")))

    # ---- STEP D
    d.page("AS", "Step D: Q4, Q5, Q7 valve drivers", (
        '<h2>STEP D: VALVE DRIVER TRANSISTORS</h2><span class="time">30 min</span>'
        '<p>Q4 and Q7 switch the spill valve and the timing valve to ground when this board drives them. Q5 lets the '
        'spill valve current circulate between pulses. They stand upright with no heatsink: each valve pulse is a few '
        'thousandths of a second.</p>'
        + F(IP.fig_to220_orient(), fid="JKB-AS-12") +
        F(board.view("top", new=["Q4", "Q5", "Q7"], done=DONE_C, callouts=[
            ("Q4", "Q4 IRL540N (SPV)", "right"), ("Q5", "Q5 IRF9540N (P-channel)", "right"),
            ("Q7", "Q7 IRL540N (TCV)", "right")], crop=(100, 20, 200, 100), scale=1.6,
                     margin=(14, 16, 64, 6)), width="80%", fid="JKB-AS-13", center=True) +
        step(1, "Fit and solder", subs(
            "Read the print on each part. IRL540N goes in Q4 and Q7. IRF9540N goes in Q5 only.",
            "Metal tab toward the relays (the hatched band on the board). Square pad = pin 1 = G.",
            "Push the legs in until the body is 2-4 mm above the board (the legs widen there and stop it). Keep it "
            "square to the board.",
            "Solder the middle leg first, check it is upright, then the outer two. Trim the leads.")) +
        step(2, "Inspect", subs("Nine joints. Each part upright, tab toward the relays, Q5 in the middle."))))

    # ---- STEP E
    d.page("AS", "Step E: K1, K2 relays", (
        '<h2>STEP E: THE RELAYS</h2><span class="time">30 min</span>'
        + two(F(IP.fig_relay_orient(), fid="JKB-AS-14"),
              '<p>K1 switches the spill valve, K2 the timing valve. At rest (no power), each connects the valve to the '
              'stock ECU. These two parts are the heart of the "never stall" design: their joints must be perfect.</p>'
              + step(1, "Fit", subs(
                  "Line the pins up with the holes: the two coil pins at the harness-edge end. Lower it straight in.",
                  "It sits flat on the board. If it will not drop in, it is the wrong way round.")) +
              step(2, "Solder", subs(
                  "Turn over (support the relays), solder two diagonal corner pins, check flat, then all eight.",
                  "The contact pins carry valve current and some join planes: give them full fillets.")) +
              step(3, "Inspect", subs("16 joints, both relays flat, no bridges between the paired pins."))) +
        F(board.view("top", new=["K1", "K2"], done=DONE_D, callouts=[
            ("K1", "K1 G2RL-2 (SPV)", "right"), ("K2", "K2 G2RL-2 (TCV)", "right")]), fid="JKB-AS-15")))

    # ---- CHECKPOINT 2
    d.page("AS", "Checkpoint 2: the stock path", (
        '<h2>CHECKPOINT 2: THE STOCK PATH</h2><span class="time">20 min</span>'
        '<p>This checkpoint proves the most important fact about the board: with no power, the valves are connected to '
        'the stock ECU and not to this board.</p>'
        + step(1, "Power OFF: continuity checks", spec([
            ["J1 E5-11 tab (SPV, harness)", "tail pad E5-11", "BEEP", "through shunt R68 and K1's NC contact"],
            ["J1 E5-12 tab (TCV, harness)", "tail pad E5-12", "BEEP", "through K2's NC contact"],
            ["tail pad E5-11", "Q4 middle leg (drain)", "no beep", "our driver is NOT connected at rest"],
            ["tail pad E5-12", "Q7 middle leg (drain)", "no beep", "our driver is NOT connected at rest"],
            ["J1 E5-10 tab", "tail pad E5-10", "BEEP", "an ordinary pass-through pin, for comparison"],
        ], head=["PROBE 1", "PROBE 2", "STANDARD", "WHY"])) +
        hint("To reach a J1 tab from outside, touch the probe tip to the metal tab inside the header, or push a spare "
             "terminal on and clip to it. The tail pads are still bare at this point, which makes them easy to probe.") +
        step(2, "Power ON at 0.10 A", subs(
            "Same as CHECKPOINT 1. Current still under 40 mA, 5 V still correct.",
            "The relays stay silent: no click. They have no way to be powered yet (no Nucleo, no RUN lead).")) +
        notice("If E5-11 or E5-12 does not beep in check 1, do not continue. Reflow the relay pins and R68 and check "
               "again (TS-2). Every later step depends on this.") +
        '<div class="boxed"><span class="check"></span> CHECKPOINT 2 passed. Record it.</div>'))

    # ---- STEP F
    d.page("AS", "Step F: Nucleo, test it before it is permanent", (
        '<h2>STEP F: THE NUCLEO (ENGINE COMPUTER)</h2><span class="time">2 h</span>'
        '<p>The Nucleo is soldered flat onto this board by its two long rows of pins (the <b>morpho</b> headers). 140 '
        'joints, and once done it does not come off. So first prove the Nucleo works while it is still loose.</p>'
        + step(1, "Test the Nucleo on USB, alone", subs(
            "Leave its jumpers as delivered (JP2 on 1-2, STLK). Plug its ST-LINK USB port (the one on the narrow "
            "end) into your computer.",
            "Its power LED lights and a USB drive appears (named NOD_H753ZI or similar).",
            "Flash the firmware now (TT-1, step 1). The upload ends with no errors.",
            "Unplug.")) +
        step(2, "Move JP2 to E5V", F(IP.fig_jp2(), width="62%", fid="JKB-AS-16") + subs(
            "Pull the jumper off pins 1-2 (STLK) and push it onto 5-6 (E5V). The Nucleo now takes its 5 V from this "
            "board.")) +
        notice("From now on, power the board from 12 V <b>before</b> plugging in USB, and unplug USB before switching "
               "12 V off. That is the order ST gives for E5V power (user manual UM2407).") +
        step(3, "Insulate the area under it", subs(
            "Nothing on this board sits under the Nucleo, but the board has bare vias (small plated holes). Lay "
            "Kapton tape over the whole area inside the Nucleo's outline (hatched in the drawing on the next page), "
            "stopping 2 mm short of the two rows of holes.",
            "Smooth it down: no bubbles, no tape over any hole."))))

    d.page("AS", "Step F: fit and solder the Nucleo", (
        F(board.view("top", new=["U2"], done=DONE_E, callouts=[("U2", "U2 NUCLEO-H753ZI\nST-LINK USB at the LEFT edge", "left")]),
          fid="JKB-AS-17", width="86%", center=True) +
        F(IP.fig_nucleo_seat(), fid="JKB-AS-18") +
        step(4, "Dry fit", subs(
            "Component side up, ST-LINK USB at the board's left edge. Lower the Nucleo so the pins under its two long "
            "headers go into the two rows of 70 holes each. Press it down evenly until it sits flat on the tape.",
            "Turn the board over and look: every pin pokes through at least 0.5 mm. Count the ends at each row: 70.")) +
        caution("If the pins do not come through, STOP. Do not solder and do not force it. Take a photo of the gap and "
                "check docs/ecu-revb/README.md [VERIFY] item 8: longer stacking headers may be needed.") +
        step(5, "Solder", subs(
            "2.4 mm tip, 340 °C, 0.8 mm solder. Solder the four corner pins (1 to 4 in the drawing).",
            "Check the Nucleo is still flat everywhere. Reheat a corner to adjust.",
            "Solder every other pin along each row, then come back for the gaps. Ground pins are slow: give them time.",
            "Do not trim these pins.")) +
        step(6, "Inspect", subs(
            "140 joints. Look between every pair with a magnifier: these rows are 2.54 mm apart, bridges are easy to "
            "make and easy to miss."))))

    d.page("AS", "Checkpoint 3: power with the Nucleo", (
        '<h2>CHECKPOINT 3: FULL POWER</h2><span class="time">15 min</span>'
        + F(board.view("bottom", new=["U2"], done=DONE_E, callouts=[("U2", "U2: 2 rows of 70", "left")]),
            fid="JKB-AS-19") +
        step(1, "Resistance checks, power OFF", subs(
            "Repeat the three checks of CHECKPOINT 1. 5 V to ground now reads lower (the Nucleo is on it): above 50 Ω "
            "is fine. 3.3 V to ground: above 50 Ω.")) +
        step(2, "Power ON", subs(
            "Set the current limit to <b>0.30 A</b>. 12.0 V. Switch on.",
            "Green D9 lights. The Nucleo's power LED lights.",
            "Current: <b>about 60 to 200 mA</b>. Write it down.",
            "5 V at C3: 4.85-5.15 V. 3.3 V at J10 pin 1 (black on J10 pin 3): 3.2-3.4 V.",
            "The yellow LED D19 may be on, off or blinking: the ATtiny is not programmed yet.",
            "No relay click. Switch off.")) +
        '<div class="boxed"><span class="check"></span> CHECKPOINT 3 passed. The electronics are done. Now the '
        'wiring.</div>'))

    # ---- STEP G: tails
    d.page("AS", "Step G: tails, plan and cut", (
        '<h2>STEP G: THE THREE TAILS</h2><span class="time">4-6 h</span>'
        '<p>The tails are 64 short wires that carry every signal from this board to the stock ECU. One end of each wire '
        'is soldered into a tail pad, the other is crimped and clicked into a plug that fits the stock ECU exactly like '
        'the truck\'s own plug did. Cavity N of each plug goes to tail pad N of the same name. No exceptions, no '
        'skipped cavities: fill all 64, even the ones the truck does not use.</p>'
        + F(IC.fig_tail_route(), fid="JKB-AS-20") +
        step(1, "Cut and strip", F(IC.fig_wire_prep(), fid="JKB-AS-21") + grid([
            ["E8 (J4)", "22", "6: cavities 1, 2, 11, 12, 13, 22", "16", "174515-6"],
            ["E6 (J3)", "16", "none", "16", "174514-6"],
            ["E5 (J2)", "26", "10: cavities 1, 2, 11, 12, 13, 14, 15, 24, 25, 26", "16", "174516-6"],
            ["TOTAL", "64", "16 big (18 AWG)", "48 small (22 AWG)", ""],
        ], ["PLUG", "WIRES", "BIG (18 AWG, 173631-6)", "SMALL (22 AWG, 173716-1)", "HOUSING"], cls="tight")) +
        notice("Set the length before you cut. It depends on where the tray sits next to the stock ECU, and that "
               "is chosen in the truck. With the glovebox out, hold the tray where it will mount and measure from its "
               "lid slots to the stock ECU's plug face along the path the tails will take: that is <b>L</b>. Cut every "
               "wire to <b>L + 80 mm</b> (pad and lid 25 mm, plug body 25 mm, slack 30 mm), and never shorter than "
               "150 mm. All 64 the same length. If you would rather not measure, 250 mm suits any spot within about "
               "17 cm of the ECU; the extra just bundles up.") +
        step(2, "Crimp one end of each wire", subs(
            "Work one plug at a time. Crimp the right size terminal on one end of each wire, inspect it (CR-2) and "
            "pull-test it. Lay them out in order.",
            "Strip 4 mm on the other end and tin it thinly (CR-1, B)."))))

    d.page("AS", "Step G: where cavity 1 is", (
        '<h2>STEP G (CONTINUED): FIND CAVITY 1</h2>'
        '<p>Toyota numbers every harness plug the same way: hold it with the <b>lock on top</b> and look at the '
        '<b>mating face</b>; cavity 1 is at the upper left, the top row counts left to right, and the second row '
        'carries on below (EWD269F page 5, and the plug drawings on page 210). Your new plugs are the same parts the '
        'truck uses, so the same rule holds. From the <b>wire side</b>, where you load terminals, everything is turned '
        'over: cavity 1 is at the upper <b>right</b>.</p>'
        + F(IC.fig_housing_faces(), fid="JKB-AS-22") +
        '<p class="small">Two independent facts agree with this drawing. The board\'s J1 pads put the wide (big-pin) '
        'columns at pins 1, 2 and 11 of E8 and 1, 2, 11, 12, 13 of E5, exactly where Toyota\'s wiring diagram puts the '
        'power and ground wires. And TE\'s 3D model of the plug puts its lock on that same top row. Because E5 and E8 '
        'have two big columns at one end and one or three at the other, the plugs can only be read one way.</p>'
        + F(IC.fig_cavity_test(), fid="JKB-AS-23", width="78%", center=True) +
        step(3, "Quick check, one plug at a time", subs(
            "Load ONE crimped wire into cavity <b>1</b>, using view B. It clicks.",
            "Click the plug onto its place on J1 (E8 plug on the E8 part, and so on), board unpowered.",
            "Meter on beep: the wire's free end to the bare tail pad 1 of that plug. It beeps. This checks your "
            "hands, not the drawing: it catches a plug held upside down before 21 more wires go in.",
            "Unplug, and carry on loading from that wire."))))

    d.page("AS", "Step G: load and solder, one wire at a time", (
        F(board.tail_map("top"), fid="JKB-AS-24") +
        two(step(4, "Load and solder in pairs", subs(
                "Take the next wire. Click it into cavity N of the plug (tug test).",
                "Push its free end into tail pad N from the TOP of the board, until the jacket is 0.5-1 mm above the "
                "board.",
                "Turn over and solder it (2.4 mm tip for 22 AWG, 3.2 mm for 18 AWG). Then the next wire.",
                "Work along row 1 of a plug, then row 2. Finish one plug before starting the next: E8, then E6, "
                "then E5.")) +
            step(5, "Close the lock", subs(
                "When a plug is full, push its locking bar home (if it has one). Every terminal is checked by it."))
            , F(IC.fig_tail_solder(), fid="JKB-AS-25")) +
        notice("Big cavities take big terminals on 18 AWG wire, and big tail pads take the same wire. If a wire of the "
               "wrong size turns up in a pad, the mapping has slipped: stop and check the last few wires.") +
        hint("Leave the wires a little loose between board and plug while you work; you will dress and sleeve them at "
             "the end.")))

    d.page("AS", "Step G: dress the tails", (
        '<h2>STEP G (CONTINUED): DRESS, SLEEVE, LABEL</h2>'
        + step(6, "Clean the tail joints", subs(
            "Brush the tail joints on the solder side with IPA. Let it dry.",
            "Trim any strand ends sticking out of a fillet longer than 1.5 mm.")) +
        step(7, "Sleeve each tail", subs(
            "Slide 10-13 mm braided sleeve over each plug's wires, from the plug end to about 15 mm from the board.",
            "Fix both ends of each sleeve with heat-shrink. Keep the heat gun away from the board and the plug.",
            "The three bundles leave the board straight up, through the lid slots, then turn toward the stock ECU.")) +
        step(8, "Label", subs(
            "Put a heat-shrink label on each sleeve near the plug: E5, E6, E8.",
            "On the E5 tail, add a second label near the board on the bundle: SPV E5-11, TCV E5-12.")) +
        caution("Never pull a tail by its wires. Hold the plug by its body when you plug or unplug it, and never let "
                "the board hang from the tails.") +
        '<div class="boxed"><span class="check"></span> STEP G complete. Go to CHECKPOINT 4.</div>'))

    d.page("AS", "Checkpoint 4: all 64 pins", (
        '<h2>CHECKPOINT 4: EVERY CAVITY REACHES ITS PIN</h2><span class="time">1 h</span>'
        + F(board.tail_map("bottom"), fid="JKB-AS-26") +
        step(1, "Continuity, cavity by cavity", subs(
            "Board unpowered, plugs not plugged in anywhere.",
            "Meter on beep. One probe on tail pad N's solder joint (bottom view above), the other pushed gently into "
            "cavity N from the plug's mating face (a thin probe tip or a sewing needle held to the probe).",
            "Every one of the 64 beeps. Tick them off in the Build Record pin table.")) +
        step(2, "No neighbour shorts", subs(
            "Probe each cavity against the cavity next to it, in both rows. No beep.",
            "<b>Expected beeps (correct):</b> E5-13, E5-14 and E5-26 are all ground and beep to each other.",
            "SPV and TCV (E5-11, E5-12) must not beep to each other or to anything else.")) +
        step(3, "Power once more", subs(
            "0.30 A limit, 12 V. Current the same as CHECKPOINT 3. No click. Switch off.")) +
        '<div class="boxed"><span class="check"></span> CHECKPOINT 4 passed.</div>'))

    # ---- STEP H
    d.page("AS", "Step H: RUN switch lead", (
        '<h2>STEP H: THE RUN SWITCH LEAD</h2><span class="time">30 min</span>'
        '<p>The RUN switch is your hand on the master switch. It sits in the supply to both relay coils: switch OFF and '
        'nothing anywhere can take the valves away from the stock ECU. It is built now so it can be tested, then '
        '<b>left unplugged</b> for the first installs.</p>'
        + two(F(IB.fig_run_lead(), fid="JKB-AS-27"),
              step(1, "Build it", subs(
                  "Two 22 AWG wires, long enough to reach the dash plus 30 cm.",
                  "Crimp a Micro-Fit terminal (43030-0007) on one end of each, as in CR-2. Click them into the 2-way "
                  "plug (43025-0200): it only clicks one way.",
                  "Solder the other ends to the toggle's two terminals and cover each joint with heat-shrink.")) +
              step(2, "Test it", subs(
                  "Meter on beep across the plug's two cavities: beep with the switch ON, silent with it OFF.",
                  "Label the plug RUN. Do not plug it into J9 yet."))) +
        notice("J9 pin 1 is the 12 V feed from the board and pin 2 is VRUN, the supply to the relay coils. If the lead "
               "is cut or unplugged, the result is the same as OFF: stock.")))

    # ---- STEP I
    d.page("AS", "Step I: clean the board", (
        '<h2>STEP I: CLEAN</h2><span class="time">30 min</span>'
        '<p>Flux left on the board is slightly conductive when damp. Most places do not care, but the sensor inputs '
        'use 100 kΩ resistors: a film of flux next to them reads as a small sensor error.</p>'
        + step(1, "Wash", subs(
            "Board unpowered, USB unplugged. Glasses on, window open, no flame or hot iron near.",
            "Pour a little IPA into a small dish. Dip the brush and scrub the solder side, a small area at a time. Pay "
            "extra attention to J1, the tail pads and the Nucleo rows.",
            "On the top side, clean around the input dividers (the rows of small resistors in the middle) and the "
            "relays.",
            "Dab dry with a lint-free cloth. Let it stand 10 minutes.")) +
        notice("Do not soak the relays or pour IPA into them, the Micro-Fit headers or J1. Brush around them.") +
        step(2, "Final look", subs(
            "With a magnifier, look at every joint you made one last time: 3 + 18 (A), 64 (B), 4 + tab + 4 (C), 9 (D), "
            "16 (E), 140 (F), 64 (G).",
            "Look for solder balls and clipped lead ends on the board and under the Nucleo: shake the board gently over "
            "a white sheet."))))

    # ================================================================ TT
    d.page("TT", "Flashing the STM32", (
        '<h2>TT: FLASHING THE TWO CHIPS</h2>'
        '<p>The board has two programmable chips. The STM32 on the Nucleo runs the engine logic. The ATtiny1616 is the '
        'watchdog that can always overrule it. Each gets its own program (firmware). Both are built from the junkr-obd '
        'repository with PlatformIO.</p>'
        + step(1, "Build and flash the STM32", subs(
            "On your computer: install PlatformIO (pip install platformio), clone the junkr-obd repository and open a "
            "terminal in it.",
            "<b>Board loose (STEP F, step 1):</b> plug the Nucleo's USB in and run "
            "<b>pio run -e ecu-b -t upload</b>. It builds and flashes through the on-board ST-LINK.",
            "<b>Board built:</b> 12 V on first (0.30 A limit), then USB, then the same command.",
            "If the upload tool cannot find the ST-LINK, drag .pio/build/ecu-b/firmware.bin onto the Nucleo's USB "
            "drive instead. It flashes and the drive reappears.")) +
        notice("The firmware target is nucleo_h743zi. It runs unchanged on the NUCLEO-H753ZI: same board, the H753 is "
               "an H743 with a crypto block that this firmware does not use.") +
        step(2, "What the firmware does at start", dash(
            "Sets both relay commands OFF and the heartbeat low before anything else.",
            "Starts in shadow mode: it listens to the stock ECU and drives nothing.",
            "Starts a 20 ms watchdog: if it ever hangs, it resets, and reset means relays off.")) +
        hint("The ST-LINK USB also gives a serial console at 115200 baud. In shadow mode it accepts two letters: "
             "T (ask for takeover: the hand-over logic still decides, and on the bench it will refuse) and S (back to "
             "shadow).")))

    d.page("TT", "Flashing the ATtiny watchdog", (
        '<h2>FLASH THE ATTINY OVER UPDI (J10)</h2>'
        + F(IB.fig_updi(), fid="JKB-TT-01") +
        step(1, "Wire the programmer", subs(
            "Use any USB-serial adapter with 3.3 V logic (CH340, CP2102 or FTDI).",
            "Solder a 4.7 kΩ resistor between its TX and RX pins (or wire it on a scrap of board). RX is now the UPDI "
            "line.",
            "Three female jumper wires: UPDI to J10 pin 2, GND to J10 pin 3. Leave J10 pin 1 (3.3 V) unconnected.")) +
        step(2, "Build and flash", subs(
            "Build: <b>pio run -e ecu-safety-b</b>.",
            "Install the flasher once: <b>pip install pymcuprog</b>.",
            "Board on 12 V (0.30 A limit). Check the link: <b>pymcuprog ping -t uart -u PORT -d attiny1616</b>, where "
            "PORT is the adapter (for example /dev/tty.usbserial-1410 on a Mac, COM5 on Windows). It reports a device ID.",
            "Flash: <b>pymcuprog write -t uart -u PORT -d attiny1616 -f .pio/build/ecu-safety-b/firmware.hex --erase "
            "--verify</b>.",
            "Unplug the adapter.")) +
        step(3, "Watch the yellow LED", subs(
            "Power the board (12 V, then USB if you want the console). After a second the yellow LED D19 is steady: "
            "the watchdog sees the STM32's heartbeat.",
            "Blinking means the watchdog has tripped. On the bench, with no engine, the relays stay off either way: "
            "see TS-2 for what to look at.")) +
        notice("Flash the ATtiny again after any change to src/ecu_safety or src/ecu_safety_b. Both chips must run "
               "firmware from the same version of the repository.")))

    d.page("TT", "Bench function check", (
        '<h2>BENCH FUNCTION CHECK</h2><span class="time">20 min</span>'
        '<p>With both chips flashed, this short check proves the safety chain behaves on the bench. Nothing here can '
        'pull in a relay, and that is the point.</p>'
        + step(1, "No RUN lead", subs(
            "J9 empty. 12 V on, USB on. Green and yellow LEDs steady. Current as CHECKPOINT 3.",
            "Send T on the console. The relays stay silent (the hand-over refuses: no engine, no RUN).")) +
        step(2, "RUN lead plugged in, switch OFF", subs(
            "Power off. Plug the RUN lead into J9 (switch OFF). Power on.",
            "Meter V⎓ from ground to J9 pin 2 (back-probe the plug): 0 V.",
            "No click.")) +
        step(3, "RUN switch ON", subs(
            "Flip ON. J9 pin 2 now reads about the supply voltage (a little under 12 V).",
            "Still no click: the STM32 and the ATtiny both say no without a running engine.",
            "Flip OFF. Power off. <b>Unplug the RUN lead from J9 and store it.</b>")) +
        caution("If a relay clicks at any time in this check, something in the safety chain is wrong. Do not take the "
                "board near the truck. See TS-2.") +
        '<h3>WHAT THIS DOES NOT TEST</h3>'
        '<p>The valve drivers, the sensor inputs, the hand-over timing and the stock ECU\'s behaviour with its outputs '
        'disconnected are tested later, with signal generators, dummy loads and a scope, and then in the truck in '
        'shadow mode, in the order given in <b>docs/ecu-revb/FIRMWARE.md</b> and the [VERIFY] list in '
        '<b>docs/ecu-revb/README.md</b>. Those steps decide whether rev B is ever allowed to drive the valves.</p>'))

    # ================================================================ FI
    d.page("FI", "Final inspection", (
        '<h2>FINAL INSPECTION</h2>'
        + grid([
            ["1", "All 17 hand parts fitted, right way round (U1 lead 1, C1/C3 polarity, Q5 = IRF9540N, relays coil end to J1)", "Visual", "<span class='check'></span>"],
            ["2", "Every joint passes SS-3: about 330 joints", "Magnifier", "<span class='check'></span>"],
            ["3", "No solder balls, clippings or tape scraps on or under the board", "Shake, look", "<span class='check'></span>"],
            ["4", "Board clean and dry (STEP I)", "Visual", "<span class='check'></span>"],
            ["5", "JP2 on 5-6 (E5V)", "Visual", "<span class='check'></span>"],
            ["6", "CHECKPOINTS 1-4 passed and recorded", "Build Record", "<span class='check'></span>"],
            ["7", "Stock path: E5-11 and E5-12 beep J1 to tail, power off", "Meter", "<span class='check'></span>"],
            ["8", "Both chips flashed from the same repo version; yellow LED steady", "Console, LED", "<span class='check'></span>"],
            ["9", "Bench function check passed; no relay click at any time", "TT-3", "<span class='check'></span>"],
            ["10", "Tails sleeved and labelled; plugs locked; no wire under strain", "Visual", "<span class='check'></span>"],
            ["11", "RUN lead tested and stored, NOT plugged into J9", "Visual", "<span class='check'></span>"],
        ], ["NO.", "ITEM", "HOW", "OK"]) +
        '<h3>STORE IT</h3>'
        '<p>Until it goes into its tray, keep the board in an anti-static bag in a box, tails coiled loosely beside it, '
        'with this manual and the Build Record.</p>'))

    d.page("FI", "Before it goes near the truck", (
        '<h2>BEFORE THE TRUCK</h2>'
        + caution("The engine must never stall while driving. The board is built so that the stock ECU is in charge "
                  "whenever anything is wrong; these rules make sure that is also true while you are learning how it "
                  "behaves.", word="WARNING") +
        '<h3>RULES FOR THE FIRST INSTALLS</h3>'
        + subs("<b>The stock ECU always stays connected</b>, on the tails. The board never runs the truck without it.",
               "<b>RUN lead unplugged from J9.</b> With J9 empty the relay coils have no supply at all: physically, "
               "nothing can take the valves. This is shadow mode: the board only listens and logs.",
               "<b>Key on, engine off first.</b> The truck must behave exactly as before: dash lamps, glow, no new "
               "check-engine light. Then start and drive normally.",
               "<b>Work through the bench and shadow checks</b> in docs/ecu-revb/FIRMWARE.md and the [VERIFY] list in "
               "docs/ecu-revb/README.md, in order. Plug in the RUN lead only when they say so, parked, engine idling, "
               "with the switch OFF.",
               "<b>Have the way back ready.</b> Unplug the board's J1 from the truck's E5, E6, E8 plugs and the tails "
               "from the stock ECU, plug the truck's plugs back into the stock ECU: the truck is exactly stock again.") +
        '<h3>IF ANYTHING SEEMS WRONG IN THE TRUCK</h3>'
        '<p>RUN switch OFF first (if fitted). Pull over safely. Engine off. Then reconnect the truck stock as above and '
        'look at the log on the bench. Nothing about this board is worth driving on a doubt.</p>'
        '<h3>WHERE THE TRUCK WORK IS DESCRIBED</h3>' + dash(
            "ECU location and plugs: behind the glovebox, passenger (left) side, plugs facing down (EWD269F p.27).",
            "Shadow-mode connection drawing: docs/standalone-ecu/INSTALL.md (same tails, same plugs).",
            "Hand-over logic, fault table and the bench order: docs/ecu-revb/FIRMWARE.md.")))

    # ================================================================ TS
    d.page("TS", "Power and short-circuit problems", (
        '<h2>POWER</h2>'
        + grid([
            ["Rail reads under 10 Ω to ground (PK-3 or a checkpoint)",
             "Solder bridge; part fitted backwards; a JLC part shorted",
             "Look at every joint made since the last good check. Lift one end of the most recent part's joints with "
             "wick until the short goes. Under the Nucleo: shake out clippings."],
            ["Supply hits its current limit at power-up",
             "Short, or C1/C3 or U1 the wrong way, or a diode backwards",
             "Power off at once. Check C1/C3 polarity and U1 orientation. Repeat the resistance checks."],
            ["No green LED, current near 0",
             "Bench lead on the wrong J1 tabs; supply polarity reversed (the board blocks it: no harm)",
             "Beep the leads to tail pads E8-12 and E5-13. Swap if reversed."],
            ["No green LED, current normal-ish, 5 V missing",
             "U1 tab or a U1 lead not soldered; D9 backwards (factory)",
             "Reflow U1. Measure VIN at C1 (+): should be about 11.4 V (12 V minus the input diode)."],
            ["5 V high (over 5.3 V) or wobbling",
             "U1 wrong part; C3 wrong value or not soldered; U1 tab not soldered",
             "Check the U1 marking (LM2592HVS-5.0) and C3. Reflow."],
            ["U1 gets hot within a minute",
             "Short on 5 V; wrong part",
             "Power off. Resistance 5 V to ground; look for bridges on the Nucleo rows."],
            ["3.3 V missing with the Nucleo fitted",
             "JP2 not on 5-6; a Nucleo 5 V or GND pin not soldered",
             "Check JP2. Reflow the Nucleo corner and power pins."],
        ], ["SYMPTOM", "LIKELY CAUSE", "WHAT TO DO"]) +
        '<h2>SOLDERING AND PARTS</h2>'
        + grid([
            ["Pad lifted (copper ring came up)",
             "Too much heat or force",
             "Stop. If the pin still passes through and the pad is attached on one side, solder it gently. If the pad "
             "is gone, solder a short wire from the pin to the next point on the same track or net (find it with the "
             "board drawing) and ask for help before powering."],
            ["Solder will not flow on a pin",
             "Ground pin (planes); dirty tip; flux burnt off",
             "Bigger tip, 370-380 °C, fresh flux, clean and tinned tip, more time."],
            ["Part fitted in the wrong place or wrong way",
             "",
             "Wick every hole until clear (SS-4), then lift the part out. Never pull on soldered pins."],
            ["Hole blocked with solder for a new part",
             "",
             "Heat from one side and wick from the other, or push a stainless needle through while it is molten."],
        ], ["SYMPTOM", "LIKELY CAUSE", "WHAT TO DO"])))

    d.page("TS", "Relays, chips and tails", (
        '<h2>RELAYS AND CHIPS</h2>'
        + grid([
            ["E5-11 or E5-12 does not beep J1 to tail (CHECKPOINT 2)",
             "Relay pin 11, 12 (K1) or 11, 12 (K2) not soldered; R68 joint (factory)",
             "Reflow the relay pins. Beep J1 E5-11 to R68's two ends, then on to K1 pin 11 (COM), then pin 12 (NC)."],
            ["A relay clicks at any time on the bench",
             "Something drives the coil chain: bridge near Q1-Q3, wrong firmware, or a solder bridge on the Nucleo pins",
             "Power off. Unplug J9 (this alone must stop it). Inspect the Nucleo rows near the TAKE pins and Q1-Q3. "
             "Re-flash both chips from the same repo version."],
            ["Upload to the STM32 fails",
             "JP2 on E5V with no 12 V; USB-only power; driver",
             "Power 12 V first, then USB. Or put JP2 back on 1-2 for a loose Nucleo. Use drag-and-drop of firmware.bin."],
            ["pymcuprog ping fails",
             "Board not powered; TX/RX swapped; resistor missing; 5 V adapter",
             "Power the board. Check the resistor between TX and RX, and that RX goes to J10 pin 2, GND to pin 3."],
            ["Yellow LED blinks after flashing",
             "The watchdog tripped: no heartbeat from the STM32",
             "Is the STM32 flashed and running? Re-flash the STM32. Check the Nucleo pins around PE2 (heartbeat)."],
        ], ["SYMPTOM", "LIKELY CAUSE", "WHAT TO DO"]) +
        '<h2>TAILS AND CRIMPS</h2>'
        + grid([
            ["Terminal will not click into the plug", "Upside down; wings not closed; bent terminal",
             "Turn it over. If still no, cut it off and crimp a new one."],
            ["Terminal backs out when tugged", "Lance flattened (it was removed once); not fully in",
             "Remove, cut off, new terminal."],
            ["A cavity does not beep (CHECKPOINT 4)", "Crimp bad; wire in the wrong pad; joint not soldered",
             "Beep the wire end at the board, then at the terminal. Find which half fails."],
            ["Two cavities beep to each other", "Two wires in one pad; bridge between tail pads",
             "Look at the solder side of the tail pads. The ground group E5-13, 14, 26 is expected."],
            ["Plug will not go onto J1 / the ECU", "Locking bar half closed; a terminal not seated; wrong key",
             "Open the bar, push every terminal home, close it. The -6 housings match the truck's key."],
        ], ["SYMPTOM", "LIKELY CAUSE", "WHAT TO DO"])))

    # ================================================================ AP
    rows = pins_rows()
    def ptable(rr):
        return grid([[p, str(n), nm, fn, w, g, t, via, "<span class='check'></span>"] for p, n, nm, fn, w, g, t, via in rr],
                    ["PLUG", "PIN", "NAME", "FUNCTION", "WIRE*", "AWG", "TERMINAL", "VIA", "CP4"], cls="tight")
    d.page("AP", "Tail pin table: E8 and E6", (
        '<h2>APPENDIX A: EVERY TAIL WIRE</h2>'
        '<p class="small">Cavity N of each tail plug goes to tail pad N on the board, and the board joins tail pad N to '
        'J1 pin N of the same plug. Every pin is a straight pass-through except E5-11 and E5-12, which go through the '
        'relays\' NC contacts at rest. <b>*WIRE</b> is the truck\'s own wire colour on the harness side (EWD269F), for '
        'reference: B black, W white, R red, G green, L blue, Y yellow, BR brown, GR grey, LG light green, P pink, '
        'O orange, V violet; X-Y = base colour with a stripe. CP4 = tick at CHECKPOINT 4.</p>'
        + ptable([r for r in rows if r[0] in ("E8", "E6")])))
    d.page("AP", "Tail pin table: E5", ptable([r for r in rows if r[0] == "E5"]) +
           '<p class="small">Unused pins ("(none)", not used in the EWD) still get a wire: the tails are 1:1 so that '
           'nothing can be missed.</p>')

    d.page("AP", "Glossary", (
        '<h2>APPENDIX B: GLOSSARY</h2><div class="cols2 small">' + "".join(
            "<p><b>%s</b> %s</p>" % (a, b) for a, b in [
                ("Barrel (plated hole)", "The copper lining of a through-hole. Solder must fill it."),
                ("Bridge", "Solder that joins two pins that should be separate."),
                ("Chisel tip", "An iron tip with a flat face, for moving heat into a joint."),
                ("Cold joint", "A joint that never got hot enough: dull, lumpy, unreliable."),
                ("COM / NC / NO", "A relay's common contact, the one it touches at rest (normally closed), and the "
                                  "one it touches when powered (normally open)."),
                ("Continuity (beep)", "Meter setting that beeps when two points are connected."),
                ("Crimp", "A terminal squeezed onto a wire so hard it becomes one piece with it."),
                ("Current limit", "The bench supply setting that caps how much current can flow into a mistake."),
                ("E5, E6, E8", "The truck's three ECU plugs (26, 16 and 22 pins)."),
                ("E5V / JP2", "The Nucleo's power selector, set to take 5 V from this board."),
                ("Electrolytic", "A capacitor with a plus and a minus leg."),
                ("Fillet", "The concave cone of solder around a pin."),
                ("Flux", "The cleaner in the solder that lets it wet the metal."),
                ("Housing / plug", "The plastic body that holds the terminals."),
                ("Lance", "The springy tab on a terminal that clicks it into its cavity."),
                ("Micro-Fit", "Molex's 3 mm connector family used for J7, J8, J9."),
                ("Morpho headers", "The Nucleo's two long rows of 70 pins each."),
                ("Nucleo", "ST's board carrying the STM32H753 engine computer and a USB programmer (ST-LINK)."),
                ("Pad", "The copper ring or square a pin is soldered to."),
                ("Plane", "A layer of solid copper inside the board (ground or power). Soaks up heat."),
                ("Relay", "A switch moved by an electromagnet (its coil)."),
                ("RUN switch", "Your dash switch. OFF = the stock ECU always drives."),
                ("Shadow mode", "The board listens to the stock ECU and drives nothing."),
                ("SPV / TCV", "Spill valve (fuel amount) and timing control valve on the pump."),
                ("Tail", "A short wire bundle from this board to a plug on the stock ECU."),
                ("Tinning", "Coating a tip or wire end with a thin layer of solder."),
                ("UPDI", "The one-wire programming port of the ATtiny (J10)."),
                ("Watchdog (ATtiny)", "The small chip that checks the main computer and can always drop the relays."),
                ("Wetting", "Solder flowing and sticking to clean metal."),
                ("Wick", "Copper braid that soaks up molten solder."),
            ]) + '</div>'))

    def rec(items):
        return grid([[a, "<span class='blank'></span>", "<span class='check'></span>"] for a in items],
                    ["ITEM", "VALUE / NOTE", "OK"], cls="tight")
    d.page("AP", "Build record", (
        '<h2>APPENDIX C: BUILD RECORD</h2>'
        '<p class="small">Board serial / note: <span class="blank" style="min-width:60mm"></span> &nbsp; Builder: '
        '<span class="blank" style="min-width:40mm"></span> &nbsp; Started: <span class="blank"></span></p>'
        + two(rec(["PK-3 VIN to ground (Ω)", "PK-3 5 V to ground (Ω)", "PK-3 3.3 V to ground (Ω)",
                   "Practice E1-E7 passed", "STEP A done", "STEP B done", "STEP C done",
                   "CP1 current at 12 V (mA)", "CP1 5 V at C3 (V)", "STEP D done", "STEP E done",
                   "CP2 E5-11 J1-tail beep", "CP2 E5-12 J1-tail beep", "CP2 E5-11 to Q4 drain: no beep",
                   "CP2 E5-12 to Q7 drain: no beep"]),
              rec(["Nucleo flashed while loose", "JP2 on 5-6", "STEP F done", "CP3 current at 12 V (mA)",
                   "CP3 5 V (V)", "CP3 3.3 V (V)", "Cavity 1 marked: E8 / E6 / E5", "STEP G done (64 wires)",
                   "CP4 64 of 64 beep", "CP4 no neighbour shorts", "STEP H RUN lead tested", "STEP I cleaned",
                   "STM32 firmware commit", "ATtiny firmware commit", "TT-3 no click, RUN lead stored"])) +
        '<p class="small">Notes, problems and fixes:</p><div style="border:0.6pt solid #000;height:48mm"></div>'))

    return d
