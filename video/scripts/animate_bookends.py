"""Tutorial video, intro and outro.
intro: the finished, wired robot turns slowly; title "ROVER-8" + subtitle fade in and out.
outro: the robot drives toward the camera, then a fade to the title card.
Run: blender -b build/rover8_wired.blend -P animate_bookends.py -- <intro|outro> build/rover8_<intro|outro>.blend"""
import bpy, sys, os, math, csv, json
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
MODE, OUT = argv[0], argv[1]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(HERE, "build", "audio")
FPS = 30
sc = bpy.context.scene
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.002; cam.data.lens = 50
DUR = {}
with open(os.path.join(AUD, "durations.csv"), encoding="utf-8") as fh:
    for r_ in list(csv.reader(fh))[1:]: DUR[r_[0]] = float(r_[2])

parts = {}
for o in bpy.data.objects:
    if o.get("part"): parts.setdefault(o["part"], []).append(o)
def bbox(objs):
    ps = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in ps) for i in range(3)]); hi = Vector([max(p[i] for p in ps) for i in range(3)])
    return (lo + hi) / 2, hi
def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = Vector(tgt) + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)

# ---------- fading camera-parented overlays (text + full-frame black)
def fade_mat(name, col, emit=True, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    mx.inputs[0].default_value = 0.0
    return m, mx
def fade(mx, f0, f1, a0, a1):
    s = mx.inputs[0]
    s.default_value = a0; s.keyframe_insert("default_value", frame=f0)
    s.default_value = a1; s.keyframe_insert("default_value", frame=f1)
def text(body, size, y, mat, z=-0.0100, bold=True):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    for fn in (("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),):
        if os.path.exists(fn): cu.font = bpy.data.fonts.load(fn, check_existing=True)
    cu.materials.append(mat)
    o = bpy.data.objects.new("Txt", cu); sc.collection.objects.link(o); o.parent = cam; o.location = (0, y, z)
    return o
def card(mat, z=-0.01005, w=0.0076, h=0.0043, y=0.0):
    me = bpy.data.meshes.new("card"); me.from_pydata([(-w / 2, y - h / 2, z), (w / 2, y - h / 2, z), (w / 2, y + h / 2, z), (-w / 2, y + h / 2, z)], [], [(0, 1, 2, 3)])
    me.materials.append(mat); o = bpy.data.objects.new("Card", me); sc.collection.objects.link(o); o.parent = cam
    return o

robot = [o for ol in parts.values() for o in ol]
c, hi = bbox(robot)
SEC = {}
if MODE == "intro":
    SEC["0"] = 30
    f_end = SEC["0"] + int(DUR["0"] * FPS) + 30
    n = 8
    for k in range(n + 1):                      # 120 degrees, slowly, ending on a front three-quarter view
        az = math.radians(-150 + 120 * k / n); fk = 1 + int(k * (f_end - 1) / n)
        shot(fk, c + Vector((0, 0, -0.005)), (math.cos(az), math.sin(az), 0.42 - 0.12 * k / n), 0.62 - 0.12 * k / n)
    # title on a soft dark band in the lower third
    band_m, band_x = fade_mat("title_band", (0.0, 0.0, 0.0))
    band = card(band_m, w=0.0076, h=0.0011, y=0.00105)   # upper third: the subtitles use the bottom
    wm, wx = fade_mat("title_white", (1, 1, 1), strength=4.0); gm, gx = fade_mat("title_grey", (0.75, 0.8, 0.88), strength=2.5)
    text("ROVER-8", 0.00052, 0.00120, wm); text("Build an eight-wheel robot, step by step", 0.00017, 0.00067, gm, bold=False)
    for mx, a in ((band_x, 0.55), (wx, 1.0), (gx, 1.0)):
        fade(mx, 15, 40, 0.0, a); fade(mx, 170, 200, a, 0.0)
else:
    fl = bpy.data.objects.get("Floor")
    if fl: fl.scale = (12, 12, 1)               # low camera looking along the floor: no visible floor edge
    # robot root drives toward the camera
    root = bpy.data.objects.new("RobotRoot", None); sc.collection.objects.link(root)
    for o in list(bpy.data.objects):
        if o is root or o in (cam, target) or o.type in ("LIGHT", "CAMERA") or o.name == "Floor" or o.parent is not None: continue
        o.parent = root; o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    pivots = []
    for w in parts["Wheel_OnePiece"] + parts["Wheel_OnePiece_L"]:
        wc = bbox([w])[0]
        pv = bpy.data.objects.new("WheelPivot", None); sc.collection.objects.link(pv); pv.parent = root; pv.location = wc
        bpy.context.view_layer.update()
        mw = w.matrix_world.copy(); w.parent = pv; w.matrix_parent_inverse = pv.matrix_world.inverted(); w.matrix_world = mw
        pivots.append(pv)
    SEC["6"] = 20
    D = 0.55; f0, f1 = 10, 10 + int(DUR["6"] * FPS)
    for o, path, idx, val in [(root, "location", 0, D)] + [(pv, "rotation_euler", 1, D / 0.028) for pv in pivots]:
        prop = getattr(o, path); prop[idx] = 0.0; o.keyframe_insert(path, index=idx, frame=f0)
        prop[idx] = val; o.keyframe_insert(path, index=idx, frame=f1)
    cam_tgt = Vector((hi.x + D + 0.05, c.y, c.z - 0.01))
    CAMP = cam_tgt + Vector((1.0, -0.2, 1.0)).normalized() * 0.65      # camera stays put, turns to follow the robot
    for fk, tg in ((1, c + Vector((0.08, 0, -0.09))), (f0, c + Vector((0.08, 0, -0.09))), (f1, c + Vector((D, 0, -0.01))), (f1 + 100, c + Vector((D, 0, -0.01)))):
        target.location = tg; target.keyframe_insert("location", frame=fk); cam.location = CAMP; cam.keyframe_insert("location", frame=fk)
    # fade to black, then the title card
    bm_, bx = fade_mat("fade_black", (0.0, 0.0, 0.0)); card(bm_, z=-0.01002)
    fade(bx, f1 - 20, f1 + 10, 0.0, 1.0)
    wm, wx = fade_mat("credit_white", (1, 1, 1), strength=4.0); gm, gx = fade_mat("credit_grey", (0.7, 0.75, 0.82), strength=2.5)
    text("ROVER-8", 0.00045, 0.00045, wm, z=-0.0100)
    text("Design  ·  Print  ·  Assemble  ·  Wire  ·  Program", 0.00016, -0.00012, gm, z=-0.0100, bold=False)
    text("Now build your own.", 0.000125, -0.00042, gm, z=-0.0100, bold=False)
    for mx in (wx, gx): fade(mx, f1 + 10, f1 + 30, 0.0, 1.0)
    f_end = f1 + 30 + 75
    for ob in [root] + pivots:
        ad = ob.animation_data
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        for fc in cb.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "SINE"; kp.easing = "EASE_IN_OUT"
sc.frame_start, sc.frame_end = 1, f_end
from bpy_extras import anim_utils
for ob in (cam, target):
    ad = ob.animation_data; cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
json.dump({"fps": FPS, "frames": f_end, "start": {k: (v - 1) / FPS for k, v in SEC.items()}},
          open(os.path.join(AUD, f"{MODE}_timing.json"), "w"), indent=1)
print("frames:", f_end, " seconds:", round(f_end / FPS, 1), SEC)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
