# Print files – redesign (Original Prusa MK4 Input Shaper, 0.4 mm nozzle)

**Materials:** PLA (25 % gyroid) for all rigid parts, TPU 95A for the wheels. The settings are stored in each 3MF file: open, slice and print.
- `3MF/` holds the projects.
- `STL/` holds every part, already turned to its print position.
- Every plate was test-sliced with no warnings (rebuilt on 3 Dec 2026).

## Recommended jobs (safest: big parts alone, centred)

| 3MF | Parts | Time | Material |
|---|---|---|---|
| `RD01_Tub_PLA` | Tub. **Supports everywhere** (threshold 55°): side-wall holes, drawer opening, switch cut-out, lock pin | 8 h 22 min | 184 g PLA |
| `RD02_Electronics_Plate_PLA` | Electronics plate | 2 h 58 min | 86 g PLA |
| `RD03_Gear_Covers_PLA` | 2 × gear cover (outer face down) | 3 h 34 min | 76 g PLA |
| `RDC_Drawer_and_Small_Parts_PLA` | Drawer, sensor bracket, 8 wedge keys, 16 peg caps, 6 sensor pin caps (0.15 mm, brim) | 2 h 15 min | 32 g PLA |
| `RD08_Wheels_Left_TPU95A` | **4 left wheels with mirrored tread**, so the arrows point forward on both sides | 11 h 33 min | 119 g TPU |

## All plates

| 3MF | Parts | Time | Material |
|---|---|---|---|
| `RD01`–`RD03` | as above | | |
| `RD09_Gear_Covers_Topo60_PLA` | 2 × **topology-optimised gear cover (60 % mass target)**, outer face down, supports (threshold 55°) for the lattice struts. Use instead of `RD03` | 3 h 11 min | 49 g PLA |
| `RD04_Battery_Drawer_PLA` | Battery drawer with loop handle | 58 min | 21 g PLA |
| `RD05_Small_Parts_PLA` | Sensor bracket, 8 wedge keys, 16 peg caps, 6 sensor pin caps | 1 h 08 min | 10 g PLA |
| `RD06_Gears_PLA` | 8 wheel gears, 4 idlers, 2 motor gears (0.12 mm layers, supports from the build plate only) | 10 h 02 min | 99 g PLA |
| `RD07_Wheels_TPU95A` | All 8 wheels: 4 right + 4 left (mirrored) | 23 h 05 min | 238 g TPU |
| `RD08_Wheels_Left_TPU95A` | The 4 left wheels only | 11 h 33 min | 119 g TPU |
| `RDA_Tub_and_Cover_PLA` | Tub + 1 cover (fills the bed: fewer jobs, but riskier) | 10 h 09 min | 222 g PLA |
| `RDB_Plate_and_Cover_PLA` | Plate + 1 cover (fills the bed) | 4 h 47 min | 124 g PLA |
| `RDC_Drawer_and_Small_Parts_PLA` | as above | 2 h 15 min | 32 g PLA |

**Wheels:** the tread has a direction.
- `Wheel_OnePiece_R` goes on the **right** side (−Y).
- `Wheel_OnePiece_L` (mirrored tread) goes on the **left** side (+Y, seen in the driving direction).

**60 % topology cover (`RD09`, added 14 Dec 2026):** the smoothed mesh exported from the 60 % study (`Pod_Cover_RD_Topo60__x2.STL`). It is watertight (17,388 triangles, 18.9 cm³ per cover). All 7 shaft bores are open with a 3 mm wall around them, and the 3 pins are intact. It is about 40 % lighter than the solid cover (RD03).
- The bores come from a mesh, so they are slightly faceted: if a shaft or bearing is tight, ream the bore with a drill of the same size by hand.
- Remove the supports under the lattice struts carefully, so the thin struts don't break.

**After printing:**
- **Tub:** remove the supports from the side-wall holes (small pliers or a screwdriver from inside the tub), the drawer opening, the switch cut-out and under the drawer lock pin.
- **Small parts:** peel the brim off the caps and keys.
- **Fit checks:**
  - Caps go onto their pins by hand and sit flat.
  - Wedge keys slide into the slots of the cover pins.
  - The drawer slides freely.

**Also needed:**
- **TT motors:** 2 × M3 × 30 + nut each (the motor kit screws).
- **Servo horn:** 1 × M2 × 8 screw.
- **Breadboard:** a mini breadboard, stuck on with its own tape.
