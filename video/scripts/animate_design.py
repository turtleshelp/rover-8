"""Tutorial video, design chapter: the finished robot turns, then splits into its three modules (plate up, wedge
keys up, gear-cover sides out), comes back together, and the joints are shown one by one: plate caps, wedge keys,
motor screws. Each move starts on the narration sentence that names it (build/audio/1.x.srt from tts.py).
Run: blender -b build/rover8.blend -P animate_design.py -- build/rover8_design.blend"""
import bpy, sys, os, math, re, csv, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "build", "audio")
FPS = 30
sc = bpy.context.scene
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.002; cam.data.lens = 50

parts = {}
for o in bpy.data.objects:
    if o.get("part"): parts.setdefault(o["part"], []).append(o)
P = lambda *names: [o for n in names for o in parts.get(n, [])]

def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    return (lo + hi) / 2, (hi - lo).length
def centre(o): return bbox([o])[0]
def side(o): return 1.0 if centre(o).y > 0 else -1.0
def long_axis(o):
    m = o.matrix_world.to_3x3(); d = [(m.col[i].normalized(), o.dimensions[i]) for i in range(3)]
    return max(d, key=lambda t: t[1])[0]

def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = Vector(tgt) + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)

HOME = {o.name: o.location.copy() for ol in parts.values() for o in ol}
def move(objs, f, off_fn, dur=30, back=False):
    """ease objs from where they are to home + off (or back home) between f and f + dur"""
    for o in objs:
        o.keyframe_insert("location", frame=f)
        o.location = HOME[o.name] + (Vector() if back else Vector(off_fn(o)))
        o.keyframe_insert("location", frame=f + dur)
    return f + dur

DUR = {}
with open(os.path.join(AUD, "durations.csv"), encoding="utf-8") as fh:
    for r_ in list(csv.reader(fh))[1:]: DUR[r_[0]] = float(r_[2])
def cue(sid, kw):
    for blk in open(os.path.join(AUD, sid + ".srt"), encoding="utf-8").read().strip().split("\n\n"):
        ln = blk.splitlines()
        if len(ln) >= 3 and " ".join(ln[2:]).startswith(kw):
            h, m, s = re.match(r"(\d+):(\d+):([\d,]+)", ln[1]).groups()
            return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))
    raise KeyError(f"{sid}: no sentence starting with {kw!r}")
SEC = {}
def at(sid, kw): return SEC[sid] + int(cue(sid, kw) * FPS)

# ---------- module groups
caps = P("UNO_Peg_Cap"); cap_drawer = min(caps, key=lambda o: centre(o).z)
plate_mod = P("Plate_RD", "UNO_R3", "ESP8266_Shield", "L298N_Module", "SG90_Servo", "SG90_Horn", "Sensor_Bracket_V2",
              "Screw_M2x8_PT_pan", "HC_SR04", "Sensor_Pin_Cap") + [c for c in caps if c is not cap_drawer]
sides = P("Pod_Cover_RD", "Gear_Idler_16T_m1.5", "Gear_Motor_16T_m1.5_DD", "Gear_Wheel_24T_m1.5", "Wheel_OnePiece", "Wheel_OnePiece_L")
keys = P("WedgeKey_RD"); screws = P("Screw_M3x30_ISO7045")
plate = parts["Plate_RD"][0]
pcx, pcy = centre(plate).x, centre(plate).y
plate_caps = [c for c in caps if c is not cap_drawer and abs(centre(c).x - pcx) > 0.09 and abs(centre(c).y - pcy) > 0.05]
if len(plate_caps) != 4:   # fall back: the four caps farthest from the plate centre
    plate_caps = sorted([c for c in caps if c is not cap_drawer], key=lambda c: -(centre(c).xy - Vector((pcx, pcy))).length)[:4]
UP = Vector((0, 0, 1))
LIFT, OUT_Y, KEY_UP = 0.11, 0.09, 0.035

c_all, s_all = bbox(plate_mod + sides + P("Tub_RD"))
WIDE = (0.6, -0.75, 0.6)
f = 1
for k in range(3):                              # opening: the finished robot turns slowly
    az = math.radians(-75 + 20 * k)
    shot(1 + k * 25, c_all, (math.cos(az), math.sin(az), 0.6), 0.62)

# 1.1 three modules
SEC["1.1"] = f = 20
fx = at("1.1", "At the bottom")
move(plate_mod, fx, lambda o: UP * LIFT)
move(keys, fx + 24, lambda o: UP * KEY_UP, 16)
move(sides, fx + 36, lambda o: Vector((0, side(o) * OUT_Y, 0)))
shot(fx - 4, c_all, WIDE, 0.62); shot(fx + 70, c_all + UP * 0.03, WIDE, 0.75)
tub_c = bbox(P("Tub_RD"))[0]
shot(fx + 110, tub_c, (0.45, -0.6, 1.0), 0.48)
fs = at("1.1", "On the sides")
side_c = bbox([o for o in sides if side(o) < 0])[0] + Vector((0, -OUT_Y, 0))
shot(fs, side_c, (0.25, -1.0, 0.35), 0.45)
fp = at("1.1", "On top sits")
plate_c = bbox(plate_mod)[0] + UP * LIFT
shot(fp, plate_c, (0.6, -0.7, 0.75), 0.38)
f = SEC["1.1"] + int(DUR["1.1"] * FPS) + 15

# 1.2 joints
SEC["1.2"] = f
fa = at("1.2", "Almost nothing")
move(sides, fa, None, back=True)
move(keys, fa + 26, None, 14, back=True)
move(plate_mod, fa + 36, None, back=True)
shot(fa, c_all + UP * 0.03, WIDE, 0.70)
fc = at("1.2", "The plate sits")
pc = max(plate_caps, key=lambda c: centre(c).x - centre(c).y)   # front-right corner faces the camera
shot(fc + 12, centre(pc), (0.7, -0.8, 0.9), 0.16); shot(fc + 62, centre(pc), (0.75, -0.75, 0.9), 0.16)
move(plate_caps, fc + 22, lambda o: UP * 0.02, 12); move(plate_caps, fc + 44, None, 12, back=True)
fk = at("1.2", "The gear covers")
move(plate_mod, fk - 4, lambda o: UP * 0.17, 26)        # higher than before: the camera goes in under it
key0 = min(keys, key=lambda o: centre(o).y)
shot(fk, centre(key0) + Vector((0, 0.01, 0)), (0.35, 0.55, 0.5), 0.15); shot(fk + 62, centre(key0) + Vector((0, 0.01, 0)), (0.4, 0.5, 0.5), 0.15)
move(keys, fk + 26, lambda o: UP * 0.02, 12); move(keys, fk + 48, None, 12, back=True)
fsc = at("1.2", "The only screws")
mot = min(P("TT_Motor"), key=lambda o: centre(o).y)
shot(fsc, centre(mot), (0.4, 0.45, 0.55), 0.17)
def out_axis(o):
    ax = long_axis(o); return ax * (0.03 if ax.dot(centre(o) - tub_c) > 0 else -0.03)
move(screws, fsc + 10, out_axis, 14); move(screws, fsc + 36, None, 14, back=True)
f = SEC["1.2"] + int(DUR["1.2"] * FPS) + 15

# 1.3 own CAD: plate back on, slow orbit
SEC["1.3"] = f
move(plate_mod, f, None, 30, back=True)
end = max(f + int(DUR["1.3"] * FPS) + 30, f + 120)
for i, fk2 in enumerate(range(f + 30, end + 1, 30)):
    az = math.radians(-60 + 10 * i)
    shot(fk2, c_all, (math.cos(az), math.sin(az), 0.55), 0.62)
f = end
sc.frame_start, sc.frame_end = 1, f

def fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action: return []
    from bpy_extras import anim_utils
    cb_ = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb_.fcurves) if cb_ else []
for ob in (cam, target):
    for fc_ in fcurves(ob):
        for kp in fc_.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
# ---------- pointer arrows on the words that name each part
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import callouts as CO
co = CO.Callouts(sc, cam)
sc.frame_set(1); _pl0 = plate.matrix_world.translation.copy()
tlo, thi = bbox(P("Tub_RD"))[0] - Vector(), None
_lo = Vector([min((o.matrix_world @ Vector(v))[i] for o in P("Tub_RD") for v in o.bound_box) for i in range(3)])
_hi = Vector([max((o.matrix_world @ Vector(v))[i] for o in P("Tub_RD") for v in o.bound_box) for i in range(3)])
co.point(Vector(((_lo.x + _hi.x) / 2 + 0.03, _lo.y, _lo.z + 0.65 * (_hi.z - _lo.z))), fx + 50, fs - 2, "tub")   # its front wall
cov = [o for o in P("Pod_Cover_RD") if side(o) < 0]
co.point(lambda fr: (lambda c_, t_: Vector((c_.x, c_.y, t_)))(bbox(cov)[0], max((o.matrix_world @ Vector(v)).z for o in cov for v in o.bound_box) - 0.004),
         fs + 12, fp - 2, "gear cover")
_plo = Vector([min((plate.matrix_world @ Vector(v))[i] for v in plate.bound_box) for i in range(3)])
_phi = Vector([max((plate.matrix_world @ Vector(v))[i] for v in plate.bound_box) for i in range(3)])
co.point(lambda fr: Vector((_phi.x - 0.035, _plo.y + 0.03, _phi.z)) + (plate.matrix_world.translation - _pl0), fp + 8, fp + 40, "electronics plate")
for i, (nm, lb) in enumerate((("UNO_R3", "Arduino UNO"), ("L298N_Module", "motor driver"), ("SG90_Servo", "servo"), ("HC_SR04", "ultrasonic sensor"))):
    co.point(P(nm), fp + 42 + i * 34, fp + 42 + i * 34 + 32, lb)
co.point(pc, fc + 22, fc + 62, "pin + snap cap")
co.point(key0, fk + 22, fk + 62, "wedge key")
co.point([s for s in P("Screw_M3x30_ISO7045") if (centre(s) - centre(mot)).length < 0.05] or P("Screw_M3x30_ISO7045"), fsc + 22, fsc + 58, "M3 × 30 screw")
co.bake()
json.dump({"fps": FPS, "frames": f, "start": {k: (v - 1) / FPS for k, v in SEC.items()}},
          open(os.path.join(AUD, "design_timing.json"), "w"), indent=1)
print("frames:", f, " seconds:", round(f / FPS, 1), SEC, "plate caps", len(plate_caps))
bpy.ops.wm.save_as_mainfile(filepath=OUT)
