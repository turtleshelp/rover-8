"""Print the local bounding box (mm) of each exported part STL. blender -b -P probe_parts.py -- <meshes dir>"""
import bpy, sys, os, json
d = sys.argv[sys.argv.index("--") + 1]
data = json.load(open(os.path.join(d, "scene.json"), encoding="utf-8-sig"))
bpy.ops.wm.read_factory_settings(use_empty=True)
for part in sorted(data["parts"]):
    bpy.ops.wm.stl_import(filepath=os.path.join(d, part + ".stl"))
    ob = bpy.context.selected_objects[0]
    vs = [v.co for v in ob.data.vertices]
    lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
    print("PROBE %-26s x %7.2f..%7.2f  y %7.2f..%7.2f  z %7.2f..%7.2f  verts %d" % (part, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], len(vs)))
    bpy.data.objects.remove(ob)
