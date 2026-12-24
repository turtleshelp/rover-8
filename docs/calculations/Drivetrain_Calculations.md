# 8WD robot – drivetrain, force and strength calculations (New Design)

**Goal:** show by calculation that the two TT motors can drive the 8-wheel vehicle (straight, on a ramp and turning), and that the printed gears, shafts and bearings are strong enough.

**Method:** every value is either measured from the CAD or slicer, or a stated assumption. Assumptions are deliberately on the pessimistic side.

> **Material note:** these calculations use PETG values. The robot was finally printed in **PLA at 25 % infill** (TPU wheels unchanged). PLA's strength is in the same range as PETG's, but PLA is more brittle and the parts are not solid. With the lowest safety factor at 5.6, the conclusions should still hold, but this has not been recalculated for PLA. Section 1.3 (mass) also uses the PETG slicer weight; the PLA set is about 490 g instead of 552 g.

---

## 1. Input data

### 1.1 Geometry (from the CAD model)

| Quantity | Symbol | Value |
|---|---|---|
| Wheel diameter / radius | D, r | 56 mm / **r = 0.028 m** |
| Gear module, pressure angle | m, α | 1.5 mm, 20° |
| Motor gear / idler (teeth) | z₁ | 16 (pitch Ø 24 mm) |
| Wheel gear (teeth) | z₂ | 24 (pitch Ø 36 mm) |
| Face width | b | 8 mm |
| Wheel positions along the vehicle (x) | xᵢ | ±30.2 mm, ±90.6 mm (4 per side) |
| Track (centre of left wheels to centre of right wheels) | B | 2 × 102 mm = **0.204 m** |
| Wheelbase (front to rear wheel axle) | L | 181.2 mm |
| Hex stub (across flats) | s | 8 mm |
| Bearing pegs (wall and cover) | d × l | Ø10 × 2.5 mm (wheel gear), Ø8 (idler and motor gear) |

### 1.2 Gear train (per side)
The motor gear (16T) drives the two inner wheel gears (24T). Each of those drives an idler (16T), which drives an outer wheel gear (24T).

- **Ratio to every wheel:** i = z₂ / z₁ = 24 / 16 = **1.5**. Idlers don't change the ratio, so all 4 wheels on a side turn at the same speed and in the same direction.
- **Meshes:** inner wheels 1 mesh; outer wheels 3 meshes.
- **Efficiency:** with η_mesh = 0.90 per printed spur mesh, the average is η = (0.90 + 0.90 + 0.73 + 0.73) / 4 ≈ **0.82**.

### 1.3 Vehicle mass

| Item | Mass |
|---|---|
| Printed PETG parts (slicer: 552 g filament − 14 g supports) | 538 g |
| Printed TPU wheels (8 ×) | 238 g |
| 2 × TT motor | 56 g |
| 4 × AA cells + holder | 107 g |
| Arduino UNO + ESP8266 shield | 45 g |
| L298N module | 26 g |
| SG90 servo + HC-SR04 + switch | 21 g |
| Wires, screws, nuts | 28 g |
| **Sum** | **1059 g** |

**Used:** m = **1.10 kg** (about 4 % reserve), so weight W = m·g = 1.10 · 9.81 = **10.8 N**, and load per wheel N = W / 8 = **1.35 N**.

### 1.4 Motor: TT gear motor 1:48 (yellow, 3–6 V)
- **Typical data at 6 V:** no-load speed n₀ ≈ 200 rpm, stall torque ≈ 0.8 kgf·cm = 0.078 N·m, stall current ≈ 1.5 A.
- **Supply:** 4 × AA gives 6.0 V fresh, about 5.2 V under load. The L298N drops 1.4–2 V. So the motor sees **U ≈ 4.5 V**.
- **Scaling:** for a permanent-magnet DC motor, speed and stall torque scale roughly with voltage:

| At 4.5 V | Value |
|---|---|
| No-load speed | n₀ ≈ 200 · 4.5 / 6 = **150 rpm** |
| Stall torque | T_s ≈ 0.078 · 4.5 / 6 = **0.0585 N·m** |
| Stall current | I_s ≈ **1.1 A** |
| No-load current | I₀ ≈ 0.12 A |

- **Usable torque:** a small DC motor should run continuously at about **≤ 50 % of stall torque**, so T_cont = **0.029 N·m**.

### 1.5 Material and surface assumptions

| Quantity | Value | Note |
|---|---|---|
| PETG tensile strength (printed, in layer plane) | 47 MPa | Prusament PETG datasheet ≈ 47–50 MPa; gear teeth are loaded in the layer plane |
| PETG design strength (× 0.5 for printing defects and fatigue) | **σ_allow = 23 MPa** | |
| PETG compressive strength / E-modulus | ≈ 55 MPa / 2.0 GPa, ν = 0.38 | |
| Rolling resistance, TPU wheel on hard floor / carpet | C_rr = 0.03 / 0.08 → **0.05 used** | |
| Tyre friction, TPU 95A on floor | μ = 0.5 (smooth) … **0.8** (high grip) | |

---

## 2. Speed

Wheel speed: n_w = n_m / i.
Driving speed: v = π · D · n_w / 60.

| Case | Motor speed | Wheel speed | Vehicle speed |
|---|---|---|---|
| No load (upper limit) | 150 rpm | 100 rpm | 0.29 m/s |
| Driving straight on the flat (17 % of stall, see 3.1) | 150 · (1 − 0.17) = 124 rpm | 83 rpm | **0.24 m/s ≈ 0.9 km/h** |

---

## 3. Driving forces

**Force available at the ground.** Per side: F_side = T_m · i · η / r.

| Motor torque | Per side | Both sides |
|---|---|---|
| Continuous (T_cont = 0.029 N·m) | 0.029 · 1.5 · 0.82 / 0.028 = **1.29 N** | **2.57 N** |
| Peak (stall, T_s = 0.0585 N·m) | **2.57 N** | **5.14 N** |

**Traction limit:** the wheels slip only at μ·W = 0.5 · 10.8 = 5.4 N (smooth floor) to 8.6 N (μ = 0.8). The motors run out of torque before the tyres slip, so **traction is never the limit**.

### 3.1 Driving straight on the flat
- Rolling resistance: F_r = C_rr · W = 0.05 · 10.8 = **0.54 N**
- Acceleration (a = 0.3 m/s², reaching 0.24 m/s in 0.8 s): F_a = m · a = 1.10 · 0.3 = **0.33 N**
- **Required: F = 0.87 N.** Available continuously: 2.57 N, so **safety factor 3.0**. ✔

Motor torque needed: T = F · r / (2 · i · η) = 0.87 · 0.028 / (2 · 1.5 · 0.82) = 0.0099 N·m, which is **17 % of stall**.

### 3.2 Climbing a ramp
- **10° ramp:** F = W·sin 10° + F_r = 1.87 + 0.54 = **2.41 N** < 2.57 N continuous, so the robot **climbs 10° continuously**. ✔
- **Steepest slope (at stall):** sin θ = (5.14 − 0.54) / 10.8 → **θ_max ≈ 25°**. The tyres would only slip at tan θ = μ, which is 27° (μ = 0.5) to 38° (μ = 0.8).

### 3.3 Turning on the spot (skid steering): the critical case
When turning on the spot, every wheel has to be dragged sideways. A wheel at distance xᵢ from the vehicle centre creates a resisting moment μ·N·|xᵢ|.

- **Resisting moment:** M_res = μ · N · Σ|xᵢ| = μ · 1.35 · (4 · 0.0906 + 4 · 0.0302) = **μ · 0.652 N·m**
- **Driving couple:** one side forwards, one backwards, so M_drive = F_side · B.

| Floor | μ | M_res | Required F_side = M_res / B + F_r/2 | Available (stall) | Result |
|---|---|---|---|---|---|
| Smooth (lino, tiles, table) | 0.5 | 0.326 N·m | 1.60 + 0.27 = **1.87 N** | 2.57 N | ✔ turns, motors at 73 % of stall |
| High-grip (rubber mat) | 0.8 | 0.522 N·m | 2.56 + 0.27 = **2.83 N** | 2.57 N | ✘ may stall |

**Conclusion:** turning on the spot works on normal floors but uses most of the motor torque. That's normal for 8-wheel skid-steer vehicles with small motors. If turning is ever too weak, any one of these helps:
- Turn in an **arc** (one side driving, the other slowed or stopped). This needs far less moment.
- Run the motors at full battery voltage (a MOSFET driver such as TB6612 instead of the L298N gives about 1.5 V more).
- Use fresh or NiMH batteries.

---

## 4. Electrical check

Motor current: I ≈ I₀ + (I_s − I₀) · T / T_s.

| Case | Torque | Current per motor | Check |
|---|---|---|---|
| Straight | 17 % of stall | 0.12 + 0.98 · 0.17 ≈ **0.29 A** | |
| Turning on the spot (μ = 0.5) | 73 % of stall | ≈ **0.84 A** | |
| Worst case (stall) | 100 % | 1.1 A | L298N allows 2 A per channel ✔ |

**Battery life** (2 motors at 0.29 A + electronics about 0.15 A = about 0.75 A):
- Alkaline AA (about 1.5 Ah at this current): about **2 h**
- NiMH 2000 mAh: about **2.6 h**

---

## 5. Strength of the printed parts

### 5.1 Gear teeth: bending (Lewis)
**Worst case:** stall torque, with the whole tooth force on a single mesh (in reality it splits over 2 meshes).

**Tooth force:** F_t = T_s / r₁ = 0.0585 / 0.012 = **4.88 N**.
The force is the same at the 24T gears: their torque is 1.5× higher, but so is their radius.

**Speed factor:** pitch-line speed v_p = π · 0.024 · 150 / 60 = 0.19 m/s, so K_v = (3.05 + v_p) / 3.05 = 1.06.

**Lewis formula:** σ_b = F_t · K_v / (b · m · Y)

| Gear | Form factor Y | σ_b | Safety vs σ_allow = 23 MPa | Safety vs 47 MPa |
|---|---|---|---|---|
| 16T (motor gear, idler) | 0.296 | 4.88 · 1.06 / (8 · 1.5 · 0.296) = **1.46 MPa** | **15.8** | 32 |
| 24T (wheel gear) | 0.337 | **1.28 MPa** | **18.0** | 37 |

✔ The teeth are far stronger than needed. The module 1.5 was chosen for printability, not for strength.

### 5.2 Gear teeth: surface pressure (Hertz)
**Formula:** σ_H = Z_E · Z_H · √( F_t / (b · d₁) · (u + 1) / u )

| Term | Value |
|---|---|
| Elasticity factor (PETG on PETG) | Z_E = √( E / (2π(1 − ν²)) ) = √( 2000 / (2π · 0.856) ) = 19.3 √MPa |
| Zone factor (α = 20°) | Z_H = √( 2 / (sin α · cos α) ) = 2.49 |
| Gear ratio | u = 24 / 16 = 1.5 |
| Pinion pitch diameter | d₁ = 24 mm |

**Result:** σ_H = 19.3 · 2.49 · √( 4.88 / (8 · 24) · 2.5 / 1.5 ) = **9.9 MPa**. Against PETG compressive strength ≈ 55 MPa, the **safety factor is 5.6**. ✔

### 5.3 Hex stub: torsion (wheel to gear)
**Worst case:** one wheel blocked, so the whole side torque goes through one stub, with no losses: T = T_s · i = 0.0585 · 1.5 = **0.088 N·m**.

**Torsion stress** (hexagon taken as its inscribed circle, d = 8 mm, which is conservative): τ = 16 T / (π d³) = 16 · 88 / (π · 512) = **0.87 MPa**.

Against PETG shear strength ≈ 0.5 · 47 = 23 MPa, the **safety factor is 27**. ✔

### 5.4 Motor gear on the D-shaft: flank pressure
**Force on the flat:** with the lever arm ≈ distance of the flat from the axis, 1.85 mm: F = T_s / 1.85 mm = 0.0585 / 0.00185 = **31.6 N**.

**Contact area:** 3.9 mm flat width × 5.5 mm engagement = 21.5 mm².

**Pressure:** p = 31.6 / 21.5 = **1.5 MPa**. Against 55 MPa, the **safety factor is 37**. ✔

### 5.5 Plain bearings (pegs in tub wall and cover)
**Radial load per wheel gear:** wheel load with a ×2 bump factor (2.7 N) + tooth force (4.9 N) ≈ **7.6 N**. The two bearings share it; here one bearing is assumed to take all of it.

**Wheel gear peg (Ø10 × 2.5 mm in the wall):**
- Pressure: p = F / (d · l) = 7.6 / (10 · 2.5) = **0.30 MPa**
- Sliding speed (at 100 rpm): v = π · 0.010 · 100 / 60 = 0.052 m/s
- **p·v = 0.016 MPa·m/s.** That's far below the about 0.1 MPa·m/s typically allowed for unlubricated plastic plain bearings, so wear is negligible. ✔

### 5.6 Wheel overhang: bending of the stub at the cover
**Lever arm:** from the cover's outer face (|y| = 88.5 mm) to the wheel centre (|y| = 102 mm) = 13.5 mm.

**Bending moment:** with a ×2 bump factor, M = 2.7 N · 13.5 mm = **36.5 N·mm**.

**Stress:** hub Ø10, section modulus W = π d³ / 32 = 98 mm³, so σ = 36.5 / 98 = **0.37 MPa**. Against 23 MPa, the **safety factor is 62**. ✔

### 5.7 Wheel retention (TPU snap cap)
The snap cap only takes sideways forces from turning: at most μ · N = 0.8 · 1.35 ≈ **1.1 N** per wheel.

The TPU cap has to stretch from Ø7.0 to Ø7.9 (about 13 %) to come off. That needs a pull-off force much larger than 1.1 N. TPU 95A stretches by more than 500 % before breaking, so the cap won't tear.

---

## 6. Summary

| Check | Required | Available / allowed | Safety factor | Result |
|---|---|---|---|---|
| Drive straight on the flat | 0.87 N | 2.57 N (continuous) | 3.0 | ✔ |
| Climb 10° ramp | 2.41 N | 2.57 N (continuous) | 1.07 | ✔ |
| Steepest slope | — | ≈ 25° | — | ✔ |
| Turn on the spot, smooth floor (μ = 0.5) | 1.87 N/side | 2.57 N/side (stall) | 1.37 | ✔ |
| Turn on the spot, high grip (μ = 0.8) | 2.83 N/side | 2.57 N/side | 0.91 | ⚠ turn in arcs |
| Motor current | ≤ 1.1 A | 2 A (L298N) | 1.8 | ✔ |
| Tooth bending (Lewis) | 1.46 MPa | 23 MPa | 15.8 | ✔ |
| Tooth contact (Hertz) | 9.9 MPa | 55 MPa | 5.6 | ✔ |
| Hex stub torsion | 0.87 MPa | 23 MPa | 27 | ✔ |
| D-shaft flank pressure | 1.5 MPa | 55 MPa | 37 | ✔ |
| Plain bearing p·v | 0.016 | ≈ 0.1 MPa·m/s | 6 | ✔ |
| Stub bending | 0.37 MPa | 23 MPa | 62 | ✔ |

**Result:**
- **Drivetrain:** the vehicle drives at about **0.24 m/s**, climbs ramps up to about **10° continuously (25° peak)** and turns on the spot on normal floors. The motors are the limiting element, not the gears or the printed parts.
- **Printed parts:** every load-carrying printed feature has a **safety factor of at least 5** against PETG failure.
- **Weak point:** turning on the spot on very grippy surfaces. Turning in an arc, or a lower-loss motor driver, solves it.

*Motor and material values are typical datasheet values. Measure the real no-load speed and current of your TT motors to confirm section 1.4.*
