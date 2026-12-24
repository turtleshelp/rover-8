"""Tutorial video: ROVER-8 wiring as built, 15 Dec 2026.
Adds every wire as a real 3D cable (Dupont housings / stripped tips), routed through the real plate slots.
Each wire gets custom props (order, frames) so the animation script can grow it pin to pin.
Run: blender -b build/rover8.blend -P wiring.py -- <out .blend> [check_prefix]"""
import bpy, math, sys, os
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else None
CHECK = argv[1] if len(argv) > 1 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as C

sc = bpy.context.scene
plate = next(o for o in bpy.data.objects if o.get("part") == "Plate_RD")
Z0 = plate.location.z                       # scene lift applied by build_scene
def W(x, y, z): return Vector((x / 1000, y / 1000, z / 1000 + Z0))
PLATE_TOP, PLATE_BOT = 54.5, 51.5
SLOTS = {"sw": (-104, -46), "mr": (-53, -56.5), "ml": (-53, 57.5), "servo": (95, 0)}
CRUISE = 50.0                               # cable height under the plate (mm)

COL = {"red": (0.75, 0.02, 0.02), "black": (0.012, 0.012, 0.012), "brown": (0.25, 0.1, 0.03), "orange": (0.95, 0.35, 0.02),
       "yellow": (0.95, 0.8, 0.02), "green": (0.02, 0.5, 0.12), "blue": (0.02, 0.15, 0.8), "white": (0.85, 0.85, 0.85)}
def wire_mat(c): return C.M("wire_" + c, COL[c], 0.45)
copper = C.M("copper", (0.95, 0.5, 0.3), 0.3, 1.0)
housing = C.M("dupont_black", (0.02, 0.02, 0.02), 0.45)
pinmetal = C.M("dupont_pin", (0.8, 0.8, 0.82), 0.25, 1.0)

# (id, from, to, colour, end type from, end type to, slot, caption)
# end types: m = Dupont male (into a female socket / breadboard), f = Dupont female (onto a male pin),
#            t = stripped wire into a screw terminal, s = soldered lead (motor, battery, switch, servo, sensor cable)
WIRES = [
    (1,  "UNO.D11", "L298N.ENA", "brown",  "m", "f", None, "D11 → ENA  (right motor speed, PWM)"),
    (2,  "UNO.D10", "L298N.IN1", "red",    "m", "f", None, "D10 → IN1  (right motor direction)"),
    (3,  "UNO.D9",  "L298N.IN2", "orange", "m", "f", None, "D9 → IN2  (right motor direction)"),
    (4,  "UNO.D8",  "L298N.IN3", "yellow", "m", "f", None, "D8 → IN3  (left motor direction)"),
    (5,  "UNO.D7",  "L298N.IN4", "green",  "m", "f", None, "D7 → IN4  (left motor direction)"),
    (6,  "UNO.D6",  "L298N.ENB", "blue",   "m", "f", None, "D6 → ENB  (left motor speed, PWM)"),
    (7,  "MOT_R.+", "L298N.OUT1", "red",   "s", "t", "mr", "Right motor red → OUT1"),
    (8,  "MOT_R.-", "L298N.OUT2", "black", "s", "t", "mr", "Right motor black → OUT2"),
    (9,  "MOT_L.+", "L298N.OUT3", "red",   "s", "t", "ml", "Left motor red → OUT3"),
    (10, "MOT_L.-", "L298N.OUT4", "black", "s", "t", "ml", "Left motor black → OUT4"),
    (11, "BAT4.+",  "L298N.12V", "red",    "s", "t", "mr", "4×AA + → L298N 12V"),
    (12, "BAT9.+",  "SW.in",     "red",    "s", "s", None, "9 V + → rocker switch"),
    (13, "SW.out",  "UNO.VIN",   "red",    "s", "m", "sw", "Rocker switch → UNO VIN"),
    (14, "UNO.5V",   "BB.P+1",  "red",    "m", "m", "mr", "UNO 5V → + rail (right side)"),
    (15, "L298N.5V", "BB.P+3",  "red",    "t", "m", "mr", "L298N 5V ← + rail (right side)"),
    (16, "SERVO.+",  "BB.P+6",  "red",    "s", "m", None, "Servo red → + rail (right side)"),
    (17, "BAT4.-",   "BB.TP-1",  "black",  "s", "m", None, "4×AA − → breadboard − rail"),
    (18, "BAT9.-",   "BB.TP-2",  "black",  "s", "m", None, "9 V − → breadboard − rail"),
    (19, "UNO.GND2", "BB.TP-4", "black",  "m", "m", "ml", "UNO GND (next to VIN) → − rail"),
    (20, "L298N.GND", "BB.TP-6", "black",  "t", "m", "ml", "L298N GND → breadboard − rail"),
    (21, "SERVO.sig", "UNO.D5", "orange", "s", "m", "mr", "Servo orange → D5"),
    (22, "SERVO.-",  "UNO.GND", "brown",  "s", "m", "mr", "Servo brown → UNO GND (digital side)"),
    (23, "UNO.3V3",  "HC.VCC",  "white",  "m", "f", None, "UNO 3.3V → HC-SR04 VCC"),
    (24, "UNO.A1",   "HC.TRIG", "yellow", "m", "f", None, "A1 → HC-SR04 TRIG"),
    (25, "UNO.A2",   "HC.ECHO", "green",  "m", "f", None, "A2 → HC-SR04 ECHO"),
    (26, "UNO.GND1", "HC.GND",  "black",  "m", "f", None, "UNO GND (power side) → HC-SR04 GND"),]

def pin(tag):
    e = bpy.data.objects.get("pin:" + tag)
    if e is None: raise KeyError("missing pin " + tag)
    d = (e.parent.matrix_world.to_3x3() @ Vector(e["dir"])).normalized()
    return e.matrix_world.translation.copy(), d

def aligned_box(name, a, b, w, mat, coll):
    """box of cross-section w x w from point a to point b"""
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    z = (b - a); L = z.length; z.normalize()
    x = z.orthogonal().normalized(); y = z.cross(x)
    R = Matrix((x, y, z)).transposed().to_4x4()
    ob.matrix_world = Matrix.Translation((a + b) / 2) @ R @ Matrix.Diagonal((w, w, L, 1))
    return ob

def end_parts(tag, kind, name, coll):
    """make the connector at a wire end; return (cable start point, outward direction, objects)"""
    p, d = pin(tag); objs = []
    if kind == "m":       # Dupont male: metal pin in the socket, 14 mm housing above
        objs.append(aligned_box(name + "_pin", p - d * 0.006, p, 0.00064, pinmetal, coll))
        objs.append(aligned_box(name + "_hous", p, p + d * 0.014, 0.0025, housing, coll))
        return p + d * 0.014, d, objs
    if kind == "f":       # Dupont female pushed onto a male pin (covers ~6 mm of it)
        objs.append(aligned_box(name + "_hous", p - d * 0.006, p + d * 0.008, 0.0025, housing, coll))
        return p + d * 0.008, d, objs
    if kind == "t":       # stripped copper into a screw terminal
        objs.append(aligned_box(name + "_cu", p - d * 0.005, p + d * 0.001, 0.0009, copper, coll))
        return p + d * 0.001, d, objs
    return p, d, objs     # soldered lead

HC_LOW = {"HC.VCC": (57.0, 25.0), "HC.TRIG": (59.0, 23.0), "HC.ECHO": (61.0, 21.0), "HC.GND": (63.0, 19.0)}  # (z, y) mm
def route(a, da, b, db, slot, b_tag=""):
    """waypoints (world) from a to b"""
    la, lb = a + da * 0.010, b + db * 0.010
    if b_tag in HC_LOW:
        # HC-SR04 pins point down: cable leaves the plug downwards through the bracket opening, runs flat between the
        # plate (54.5) and the bracket arm underside (65.8), out to the free left side, back past the servo, then up to the UNO
        z, ys = HC_LOW[b_tag]; bx, by = b.x * 1000, b.y * 1000
        h = (la.z - Z0) * 1000 + 14
        low = [W(bx, by, z), W(bx, ys, z), W(66.0, ys, z), W(44.0, ys, z + 3)]   # stays low behind the sensor
        pts = [a, la, W(la.x * 1000, la.y * 1000, h), W(la.x * 1000 + 14, la.y * 1000, h - 2)] + low[::-1] + [b]
        out = [pts[0]]
        for q in pts[1:]:
            if (q - out[-1]).length > 0.0015: out.append(q)
        return out
    za, zb = (a.z - Z0) * 1000, (b.z - Z0) * 1000
    pts = [a, la]
    mm = lambda v: (v.x * 1000, v.y * 1000)
    if slot:
        sx, sy = SLOTS[slot]
        hi_first = za > zb
        hl, ll = (la, lb) if hi_first else (lb, la)
        hz = max((hl.z - Z0) * 1000, PLATE_TOP + 6)
        # top side: run at the lead height, then drop straight into the slot
        top_seg = [W(*mm(hl), hz), W(sx, sy, hz), W(sx, sy, PLATE_TOP + 1)]
        # tub side: right under the plate, along to above the low end, then down
        bot_seg = [W(sx, sy, PLATE_BOT - 1), W(sx, sy, CRUISE), W(*mm(ll), CRUISE)]
        mid = top_seg + bot_seg
        pts += mid if hi_first else mid[::-1]
    else:
        if min(za, zb) > PLATE_TOP:          # both on top: arch over
            h = max(za, zb) + 12 + 0.12 * (a - b).length * 1000
            pts += [W(la.x * 1000, la.y * 1000, h), W(lb.x * 1000, lb.y * 1000, h)]
        elif (a - b).length > 0.03:          # both in the tub: cruise under the plate
            pts += [W(la.x * 1000, la.y * 1000, CRUISE), W(lb.x * 1000, lb.y * 1000, CRUISE)]
    pts += [lb, b]
    # drop near-duplicates
    out = [pts[0]]
    for q in pts[1:]:
        if (q - out[-1]).length > 0.0015: out.append(q)
    return out

def chaikin(pts, n):
    for _ in range(n):
        out = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            out += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        out.append(pts[-1]); pts = out
    return pts

wcoll = bpy.data.collections.get("Wires") or bpy.data.collections.new("Wires")
if wcoll.name not in sc.collection.children: sc.collection.children.link(wcoll)
for o in list(wcoll.objects): bpy.data.objects.remove(o)

for wid, a_tag, b_tag, col, ka, kb, slot, cap in WIRES:
    name = f"W{wid:02d}"
    a, da, oa = end_parts(a_tag, ka, name + "a", wcoll)
    b, db, ob_ = end_parts(b_tag, kb, name + "b", wcoll)
    pts = route(a, da, b, db, slot, b_tag)
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.0007; cu.bevel_resolution = 3; cu.use_fill_caps = True
    cu.bevel_factor_mapping_end = "SPLINE"
    pts = chaikin(pts, 5)
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for sp_pt, p in zip(sp.points, pts): sp_pt.co = (*p, 1)
    ob = bpy.data.objects.new(name, cu); wcoll.objects.link(ob)
    cu.materials.append(wire_mat(col))
    ob["wire_id"] = wid; ob["from"] = a_tag; ob["to"] = b_tag; ob["caption"] = cap
    for i, o in enumerate(oa): o["wire_id"] = wid; o["end"] = "a"
    for i, o in enumerate(ob_): o["wire_id"] = wid; o["end"] = "b"
print("wires:", len(WIRES))

if OUT:
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print("saved", OUT)

# ------------------------------------------------------------------ check stills
if CHECK:
    cam = sc.camera; target = bpy.data.objects["Target"]
    # caption: text parented to the camera
    cu = bpy.data.curves.new("cap", "FONT"); cu.size = 0.0012; cu.align_x = "LEFT"; cu.align_y = "TOP"
    capo = bpy.data.objects.new("Caption", cu); sc.collection.objects.link(capo)
    cm = C.M("caption_mat", (1, 1, 1), 1.0, 0, emit=(1, 1, 1)); cu.materials.append(cm)
    capo.parent = cam; capo.location = (-0.0345, 0.0188, -0.1)
    bgme = bpy.data.meshes.new("capbg"); bgme.from_pydata([(-0.0358, 0.0198, -0.1003), (-0.0115, 0.0198, -0.1003), (-0.0115, 0.0, -0.1003), (-0.0358, 0.0, -0.1003)], [], [(0, 1, 2, 3)])
    bgm = C.M("capbg_mat", (0, 0, 0), 1.0); bgme.materials.append(bgm)
    bgo = bpy.data.objects.new("CaptionBG", bgme); sc.collection.objects.link(bgo); bgo.parent = cam
    cam.data.lens = 50; cam.data.sensor_width = 36; cam.data.clip_start = 0.002
    def centre(tags):
        ps = [pin(t)[0] for t in tags]; return sum(ps, Vector()) / len(ps)
    hide_plate = ["Plate_RD", "UNO_R3", "ESP8266_Shield", "L298N_Module", "UNO_Peg_Cap", "Sensor_Bracket_V2", "HC_SR04", "Sensor_Pin_Cap", "SG90_Horn", "Screw_M2x8_PT_pan"]
    shots = [
        ("01_ribbon", ["UNO.D11", "UNO.D6", "L298N.ENA", "L298N.ENB"], (0.25, -1.0, 0.9), 0.20, False, [1, 2, 3, 4, 5, 6]),
        ("02_shield_digital", ["UNO.D11", "UNO.D5"], (0.9, -0.5, 1.2), 0.12, False, [1, 2, 3, 4, 5, 6, 21, 22]),
        ("03_l298n_logic_power", ["L298N.ENA", "L298N.ENB", "L298N.12V", "L298N.5V"], (1.0, -0.6, 1.0), 0.15, False, [1, 2, 3, 4, 5, 6, 11, 15, 20]),
        ("04_l298n_outputs", ["L298N.OUT1", "L298N.OUT3"], (-0.9, 0.0, 1.0), 0.13, False, [7, 8, 9, 10]),
        ("05_shield_power_analog", ["UNO.3V3", "UNO.VIN", "UNO.A1", "UNO.A2"], (1.0, 0.3, 1.0), 0.12, False, [13, 14, 19, 23, 24, 25, 26]),
        ("06_breadboard", ["BB.P+1", "BB.TP-13", "BB.8e"], (-0.6, -0.35, 1.0), 0.16, True, [14, 15, 16, 17, 18, 19, 20]),
        ("07_batteries_switch", ["BAT9.+", "BAT4.+", "SW.in"], (0.7, 0.25, 1.0), 0.20, True, [11, 12, 13, 17, 18]),
        ("08_motors", ["MOT_R.+", "MOT_L.+"], (0.35, 0.0, 1.0), 0.28, True, [7, 8, 9, 10]),
        ("09_servo_sensor", ["SERVO.sig", "HC.VCC", "HC.GND"], (0.9, -0.7, 0.5), 0.18, False, [16, 21, 22, 23, 24, 25, 26]),
        ("09b_sensor_holder", ["HC.VCC", "HC.GND"], (-0.3, -1.0, 0.45), 0.14, False, [23, 24, 25, 26]),
        ("10_overview", ["UNO.D11", "L298N.ENA", "BB.14a"], (0.6, -0.8, 1.0), 0.40, False, list(range(1, 27))),
    ]
    caps = {w[0]: w[7] for w in WIRES}
    ztop = Z0 + PLATE_TOP / 1000
    def cutaway(on):
        """plate off: hide the plate + everything on it, trim each cable where it passes through the plate"""
        for o in bpy.data.objects:
            if o.get("part") in hide_plate: o.hide_render = on
        for o in wcoll.objects:
            if o.type == "CURVE":
                cu_ = o.data; cu_.bevel_factor_start, cu_.bevel_factor_end = 0.0, 1.0; o.hide_render = False
                if not on: continue
                ps = [Vector(p.co[:3]) for p in cu_.splines[0].points]
                L = [0.0]
                for p, q in zip(ps[:-1], ps[1:]): L.append(L[-1] + (q - p).length)
                below = [p.z < ztop for p in ps]
                if not any(below): o.hide_render = True; continue
                if all(below): continue
                if below[0]:
                    i = below.index(False); cu_.bevel_factor_end = L[i] / L[-1]
                else:
                    i = len(below) - 1 - below[::-1].index(False); cu_.bevel_factor_start = L[i] / L[-1]
                cu_.bevel_factor_mapping_start = cu_.bevel_factor_mapping_end = "SPLINE"
            elif on:   # connector parts: hide the ones sitting above the plate
                o.hide_render = o.matrix_world.translation.z > ztop
            else:
                o.hide_render = False
    for name, tags, off, dist, hp, ids in shots:
        t = centre(tags); target.location = t
        cam.location = t + Vector(off).normalized() * dist
        cam.data.clip_start = 0.002
        cutaway(hp)
        cu.body = "\n".join(f"{i:>2}  {caps[i]}" for i in ids) if len(ids) < 12 else "All 26 wires"
        n = len(ids) if len(ids) < 12 else 1; bgme.vertices[2].co.y = bgme.vertices[3].co.y = 0.0188 - 0.00140 * n - 0.0010
        sc.render.filepath = f"{CHECK}_{name}.png"
        bpy.ops.render.render(write_still=True); print("rendered", sc.render.filepath)
    for o in bpy.data.objects:
        if o.get("part") in hide_plate: o.hide_render = False
