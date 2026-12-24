"""Find through-slots in Plate_RD (world mm), plate top height, scene z shift. blender -b <blend> -P probe_geom.py"""
import bpy
from mathutils import Vector
plate = next(o for o in bpy.data.objects if o.get("part") == "Plate_RD")
tub = next(o for o in bpy.data.objects if o.get("part") == "Tub_RD")
print("PLATE loc", tuple(round(v * 1000, 2) for v in plate.location), "TUB loc", tuple(round(v * 1000, 2) for v in tub.location))
inv = plate.matrix_world.inverted()
def hits(x, y):
    o = inv @ Vector((x / 1000, y / 1000, 0.3)); d = Vector((0, 0, -1))
    ok, loc, n, i = plate.ray_cast(o, d)
    return (plate.matrix_world @ loc).z * 1000 if ok else None
zs = {}
cells = set()
for xi in range(-113, 114):
    for yi in range(-72, 73):
        z = hits(xi, yi)
        if z is None: cells.add((xi, yi))
        else: zs[round(z, 1)] = zs.get(round(z, 1), 0) + 1
print("PLATE TOP heights (most common):", sorted(zs.items(), key=lambda kv: -kv[1])[:4])
seen = set()
for c in sorted(cells):
    if c in seen: continue
    st = [c]; g = []; seen.add(c)
    while st:
        a = st.pop(); g.append(a)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b = (a[0] + d[0], a[1] + d[1])
            if b in cells and b not in seen: seen.add(b); st.append(b)
    if len(g) > 12:
        xs = [a[0] for a in g]; ys = [a[1] for a in g]
        print("SLOT x %d..%d  y %d..%d  (%d cells)" % (min(xs), max(xs), min(ys), max(ys), len(g)))
