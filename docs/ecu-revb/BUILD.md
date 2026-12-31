# Building rev B

The full step-by-step assembly manual (soldering and crimping school, checkpoints, flashing) is
[manual/JUNKR_ECU_revB_Assembly_Manual.pdf](manual/JUNKR_ECU_revB_Assembly_Manual.pdf).

Everything is hand soldered. Nothing is finer than SOT-23 or SOIC, and the
passives are 0805 with hand-solder pads. Work from the smallest parts up.

Print the soldering holder first
([hardware/solder_holder](../../hardware/solder_holder/README.md)): two printed
end frames push onto the board ends (no hardware). Push the parts in with the
parts side up, then flip the rig onto a kitchen sponge, which holds the parts
in while you solder their legs.

![board](../../kicad/ecu_revb/renders/board_bw.png)

## 1. Small parts

1. The SOIC and SOT-23 ICs: U3 LM2903, U4 INA240A1, U5 ATtiny1616, U6/U7
   UCC27517, U8 SN65HVD230. Check pin 1 against the silkscreen dot.
2. The 0805 resistors and capacitors, block by block (the BOM's Block column).
3. The diodes: BAT54S, 1N4148W, BZT52, SS310, SMCJ (check the band), LEDs.
4. Q1-Q3 2N7002, Q6 BSS123.
5. R68, the 2512 shunt. Use plenty of solder: it carries the SPV current.

Wash the flux off around the input dividers. Flux residue at 100k shows up as sensor error.

## 2. Power parts

1. U1 LM2592HVS-5.0 (TO-263, solder the tab; the board's U1 value text still says LM2596HVS-5.0), L1, D8, C1-C3, F1-F3.
2. Power up from a bench supply at 12 V with a 200 mA limit, before the
   Nucleo goes on. Check 5 V at the Nucleo's E5V pad.

## 3. Valve drivers and relays

1. Q4, Q5, Q7 (TO-220), standing upright, tab facing the silkscreen's thick
   line. No heatsink is needed: the valves are on for a few ms per injection.
2. K1, K2 G2RL-2-DC12. The coil pins are not symmetric, so match the silkscreen.
3. J7, J8, J9 Micro-Fit headers, J10 UPDI header.

## 4. The Nucleo

1. On the NUCLEO-H753ZI (the H743ZI2 is obsolete; same MB1364 board), move **JP2 to 5-6 (E5V)**, so it takes 5 V from this board.
2. Put Kapton tape on the area under the Nucleo, or use nylon spacers.
   Nothing on this board sits under it.
3. Set the Nucleo flat on the board, with the ST-LINK USB at the left edge.
   The morpho pins go through. Solder the four corners, check it is flat,
   then the rest (140 pins).
4. Power up again at 12 V. The Nucleo's power LED lights.

## 5. Harness header and tails

1. J1 TE 176122-6: clamp it flat to the board edge, solder the two end pins,
   check it is square, then the rest. 64 pins, no bridges.
2. Tails J2-J4: the same tails as the rev C tap board, wire plus new TE plugs
   that the stock ECU plugs into. Every wire is 1:1 except E5-11 (SPV) and
   E5-12 (TCV), which come from the relay NC contacts on the board.

## 6. Flash and bench test before the truck

1. Flash the ATtiny over UPDI (J10), then the STM32 over the Nucleo's USB (env `ecu-b`; the nucleo_h743zi target also runs on the H753ZI).
2. With the RUN switch off, check that both relays stay off with power on.
3. Bench test the [VERIFY] list in [README.md](README.md) before driving on
   the road. Shadow mode (RUN switch off) is safe to run in the truck from
   day one: the stock ECU drives everything.
