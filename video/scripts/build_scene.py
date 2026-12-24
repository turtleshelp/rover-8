"""Tutorial video: build the ROVER-8 Blender scene.
Printed parts come from the SolidWorks export (STL + exact assembly transforms); every bought
component is replaced by a realistic self-made model from components.py in the same local frame.
Run:  blender -b -P build_scene.py -- <meshes dir> <out .blend> [test_prefix]"""
import bpy, json, sys, os, math, importlib
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as C; importlib.reload(C)

argv = sys.argv[sys.argv.index("--") + 1:]
MESH_DIR, OUT_BLEND = argv[0], argv[1]
TEST = argv[2] if len(argv) > 2 else None
data = json.load(open(os.path.join(MESH_DIR, "scene.json"), encoding="utf-8-sig"))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
mats = C.mats()

# ---------- printed parts: real filament colours (photos: black PLA body, blue TPU wheels)
pla = C.M("PLA_black", (0.018, 0.018, 0.02), 0.6)
pla_gear = C.M("PLA_gear", (0.018, 0.018, 0.02), 0.5)
tpu = C.M("TPU_blue", (0.01, 0.06, 0.75), 0.45)
hw = C.M("steel", (0.72, 0.72, 0.74), 0.3, 1.0)
PRINTED = {"Wheel_OnePiece": tpu, "Wheel_OnePiece_L": tpu, "Gear_Idler_16T_m1.5": pla_gear, "Gear_Motor_16T_m1.5_DD": pla_gear,
           "Gear_Wheel_24T_m1.5": pla_gear, "Screw_M3x30_ISO7045": hw, "Nut_M3_ISO4032": hw, "Screw_M2x8_PT_pan": hw,
           "SG90_Horn": mats["white"]}

coll = bpy.data.collections.new("Robot"); scene.collection.children.link(coll)
lib = {}
for part, info in data["parts"].items():
    if part in C.BUILDERS: continue
    bpy.ops.wm.stl_import(filepath=os.path.join(MESH_DIR, info["stl"]))
    ob = bpy.context.selected_objects[0]; me = ob.data
    me.transform(Matrix.Scale(0.001, 4))
    # SolidWorks shifts STL data into positive space: move it back onto the part's own origin
    lo = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
    sw_lo = Vector(info.get("min_m") or info["bbox_m"][0:3])
    me.transform(Matrix.Translation(sw_lo - lo))
    me.name = part
    me.materials.append(PRINTED.get(part, pla))
    lib[part] = me
    bpy.data.objects.remove(ob)

def xf(a):
    return Matrix(((a[0], a[3], a[6], a[9]), (a[1], a[4], a[7], a[10]), (a[2], a[5], a[8], a[11]), (0, 0, 0, 1)))

for c in data["components"]:
    M = xf(c["xf"]); part = c["part"]
    if part in C.BUILDERS:
        if part == "TT_Motor":
            side = "L" if M.translation.y > 0 else "R"
            ob = C.build_tt(coll, mats, name=f"TT_Motor_{side}", tag=f"MOT_{side}")
        else:
            ob = C.BUILDERS[part](coll, mats)
    else:
        ob = bpy.data.objects.new(c["name"], lib[part]); coll.objects.link(ob)
    ob.matrix_world = M
    if part == "Breadboard_Mini":   # the breadboard sits on the tub floor in front of the 4xAA pack
        ob.matrix_world = Matrix.Translation((-0.010, 0.0, 0.016))   # rails along the robot, gap to the battery
    ob["part"] = part; ob["sw_name"] = c["name"]
    if part == "SG90_Servo":   # own servo model has its shaft at the other end than the SW servo: turn it so the shaft
        _c = ob.matrix_world @ Vector((0.0, 0.0114, 0.0))   # sits under the horn hub (horn screw), body centre fixed
        ob.matrix_world = Matrix.Translation(_c) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-_c) @ ob.matrix_world
    if part == "Battery_4xAA":   # leads to the front, toward the breadboard
        ob.matrix_world = ob.matrix_world @ Matrix.Rotation(math.pi, 4, "Z")

# 9 V block (not in the CAD): on its side in the tub, between the battery drawer and the left motor, snap to the rear
nine = C.build_9v(coll, mats)
nine.matrix_world = Matrix.Translation((-0.079, 0.0375, 0.02925)) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
nine["part"] = "Battery_9V"
# terminals face into the tub: turn the block 180 deg about its own vertical axis
_c = nine.matrix_world @ Vector((0.0, 0.0, 0.00875))
nine.matrix_world = Matrix.Translation(_c) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Translation(-_c) @ nine.matrix_world

# ---------- floor, light, camera
bpy.context.view_layer.update()
zmin = min((o.matrix_world @ Vector(v)).z for o in coll.objects if o.type == "MESH" for v in o.bound_box)
for o in coll.objects:
    if o.parent is None: o.location.z -= zmin
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0))
floor = bpy.context.object; floor.name = "Floor"
floor.data.materials.append(C.M("floor", (0.55, 0.42, 0.3), 0.55))

world = bpy.data.worlds.new("World"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.75, 0.78, 0.82, 1); bg.inputs[1].default_value = 0.12

target = bpy.data.objects.new("Target", None); scene.collection.objects.link(target); target.location = (0, 0, 0.05)
def light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.size = size
    lo = bpy.data.objects.new(name, ld); lo.location = loc; scene.collection.objects.link(lo)
    t = lo.constraints.new("TRACK_TO"); t.target = target; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
light("Key", (0.5, -0.6, 0.8), 45, 0.6); light("Fill", (-0.7, -0.3, 0.4), 12, 1.0); light("Rim", (-0.3, 0.7, 0.6), 30, 0.5)

cd = bpy.data.cameras.new("Cam"); cd.lens = 50; cd.dof.use_dof = False
cam = bpy.data.objects.new("Cam", cd); scene.collection.objects.link(cam); scene.camera = cam
t = cam.constraints.new("TRACK_TO"); t.target = target; t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"

for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: scene.render.engine = eng; break
    except TypeError: pass
try: scene.eevee.use_raytracing = True
except Exception: pass
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.fps = 30
scene.view_settings.view_transform = "AgX"
try: scene.view_settings.look = "AgX - Punchy"
except TypeError: pass
scene.unit_settings.system = "METRIC"; scene.unit_settings.length_unit = "MILLIMETERS"
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print("saved", OUT_BLEND, "objects", len(bpy.data.objects))

if TEST:
    shots = {"robot": ((0.48, -0.42, 0.34), (0, 0, 0.04), 50),
             "plate": ((0.17, -0.20, 0.26), (-0.03, 0.0, 0.065), 50),
             "l298n": ((0.0, -0.07, 0.16), (-0.082, 0.0, 0.065), 60)}
    for k, (loc, tgt, lens) in shots.items():
        cam.location = loc; target.location = tgt; cd.lens = lens
        scene.render.filepath = f"{TEST}_{k}.png"
        bpy.ops.render.render(write_still=True); print("rendered", scene.render.filepath)
