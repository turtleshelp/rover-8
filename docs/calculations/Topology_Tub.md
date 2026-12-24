# Topology optimization – Tub (`Tub_RD`)

**Method:** we follow a standard topology-study guide.

**Why the tub:** every load in the robot ends in the tub:
- the battery and drawer
- the electronics plate
- both motors and their reaction torque
- the inner bearings of all 8 wheel shafts
- the pins of both gearbox covers

It is also the heaviest printed part.

**Files:**
- **Script:** `cad/scripts/rd_topo_tub.ps1`. It builds and runs one Topology Study per mass reduction.
- **Working copy:** `C:\CPPS_Topology\Tub_RD_Topology.SLDPRT`. This folder is outside OneDrive, because Simulation writes large temporary and result files next to the part, and that failed inside OneDrive. The assembly part `cad/SolidWorks/Tub_RD.SLDPRT` is never changed.

## 1. Material: PLA (custom, like the guide copies ABS and edits it)
| Property | Value |
|---|---|
| Elastic modulus | 3500 MPa |
| Poisson's ratio | 0.36 |
| Shear modulus | 1290 MPa |
| Density | 1240 kg/m³ |
| Tensile strength | 57 MPa |
| Yield strength (used for the factor of safety) | 50 MPa |

The study uses solid material. The real part is printed at 25 % infill, so it is lighter and weaker than the solid model. The required factor of safety of 1.25 (as in the guide) is checked on the solid model.

## 2. Fixtures (where the tub is held)
The ground carries the robot through the 8 wheels. Their shafts sit in the tub wall (inner bearing) and in the covers (outer bearing). The covers pass their share into the tub through the cover pins.
- **Fixed geometry:**
  - the 8 wheel-gear bearing holes (Ø10.4)
  - the 6 cover pin holes (Ø5.4)

## 3. Loads
**Dynamic factor:** k = 3 on all weights, for bumps and small drops. The motor torque is already the stall (peak) value, so it gets no factor.

| Load | Where | Value |
|---|---|---|
| Plate + electronics: plate ≈ 94 g printed, UNO + shield 45 g, L298N 26 g, servo + sensor + bracket ≈ 25 g, caps and wires ≈ 20 g → 210 g | Wall top (Z 51.5), where the plate sits; normal force | 0.210 · 9.81 · 3 = **6.2 N** |
| Drawer + 4 × AA holder with cells (107 g + 18 g) → 125 g | Drawer rail tops (Z 19); normal force | 0.125 · 9.81 · 3 = **3.7 N** |
| 2 TT motors with kit screws (2 × 32 g) | 4 motor screw holes, −Z | 0.064 · 9.81 · 3 = **1.9 N** |
| Motor reaction torque: stall at 4.5 V = 0.0585 N·m (`Drivetrain_Calculations.md` 1.4) | The 2 screw holes of each motor, about the shaft axis | **0.0585 N·m** per motor |
| Idler tooth forces: about 2 N per idler at stall, half into the tub wall | 4 idler bearing holes, −Z | **1 N** each (4 N total) |
| Tub's own weight | Gravity | **3 g** (29.4 m/s², −Z) |

## 4. Goal, constraints and manufacturing controls
- **Goal:** best stiffness-to-weight ratio.
- **Mass constraint:** reduce the mass by 30 %, 60 % and 80 %. Each is a separate study.
- **Factor of safety constraint:** greater than **1.25**.
- **Preserved regions:**
  - All load and fixture faces are kept automatically.
  - Extra faces kept, so the parts still fit:
    - the motor shaft and nub holes (Ø12, Ø4.4)
    - the plate pins and corner columns (Ø3.1, Ø8)
    - the switch cut-out
    - the drawer opening and its lock boss
    - the drawer rails and stop
- **Symmetry control:** left out.
  - Through the API, every plane was rejected (error 4).
  - The tub is not mirror-symmetric anyway: the switch cut-out is on one side.
  - The loads are symmetric, so the result is nearly symmetric.
- **Mesh:** solid mesh, 2.6 mm elements (SolidWorks default for this part).
  - That's about 112,000 elements.
  - The walls are 2.4–3 mm thick and the floor 4 mm.

## 5. Results
Only the 30 % run was kept: `cad/Topology/Tub_RD_Topology-30%.CWR` (open it with `Tub_RD_Topology.SLDPRT` in SolidWorks Simulation). The printed tub is the normal, non-optimised one.
