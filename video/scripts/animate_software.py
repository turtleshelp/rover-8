"""Tutorial video, software chapter: a laptop's USB cable plugs into the UNO, the shield's two jumper caps come off,
the sketch uploads (drawn editor screen), the caps go back on; then a phone (overlay) joins the Rover8 network,
the robot drives forward and stops 20 cm before an obstacle. Each step starts on its narration sentence.
Run: blender -b build/rover8_wired.blend -P animate_software.py -- build/rover8_software.blend"""
import bpy, bmesh, sys, os, math, re, csv, json
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "build", "audio"); SCR = os.path.join(HERE, "build", "screens"); CODE = os.path.join(HERE, "build", "code")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as C
FPS = 30
sc = bpy.context.scene
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.001; cam.data.lens = 50
new_coll = bpy.data.collections.new("Software"); sc.collection.children.link(new_coll)

parts = {}
for o in bpy.data.objects:
    if o.get("part"): parts.setdefault(o["part"], []).append(o)
P = lambda n: parts[n][0]

def vis(o, f, show):
    o.hide_render = not show; o.hide_viewport = not show
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)
def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    return lo, hi
def centre(objs): lo, hi = bbox(objs); return (lo + hi) / 2
def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = Vector(tgt) + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)
def keyloc(o, f, loc):
    o.location = loc; o.keyframe_insert("location", frame=f)
def boxmesh(name, size, mat, parent=None, bevel=0.0006):
    me = bpy.data.meshes.new(name); sx, sy, sz = (s / 2 for s in size)
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); new_coll.objects.link(o)
    if parent: o.parent = parent
    if bevel:
        bv = o.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = 2
    return o
def img_mat(name, path, alpha=False):
    img = bpy.data.images.load(path, check_existing=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(tx.outputs[0], em.inputs[0])
    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tx.outputs["Alpha"], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    return m, img
def quad(name, w, h, mat, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv[i].uv = co
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); new_coll.objects.link(o)
    if parent: o.parent = parent
    return o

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
SEC = {}
def at(sid, kw, plus=0.0): return SEC[sid] + int((cue(sid, kw) + plus) * FPS)

# ---------- robot root (drives in 5.2) + wheel pivots (spin)
EXCL = {cam.name, target.name}
root = bpy.data.objects.new("RobotRoot", None); sc.collection.objects.link(root)
for o in list(bpy.data.objects):
    if o is root or o.name in EXCL or o.type in ("LIGHT", "CAMERA") or o.name == "Floor" or o.parent is not None: continue
    if o.users_collection and o.users_collection[0] is new_coll: continue
    o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
bpy.context.view_layer.update()
pivots = []
for o in parts["Wheel_OnePiece"] + parts["Wheel_OnePiece_L"]:
    c = centre([o])
    pv = bpy.data.objects.new("WheelPivot", None); sc.collection.objects.link(pv); pv.parent = root; pv.location = c
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy(); o.parent = pv; o.matrix_parent_inverse = pv.matrix_world.inverted(); o.matrix_world = mw
    pivots.append(pv)

# ---------- shield jumper caps: cut them out of the shield mesh, rebuild as separate objects at the same place
shield = P("ESP8266_Shield")
bm = bmesh.new(); bm.from_mesh(shield.data); bm.verts.ensure_lookup_table()
seen, kill = set(), []
for v in bm.verts:
    if v in seen: continue
    isl, stack = [], [v]
    while stack:
        w = stack.pop()
        if w in seen: continue
        seen.add(w); isl.append(w); stack += [e.other_vert(w) for e in w.link_edges]
    zs = [w.co.z * 1000 for w in isl]
    if abs(min(zs) - 4.1) < 0.05 and abs(max(zs) - 10.0) < 0.05: kill.append(isl)
cap_boxes = []
for isl in kill:
    lo = Vector([min(w.co[i] for w in isl) for i in range(3)]); hi = Vector([max(w.co[i] for w in isl) for i in range(3)])
    cap_boxes.append((lo, hi))
bmesh.ops.delete(bm, geom=[w for isl in kill for w in isl], context="VERTS"); bm.to_mesh(shield.data); bm.free()
blk = next((m for m in shield.data.materials if m and "black" in m.name.lower()), shield.data.materials[0])
jcaps = []
for i, (lo, hi) in enumerate(cap_boxes):
    o = boxmesh(f"ShieldJumperCap{i}", tuple(hi - lo), blk, parent=shield, bevel=0.00015)
    o.matrix_parent_inverse = Matrix.Identity(4); o.location = (lo + hi) / 2; jcaps.append(o)
print("jumper caps cut:", len(jcaps))
bpy.context.view_layer.update()

# ---------- laptop + USB cable
uno = P("UNO_R3")
port = uno.matrix_world @ Vector((-6.35e-3, 38.0e-3, 7.1e-3))
d = (uno.matrix_world.to_3x3() @ Vector((-1, 0, 0))).normalized()
side = Vector((d.x, d.y, 0)).normalized()
print("USB port", [round(x * 1000) for x in port], "faces", [round(x, 2) for x in d])
alu = C.M("laptop_alu", (0.32, 0.33, 0.35), 0.35, 0.9); dark = C.M("laptop_dark", (0.02, 0.02, 0.025), 0.4)
key_m = C.M("laptop_keys", (0.05, 0.05, 0.055), 0.6); cab_m = C.M("usb_cable", (0.02, 0.02, 0.02), 0.45)
plug_m = C.M("usb_plug", (0.75, 0.75, 0.77), 0.25, 1.0)
LP = port + side * 0.34 + Vector((-0.20, 0, 0)); LP.z = 0.0
yaw = math.atan2(side.y, side.x) + math.pi / 2         # laptop front faces away from the robot (toward the camera)
lap = bpy.data.objects.new("Laptop", None); new_coll.objects.link(lap)
lap.location = LP; lap.rotation_euler = (0, 0, yaw)
base = boxmesh("LaptopBase", (0.30, 0.20, 0.014), alu, lap, 0.003); base.location = (0, 0, 0.007)
kb = boxmesh("LaptopKeys", (0.26, 0.09, 0.001), key_m, lap, 0); kb.location = (0, 0.035, 0.0145)
hinge = bpy.data.objects.new("LaptopHinge", None); new_coll.objects.link(hinge); hinge.parent = lap
hinge.location = (0, 0.10, 0.014); hinge.rotation_euler = (math.radians(-12), 0, 0)
lid = boxmesh("LaptopLid", (0.30, 0.006, 0.19), alu, hinge, 0.003); lid.location = (0, 0, 0.095)
bez = boxmesh("LaptopBezel", (0.29, 0.001, 0.18), dark, hinge, 0); bez.location = (0, -0.0035, 0.095)
scr_quads = {}
for st in ("idle", "up", "done"):
    m, _ = img_mat("ide_" + st, os.path.join(SCR, f"ide_{st}.png"))
    q = quad("Screen_" + st, 0.272, 0.170, m, hinge); q.location = (0, -0.0041, 0.097); q.rotation_euler = (math.pi / 2, 0, 0)
    scr_quads[st] = q
bpy.context.view_layer.update()
lap_port = lap.matrix_world @ Vector((0.15, 0.02, 0.007))
plug = boxmesh("USBPlug", (0.012, 0.016, 0.011), plug_m, None, 0.0008)
q = Vector((0, -1, 0)).rotation_difference(d); plug.rotation_mode = "QUATERNION"; plug.rotation_quaternion = q
seated = port + d * 0.002; start = port + d * 0.045
plug2 = boxmesh("USBPlugLaptop", (0.016, 0.012, 0.007), plug_m, None, 0.0006); plug2.location = lap_port + Vector((0.008, 0, 0)).copy()
p0 = seated + d * 0.009
pts = [p0, p0 + d * 0.03, p0 + d * 0.07 + Vector((0, 0, -0.01)), p0 + d * 0.10 + Vector((0, 0, -0.06)),
       Vector((lap_port.x + 0.10, lap_port.y + side.y * -0.02, 0.006)), lap_port + Vector((0.05, 0, -0.001)), lap_port + Vector((0.016, 0, 0))]
pts[3].z = max(pts[3].z, 0.03)
def chaikin(ps, n):
    for _ in range(n):
        q_ = [ps[0]]
        for a, b in zip(ps[:-1], ps[1:]): q_ += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        ps = q_ + [ps[-1]]
    return ps
pts = chaikin(pts, 4)
cu = bpy.data.curves.new("USBCable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0018; cu.bevel_resolution = 3
sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
cu.materials.append(cab_m); cu.use_fill_caps = True
cable = bpy.data.objects.new("USBCable", cu); new_coll.objects.link(cable)
cu.bevel_factor_mapping_end = "SPLINE"

# ---------- phone overlay (camera-parented, left side) + code PiP (top right)
phones = {}
PHONES = ["phone_wifi", "phone_app_drive", "phone_app_stop"] + [f"phone_app_scan{i}" for i in range(5)]
for n in PHONES:
    m, img = img_mat(n, os.path.join(SCR, n + ".png"), alpha=True)
    h = 0.0037; w = h * img.size[0] / img.size[1]
    o = quad(n, w, h, m, cam); o.location = (-0.0036 + 0.00018 + w / 2, -0.00005, -0.0100); phones[n] = o
def pip(pid, f_on, f_off):
    m, img = img_mat("pip_" + pid, os.path.join(CODE, pid + ".png"))
    w = 0.0030; h = w * img.size[1] / img.size[0]
    o = quad("PiP_" + pid, w, h, m, cam); o.location = (0.0036 - 0.00012 - w / 2, 0.002025 - 0.00012 - h / 2, -0.0101)
    vis(o, 1, False); vis(o, f_on, True); vis(o, f_off, False)

# ---------- obstacle + 20 cm marker
hc_lo, hc_hi = bbox([P("HC_SR04")])
D = 0.40                                      # drive distance
box_x = hc_hi.x + D + 0.20
card = C.M("cardboard", (0.42, 0.28, 0.14), 0.8)
obst = boxmesh("Obstacle", (0.12, 0.30, 0.16), card, None, 0.002); obst.location = (box_x + 0.06, 0.0, 0.08)
red = C.M("marker_red", (0.75, 0.02, 0.02), 0.5)
mz = (hc_lo.z + hc_hi.z) / 2
bar = boxmesh("Marker", (0.20, 0.002, 0.002), red, None, 0); bar.location = (hc_hi.x + D + 0.10, (hc_lo.y + hc_hi.y) / 2, mz)
tcu = bpy.data.curves.new("MarkerText", "FONT"); tcu.body = "20 cm"; tcu.size = 0.03; tcu.align_x = "CENTER"; tcu.materials.append(red)
mtxt = bpy.data.objects.new("MarkerText", tcu); new_coll.objects.link(mtxt)
mtxt.location = (hc_hi.x + D + 0.10, (hc_lo.y + hc_hi.y) / 2, mz + 0.012); mtxt.rotation_euler = (math.pi / 2, 0, 0)

# ---------- timeline
f = 1
robot_c = centre(parts["Plate_RD"]); mid = (robot_c + LP) / 2 + Vector((0, 0, 0.04))
for o in (plug, plug2, cable, obst, bar, mtxt, *jcaps, *phones.values(), *scr_quads.values()):
    if o not in jcaps: vis(o, 1, False)
vis(lap, 1, True)
for ch in lap.children_recursive:
    if ch.name.startswith("Screen_"): continue
    vis(ch, 1, True)
vis(scr_quads["idle"], 1, True)

# 5.1 upload
SEC["5.1"] = f = 20
shot(1, mid, (0.45, -1.0, 0.6), 0.85); shot(f + 60, mid, (0.35, -1.0, 0.55), 0.80)
fp = f + 30
vis(plug, fp, True); keyloc(plug, fp, start); keyloc(plug, fp + 14, seated)
vis(cable, fp + 14, True); cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=fp + 14)
cu.bevel_factor_end = 1.0; cu.keyframe_insert("bevel_factor_end", frame=fp + 50); vis(plug2, fp + 50, True)
jc = centre(jcaps)
fs = at("5.1", "The WiFi shield")
shot(fs - 22, mid, (0.35, -1.0, 0.55), 0.80); shot(fs - 8, jc, (0.25, -0.45, 1.0), 0.40)   # up and over the laptop lid
shot(fs + 6, jc, (-0.25, 0.55, 1.0), 0.10)
fj = at("5.1", "So before", 0.8)
for i, o in enumerate(jcaps):
    home = o.location.copy(); s0 = fj + i * 14
    keyloc(o, s0, home); keyloc(o, s0 + 10, home + Vector((0, 0, 0.014))); keyloc(o, s0 + 18, home + Vector((0, -0.02, 0.02)))
    vis(o, 1, True); vis(o, s0 + 19, False); o["home"] = home
shot(fj + 40, jc, (-0.3, 0.5, 1.0), 0.10)
fu = at("5.1", "Upload the sketch")
bpy.context.view_layer.update()
sc_c = scr_quads["idle"].matrix_world.translation.copy(); print("screen centre", [round(x * 1000) for x in sc_c])
scr_n = (hinge.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
shot(fu - 20, jc, (0.25, -0.45, 1.0), 0.40); shot(fu - 2, sc_c, scr_n + Vector((0.12, 0, 0.08)), 0.36)
shot(fu + 56, sc_c, scr_n + Vector((0.08, 0, 0.06)), 0.35)
for st, a, b in (("idle", 1, fu + 4), ("up", fu + 4, fu + 52), ("done", fu + 52, 10 ** 6)):
    if st != "idle": vis(scr_quads[st], 1, False)
    vis(scr_quads[st], a, True); vis(scr_quads[st], b, False)
fb = fu + 72
shot(fb - 14, jc, (0.25, -0.45, 1.0), 0.40); shot(fb, jc, (-0.25, 0.55, 1.0), 0.10)
for i, o in enumerate(jcaps):
    home = Vector(o["home"]); s0 = fb + 12 + i * 14
    vis(o, s0, True); keyloc(o, s0, home + Vector((0, -0.02, 0.02))); keyloc(o, s0 + 8, home + Vector((0, 0, 0.014))); keyloc(o, s0 + 18, home)
f = max(SEC["5.1"] + int(DUR["5.1"] * FPS) + 15, fb + 12 + 14 * len(jcaps) + 30)

# 5.2 drive
SEC["5.2"] = f
cu.keyframe_insert("bevel_factor_end", frame=f); cu.bevel_factor_end = 0.0; cu.keyframe_insert("bevel_factor_end", frame=f + 20)
keyloc(plug, f, seated); keyloc(plug, f + 10, start); vis(plug, f + 11, False); vis(cable, f + 21, False); vis(plug2, f + 21, False)
side_view = (0.12, -1.0, 0.32)
rc = centre(parts["Plate_RD"]); FOLLOW = Vector((rc.x + 0.13, rc.y, 0.07))   # robot sits right of the phone overlay
shot(f + 25, FOLLOW, side_view, 0.85)
vis(lap, f + 30, False)
for ch in lap.children_recursive: vis(ch, f + 30, False)
vis(obst, f + 25, True)
fw = f + 20
fa = at("5.2", "Connect your phone")
vis(phones["phone_wifi"], fw, True); vis(phones["phone_wifi"], fa + 20, False)
fh = at("5.2", "Hold the arrow"); ft = at("5.2", "Tap Scan"); fi = at("5.2", "If something")
D1 = 0.15                                     # first drive, then stop and scan, then on to the obstacle
def drive(f0, f1, x0, x1):
    keyloc(root, f0, Vector((x0, 0, 0))); keyloc(root, f1, Vector((x1, 0, 0)))
    for pv in pivots:
        pv.rotation_euler.y = x0 / 0.028; pv.keyframe_insert("rotation_euler", index=1, frame=f0)
        pv.rotation_euler.y = x1 / 0.028; pv.keyframe_insert("rotation_euler", index=1, frame=f1)
    for k in range(0, 9):
        t = k / 8; fk = int(f0 + t * (f1 - f0)); xk = x0 + (x1 - x0) * (1 - math.cos(math.pi * t)) / 2
        shot(fk, FOLLOW + Vector((xk + 0.03 * (xk / D), 0, 0)), side_view, 0.85)
vis(phones["phone_app_drive"], fa + 20, True)
fd0 = fh + 8; fd1 = ft - 6
drive(fd0, fd1, 0.0, D1)
vis(phones["phone_app_drive"], ft, False)
sc_frames = [ft + int(k * (fi - ft) / 5) for k in range(6)]
for i in range(5):                            # the radar fills while the sensor sweeps
    vis(phones[f"phone_app_scan{i}"], sc_frames[i], True); vis(phones[f"phone_app_scan{i}"], sc_frames[i + 1], False)
f2 = fi + int(1.6 * FPS)
vis(phones["phone_app_drive"], fi, True); vis(phones["phone_app_drive"], f2, False)
drive(fi, f2, D1, D)
fd1 = f2
vis(phones["phone_app_stop"], fd1, True)
fend = SEC["5.2"] + int(DUR["5.2"] * FPS) + 45
vis(phones["phone_app_stop"], fend, False)
vis(bar, fd1 + 8, True); vis(mtxt, fd1 + 8, True)
gap_c = Vector((hc_hi.x + D + 0.02, 0, mz))
shot(fd1 + 20, gap_c, (0.12, -1.0, 0.35), 0.75); shot(fend, gap_c, (0.2, -1.0, 0.38), 0.72)
pip("cfg_obstacle", fi, fend - 3)
f = fend
sc.frame_start, sc.frame_end = 1, f

def fcurves(ob, data=False):
    ad = (ob.data if data else ob).animation_data
    if not ad or not ad.action: return []
    from bpy_extras import anim_utils
    cb_ = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb_.fcurves) if cb_ else []
for ob in (cam, target):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
for ob in [root] + pivots:                     # drive: same easing on body and wheels so they never slip
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "SINE"; kp.easing = "EASE_IN_OUT"
json.dump({"fps": FPS, "frames": f, "start": {k: (v - 1) / FPS for k, v in SEC.items()}},
          open(os.path.join(AUD, "software_timing.json"), "w"), indent=1)
# ---------- pointer arrows
import callouts as CO
co = CO.Callouts(sc, cam)
def on_phone(name, px, py):               # a point on the phone overlay image (600 x 1220 px)
    q = phones[name]; w_, h_ = q.dimensions.x, q.dimensions.y
    return lambda fr: q.matrix_world @ Vector(((px / 600 - 0.5) * w_, (0.5 - py / 1220) * h_, 0))
co.point(lambda fr: plug.matrix_world.translation.copy(), fp + 16, fp + 70, "USB")
fwj = at("5.1", "The WiFi shield", 2.4)
co.point(jcaps, fwj, fj + 2, "jumper caps · columns 0 + 1")
co.point(on_phone("phone_wifi", 160, 232), fw + 10, fa + 18, "Rover8 · cpps2026")
co.point(on_phone("phone_app_drive", 296, 716), fh + 2, fh + 45, "hold to drive")
fsp = at("5.2", "The status panel")
co.point(on_phone("phone_app_drive", 95, 292), fsp + 4, ft - 2, "distance ahead")
co.point(on_phone("phone_app_scan0", 495, 605), ft + 4, ft + 40, "Scan")
co.point(P("HC_SR04"), ft + 42, at("5.2", "Every echo") - 2, "sensor on the servo")
co.point(on_phone("phone_app_scan2", 300, 840), at("5.2", "Every echo", 0.3), fi - 2, "echoes on the radar")
co.point(Vector((box_x + 0.004, -0.06, 0.13)), fi + 4, fd1 - 4, "obstacle")
co.point(on_phone("phone_app_stop", 85, 498), fd1 + 10, fend - 4, "OBSTACLE", where=(1.0, -0.9))
co.bake()
print("frames:", f, " seconds:", round(f / FPS, 1), SEC)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
