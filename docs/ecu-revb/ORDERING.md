# Ordering rev B (one board)

JLCPCB makes the boards and fits all the small surface-mount parts. You
solder the big parts and the Nucleo. This is exactly what was ordered for the
first build on 2026-12-07/08; every line was in stock that day.

| Order | What | Paid (USD) |
| --- | --- | --- |
| JLCPCB | 5 bare boards, 2 of them with the 151 small parts fitted (2 is JLC's assembly minimum) | $179.14 + shipping |
| Mouser | Nucleo, relays, TO-220s, buck regulator, the two big caps, Micro-Fit headers, E5/E8 tail plugs, crimps (17 lines) | ~$121 incl. UPS Ground $8.49 and ~$18 tariff |
| Ballenger Motorsports | J1 harness header, CONN-100747 (TE 176122-6 is not stocked at Mouser or DigiKey) | $29.99 + shipping |
| DigiKey | E6 tail plug, TE 174514-6 (Mouser has no -6) | $10.49 incl. $8.49 FedEx Ground |

About **$340** plus JLC and Ballenger shipping, for one working board and four
spare PCBs (one of them already assembled). Not included: 22 and 18 AWG wire
for the tails, the dash RUN switch, and J8 dummy loads (only if the bench test
asks for them).

## JLCPCB

Files are in `kicad/ecu_revb/fab/`:

| Upload as | File |
| --- | --- |
| Gerber | `junkr_ecu_b_gerbers_jlcpcb.zip` |
| BOM | `jlcpcb/bom_jlcpcb.csv` |
| CPL (pick and place) | `jlcpcb/cpl_jlcpcb.csv` (SOIC rotations already corrected for JLC) |

1. Sign in at jlcpcb.com, Order now, upload the Gerber zip.
2. Board settings:
   - Layers **4**, 200 x 140 mm, 1.6 mm, FR4 **TG155**, **ENIG**.
   - Outer copper 1 oz, inner 0.5 oz, specify stackup **No**.
   - Min via hole **0.3 mm**, via covering **Plugged**. Quantity **5**.
   - **Confirm production file: Yes.**
3. **PCB Assembly on**: **Economic**, top side, quantity **2**.
   **Confirm parts placement: Yes.**
4. Upload `bom_jlcpcb.csv` and `cpl_jlcpcb.csv`. All 45 part types match an
   in-stock LCSC part. The hand parts are simply not in the files.
5. In the placement preview, U3 and U5 (SOIC) should sit on their pads with
   pin 1 at the silkscreen dot. The preview is too coarse for the SOT-23 parts.
6. Product description (customs): **Programmable Controller, HS 853890**.
   Save to cart, choose shipping, pay. Tick "do not confirm automatically".
7. About 4-6 hours after paying, JLC posts its engineered placement under
   Order History. Check pin 1 of Q1-Q3, Q6, D10-D13 (SOT-23) and U6/U7
   (SOT-23-5), and the band side of the diodes, then approve.

## Mouser

`kicad/ecu_revb/fab/mouser_cart.csv` holds one board's hand parts. Add them at
mouser.com > Cart, typing each part number and quantity, or upload the file
in the BOM Tool. Use the loose-piece Mouser numbers for the crimps
(571-173716-1-LP, 571-173631-6-LP); the plain numbers are reels of thousands.

Parts that differ from the first draft, and why:

- **NUCLEO-H753ZI** instead of H743ZI2: the H743ZI2 is obsolete. Same MB1364
  board, pinout and JP2 jumper; the H743 firmware runs on it unchanged.
- **LM2592HVS-5.0/NOPB** for U1: TI makes no LM2596 HV part. The LM2592HV has
  the same pinout, takes up to 60 V and supplies 2 A. The board's U1 value
  text still says LM2596HVS-5.0.
- **C1 EEU-FC1J470** (47 uF 63 V) and **C3 EEU-FR1E221** (220 uF 25 V): both
  8 mm with 3.5 mm pitch, to fit the footprints.
- **173631-6** big receptacles: same 070 MLC 20-16 AWG socket; the -1 loose
  piece is out of stock.
- **Tail plug housings** (174514/5/6-6): -6 is the gray key. TE lists these
  as mates for the 64-way -6 header family, and the 2026-10-23 E8 fit test (a
  printed plug with the 176122-6 key ridges) clicked into the truck's ECU.
  No check on the truck is needed.
