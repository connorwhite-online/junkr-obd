# Ordering rev B

Rev B is hand soldered. You order two things: the bare board from JLCPCB,
and the parts kit from Mouser. **Nothing has been ordered.** Prices are
estimates from 2026-11-30, not quotes.

## Bare board (JLCPCB)

1. jlcpcb.com, Order now, upload
   `kicad/ecu_revb/fab/junkr_ecu_b_gerbers_jlcpcb.zip`.
2. Settings:
   - Layers **4**, 200 x 140 mm (read from the Gerbers), 1.6 mm thick.
   - Material FR4 **TG155** (heat under the dash).
   - Surface finish **ENIG** (flat pads for the Nucleo and the SOICs).
   - Outer copper 1 oz, inner 0.5 oz. Specify stackup **No**.
   - Min via hole 0.3 mm, the cheapest option. The smallest vias are 0.3 mm
     holes in 0.6 mm pads.
   - Quantity **5** (the minimum). PCB Assembly **off**.
3. Leave "confirm production file" ticked, so you see the file before it is made.

Expect about $40-60 for 5 boards plus shipping. Only one is needed for the first build.

## Parts kit (Mouser)

`kicad/ecu_revb/fab/bom.csv` has one line per part with an MPN and a Mouser
search link. Order the **Order qty** column: it adds spares of the 0805 and
SOT-23 parts. Expect about $150 including the NUCLEO-H743ZI2 (about $30) and
the TE 176122-6 header.

Not in the kit:

- The tails J2-J4 to the stock ECU: wire plus new TE plugs, as in
  [BUILD.md](BUILD.md).
- The RUN switch on the dash and its 2-pin Micro-Fit lead (J9).
- The optional dummy loads for J8 (only if the bench test asks for them).
