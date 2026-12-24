"""Tutorial video, assembly chapter: the parts move into place in the build order of cad/README.md.
Each step starts on the narration sentence that names it (build/audio/3.x.srt from tts.py).
Run: blender -b build/rover8.blend -P animate_assembly.py -- build/rover8_assembly.blend"""
import bpy, sys, os, math, re, csv, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "build", "audio")
FPS = 30
sc = bpy.context.scene
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.001; cam.data.lens = 50

parts = {}
for o in bpy.data.objects:
    if o.get("part"): parts.setdefault(o["part"], []).append(o)

# ---------- helpers
def vis(o, f, show):
    o.hide_render = not show; o.hide_viewport = not show
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)

def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    return (lo + hi) / 2, (hi - lo).length

def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = tgt + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)

T_MOVE = 24
def fly(o, f, off, dur=T_MOVE):
    """o appears at its final place + off at frame f and eases in"""
    end = o.location.copy()
    vis(o, 1, False); vis(o, f, True)
    o.location = end + Vector(off); o.keyframe_insert("location", frame=f)
    o.location = end; o.keyframe_insert("location", frame=f + dur)
    return f + dur

def fly_all(objs, f, off_fn, gap=6, dur=T_MOVE):
    last = f
    for i, o in enumerate(objs):
        last = fly(o, f + i * gap, off_fn(o), dur)
    return last

def centre(o): return bbox([o])[0]
def side(o): return 1.0 if centre(o).y > 0 else -1.0
def long_axis(o):
    m = o.matrix_world.to_3x3(); d = [(m.col[i].normalized(), o.dimensions[i]) for i in range(3)]
    return max(d, key=lambda t: t[1])[0]

# ---------- narration timing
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

# ---------- sort the parts into build steps
tub = parts["Tub_RD"][0]
caps = parts["UNO_Peg_Cap"]
uno, l298 = parts["UNO_R3"][0], parts["L298N_Module"][0]
def inside_xy(o, box_obj, pad=0.004):
    ps = [box_obj.matrix_world @ Vector(c) for c in box_obj.bound_box]; p = centre(o)
    return all(min(q[i] for q in ps) - pad <= p[i] <= max(q[i] for q in ps) + pad for i in (0, 1))
cap_drawer = min(caps, key=lambda o: centre(o).z)
rest = [c for c in caps if c is not cap_drawer]
cap_uno = [c for c in rest if inside_xy(c, uno)]
cap_l298 = [c for c in rest if inside_xy(c, l298) and c not in cap_uno]
cap_plate = [c for c in rest if c not in cap_uno and c not in cap_l298]
print("caps: drawer 1, plate", len(cap_plate), "uno", len(cap_uno), "l298", len(cap_l298))

everything = [o for ol in parts.values() for o in ol if o is not tub]
for o in everything: vis(o, 1, False)
UP = Vector((0, 0, 1))
def up(d): return lambda o: UP * d
def out_y(d): return lambda o: Vector((0, side(o) * d, 0))
def along_out(d):
    def fn(o):
        ax = long_axis(o); c = centre(o)
        return ax * (d if ax.dot(c) > 0 else -d)
    return fn
def along_in(d):
    return lambda o: -along_out(d)(o)

TOP, SIDE, REAR, FRONT, HIGH = (0.6, -0.75, 0.8), (0.2, -1.0, 0.45), (-1.0, -0.55, 0.7), (1.0, -0.55, 0.6), (0.35, -0.45, 1.0)
SEC_START = {}
f = 1
# intro: the empty tub
c0, s0 = bbox([tub])
shot(f, c0, (0.7, -0.6, 0.8), 0.5); shot(f + 45, c0, (0.6, -0.75, 0.8), 0.45); f += 45

def step(sid, kw, objs, off_fn, view, dist=None, gap=6, then=None):
    """start the step on its sentence; returns the frame the last part is seated"""
    fs = SEC_START[sid] + int(cue(sid, kw) * FPS)
    c, s = bbox(objs)
    d = dist or min(max(1.2 * s + 0.06, 0.12), 0.5)
    shot(fs - 5, c, view, d)
    end = fly_all(objs, fs, off_fn, gap)
    for objs2, fn2, gap2 in (then or []):
        end = fly_all(objs2, end - 6, fn2, gap2)
    shot(end + 10, c, view, d * 0.97)
    return end

def section(sid, f):
    SEC_START[sid] = f
    return f + int(math.ceil(DUR[sid] * FPS)) + 20

# 3.1 drivetrain
f_next = section("3.1", f)
motors = parts["TT_Motor"]
step("3.1", "First the two motors", motors, up(0.09), HIGH, gap=10,
     then=[(parts["Screw_M3x30_ISO7045"], along_out(0.045), 5), (parts["Nut_M3_ISO4032"], along_in(0.02), 5)])
gears = parts["Gear_Motor_16T_m1.5_DD"] + parts["Gear_Idler_16T_m1.5"] + parts["Gear_Wheel_24T_m1.5"]
gears.sort(key=lambda o: (side(o), centre(o).x))
step("3.1", "Next come the gears", gears, out_y(0.05), SIDE, dist=0.42, gap=3)
step("3.1", "Then the gear covers", parts["Pod_Cover_RD"], out_y(0.08), SIDE, dist=0.42, gap=8,
     then=[(parts["WedgeKey_RD"], up(0.04), 4)])
wheels = sorted(parts["Wheel_OnePiece"] + parts["Wheel_OnePiece_L"], key=lambda o: (side(o), centre(o).x))
step("3.1", "Then the eight wheels", wheels, out_y(0.08), SIDE, dist=0.48, gap=5)
f = f_next

# 3.2 tub: battery into the drawer (outside the robot), drawer slides in, cap, switch, breadboard + 9 V
f_next = section("3.2", f)
drawer, bat4 = parts["Drawer_RD"][0], parts["Battery_4xAA"][0]
OUTX = Vector((-0.15, 0, 0))
fb = SEC_START["3.2"] + int(cue("3.2", "The four AA") * FPS)
cb, sb = bbox([drawer, bat4])
shot(fb - 5, cb + OUTX * 0.6, REAR, 0.32)
for o in (drawer, bat4):
    end = o.location.copy(); vis(o, 1, False); vis(o, fb, True)
    o.location = end + OUTX; o.keyframe_insert("location", frame=fb)
bat_end = bat4.location.copy() - OUTX
bat4.location = bat_end + OUTX + UP * 0.07; bat4.keyframe_insert("location", frame=fb)
bat4.location = bat_end + OUTX; bat4.keyframe_insert("location", frame=fb + T_MOVE)
fd = SEC_START["3.2"] + int(cue("3.2", "The drawer slides") * FPS)
shot(fd - 5, cb + OUTX * 0.4, REAR, 0.32)
for o in (drawer, bat4):
    o.location = o.location; o.keyframe_insert("location", frame=fd)
    o.location = o.location - OUTX; o.keyframe_insert("location", frame=fd + 36)
fly(cap_drawer, fd + 36, Vector((-0.03, 0, 0)))
shot(fd + 60, cb, REAR, 0.30)
step("3.2", "The rocker switch", parts["KCD11_Rocker_Switch"], lambda o: Vector((-0.04, 0, 0)), REAR, dist=0.20)
step("3.2", "The breadboard", parts["Breadboard_Mini"] + parts["Battery_9V"], up(0.10), HIGH, dist=0.30, gap=14)
f = f_next

# 3.3 electronics plate
f_next = section("3.3", f)
step("3.3", "Now the electronics plate", parts["Plate_RD"], up(0.12), TOP, dist=0.45, then=[(cap_plate, up(0.025), 5)])
step("3.3", "The Arduino UNO", [uno], up(0.06), TOP, dist=0.20, then=[(cap_uno, up(0.02), 4), (parts["ESP8266_Shield"], up(0.04), 1)])
step("3.3", "The L298N", [l298], up(0.06), TOP, dist=0.18, then=[(cap_l298, up(0.02), 4)])
step("3.3", "At the front", parts["SG90_Servo"], up(0.07), FRONT, dist=0.20,
     then=[(parts["SG90_Horn"], up(0.03), 1), (parts["Sensor_Bracket_V2"], up(0.04), 1), (parts["Screw_M2x8_PT_pan"], up(0.02), 1)])
step("3.3", "The ultrasonic sensor", parts["HC_SR04"], lambda o: Vector((0.05, 0, 0)), FRONT, dist=0.18,
     then=[(parts["Sensor_Pin_Cap"], lambda o: Vector((0.025, 0, 0)), 4)])
f = f_next

# outro: slow orbit around the finished, unwired robot
call, sall = bbox(everything + [tub])
for k in range(5):
    az = math.radians(-50 + 25 * k)
    shot(f + k * 30, call, (math.cos(az), math.sin(az), 0.75), 0.55)
f += 120
sc.frame_start, sc.frame_end = 1, f

def fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action: return []
    from bpy_extras import anim_utils
    cb_ = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb_.fcurves) if cb_ else []
for ob in (cam, target):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
json.dump({"fps": FPS, "frames": f, "start": {k: (v - 1) / FPS for k, v in SEC_START.items()}},
          open(os.path.join(AUD, "assembly_timing.json"), "w"), indent=1)
# ---------- pointer arrows on the sentence that names each part
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import callouts as CO
co = CO.Callouts(sc, cam)
def P_(*names): return [o for n in names for o in parts.get(n, [])]
ARROWS = [("3.1", "First the two motors", P_("TT_Motor"), "TT gear motors", 1.2),
          ("3.1", "Next come the gears", P_("Gear_Wheel_24T_m1.5"), "gear train", 1.0),
          ("3.1", "Then the gear covers", P_("Pod_Cover_RD"), "gear cover", 1.8),
          ("3.1", "Then the eight wheels", P_("Wheel_OnePiece", "Wheel_OnePiece_L"), "TPU wheel", 1.0),
          ("3.2", "The four AA", P_("Battery_4xAA"), "4 × AA pack", 1.5),
          ("3.2", "The drawer slides", P_("Drawer_RD"), "battery drawer", 1.0),
          ("3.2", "The rocker switch", P_("KCD11_Rocker_Switch"), "rocker switch", 0.8),
          ("3.2", "The breadboard", P_("Breadboard_Mini"), "mini breadboard", 1.2),
          ("3.2", "The breadboard", P_("Battery_9V"), "9 V block", 2.2),
          ("3.3", "Now the electronics plate", P_("Plate_RD"), "electronics plate", 1.0),
          ("3.3", "The Arduino UNO", P_("UNO_R3"), "Arduino UNO", 0.8),
          ("3.3", "The Arduino UNO", P_("ESP8266_Shield"), "ESP8266 WiFi shield", 2.6),
          ("3.3", "The L298N", P_("L298N_Module"), "L298N motor driver", 0.8),
          ("3.3", "At the front", P_("SG90_Servo"), "SG90 servo", 0.8),
          ("3.3", "At the front", P_("Sensor_Bracket_V2"), "sensor bracket", 2.4),
          ("3.3", "The ultrasonic sensor", P_("HC_SR04"), "HC-SR04 sensor", 0.8)]
ons = [SEC_START[s_] + int((cue(s_, k_) + d_) * FPS) for s_, k_, _o, _l, d_ in ARROWS]
for i, (sid, kw, objs, label, delay) in enumerate(ARROWS):
    if not objs: print("callout: no part for", label); continue
    nxt = min([o_ for j, o_ in enumerate(ons) if j > i and ARROWS[j][1] != kw] or [10 ** 6])
    co.point(objs, ons[i], min(ons[i] + int(2.6 * FPS), nxt - 2), label)
co.bake()
print("frames:", f, " seconds:", round(f / FPS, 1), {k: v for k, v in SEC_START.items()})
bpy.ops.wm.save_as_mainfile(filepath=OUT)
