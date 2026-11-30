"""Where every part goes (board mm, origin top-left, y down).

Board: 200 x 140 mm, 4 layers, the rev A outline and mounting holes so the
rev A tray and lid (with their tail slots) still fit.

    y   0-34   harness header J1 (plugs enter the top edge), tails J2-J4, AUX J7
    y  34-67   input conditioning, supervisor (left), relays (right)
    y  67-139  NUCLEO-H743ZI2 lying flat (left, ST-LINK USB at the left edge);
               drivers and power (right column, x > 148)
"""
W, H = 200.0, 140.0

HX, HY = 159.0, 25.0          # TE 176122-6, as rev A
TAIL_DY = 3.0
TAIL_X0 = {"E8": -109.548, "E6": -72.901, "E5": -45.954}
NX, NY = 42.0, 135.0          # Nucleo pad 1 (CN11-1); rotated 90 deg -> x 8.3..146.6, y 67.8..138.8

ANCHORS = {
    "J1": (HX, HY, 0),
    "J2": (HX + TAIL_X0["E5"], HY + TAIL_DY, 0),
    "J3": (HX + TAIL_X0["E6"], HY + TAIL_DY, 0),
    "J4": (HX + TAIL_X0["E8"], HY + TAIL_DY, 0),
    "J7": (171.0, 6.0, 0),
    "U2": (NX, NY, 90),
}

REGION = {
    "inputs": (2, 33, 147, 67),
    "safety": (2, 33, 147, 67),
    "mcu": (2, 33, 147, 67),
    "relays": (148, 33, 199, 100),
    "drivers": (148, 33, 199, 120),
    "power": (148, 96, 199, 139),
    "aux": (156, 13, 199, 34),
    "connectors": (40, 30, 160, 40),
}

FIXED = {
    "K1": (153.0, 38.0, 0), "K2": (167.0, 38.0, 0),
    "J8": (191.0, 41.0, 90), "J9": (191.0, 56.0, 90),
    "Q4": (153.0, 73.0, 0), "Q5": (165.0, 73.0, 0), "Q7": (177.0, 73.0, 0),
    "U1": (160.0, 124.0, 0), "L1": (176.0, 126.0, 0),
    "U3": (60.0, 52.0, 0), "U5": (120.0, 52.0, 0),
}

HOLES = ((4, 46), (W - 4, H - 4), (4, H - 4), (W - 4, 30))

MOVES = {}
