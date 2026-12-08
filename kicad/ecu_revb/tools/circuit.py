"""Junkr ECU rev B: the relay-backed minimal board, as code.

Single source of truth. gen_sch.py turns it into the KiCad schematic,
gen_pcb.py into the board, gen_fab.py into the fab files.

What rev B is (decided 2026-11-18, "the engine must never stall while driving"):
- The stock ECU stays in the truck for good, on 150 mm tails (J2-J4). Every
  harness pin passes straight through to it, except the two that set fuel and
  timing: the spill valve (SPV, E5-11) and the timing control valve (TCV, E5-12).
- Those two go through relays K1 / K2. Relay off (no power, fault, RUN switch
  off) = the stock ECU drives them. Relay on = this board drives them.
- Coil current needs all three: the dash RUN switch (in series with the coil
  supply), the STM32 (TAKE_FUEL / TAKE_TIME) and the ATtiny supervisor
  (SAFE_OK). The wiring is the AND gate.
- The stock ECU keeps reading every sensor, keeps the gearbox, lamps, glow,
  EGR and the SVR relay, and keeps its outputs loaded, so it is always ready.
- This board only reads (high impedance, the stock ECU supplies VC and the
  sensor pull-ups) and drives SPV + TCV. The engine CPU is a NUCLEO-H743ZI2
  soldered flat on its morpho pins: no fine-pitch parts on the carrier.

Net naming
  <PIN>      a harness signal shared by the harness, the stock ECU tails and us
  H_SPV/H_TCV   harness side (the valve coil)
  SPV_COM    after the SPV current shunt, relay K1 COM
  S_SPV/S_TCV   stock ECU side (relay NC, to the tails)
  O_SPV/O_TCV   our driver side (relay NO)
"""
import collections

from customsyms import NPINS, PAD0, pinout

R = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
C = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"
FP = dict(
    R0805=R, C0805=C,
    R1206="Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder",
    C1206="Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder",
    R2512="Resistor_SMD:R_2512_6332Metric_Pad1.40x3.35mm_HandSolder",
    SOT23="Package_TO_SOT_SMD:SOT-23", SOT235="Package_TO_SOT_SMD:SOT-23-5",
    SMA="Diode_SMD:D_SMA", SMC="Diode_SMD:D_SMC", SOD123="Diode_SMD:D_SOD-123",
    LED="LED_SMD:LED_0805_2012Metric_Pad1.15x1.40mm_HandSolder",
    SOIC8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    SOIC20W="Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm",
    TO220="Package_TO_SOT_THT:TO-220-3_Vertical",
    TO263="Package_TO_SOT_SMD:TO-263-5_TabPin3",
    PTC="Fuse:Fuse_1812_4532Metric_Pad1.30x3.40mm_HandSolder",
    G2RL="Relay_THT:Relay_DPDT_Omron_G2RL-2",
    CP8="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
    CP10="Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
    L1260="Inductor_SMD:L_Bourns_SRR1260",
)

MPN = {  # value -> manufacturer part number
    "NUCLEO-H743ZI2": "NUCLEO-H753ZI",  # H743ZI2 obsolete; same MB1364 board
    "ATtiny1616-SN": "ATTINY1616-SNR",
    "LM2903": "LM2903DR",
    "INA240A1": "INA240A1DR",
    "UCC27517ADBVR": "UCC27517ADBVR",
    "SN65HVD230": "SN65HVD230DR",
    "LM2596HVS-5.0": "LM2592HVS-5.0/NOPB",  # TI makes no LM2596HV; LM2592HV is the 60 V, 2 A, same-pinout part
    "IRL540N": "IRL540NPBF",
    "IRF9540N": "IRF9540NPBF",
    "2N7002": "2N7002", "BSS123": "BSS123",
    "SMCJ33A": "SMCJ33A", "SMCJ58A": "SMCJ58A", "SMCJ70A": "SMCJ70A",
    "SS310": "SS310", "B560C": "B560C-13-F",
    "BAT54S": "BAT54S", "1N4148W": "1N4148W", "BZT52C12": "BZT52C12", "BZT52C24": "BZT52C24",
    "G2RL-2-DC12": "G2RL-2 DC12",
    "33uH": "SRR1260-330M",
    "PTC 1.1A": "1812L110/33MR", "PTC 0.5A": "1812L050/30PR",
    "100u 63V": "EEU-FC1J470", "220u 16V": "EEU-FR1E221",  # 8 mm / 3.5 mm parts that fit CP8 (C1 fitted as 47 uF)
    "0R02 3W": "CRA2512-FZ-R020ELF",
    "TE 176122-6": "176122-6",
    "Micro-Fit 2x6": "43045-1212", "Micro-Fit 2x2": "43045-0412", "Micro-Fit 2x1": "43045-0212",
}

RESERVED = {"U1", "U2", "U5", "J1", "J2", "J3", "J4", "J7", "J8", "J9", "J10", "K1", "K2"}
Part = collections.namedtuple("Part", "ref lib value fp sheet fields")


class Circuit:
    def __init__(self):
        self.parts = []
        self.conns = {}
        self.counts = collections.Counter()
        self.nets = collections.defaultdict(list)
        self.nc = collections.defaultdict(set)
        self.sheet = None

    def part(self, prefix, lib, value, fp, pins=None, ref=None, **fields):
        if ref is None:
            while True:
                self.counts[prefix] += 1
                ref = "%s%d" % (prefix, self.counts[prefix])
                if ref not in self.conns and ref not in RESERVED:
                    break
        f = dict(fields)
        if value in MPN and "MPN" not in f:
            f["MPN"] = MPN[value]
        p = Part(ref, lib, value, FP.get(fp, fp), self.sheet, f)
        self.parts.append(p)
        self.conns[ref] = {}
        if pins:
            self.connect(ref, pins)
        return ref

    def connect(self, ref, pins):
        for pin, net in pins.items():
            pin = str(pin)
            if net is None:
                self.nc[ref].add(pin)
                continue
            self.conns[ref][pin] = net
            self.nets[net].append((ref, pin))

    def R(self, value, a, b, fp="R0805", **kw):
        return self.part("R", "Device:R", value, fp, {1: a, 2: b}, **kw)

    def C(self, value, a, b="GND", fp="C0805", **kw):
        return self.part("C", "Device:C", value, fp, {1: a, 2: b}, **kw)

    def D(self, value, k, a, fp="SOD123", lib="Device:D", **kw):
        return self.part("D", lib, value, fp, {1: k, 2: a}, **kw)

    def LED(self, k, a, color, **kw):
        return self.part("D", "Device:LED", color, "LED", {1: k, 2: a}, **kw)

    def NFET(self, value, g, s, d, fp="SOT23", **kw):
        if fp == "TO220":
            return self.part("Q", "Device:Q_NMOS_GDS", value, fp, {1: g, 2: d, 3: s}, **kw)
        return self.part("Q", "Device:Q_NMOS_GSD", value, fp, {1: g, 2: s, 3: d}, **kw)

    def PFET(self, value, g, s, d, fp="TO220", **kw):
        return self.part("Q", "Device:Q_PMOS_GDS", value, fp, {1: g, 2: d, 3: s}, **kw)

    def clamp(self, net):
        """BAT54S: signal clamped between GND and 3V3."""
        return self.part("D", "Diode:BAT54S", "BAT54S", "SOT23", {1: "GND", 2: "3V3", 3: net})


c = Circuit()
PO = pinout()


def nm(plug, pin):
    n = PO[(plug, pin)]["name"]
    if not n:
        return "%s_%d_NC" % (plug, pin)
    n = {"L": "SHIFT_L", "2": "SHIFT_2", "P": "PATTERN"}.get(n, n)
    if n[-1] in "+-":
        n = n[:-1] + ("P" if n[-1] == "+" else "N")
    return n.replace("/", "").replace("-", "").replace("+", "P")


SWITCHED = {("E5", 11): ("H_SPV", "S_SPV"), ("E5", 12): ("H_TCV", "S_TCV")}


def harness_net(plug, pin):
    if (plug, pin) in SWITCHED:
        return SWITCHED[(plug, pin)][0]
    n = nm(plug, pin)
    return "GND" if n in ("E01", "E02", "E1") else n


def tail_net(plug, pin):
    if (plug, pin) in SWITCHED:
        return SWITCHED[(plug, pin)][1]
    n = nm(plug, pin)
    return "GND" if n in ("E01", "E02", "E1") else n


# ===========================================================================
# Sheet 1: harness header and tails to the stock ECU
# ===========================================================================
c.sheet = "connectors"
hdr = {}
for plug in ("E8", "E6", "E5"):
    for pin in range(1, NPINS[plug] + 1):
        hdr[PAD0[plug] + pin] = harness_net(plug, pin)
c.part("J", "junkr_ecu:TE_176122-6", "TE 176122-6", "junkr_ecu:TE_176122-6_RA", hdr, ref="J1",
       note="harness plugs E5/E6/E8 click in here; Ballenger CONN-100747 also fits")
for k, plug in enumerate(("E5", "E6", "E8")):
    c.part("J", "junkr_ecu:TAILS_" + plug, "Tails %s" % plug, "junkr_ecu:Tails_" + plug,
           {pin: tail_net(plug, pin) for pin in range(1, NPINS[plug] + 1)}, ref="J%d" % (2 + k),
           note="150 mm tails to a new TE plug for the stock ECU (it stays in the truck)")

# ===========================================================================
# Sheet 2: fuel and timing hand-over relays
# ===========================================================================
c.sheet = "relays"
# K1 spill valve. Pole 1 switches the valve, pole 2 gives the stock ECU's output
# the optional dummy load (J8) while we drive. Omron: 11 COM, 12 NC, 14 NO.
c.part("K", "Relay:G2RL-2", "G2RL-2-DC12", "G2RL",
       {"A1": "VRUN", "A2": "K1_N", 11: "SPV_COM", 12: "S_SPV", 14: "O_SPV",
        21: "S_SPV", 22: None, 24: "DUMMY_SPV"}, ref="K1")
c.part("K", "Relay:G2RL-2", "G2RL-2-DC12", "G2RL",
       {"A1": "VRUN", "A2": "K2_N", 11: "H_TCV", 12: "S_TCV", 14: "O_TCV",
        21: "S_TCV", 22: None, 24: "DUMMY_TCV"}, ref="K2")
# Coil clamp: diode + 24 V zener (fast release = short hand-back gap)
for k in ("K1", "K2"):
    c.D("1N4148W", k + "_Z", k + "_N")
    c.D("BZT52C24", k + "_Z", "VRUN", lib="Device:D_Zener")
# The AND gate: RUN switch feeds VRUN; STM32 FET and supervisor FET in series
c.NFET("2N7002", "TAKE_FUEL", "KSAFE", "K1_N")
c.NFET("2N7002", "TAKE_TIME", "KSAFE", "K2_N")
c.NFET("2N7002", "SAFE_OK", "GND", "KSAFE")
c.R("100k", "TAKE_FUEL", "GND")
c.R("100k", "TAKE_TIME", "GND")
c.R("100k", "SAFE_OK", "GND")
c.part("J", "Connector_Generic:Conn_01x02", "Micro-Fit 2x1",
       "Connector_Molex:Molex_Micro-Fit_3.0_43045-0212_2x01_P3.00mm_Vertical",
       {1: "VIN", 2: "VRUN"}, ref="J9", note="dash RUN switch: closed = may take over, open = stock")
c.R("10k", "VRUN", "GND")
# Stock outputs keep a load while we drive, so their edges stay visible
c.R("2k2", "S_SPV", "PB", fp="R1206")
c.R("2k2", "S_TCV", "PB", fp="R1206")
c.part("J", "Connector_Generic:Conn_02x02_Odd_Even", "Micro-Fit 2x2",
       "Connector_Molex:Molex_Micro-Fit_3.0_43045-0412_2x02_P3.00mm_Vertical",
       {1: "DUMMY_SPV", 2: "PB", 3: "DUMMY_TCV", 4: "PB"}, ref="J8",
       note="optional dummy loads for the stock SPV/TCV outputs while we drive; leave empty unless the bench test asks")

# ===========================================================================
# Sheet 3: power
# ===========================================================================
c.sheet = "power"
c.D("SS310", "VIN_RAW", "PB", fp="SMA", lib="Device:D_Schottky")
c.D("SS310", "VIN_RAW", "IGSW", fp="SMA", lib="Device:D_Schottky")
c.part("F", "Device:Polyfuse", "PTC 1.1A", "PTC", {1: "VIN_RAW", 2: "VIN"})
c.D("SMCJ33A", "VIN", "GND", fp="SMC", lib="Device:D_TVS")
c.part("C", "Device:C_Polarized", "100u 63V", "CP8", {1: "VIN", 2: "GND"})
c.C("1u 100V", "VIN", fp="C1206")
c.part("U", "Regulator_Switching:LM2596S-5", "LM2596HVS-5.0", "TO263",
       {1: "VIN", 2: "BUCK_SW", 3: "GND", 4: "V5", 5: "GND"}, ref="U1",
       note="fit LM2592HVS-5.0 (60 V in, 2 A, same pinout): survives the 33 V TVS clamp")
c.D("B560C", "BUCK_SW", "GND", fp="SMC", lib="Device:D_Schottky")
c.part("L", "Device:L", "33uH", "L1260", {1: "BUCK_SW", 2: "V5"})
c.part("C", "Device:C_Polarized", "220u 16V", "CP8", {1: "V5", 2: "GND"})
c.C("100n", "V5")
c.LED("PWR_K", "V5", "green")
c.R("2k2", "PWR_K", "GND")

# ===========================================================================
# Sheet 4: engine CPU (NUCLEO-H743ZI2 on its morpho pins)
# ===========================================================================
c.sheet = "mcu"
MCU_PINS = {
    # timing edges, all on 32-bit TIM2 (one clock)
    "PA15": "NE_DIG",       # TIM2_CH1 pump speed teeth
    "PB3": "TDC_DIG",       # TIM2_CH2 crank TDC (Nucleo SWO line; the ST-LINK only listens)
    "PB10": "SPV_H_DIG",    # TIM2_CH3 the spill valve coil (whoever drives it)
    "PB11": "SPV_S_DIG",    # TIM2_CH4 the stock ECU's spill valve command
    "PD12": "TCV_H_DIG",    # TIM4_CH1
    "PD13": "TCV_S_DIG",    # TIM4_CH2
    "PD14": "SP1_DIG",      # TIM4_CH3 vehicle speed
    # drivers
    "PE9": "SPV_CMD",       # TIM1_CH1
    "PE11": "SPV_REC",      # TIM1_CH2 hold recirculation
    "PC6": "TCV_CMD",       # TIM8_CH1
    "PB2": "ISPV",          # COMP1_INP spill valve current (peak detect)
    "PD3": "TAKE_FUEL", "PD4": "TAKE_TIME",
    # supervisor link
    "PE2": "HB", "PE3": "SAFE_OK", "PE4": "DRV_INH",
    "PD5": "TINY_RX", "PD6": "TINY_TX",          # USART2
    # analog
    "PA0": "PIM_A", "PA4": "VA_A", "PA5": "THW_A", "PA6": "THA_A", "PB1": "THF_A",
    "PC0": "VRP_A", "PF3": "VRT_A", "PF4": "VC_A", "PF5": "E2_A", "PF6": "AUX1_A",
    "PF7": "AUX2_A", "PF8": "VB_A", "PF11": "ISPV", "PF12": "IGSW_A", "PF13": "IDL_A",
    "PF14": "STA_A", "PF9": "STP_A", "PF10": "AC_A", "PA3": "RUN_A",
    # comms
    "PD0": "CAN_RX", "PD1": "CAN_TX",            # FDCAN1
    "PG14": "LOG_TX", "PG9": "LOG_RX",           # USART6 to the AUX logger
}
MCU_AF = {
    "PA15": "TIM2_CH1", "PB3": "TIM2_CH2", "PB10": "TIM2_CH3", "PB11": "TIM2_CH4",
    "PD12": "TIM4_CH1", "PD13": "TIM4_CH2", "PD14": "TIM4_CH3",
    "PE9": "TIM1_CH1", "PE11": "TIM1_CH2", "PC6": "TIM8_CH1", "PB2": "COMP1_INP",
    "PD5": "USART2_TX", "PD6": "USART2_RX", "PD0": "FDCAN1_RX", "PD1": "FDCAN1_TX",
    "PG14": "USART6_TX", "PG9": "USART6_RX",
}
ADC_PINS = ["PA0", "PA4", "PA5", "PA6", "PB1", "PC0", "PF3", "PF4", "PF5", "PF6", "PF7", "PF8",
            "PF11", "PF12", "PF13", "PF14", "PF9", "PF10", "PA3"]
# Pins the NUCLEO-H743ZI2 already uses (UM2407): never on our map
NUCLEO_BUSY = {"PA1", "PA2", "PA7", "PC1", "PC4", "PC5", "PG11", "PG13", "PB13",   # Ethernet RMII
               "PB0", "PE1", "PB14", "PC13",                                       # LEDs, button
               "PD8", "PD9", "PA13", "PA14",                                       # ST-LINK VCP, SWD
               "PA8", "PA9", "PA10", "PA11", "PA12", "PG6", "PG7",                 # USB OTG
               "PH0", "PH1", "PC14", "PC15"}                                       # clocks
NUCLEO_POWER = {"GND": "GND", "AGND": "GND", "E5V": "V5", "+3V3": "3V3", "~{BOOT0}": "BOOT0",
                "~{RST}": "NRST"}
MCU_REF = "U2"
c.part("U", "MCU_Module:NUCLEO144-H743ZI", "NUCLEO-H743ZI2", "junkr_ecu:Nucleo144_MB1364_Morpho_2x35",
       ref=MCU_REF, note="solder flat on its morpho pins; JP2 on 5-6 (5V_EXT)")
c.C("10u", "3V3", fp="C1206")
c.C("100n", "3V3")

# ===========================================================================
# Sheet 5: inputs (read only; the stock ECU owns VC and the pull-ups)
# ===========================================================================
c.sheet = "inputs"
# 0-5 V sensors: 100k / 150k (x0.6), 250k load on the stock ECU's signal, 47 nF hold cap
for sig, adc in (("PIM", "PIM_A"), ("VA", "VA_A"), ("THW", "THW_A"), ("THA", "THA_A"),
                 ("THF", "THF_A"), ("VRP", "VRP_A"), ("VRT", "VRT_A"), ("VC", "VC_A"),
                 ("E2", "E2_A"), ("AUX_AN1", "AUX1_A"), ("AUX_AN2", "AUX2_A")):
    c.R("100k", sig, adc)
    c.R("150k", adc, "GND")
    c.C("47n", adc)
# 12 V level: 68k / 22k (14.4 V -> 3.5 V)
for sig, adc in (("PB", "VB_A"), ("IGSW", "IGSW_A"), ("IDL", "IDL_A"), ("STA", "STA_A"),
                 ("STP", "STP_A"), ("AC", "AC_A"), ("VRUN", "RUN_A"), ("SP1", "SP1_DIG")):
    c.R("68k", sig, adc)
    c.R("22k", adc, "GND")
    c.C("1n" if sig == "SP1" else "10n", adc)
# Valve coil edges: 100k / 33k, clamped to 3V3 (the coil flies back to 60-80 V)
for sig, dig in (("H_SPV", "SPV_H_DIG"), ("S_SPV", "SPV_S_DIG"),
                 ("H_TCV", "TCV_H_DIG"), ("S_TCV", "TCV_S_DIG")):
    c.R("100k", sig, dig)
    c.R("33k", dig, "GND")
    c.clamp(dig)
# VR sensors (NE pump speed, TDC crank): differential attenuator /22 into an
# LM2903 with 15 mV hysteresis. 105k per leg, so the stock ECU does not notice.
c.R("10k", "3V3", "VBIAS")
c.R("10k", "VBIAS", "GND")
c.C("1u", "VBIAS")
pins = {8: "V5", 4: "GND"}
for (s, out), (pp, pn, po) in zip((("NE", "NE_DIG"), ("TDC", "TDC_DIG")), ((3, 2, 1), (5, 6, 7))):
    c.R("100k", s + "P", s + "_P")
    c.R("100k", s + "N", s + "_N")
    c.R("4k7", s + "_P", "VBIAS")
    c.R("4k7", s + "_N", "VBIAS")
    c.C("1n", s + "_P", s + "_N")
    c.R("1M", out, s + "_P")
    c.R("4k7", "3V3", out)
    pins[pp], pins[pn], pins[po] = s + "_P", s + "_N", out
c.part("U", "Comparator:LM2903", "LM2903", "SOIC8", pins)
c.C("100n", "V5")

# ===========================================================================
# Sheet 6: our spill valve and timing valve drivers
# ===========================================================================
c.sheet = "drivers"
# SPV current shunt in the harness leg: measures the coil whoever drives it,
# so the stock ECU's peak and hold can be learned in shadow mode.
c.R("0R02 3W", "H_SPV", "SPV_COM", fp="R2512")
c.part("U", "Amplifier_Current:INA240A1D", "INA240A1", "SOIC8",
       {8: "H_SPV", 1: "SPV_COM", 2: "GND", 4: "GND", 3: "GND", 7: "GND", 6: "V5", 5: "ISPV_O"})
c.C("100n", "V5")
c.R("10k", "ISPV_O", "ISPV")
c.R("15k", "ISPV", "GND")
c.C("1n", "ISPV")
c.D("SMCJ70A", "H_SPV", "GND", fp="SMC", lib="Device:D_TVS")   # keeps the INA240 under 90 V
# SPV: peak and hold. Low side IRL540N; recirculation through SS310 + IRF9540N
# during hold (slow decay); both off = fast decay into the 58 V TVS.
c.part("U", "junkr_ecu:UCC27517A", "UCC27517ADBVR", "SOT235",
       {1: "V5", 2: "GND", 3: "SPV_CMD", 4: "DRV_INH", 5: "SPV_GATE_R"})
c.C("1u", "V5")
c.R("4R7", "SPV_GATE_R", "SPV_GATE")
c.R("10k", "SPV_GATE", "GND")
c.NFET("IRL540N", "SPV_GATE", "GND", "O_SPV", fp="TO220")
c.D("SMCJ58A", "O_SPV", "GND", fp="SMC", lib="Device:D_TVS")
c.D("SS310", "SPV_REC_N", "O_SPV", fp="SMA", lib="Device:D_Schottky")
c.PFET("IRF9540N", "SPV_REC_G", "SPV_REC_N", "PB")
c.R("10k", "SPV_REC_N", "SPV_REC_G")
c.D("BZT52C12", "SPV_REC_N", "SPV_REC_G", lib="Device:D_Zener")
c.NFET("BSS123", "SPV_REC", "GND", "SPV_REC_GN")
c.R("2k2", "SPV_REC_G", "SPV_REC_GN")
c.R("100k", "SPV_REC", "GND")
c.R("100k", "SPV_CMD", "GND")
# TCV: PWM low side, freewheel to +B
c.part("U", "junkr_ecu:UCC27517A", "UCC27517ADBVR", "SOT235",
       {1: "V5", 2: "GND", 3: "TCV_CMD", 4: "DRV_INH", 5: "TCV_GATE_R"})
c.C("1u", "V5")
c.R("10R", "TCV_GATE_R", "TCV_GATE")
c.R("10k", "TCV_GATE", "GND")
c.NFET("IRL540N", "TCV_GATE", "GND", "O_TCV", fp="TO220")
c.D("SS310", "PB", "O_TCV", fp="SMA", lib="Device:D_Schottky")
c.R("100k", "TCV_CMD", "GND")

# ===========================================================================
# Sheet 7: safety supervisor (ATtiny1616)
# ===========================================================================
c.sheet = "safety"
# SAFE_OK high = coils may be powered. DRV_INH high (default, pulled up) = our
# gate drivers are blocked. A dead or unpowered ATtiny = stock ECU in charge.
c.part("U", "MCU_Microchip_ATtiny:ATtiny1616-S", "ATtiny1616-SN", "SOIC20W",
       {1: "3V3", 20: "GND", 16: "UPDI", 17: "NE_DIG", 18: "SPV_CMD", 19: "SPV_H_DIG",
        2: "HB", 3: "TDC_DIG", 4: "RUN_A", 5: "SAFE_OK", 6: "DRV_INH", 7: "TINY_LED",
        8: "TINY_RX", 9: "TINY_TX", 10: "SPV_S_DIG", 11: "TAKE_FUEL",
        12: None, 13: None, 14: None, 15: None}, ref="U5")
c.C("100n", "3V3")
c.R("10k", "3V3", "DRV_INH")
c.part("J", "Connector_Generic:Conn_01x03", "UPDI", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
       {1: "3V3", 2: "UPDI", 3: "GND"}, ref="J10")
c.LED("TINY_LED_K", "3V3", "yellow")
c.R("1k", "TINY_LED", "TINY_LED_K")

# ===========================================================================
# Sheet 8: CAN and AUX (logger, EGT, wideband)
# ===========================================================================
c.sheet = "aux"
c.part("U", "Interface_CAN_LIN:SN65HVD230", "SN65HVD230", "SOIC8",
       {1: "CAN_TX", 2: "GND", 3: "3V3", 4: "CAN_RX", 5: None, 6: "CANL", 7: "CANH", 8: "GND"})
c.C("100n", "3V3")
c.R("120", "CANH", "CAN_TERM")
c.R("0", "CAN_TERM", "CANL", note="DNP unless this board ends the CAN bus")
c.part("F", "Device:Polyfuse", "PTC 0.5A", "PTC", {1: "VIN", 2: "AUX_12V"})
c.part("F", "Device:Polyfuse", "PTC 0.5A", "PTC", {1: "V5", 2: "AUX_5V"})
c.R("1k", "LOG_TX", "LOG_TX_O")
c.R("1k", "LOG_RX_I", "LOG_RX")
c.part("J", "Connector_Generic:Conn_02x06_Odd_Even", "Micro-Fit 2x6",
       "Connector_Molex:Molex_Micro-Fit_3.0_43045-1212_2x06_P3.00mm_Vertical",
       {1: "CANH", 2: "CANL", 3: "AUX_12V", 4: "GND", 5: "AUX_5V", 6: "GND", 7: "AUX_AN1",
        8: "AUX_AN2", 9: "LOG_TX_O", 10: "LOG_RX_I", 11: "BOOT0", 12: "NRST"}, ref="J7")


# ---------------------------------------------------------------------------
# Nucleo pins (needs the symbols)
# ---------------------------------------------------------------------------
def finish_mcu():
    import sexpr
    import symlib
    errors = []
    mcu = symlib.load("MCU_ST_STM32H7:STM32H743ZITx")
    alts = {}
    for sub in sexpr.findall(mcu, "symbol"):
        for p in sexpr.findall(sub, "pin"):
            alts[str(sexpr.find(p, "name")[1])] = {str(a[1]) for a in sexpr.findall(p, "alternate")}
    for pin, af in MCU_AF.items():
        if af not in alts.get(pin, set()):
            errors.append("%s has no %s" % (pin, af))
    for pin in ADC_PINS:
        if not any(a.startswith("ADC") for a in alts.get(pin, ())):
            errors.append("%s is not an ADC pin" % pin)
    for pin in MCU_PINS:
        if pin in NUCLEO_BUSY:
            errors.append("%s is used on the Nucleo" % pin)
    nuc = symlib.pins(symlib.load("MCU_Module:NUCLEO144-H743ZI"))
    conn, seen = {}, set()
    for p in nuc:
        port = p.name.split("/")[-1] if "/" in p.name else p.name
        if p.number in ("71", "72", "143", "144"):     # no 36th morpho row on MB1364
            conn[p.number] = None
        elif port in MCU_PINS:
            conn[p.number] = MCU_PINS[port]
            seen.add(port)
        elif p.name in NUCLEO_POWER:
            conn[p.number] = NUCLEO_POWER[p.name]
        else:
            conn[p.number] = None
    for k in MCU_PINS:
        if k not in seen:
            errors.append("%s not on the morpho headers" % k)
    c.connect(MCU_REF, conn)
    return errors


ERRORS = finish_mcu()


def check():
    issues = list(ERRORS)
    for n, lst in c.nets.items():
        if len(lst) < 2:
            issues.append("net %s has only %s" % (n, lst))
    return issues


if __name__ == "__main__":
    for i in check():
        print("CHECK:", i)
    print(len(c.parts), "parts,", len(c.nets), "nets")
