"""Tutorial video, 3D printing chapter: a self-made bed-slinger printer (generic, no brand look) prints the tub,
then a set of gears, then a right and a left wheel, layer by layer. Each print starts on the narration sentence
that names it (build/audio/2.x.srt from tts.py).
Growth: every printed copy has an object property "grow" (world z of the current layer); its material hides
everything above it, quantised to visible layer steps. The nozzle follows the layer, the bed slides in y.
Run: blender -b build/rover8.blend -P animate_printing.py -- build/rover8_printing.blend"""
import bpy, sys, os, math, re, csv, json, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "build", "audio")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as C
FPS = 30
random.seed(4)
sc = bpy.context.scene
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.002; cam.data.lens = 50
coll = bpy.data.collections.new("Printer"); sc.collection.children.link(coll)

parts = {}
for o in bpy.data.objects:
    if o.get("part"): parts.setdefault(o["part"], []).append(o)
for ol in parts.values():                      # the robot itself is not in this chapter
    for o in ol: o.hide_render = o.hide_viewport = True

def vis(o, f, show):
    o.hide_render = not show; o.hide_viewport = not show
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)

def box(name, size, loc, mat, parent=None):
    me = bpy.data.meshes.new(name); sx, sy, sz = (s / 2 for s in size)
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc
    if parent: o.parent = parent
    bv = o.modifiers.new("bevel", "BEVEL"); bv.width = min(size) * 0.12; bv.segments = 2
    return o

def cyl(name, r1, r2, h, loc, mat, parent=None, n=24):
    me = bpy.data.meshes.new(name)
    v = [(r1 * math.cos(2 * math.pi * i / n), r1 * math.sin(2 * math.pi * i / n), 0) for i in range(n)] + \
        [(r2 * math.cos(2 * math.pi * i / n), r2 * math.sin(2 * math.pi * i / n), h) for i in range(n)]
    fc = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    me.from_pydata(v, [], fc); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = loc
    if parent: o.parent = parent
    for p in me.polygons: p.use_smooth = True
    return o

# ---------- printer (dimensions roughly of a 250 x 210 mm bed-slinger)
alu = C.M("alu_dark", (0.06, 0.06, 0.065), 0.35, 0.8)
black = C.M("printer_black", (0.015, 0.015, 0.017), 0.5)
steel = C.M("rod_steel", (0.75, 0.75, 0.77), 0.15, 1.0)
pei = C.M("pei_sheet", (0.42, 0.29, 0.12), 0.55, 0.6)
brass = C.M("brass", (0.8, 0.55, 0.2), 0.25, 1.0)
screen = C.M("lcd", (0.02, 0.05, 0.08), 0.2, 0, emit=(0.05, 0.25, 0.4))
X0 = Vector((0.0, 0.0, 0.0))
base = box("PR_base", (0.36, 0.44, 0.045), (0, 0, 0.0225), alu)
for x in (-0.07, 0.07): cyl("PR_yrod", 0.004, 0.004, 0.40, (x, -0.20, 0.052), steel).rotation_euler = (-math.pi / 2, 0, 0)
box("PR_lcd_box", (0.12, 0.05, 0.06), (0, -0.235, 0.035), black).rotation_euler = (math.radians(-20), 0, 0)
box("PR_lcd", (0.08, 0.002, 0.04), (0, -0.262, 0.045), screen).rotation_euler = (math.radians(-20), 0, 0)
BED_Z = 0.072                                   # top of the print sheet
bed = box("PR_bed", (0.26, 0.22, 0.008), (0, 0, BED_Z - 0.005), black)
sheet = box("PR_sheet", (0.254, 0.214, 0.0015), (0, 0, 0.0043), pei, parent=bed)
for x in (-0.18, 0.18):
    box("PR_zcol", (0.035, 0.035, 0.42), (x, 0.03, 0.045 + 0.21), alu)
    cyl("PR_zrod", 0.004, 0.004, 0.40, (x * 0.86, 0.03, 0.05), steel)
box("PR_top", (0.395, 0.035, 0.03), (0, 0.03, 0.48), alu)
gantry = box("PR_gantry", (0.37, 0.03, 0.03), (0, 0.03, 0.15), black)
for dz in (-0.009, 0.009): cyl("PR_xrod", 0.003, 0.003, 0.34, (-0.17, -0.018, dz), steel, parent=gantry).rotation_euler = (0, math.pi / 2, 0)
head = box("PR_head", (0.055, 0.04, 0.075), (0, -0.035, 0.0), black, parent=gantry)   # carriage + extruder
fan = cyl("PR_fan", 0.014, 0.014, 0.003, (0, -0.0215, 0.005), alu, parent=head); fan.rotation_euler = (math.pi / 2, 0, 0)
noz = cyl("PR_nozzle", 0.0045, 0.0007, 0.008, (0, 0.0, -0.0375), brass, parent=head); noz.rotation_euler = (math.pi, 0, 0)
NOZ_DROP = 0.0375 + 0.008                       # gantry centre -> nozzle tip



# ---------- growing material: hides everything above the object's "grow" height, in visible layer steps
LAYER = 0.0008                                  # drawn layer height (real 0.2 mm would be invisible on screen)
def grow_mat(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); mix = N.new("ShaderNodeMixShader")
    pb = N.new("ShaderNodeBsdfPrincipled"); pb.inputs["Base Color"].default_value = (*col, 1); pb.inputs["Roughness"].default_value = rough
    tr = N.new("ShaderNodeBsdfTransparent")
    geo = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ")
    q = N.new("ShaderNodeMath"); q.operation = "SNAP"; q.inputs[1].default_value = LAYER
    at = N.new("ShaderNodeAttribute"); at.attribute_type = "OBJECT"; at.attribute_name = "grow"
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"
    L.new(geo.outputs["Position"], sep.inputs[0]); L.new(sep.outputs[2], q.inputs[0])
    L.new(q.outputs[0], gt.inputs[0]); L.new(at.outputs["Fac"], gt.inputs[1])
    # layer lines: a faint darker stripe at every layer on the visible part
    wv = N.new("ShaderNodeMath"); wv.operation = "PINGPONG"; wv.inputs[1].default_value = LAYER / 2
    L.new(sep.outputs[2], wv.inputs[0])
    st = N.new("ShaderNodeMapRange"); st.inputs["From Max"].default_value = LAYER / 2
    st.inputs["To Min"].default_value = 0.75; st.inputs["To Max"].default_value = 1.0
    L.new(wv.outputs[0], st.inputs["Value"])
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    mul.inputs[6].default_value = (*col, 1); L.new(st.outputs["Result"], mul.inputs[7])
    L.new(mul.outputs[2], pb.inputs["Base Color"])
    L.new(gt.outputs[0], mix.inputs[0]); L.new(pb.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs[0])
    for attr, val in (("surface_render_method", "DITHERED"), ("use_transparent_shadow", True)):
        try: setattr(m, attr, val)
        except Exception: pass
    return m
PLA = grow_mat("print_PLA", (0.03, 0.03, 0.035), 0.55)
TPU = grow_mat("print_TPU", (0.01, 0.06, 0.75), 0.45)

def print_copy(src, rot, xy, mat, name):
    """copy of a robot part lying in print orientation on the sheet at bed-local (x, y)"""
    me = src.data.copy(); me.materials.clear(); me.materials.append(mat)
    R = (rot @ src.matrix_world.to_3x3()).to_4x4()
    vs = [R @ v.co for v in me.vertices]
    lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.parent = bed
    o.matrix_basis = Matrix.Translation(Vector((xy[0] - (lo.x + hi.x) / 2, xy[1] - (lo.y + hi.y) / 2, 0.005 - lo.z))) @ R
    o["grow"] = 0.0
    return o, (hi - lo)

FLAT = Matrix.Rotation(math.radians(90), 3, "X")  # gear / wheel axis (robot y) -> vertical
tub, tsz = print_copy(parts["Tub_RD"][0], Matrix.Identity(3), (0, 0), PLA, "Print_Tub")
gears = [print_copy(parts[p][0], FLAT, xy, PLA, "Print_" + p)[0] for p, xy in
         (("Gear_Wheel_24T_m1.5", (-0.05, 0.02)), ("Gear_Wheel_24T_m1.5", (0.0, 0.02)), ("Gear_Idler_16T_m1.5", (0.045, 0.02)),
          ("Gear_Motor_16T_m1.5_DD", (-0.025, -0.03)), ("Gear_Idler_16T_m1.5", (0.02, -0.03)))]
gears[1].data = gears[0].data
wheels = [print_copy(parts[p][0], FLAT, xy, TPU, "Print_" + p)[0] for p, xy in (("Wheel_OnePiece", (-0.04, 0)), ("Wheel_OnePiece_L", (0.04, 0)))]
for o in [tub] + gears + wheels: vis(o, 1, False)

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

def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = Vector(tgt) + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)

# ---------- captions (same style as the wiring chapter)
capbg_m = C.M("capbg_mat3", (0, 0, 0), 1.0); cap_m = C.M("caption_mat3", (1, 1, 1), 1.0, 0, emit=(1, 1, 1))
def caption(text, f_on, f_off):
    cu = bpy.data.curves.new("cap", "FONT"); cu.body = text; cu.size = 0.00017; cu.align_x = "LEFT"; cu.align_y = "BOTTOM"
    cu.materials.append(cap_m)
    o = bpy.data.objects.new("Cap", cu); sc.collection.objects.link(o); o.parent = cam
    o.location = (-0.00335, 0.00158, -0.01)   # top left: the bottom is kept free for the subtitles
    me = bpy.data.meshes.new("capbg"); w = 0.000098 * len(text) + 0.0003
    me.from_pydata([(-0.00345, 0.00148, -0.01002), (-0.00345 + w, 0.00148, -0.01002), (-0.00345 + w, 0.00188, -0.01002), (-0.00345, 0.00188, -0.01002)], [], [(0, 1, 2, 3)])
    me.materials.append(capbg_m)
    bg = bpy.data.objects.new("CapBG", me); sc.collection.objects.link(bg); bg.parent = cam
    for x in (o, bg):
        vis(x, 1, False); vis(x, f_on, True); vis(x, f_off, False)

# ---------- printing: grow + nozzle path + bed travel
PARK_Z = 0.24
def gantry_at(f, z): gantry.location.z = z + NOZ_DROP; gantry.keyframe_insert("location", index=2, frame=f)
def run_print(objs, f0, f1):
    """objs grow from the sheet to their top between f0 and f1; nozzle zig-zags over them"""
    pts = []
    for o in objs:                                   # bed-local bounding boxes (parts sit at local z 0.005 = sheet top)
        lo = Vector([min((o.matrix_basis @ v.co)[i] for v in o.data.vertices) for i in range(3)])
        hi = Vector([max((o.matrix_basis @ v.co)[i] for v in o.data.vertices) for i in range(3)])
        pts.append((lo, hi))
    top = BED_Z + max(hi.z - lo.z for lo, hi in pts) + 0.0005
    for o in objs:
        vis(o, f0, True)
        o["grow"] = BED_Z; o.keyframe_insert('["grow"]', frame=f0)
        o["grow"] = top; o.keyframe_insert('["grow"]', frame=f1)
    gantry_at(f0 - 12, BED_Z + 0.02); gantry_at(f0, BED_Z)
    for f in range(f0, f1 + 1, 3):
        t = (f - f0) / max(1, f1 - f0); z = BED_Z + t * (top - BED_Z)
        live = [(lo, hi) for lo, hi in pts if BED_Z + hi.z - lo.z >= z - 1e-4] or pts
        lo, hi = random.choice(live)
        x = random.uniform(lo.x, hi.x); y = random.uniform(lo.y, hi.y)
        head.location.x = x; head.keyframe_insert("location", index=0, frame=f)
        bed.location.y = -y; bed.keyframe_insert("location", index=1, frame=f)
        gantry_at(f, z)
    gantry_at(f1 + 15, PARK_Z)
    head.location.x = 0.13; head.keyframe_insert("location", index=0, frame=f1 + 15)
    bed.location.y = 0.09; bed.keyframe_insert("location", index=1, frame=f1 + 15)   # bed forward to take the part off

def linear(o, path):
    ad = o.animation_data
    if not ad or not ad.action: return
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in (cb.fcurves if cb else []):
        if fc.data_path == path:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

SEC = {}
f = 1
bed.location.y = 0.09; bed.keyframe_insert("location", index=1, frame=1)
head.location.x = 0.13; head.keyframe_insert("location", index=0, frame=1)
gantry_at(1, PARK_Z)
PC = Vector((0, 0, 0.24))
SEC["2.1"] = f = 20
shot(1, PC, (0.55, -1.0, 0.45), 1.55); shot(f + int(cue("2.1", "The rigid") * FPS), PC + Vector((0, -0.02, -0.06)), (0.35, -1.0, 0.5), 1.2)
# tub: starts on "The rigid parts", ends with the 2.1 voice
ft0 = f + int(cue("2.1", "The rigid") * FPS); ft1 = f + int(DUR["2.1"] * FPS)
run_print([tub], ft0, ft1)
caption("Tub  ·  PLA, 25 % gyroid  ·  8 h 22 min, shown sped up", ft0, ft1 + 25)
shot(ft0 + 60, Vector((0, -0.02, BED_Z + 0.03)), (0.5, -1.0, 0.75), 0.55)
shot(ft1 - 10, Vector((0, -0.02, BED_Z + 0.03)), (0.75, -0.9, 0.7), 0.52)
f = ft1 + 20
# the finished tub is taken off the sheet
tub.keyframe_insert("location", frame=f); tub.location.z += 0.25; tub.keyframe_insert("location", frame=f + 18); vis(tub, f + 18, False)

SEC["2.2"] = f = f + 22
fg0 = f + int(cue("2.2", "The gears") * FPS) + 4; fw0 = f + int(cue("2.2", "The wheels") * FPS)
run_print(gears, fg0, fw0 - 22)
caption("Gears  ·  PLA, 0.12 mm layers", fg0, fw0 - 4)
shot(fg0 - 6, Vector((0, -0.01, BED_Z + 0.012)), (0.3, -1.0, 0.33), 0.30)
for o in gears:
    o.keyframe_insert("location", frame=fw0 - 8); o.location.z += 0.2; o.keyframe_insert("location", frame=fw0 + 6); vis(o, fw0 + 6, False)
fw1 = f + int(cue("2.2", "The left and right") * FPS) + 20
run_print(wheels, fw0 + 4, fw1)
caption("Wheels  ·  TPU 95A  ·  right and left (mirrored tread)", fw0 + 4, fw1 + 70)
shot(fw0 + 2, Vector((0, 0, BED_Z + 0.015)), (0.4, -1.0, 0.7), 0.30)
shot(fw1 - 10, Vector((0, 0, BED_Z + 0.015)), (0.3, -1.0, 0.55), 0.26)
# finish: close side view of both wheels so the opposite tread arrows are readable
shot(fw1 + 30, Vector((0, 0.09, BED_Z + 0.015)), (0.05, -1.0, 0.25), 0.20)
f = max(fw1 + 80, SEC["2.2"] + int(DUR["2.2"] * FPS) + 30)
shot(f, Vector((0, 0.09, BED_Z + 0.015)), (-0.12, -1.0, 0.3), 0.20)
sc.frame_start, sc.frame_end = 1, f

for o in [tub] + gears + wheels: linear(o, '["grow"]')
def fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action: return []
    from bpy_extras import anim_utils
    cb_ = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    return list(cb_.fcurves) if cb_ else []
for ob in (cam, target):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
for ob in (head, bed, gantry):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
import callouts as CO
co = CO.Callouts(sc, cam)
co.point(lambda fr: noz.matrix_world.translation + Vector((0, 0, -0.004)), SEC["2.1"] + int(1.5 * FPS), ft0 - 2, "0.4 mm nozzle")
co.point(gears, fg0 + 40, fw0 - 10, "gears · 0.12 mm layers")
for w_ in wheels:
    co.point(w_, fw1 + 34, f - 6, "left wheel" if w_.get("part", "").endswith("_L") or w_.name.endswith("_L") else "right wheel")
co.bake()
json.dump({"fps": FPS, "frames": f, "start": {k: (v - 1) / FPS for k, v in SEC.items()}},
          open(os.path.join(AUD, "printing_timing.json"), "w"), indent=1)
print("frames:", f, " seconds:", round(f / FPS, 1), SEC, "tub", [round(x * 1000) for x in tsz])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
