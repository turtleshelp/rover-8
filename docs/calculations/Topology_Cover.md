# Topology optimization – Side pod cover (`Pod_Cover_RD`)

**Method:** we follow a standard topology-study guide.

**Why the cover:**
- It is the most highly loaded part for its size. It is the outer bearing of all 4 wheel gears and both idlers.
- Because the wheels sit outside it, it carries about twice the wheel load.
- Its boundary conditions are clean: 3 pins hold it, and 6 bearing holes load it.

**Files:**
- **Script:** `cad/scripts/rd_topo_cover_guide.ps1`. It set up the studies with only the guide's settings. We finished the 30 % study in the GUI (symmetry plane), then made the 60 % and 80 % studies as copies of it.
- **Working copy:** `C:\CPPS_Topology\Pod_Cover_RD_Guide.SLDPRT`. This folder is outside OneDrive, because Simulation fails to write its temporary files inside OneDrive. The assembly part is never changed.

## 1. Material: PLA (custom, like the guide copies ABS and edits it)
| Property | Value |
|---|---|
| Elastic modulus | 3500 MPa |
| Poisson's ratio | 0.36 |
| Shear modulus | 1290 MPa |
| Density | 1240 kg/m³ |
| Tensile strength | 57 MPa |
| Yield strength (used for the factor of safety) | 50 MPa |

## 2. Fixture (where the cover is held)
- **Fixed geometry:** the 3 Ø5 pins that pass through the tub wall. Wedge keys clamp them there.
- **Roller/slider on the rim face** (the face that touches the tub wall): it can't move into the wall, but it can slide along it. This is how the wedge-key clamp is held back.

## 3. Loads
**Dynamic factor:** k = 3 on the wheel load, for bumps and small drops (same as the tub study). The tooth force is already the stall (peak) value, so it gets no factor.

**Wheel-gear bearing force (lever rule):**
- The wheel load is 1.35 N × 3 = 4.05 N (`Drivetrain_Calculations.md`).
- The wheel centre is 15 mm outside the cover bearing.
- The tub bearing is 15.5 mm inside the cover bearing.
- So the cover bearing takes 4.05 · (15.5 + 15) / 15.5 = **7.97 N**, upwards.

| Load | Where | Value |
|---|---|---|
| Wheel load (lever rule above) + tooth force at stall (4.88 N), both upwards (worst case) | 4 wheel-gear bearing holes (Ø10.4), +Z | 7.97 + 4.88 = **12.85 N** each (51.4 N total) |
| Tooth force at stall (two meshes per idler, shared by two bearings) | 2 idler bearing holes (Ø8.4), +Z | **4.88 N** each (9.76 N total) |
| Tooth force at stall with uneven load: when both meshes carry the same, their forces cancel. When one side is blocked, all the torque goes through one mesh, so 4.88 N tangential (+ 1.78 N radial) is not cancelled. Worst case: all of it into the cover. | Motor-gear bearing hole (Ø8.8), +Z | **4.88 N** |
| Turning (skid steering): side force on each wheel μ · N · k = 0.8 · 1.35 · 3 | 4 wheel-gear bearing holes, along Y, inwards (towards the tub) | **3.24 N** each (13.0 N total) |
| Wedge-key clamp (about 14 N per key) | **not applied**: the pins are the fixture, so a clamp force on them goes straight into the fixture. It doesn't load the cover; it only makes a local stress spot at the fixture. That spot swamped the stiffness measure, and the run stopped after 7 iterations with the plate empty and the bearing rings "floating". | 0 |
| Cover's own weight | Gravity | **3 g** (29.4 m/s², −Z) |

## 4. Goal, constraints and manufacturing controls
- **Goal:** best stiffness-to-weight ratio.
- **Mass constraint:** reduce the mass by **30 %, 60 % and 80 %**, one study each.
- **Factor of safety constraint:** greater than **1.25**.
- **Preserved regions:**
  - The load and fixture faces are kept automatically.
  - The only extra preserved faces are the 3 posts (Ø6).
  - No extra frame, no boss depth and no thickness control, because the guide uses none.
- **Symmetry control:** half symmetry about the Front Plane (X = 0). We set it by hand in the GUI, because the API rejected the plane.
- **Iterations:** default, with the automatic convergence check.
- **Mesh:** standard solid mesh.
  - Element size 2.22 mm: the default size × 1.5, slightly coarser, as the guide allows.
  - 35,029 elements and 59,907 nodes.

## 5. Results (runs of 8 Dec 2026)
All three runs converged on their own and reached the target mass exactly.

| Study | Iterations | Solver time | Mass left (of the solid) | Element mass shown (default slider) |
|---|---|---|---|---|
| 30 % | 25 | 6 min 27 s | 70.0 % | 35.7 g |
| 60 % | 33 | 10 min 43 s | 40.0 % | 22.0 g |
| 80 % | 34 | 13 min 01 s | 20.0 % | 11.3 g |

**Pictures** (Material Mass plot, default slider) are in `cad/renders/`, four per study, named `Topo_Cover_<30|60|80>pct_<view>.png`:
- `iso`
- `outside`: the outer face
- `inside`: the tub side, with the posts
- `tri`

### 30 %
- Most of the plate stays.
- **Removed:** the windows above the inner wheel-gear holes next to the posts, and the corners at both ends.
- **Reading:** the bearing loads go up into the posts and the top lip, which hang on the tub wall. The end corners carry almost nothing.

### 60 %
- The result is a clear **truss**:
  - The bearing rings are joined along the bottom.
  - Diagonal struts run from the rings up to the 3 posts and the top lip. They form an A-frame under each post.
  - Big openings sit between the struts.

### 80 %
- Only the main load paths remain: the 6 bearing rings, single diagonal struts to the posts, a thin top lip and thin end walls.
- The rest of the plate is open.
- **Reading:** this is the 60 % truss reduced to its most important members. It is the lightest proposal.
- **Rebuild:** the 60 % shape is the safer one to rebuild as the new cover: a ribbed frame with bearing bosses and posts.

## Print file of the 60 % shape (14 Dec 2026)

- Material Mass plot of the 60 % study → **Export Smoothed Mesh** (new part file, solid body). This gave `C:\CPPS_Topology\Pod_Cover_RD_Guide_60%_smoothed_mesh_body.SLDPRT` and the STL `Pod_Cover_RD_Guide-60%_Smooth.stl`.
- The STL was converted from metres to millimetres and turned to print position (outer face down). Result: `printing/STL/Pod_Cover_RD_Topo60__x2.STL`. It is watertight, 18.88 cm³ per cover (≈ 23 g PLA solid), and all bores and pins are present.
- Plate: `printing/3MF/RD09_Gear_Covers_Topo60_PLA.3mf`. Both covers, PLA 25 % gyroid, supports at 55°: **3 h 11 min, 48.7 g**. The solid covers (RD03) take 3 h 34 min and 76 g.

