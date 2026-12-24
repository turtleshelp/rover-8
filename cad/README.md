# 8WD robot – Redesign (modular chassis)

This is a new chassis around the **unchanged drivetrain**: same gears, wheels, gear positions, footprint and heights. This is the **only design** now. The earlier designs (first chassis, sliding deck) were removed on 2 Dec 2026.

**Open:** `SolidWorks/8WD_Redesign.SLDASM`.

## Folders
| Folder | Contents |
|---|---|
| `SolidWorks/` | The assembly and all its parts. Chassis parts end in `_RD`. Every part is modelled by us in SolidWorks with full feature history (no downloaded models). The gears and wheels are reused from the first design. The bought parts (TT motors, UNO, L298N, 4×AA holder, KCD11, breadboard, HC-SR04, SG90 + horn) are our own **block models**: real outer size, mounting holes, shafts and pins, so every fit is checked. `_source/` holds the two templates that `rd_parts.ps1` builds the tub and covers from. |
| `scripts/` | `rd_parts.ps1` builds the chassis parts, `rd_cap.ps1` the cap, `rd_wheel_mirror.ps1` the left wheel; `rd_assembly.ps1` and `rd_wheels_left.ps1` build the assembly; `rd_check.ps1` checks it; `rd_own_blocks.ps1` builds the block models of the TT motor, HC-SR04, SG90 and horn (measured from the bought parts); the other blocks are the `_simple` parts (copies kept in `SolidWorks/_source/`); `rd_uno_sockets.ps1` cuts the UNO header sockets for the shield pins; `rd_probe.ps1` measures size and holes; `rd_explode.ps1` builds the exploded view; `rd_render*.ps1` make the pictures; `rd_build_3mf.ps1` writes the print files to `../printing`. |
| `renders/` | Pictures (`RD_*.png`) |
| `../printing/` | Print files (STL, PrusaSlicer 3MF), see [PRINT_NOTES.md](../printing/PRINT_NOTES.md) |

## Concept: 3 modules, each removable on its own
1. **Electronics plate (`Plate_RD`)** sits on the tub walls (Z 51.5–54.5) and carries everything electronic:
   - L298N at the rear centre, above the battery, turned so its **heatsink faces the rear** (motor outputs to the left and right, power terminal toward the UNO)
   - UNO + WiFi shield in the middle, turned 90° with the USB port at the right-hand edge
   - mini breadboard beside the UNO in the CAD model. **On the built robot the breadboard and the 9 V block sit on the tub floor, in front of the 4×AA pack.**
   - servo, horn, sensor bracket V2 and HC-SR04 at the front, as before

   Three cable slots sit right above the motor terminals and the switch. The plate is held by **4 pins + caps** at the corners.
2. **Tub (`Tub_RD`)** holds the 2 TT motors (both now **facing the rear**) and the battery:
   - **Battery drawer** (`Drawer_RD`): the 4×AA holder sits in a tray that slides in from the back on two floor rails up to a stop. It's locked by **1 pin + cap**.
     - **Fit:** easy sliding. There's 0.6 mm play per side between the rails and 1.9 mm around the tray in the rear-wall opening. The holder sits in a 63.2 × 59 mm pocket (0.5–0.6 mm play), so the batteries drop in.
     - **Handle:** a **finger-loop handle** on the front, 30 mm wide and sticking out 12 mm, with a 22 × 9 mm finger gap. It prints without supports.
   - **Power switch:** KCD11 rocker, snapped into the rear wall next to the drawer. The wall is thinned to 1.5 mm there for its clips.
3. **Gear pods (`Pod_Cover_RD`):** each cover has **3 posts** (Ø6 at X 0 / ±60.4, Z 45.8, 1.3 mm above the gear teeth). Each post has a **Ø5 pin with a slot** that goes through the tub wall (Ø5.4 hole).
   - **Lock:** a **wedge key** (`WedgeKey_RD`) pushed down through the slot from inside the tub. Its taper pulls the cover **tight against the wall**.
   - **Bottom edge:** with 3 rigid, clamped joints along the top, it can't swing out.
   - **Plate:** the keys sit 0.2 mm under the plate, so they can't work loose while it's on.
   - **Opening:** lift the key out by its lip.

## Wheels: tread direction
- **Two versions:** the wheel tread has arrows, so there's a right and a left version.
  - `Wheel_OnePiece` goes on the 4 **right** wheels (−Y).
  - `Wheel_OnePiece_L` goes on the 4 **left** wheels (+Y).
- **How the tread is modelled (9 Dec 2026, `rd_wheel_simple.ps1`):** a ring at the groove bottom (D52.4), **one** chevron lug sketched on the Top Plane (45° V, 5.6 mm wide), a **circular pattern** of 20 lugs around the wheel axis, and one cut that trims the lug tops to D56. It replaced 24 one-millimetre slice extrudes; size, grooves, hub, hex socket and snap cap are unchanged. Picture: `renders/Wheel_Simple_Iso.png`.
- **How the left wheel is made:** `Wheel_OnePiece_L` is `Wheel_OnePiece` mirrored through the plane containing its axle (`rd_wheel_mirror.ps1`). Only the tread direction changes; the hub, hex socket and snap cap are identical.
- **Result:** the arrows point in the driving direction on both sides.

## Joints – no screws except the TT motors' kit screws
| Joint | Lock |
|---|---|
| Plate → tub | 4 Ø3.1 pins on the corner columns + caps |
| Covers → tub | 2 × 3 posts with Ø5 slotted pins through the wall + **wedge keys** inside (pressed and locked) |
| Drawer → tub | 1 Ø3.1 pin in the rear wall + cap |
| UNO, L298N → plate | standoffs with Ø3.1 pegs + caps |
| Switch → tub | its own snap clips |
| TT motors → tub | 2 × M3 × 30 + nut each (the kit screws). The **only screws.** |
| Sensor bracket → servo | horn pocket + M2 × 8 (unchanged) |

**One cap for everything:** `UNO_Peg_Cap`, PLA.
- **Size:** Ø4.4 × 4.5 with a blind Ø3.1 bore, 3.0 deep.
- **Slit:** 0.5 mm up one side, so it springs instead of cracking.
- **Pins:** every pin sticks out 2.9 mm past the part it holds, so the cap sits down flat on that part.
- **Count:** 17 caps (4 plate, 1 drawer, 4 UNO, 4 L298N, plus spares).

**Wedge key** (`WedgeKey_RD`), 6 needed:
- **Shape:** 1.5 mm thick, 11 mm long, tapering 2.4 → 3.6 mm, with a pull lip at the top.
- **Fit:** fully seated where it's 3.0 mm wide, which is the slot length between the wall and the slot end.
- **Print:** flat.

## Short wiring
- **Battery → L298N:** both at the rear, the L298N directly above the 4×AA pack. The switch in the rear wall is in the 9 V line to the UNO.
- **Motors:** both motors face the rear, so their terminals sit at the rear corners right under the plate's cable slots, next to the L298N.
- **Left motor change:** its screw and nub holes moved to the other side of its shaft. Its turning direction is unchanged.
- **UNO:** in the middle, between the L298N (behind it) and the servo and sensor (in front of it).

## Assembly order (each module separately)
1. Motors into the tub (kit screws).
2. Gears, then the covers: posts through the wall, wedge keys pushed down from inside.
3. Wheels.
4. Battery in the drawer, slide in, cap.
5. Breadboard and 9 V block onto the tub floor.
6. Electronics plate on the 4 pins, 4 caps. Then wire it as in [HARDWARE.md](../docs/HARDWARE.md).

**For service:**
- **Battery:** drawer only.
- **Electronics:** 4 caps, plus the motor and battery wires at the L298N screw terminals.
- **Gears:** plate off, pull 3 keys, then the cover.

## Checks (9 Dec 2026, own block models)
- **Assembly:** 71 components, 58 mates, **0 errors**, nothing unconstrained.
- **Interference:** only the 6 wedge keys (planned preload, below). The block models fixed the old overlaps of the downloaded sensor, servo and horn models.
- **Wedge keys:** each key overlaps its pin slot by 0.5 mm³. That's the planned wedge preload.
- **New parts:** the tub, covers, plate, drawer, switch, motors, caps and breadboard touch nothing.
- **Exploded view (rebuilt 9 Dec 2026):** `Exploded View1` in the Default configuration (`rd_explode.ps1`). It shows the build order:
  - motors (+ kit screws and nuts) up out of the tub
  - gears, covers, then wheels outward along ±Y; wedge keys up out of their slots
  - drawer, its cap and the switch out the back (−X); battery lifted out of the drawer
  - electronics plate module up, its 4 caps and the board caps above it

  The 22 explode lines are a 3D explode-line sketch. Pictures: `renders/RD_Exploded_Iso.png` and `RD_Exploded_Rear.png` (`rd_render_explode.ps1`).

