# Ordering rev B (one board)

JLCPCB makes the boards and fits all the small surface-mount parts. You
solder the big parts and the Nucleo, from one Mouser order. **Nothing has
been ordered.** Prices are estimates from 2026-12-02, not quotes.

| Order | What | Estimate |
| --- | --- | --- |
| JLCPCB | 5 bare boards, 2 of them with the 151 small parts fitted (JLC's minimum assembly quantity is 2) | ~$185 + shipping |
| Mouser | Nucleo, relays, TO-220s, LM2592HV, the two big capacitors, Micro-Fit headers, E5/E8 tail plugs and crimps (17 lines, all in stock 2026-12-08) | ~$121 with ground shipping and tariff |
| Ballenger Motorsports | J1 harness header CONN-100747 (TE 176122-6 is not stocked at Mouser or DigiKey) | |
| DigiKey | E6 tail plug TE 174514-6 (Mouser has no -6) | ~$2 + shipping |

## JLCPCB

Files are in `kicad/ecu_revb/fab/`:

| Upload as | File |
| --- | --- |
| Gerber | `junkr_ecu_b_gerbers_jlcpcb.zip` |
| BOM | `jlcpcb/bom_jlcpcb.csv` |
| CPL (pick and place) | `jlcpcb/cpl_jlcpcb.csv` |

1. Sign in at jlcpcb.com, Order now, upload the Gerber zip.
2. Board settings:
   - Layers **4**. Size reads 200 x 140 mm. Thickness 1.6 mm.
   - Material FR4 **TG155**. Surface finish **ENIG**.
   - Outer copper 1 oz, inner 0.5 oz, specify stackup **No**.
   - Min via hole 0.3 mm (the cheapest). Quantity **5**.
   - **Confirm production file: Yes.**
3. **PCB Assembly on**:
   - **Standard** PCBA, top side, quantity **2** (the lowest it allows).
   - **Confirm parts placement: Yes.**
4. Upload `bom_jlcpcb.csv` and `cpl_jlcpcb.csv`. All 45 lines should match an
   in-stock part (checked 2026-12-02). Nothing on the parts page is left out
   on purpose: the hand parts simply are not in the files.
5. On the placement preview, check the rotation and pin 1 of these parts
   first, and fix any that are off:
   - the SOT-23 parts: Q1-Q3, Q6, D10-D13
   - U6/U7 (SOT-23-5)
   - the SOICs: U3, U4, U5, U8
   - the polarised diodes (band side): D1-D8, D14-D18, and the LEDs.
6. Choose shipping, pay. You will get an email to approve the production
   file and the placement before JLC starts. Do not let it confirm
   automatically.

## Mouser

`kicad/ecu_revb/fab/mouser_cart.csv` holds one board's worth of hand parts by
manufacturer part number. Upload it at mouser.com, BOM Tool (Upload a BOM).
Map the columns as Mfr Part Number and Quantity, then add all to the cart.

- **176122-6 harness header**: if Mouser is out of stock, Ballenger
  Motorsports sells it as CONN-100747.
- **Tail plug housings** (174514/5/6-6): the -6 suffix is the gray key. TE
  lists these as mates for the 64-way -6 header family, and the 2026-10-23 E8
  fit test (a printed plug with the 176122-6 key ridges) clicked into the
  truck's ECU, so the -6 plugs match. No check on the truck is needed.
- **Not in the cart**: 22 and 18 AWG wire for the tails, the dash RUN switch,
  and dummy loads for J8 (only if the bench test asks for them).
