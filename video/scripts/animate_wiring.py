"""Tutorial video, wiring chapter: animate the 26 wires one by one (camera fly-to, plug in, cable grows, plug in,
caption). L298N jumpers ENA / ENB / 5V-EN come off first. The plate turns see-through while a cable runs in the tub.
Run: blender -b build/rover8_wired.blend -P animate_wiring.py -- <out .blend> [preview.mp4 [last_wire_id]]"""
import bpy, sys, os, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]; PREVIEW = argv[1] if len(argv) > 1 else None
LAST = int(argv[2]) if len(argv) > 2 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import components as C

sc = bpy.context.scene
FPS = 30
ORDER = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26]
T_MOVE, T_PLUG, T_GROW, T_HOLD = 10, 5, 22, 12   # fast          # frames; later stretched to the narration length

plate = next(o for o in bpy.data.objects if o.get("part") == "Plate_RD")
Z0 = plate.location.z
ZTOP = Z0 + 0.0545
cam = sc.camera; target = bpy.data.objects["Target"]
cam.data.clip_start = 0.001; cam.data.lens = 50
wcoll = bpy.data.collections["Wires"]
wires = {o["wire_id"]: o for o in wcoll.objects if o.type == "CURVE"}
ends = {}
for o in wcoll.objects:
    if o.type == "MESH": ends.setdefault((o["wire_id"], o["end"]), []).append(o)

# ---------- helpers
def key(o, path, f, v, data=False):
    tgt = o.data if data else o
    setattr(tgt, path, v); tgt.keyframe_insert(path, frame=f)

def vis(o, f, show):
    o.hide_render = not show; o.hide_viewport = not show
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)

def poly(o):
    return [o.matrix_world @ Vector(p.co[:3]) for p in o.data.splines[0].points]

def length_frac(ps):
    L = [0.0]
    for a, b in zip(ps[:-1], ps[1:]): L.append(L[-1] + (b - a).length)
    return L

# ---------- cutaway: hide the plate + what sits on it, cut cables at plate level (keyed as steps)
HIDE_PARTS = ["Plate_RD", "UNO_R3", "ESP8266_Shield", "L298N_Module", "UNO_Peg_Cap", "Sensor_Bracket_V2", "HC_SR04",
              "Sensor_Pin_Cap", "SG90_Horn", "Screw_M2x8_PT_pan"]
HIDE = [o for o in bpy.data.objects if o.get("part") in HIDE_PARTS]
placed = []                       # wire ids fully drawn so far
for o in HIDE: vis(o, 1, True)
def step(o, path, f, v):          # hold old value until f-1, jump at f
    cu_ = o.data
    cu_.keyframe_insert(path, frame=f - 1)
    setattr(cu_, path, v); cu_.keyframe_insert(path, frame=f)
def trim(w):
    ps = poly(w); L = length_frac(ps); below = [p.z < ZTOP for p in ps]
    if not any(below): return None
    if all(below): return (0.0, 1.0)
    if below[0]: return (0.0, L[below.index(False)] / L[-1])
    i = len(below) - 1 - below[::-1].index(False); return (L[i] / L[-1], 1.0)
STATE = {"cut": False}
def cut(f, on, skip=None):
    if STATE["cut"] == on: return
    STATE["cut"] = on
    for o in HIDE: vis(o, f, not on)
    for wid2 in placed:
        if wid2 == skip: continue
        w2 = wires[wid2]; t = trim(w2)
        if t is None: vis(w2, f, not on)
        elif t != (0.0, 1.0):
            s, e = t if on else (0.0, 1.0)
            step(w2, "bevel_factor_start", f, s); step(w2, "bevel_factor_end", f, e)
        for side in ("a", "b"):
            for o in ends.get((wid2, side), []):
                if o.matrix_world.translation.z > ZTOP: vis(o, f, not on)
def crossing(w):
    """fraction along the cable where it passes the plate, and whether end a is in the tub"""
    ps = poly(w); L = length_frac(ps); below = [p.z < ZTOP for p in ps]
    if all(below): return None, True
    if not any(below): return None, False
    if below[0]: return L[below.index(False)] / L[-1], True
    return L[len(below) - 1 - below[::-1].index(False)] / L[-1], False
# ---------- captions (camera-parented text, one per step)
capbg_m = C.M("capbg_mat2", (0, 0, 0), 1.0); cap_m = C.M("caption_mat2", (1, 1, 1), 1.0, 0, emit=(1, 1, 1))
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

# ---------- camera moves
def shot(f, tgt, off, dist):
    target.location = tgt; target.keyframe_insert("location", frame=f)
    cam.location = tgt + Vector(off).normalized() * dist; cam.keyframe_insert("location", frame=f)

# ---------- narration timing (build/audio from tts.py): each section's voice starts with its first wire,
# the group then pauses (slow orbit + code window) until the voice has finished
import csv, re, json
AUD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "audio")
CODE = os.path.join(os.path.dirname(AUD), "code")
DUR = {}
if os.path.exists(os.path.join(AUD, "durations.csv")):
    with open(os.path.join(AUD, "durations.csv"), encoding="utf-8") as fh:
        for r_ in list(csv.reader(fh))[1:]: DUR[r_[0]] = float(r_[2])
GROUPS = {"4.1": [1, 2, 3, 4, 5, 6], "4.2": [7, 8, 9, 10], "4.3": [11, 12, 13], "4.4": [14, 15, 16],
          "4.5": [17, 18, 19, 20], "4.6": [21, 22], "4.7": [23, 24, 25, 26]}
SEC_OF = {w_: s_ for s_, ws_ in GROUPS.items() for w_ in ws_}
PIPS = {"4.0": [("cfg_pins", None)], "4.1": [("cfg_pins", None), ("cfg_pwm", "The IN pins"), ("mot_dir", "In the code")],
        "4.2": [("cfg_invert", None)], "4.3": [("cfg_split", None)],
        "4.6": [("cfg_servo", None), ("sen_servo", "The code sends")], "4.7": [("cfg_us", None), ("sen_measure", "To measure")]}
SEC_START = {}
def cue_time(sid, kw):
    p = os.path.join(AUD, sid + ".srt")
    if not os.path.exists(p): return 0.0
    for blk in open(p, encoding="utf-8").read().strip().split("\n\n"):
        ln = blk.splitlines()
        if len(ln) >= 3 and kw in " ".join(ln[2:]):
            h, m, s = re.match(r"(\d+):(\d+):([\d,]+)", ln[1]).groups()
            return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))
    return 0.0
def pip(pid, f_on, f_off):
    path = os.path.join(CODE, pid + ".png")
    if not os.path.exists(path) or f_off - f_on < 10: return
    img = bpy.data.images.load(path, check_existing=True); ar = img.size[1] / img.size[0]
    w_ = 0.0030; h_ = w_ * ar; x1, y1 = 0.0036 - 0.00012, 0.002025 - 0.00012
    me = bpy.data.meshes.new("pip")
    me.from_pydata([(x1 - w_, y1 - h_, -0.0101), (x1, y1 - h_, -0.0101), (x1, y1, -0.0101), (x1 - w_, y1, -0.0101)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(); uv = me.uv_layers[0].data
    for i_, co in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv[i_].uv = co
    m = bpy.data.materials.new("pip_" + pid); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes): nt.nodes.remove(n_)
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = img; em = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(tx.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(m)
    o = bpy.data.objects.new("PiP_" + pid, me); sc.collection.objects.link(o); o.parent = cam
    vis(o, 1, False); vis(o, f_on, True); vis(o, f_off, False)
def section_pips(sid, f_end):
    lst = PIPS.get(sid, []); s0 = SEC_START[sid]
    ts = [s0 + 15 if kw is None else s0 + int(cue_time(sid, kw) * FPS) for _, kw in lst]
    for i_, (pid, _) in enumerate(lst):
        pip(pid, ts[i_], ts[i_ + 1] if i_ + 1 < len(lst) else f_end - 3)
def orbit(c, f_from, f_to, dist, off=(0.6, -0.75, 0.8)):
    """camera eases to an overview of c, then circles slowly (about 2 degrees per second) until f_to"""
    v = Vector(off).normalized(); az0 = math.atan2(v.y, v.x); el = math.asin(v.z)
    sweep = math.radians(min(80.0, 2.0 * (f_to - f_from) / FPS))
    fs = list(range(f_from + 20, f_to, 30)) + [f_to]
    for fk in fs:
        az = az0 + sweep * (fk - fs[0]) / max(1, f_to - fs[0])
        shot(fk, c, (math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)), dist)
def pause(sid, f, c, dist, off=(0.6, -0.75, 0.8)):
    """hold until the section's voice is over (+0.5 s) with the code window up; returns the new frame"""
    need = SEC_START[sid] + int(math.ceil(DUR.get(sid, 0.0) * FPS)) + 15
    if need - f >= 25:
        orbit(c, f, need, dist, off); f = need
    section_pips(sid, f)
    return f

# ---------- initial state: everything unwired
for o in wcoll.objects:
    vis(o, 1, False)
for w in wires.values():
    key(w, "bevel_factor_start", 1, 0.0, data=True); key(w, "bevel_factor_end", 1, 0.0, data=True)
    w.data.bevel_factor_mapping_start = w.data.bevel_factor_mapping_end = "SPLINE"

import callouts as CO
co = CO.Callouts(sc, cam)
def pin_label(tag):
    dev, p = tag.split(".", 1)
    if dev == "BB": return "+ rail" if p.startswith("P+") else "− rail"
    p = p.replace("-", "−")
    if dev in ("MOT_R", "MOT_L"): return ("right" if dev == "MOT_R" else "left") + " motor " + p
    if dev == "BAT4": return "4×AA " + p
    if dev == "BAT9": return "9 V " + p
    if dev == "SW": return "rocker switch"
    if dev == "SERVO": return {"sig": "servo signal", "+": "servo +", "−": "servo −"}.get(p, "servo")
    if dev == "UNO": return {"GND1": "GND", "GND2": "GND", "3V3": "3.3V"}.get(p, p)
    if dev == "L298N": return p
    if dev == "HC": return "HC-SR04 " + p
    return p

f = 1
# ---------- intro: overview
shot(f, Vector((-0.03, 0, Z0 + 0.06)), (0.6, -0.8, 0.75), 0.42); f += 30
shot(f, Vector((-0.03, 0, Z0 + 0.06)), (0.7, -0.6, 0.8), 0.40); f += 15

# ---------- L298N jumpers off (ENA, ENB, 5V-EN): all three must be removed on this robot
l298 = next(o for o in bpy.data.objects if o.get("part") == "L298N_Module")
jm = C.M("jumper_cap", (0.02, 0.02, 0.02), 0.4)
caps = []
for tag in ("J_ENA", "J_ENB", "J_5VEN"):
    e = bpy.data.objects["pin:L298N." + tag]
    me = bpy.data.meshes.new("jcap")
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free(); me.materials.append(jm)
    cp = bpy.data.objects.new("Jumper_" + tag, me); sc.collection.objects.link(cp)
    bpy.context.view_layer.update()
    rot = l298.matrix_world.to_quaternion()
    cp.location = e.matrix_world.translation - Vector((0, 0, 0.0025))
    cp.rotation_mode = "QUATERNION"; cp.rotation_quaternion = rot
    cp.scale = (0.0052, 0.0026, 0.0058) if tag == "J_5VEN" else (0.0026, 0.0052, 0.0058)   # ENA/ENB pairs run along board y
    caps.append(cp)
bpy.context.view_layer.update()
jc = sum((c.matrix_world.translation for c in caps), Vector()) / 3
SEC_START["4.0"] = f; shot(f, jc, (0.9, -0.5, 1.0), 0.11); f0 = f + 20
caption("Remove the 3 jumpers: ENA, ENB, 5V-EN", f0, f0 + 80)
co.point(jc, f0, f0 + 40, "ENA · ENB · 5V-EN jumpers")
for i, cp in enumerate(caps):
    s = f0 + 12 + i * 20
    key(cp, "location", s, cp.location.copy())
    key(cp, "location", s + 12, cp.location + Vector((0, 0, 0.025)))
    vis(cp, 1, True); vis(cp, s + 13, False)
f = f0 + 80
shot(f, jc, (0.9, -0.5, 1.0), 0.11)
f = pause("4.0", f, jc, 0.13, (0.9, -0.5, 1.0))

# ---------- wires
SLOW = (18, 14, 45, 26)          # move, plug, grow, hold for wires 7-26 (slower than the ribbon)
UP = Vector((0, 0, 1))
def end_view(tag, end_objs, default, wid=99):
    """camera offset + distance for an end: side-on and close when the plug goes in sideways"""
    d = None
    if end_objs:
        d = end_objs[0].matrix_world.col[2].to_3d().normalized()
    else:
        e = bpy.data.objects.get("pin:" + tag)
        if e is not None and "dir" in e:
            d = (e.matrix_world.to_3x3().normalized() @ Vector(e["dir"])).normalized()
    if d is None or not end_objs: return default, 0.14   # soldered end: no plug to show, normal view
    p = (end_objs[0].matrix_world.translation if end_objs else bpy.data.objects["pin:" + tag].matrix_world.translation)
    if d.z < -0.7 and tag.startswith("HC."):      # pins pointing down (HC-SR04): low view from the GND end of the row,
        g = bpy.data.objects["pin:HC.GND"].matrix_world.translation - bpy.data.objects["pin:HC.VCC"].matrix_world.translation
        g.z = 0; g.normalize()                    # so the plugs already in place never hide the next one
        pref = (Vector((-0.9, 0, 0)) + g * 0.15 + UP * 0.3).normalized()   # from behind the sensor
        return tuple(clear_view(p, pref, 0.09, 0)), 0.09
    elif d.z > 0.7:                               # vertical pin (headers, breadboard): keep the 3/4 view, closer
        pref, dist = Vector(default), 0.10
    else:
        s = d.cross(UP).normalized()
        if s.dot(Vector(default)) < 0: s = -s
        pref, dist = s * 0.85 + d * 0.35 + UP * 0.45, 0.085   # across the insertion direction, a bit front + above
    need = d if abs(d.z) < 0.7 else None          # sideways entry: prefer the camera on the entry side
    return tuple(clear_view(p, pref.normalized(), dist, wid, need)), dist

WIRE_OBS = set(o.name for o in wcoll.objects)
def clear(p, v, dist, wid=99):
    dg = bpy.context.evaluated_depsgraph_get()
    o = p + v * 0.004; left = dist
    for _ in range(12):
        hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, o, v, distance=left)
        if not hit: return True
        if ob.name not in WIRE_OBS or ob.get("wire_id", 99) < wid: return False   # boards + cables already in place block
        step_ = (loc - o).length + 0.0005; o = loc + v * 0.0005; left -= step_
        if left <= 0: return True
    return True
def clear_view(p, pref, dist, wid=99, need=None):
    if clear(p, pref, dist, wid) and (need is None or pref.dot(need) > 0.15): return pref
    best, score = pref, -9
    for el in (0.04, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9):
        for k in range(24):
            az = k * math.pi / 12
            v = Vector((math.cos(az) * math.cos(el * 1.4), math.sin(az) * math.cos(el * 1.4), math.sin(el * 1.4))).normalized()
            if v.z < 0.04 or not clear(p, v, dist, wid): continue
            sc_ = v.dot(pref) + (2.0 if need is None or v.dot(need) >= 0.15 else 0.0)   # entry side wins if any is clear
            if sc_ > score: best, score = v, sc_
    return best
# precompute clear camera views for every plug end (everything temporarily visible)
_saved = {o.name: o.hide_viewport for o in bpy.data.objects}
for o in bpy.data.objects: o.hide_viewport = False
_acts = {}
for w_ in wires.values():            # full-length cables for the line-of-sight test
    ad = w_.data.animation_data
    if ad: _acts[w_.name] = ad.action; ad.action = None
    w_.data.bevel_factor_start, w_.data.bevel_factor_end = 0.0, 1.0
bpy.context.view_layer.update()
VIEWS = {}
for wid_, w_ in wires.items():
    if wid_ <= 6: continue
    pa, pb_ = poly(w_)[0], poly(w_)[-1]
    da_ = (0.25, -0.35, 1.0) if pa.z < ZTOP else (0.6, -0.75, 0.8)
    db_ = (0.25, -0.35, 1.0) if pb_.z < ZTOP else (0.6, -0.75, 0.8)
    VIEWS[wid_] = (end_view(w_["from"], ends.get((wid_, "a")), da_, wid_), end_view(w_["to"], ends.get((wid_, "b")), db_, wid_))
for o in bpy.data.objects: o.hide_viewport = _saved[o.name]
for w_ in wires.values():
    if w_.name in _acts: w_.data.animation_data.action = _acts[w_.name]
    w_.data.bevel_factor_end = 0.0
bpy.context.view_layer.update()
info = {}
for wid in ORDER:
    if LAST and wid > LAST: break
    w = wires[wid]; ps = poly(w)
    a, b = ps[0], ps[-1]
    sid = SEC_OF[wid]
    if wid == GROUPS[sid][0]: SEC_START[sid] = f
    cx, a_low = crossing(w)
    tub = cx is not None or a_low
    TM, TP, TG, TH = (T_MOVE, T_PLUG, T_GROW, T_HOLD) if wid <= 6 else SLOW   # ribbon fast, rest slower
    span = max((p - q).length for p in (a, b) for q in ps)
    off_top, off_tub = (0.6, -0.75, 0.8), (0.25, -0.35, 1.0)
    dist = min(max(1.0 * span + 0.07, 0.11), 0.30)
    oa = off_tub if a_low else off_top
    ob = off_tub if (b.z < ZTOP) else off_top
    if wid > 6:   # close side-on view at each plug so the insertion is visible
        (va, da), (vb, db) = VIEWS[wid]
    else:
        va, da, vb, db = oa, dist, ob, dist
    f_arrive = f + TM
    cut(f, a_low)                                # start in the tub: cut away before flying in, else plate back
    shot(f_arrive, a, va, da)
    for o in ends.get((wid, "a"), []):
        d = o.matrix_world.col[2].to_3d().normalized(); base = o.location.copy()
        vis(o, 1, False); vis(o, f_arrive, True)
        key(o, "location", f_arrive, base + d * 0.015); key(o, "location", f_arrive + TP, base)
    g0 = f_arrive + TP
    shot(g0, a, va, da)
    vis(w, g0, True)
    key(w, "bevel_factor_end", g0, 0.0, data=True); key(w, "bevel_factor_end", g0 + TG, 1.0, data=True)
    if cx is not None:
        fc = int(g0 + cx * TG)
        if a_low:                                 # leaving the tub: plate comes back at the crossing
            cut(fc, False)
        else:                                     # going down into the tub: cut away at the crossing
            cut(fc, True, skip=wid)
            step(w, "bevel_factor_start", fc, cx)
            for o in ends.get((wid, "a"), []): vis(o, fc, False)
    mid = ps[len(ps) // 2]
    shot(g0 + TG // 2, mid, ob if (cx is not None and not a_low) else oa, dist * 1.15)
    fb = g0 + TG
    shot(fb, b, vb, db)
    for o in ends.get((wid, "b"), []):
        d = o.matrix_world.col[2].to_3d().normalized(); base = o.location.copy()
        vis(o, 1, False); vis(o, fb, True)
        key(o, "location", fb, base + d * 0.015); key(o, "location", fb + TP, base)
    f_end = fb + TP + TH
    caption(f"{wid}.  {w['caption']}", f_arrive - 5, f_end)
    co.point(a.copy(), f_arrive, fb - 9, pin_label(w["from"]))
    co.point(b.copy(), fb - 8, f_end, pin_label(w["to"]))
    shot(f_end, b, vb, db)
    placed.append(wid)                            # cutaway (if on) is lifted at the start of the next top-side wire
    info[wid] = (f_arrive, f_end)
    f = f_end
    if wid == GROUPS[sid][-1]:                    # group done: hold an overview until the voice has finished
        gp = [p for w2 in GROUPS[sid] for p in (poly(wires[w2])[0], poly(wires[w2])[-1])]
        gc = sum(gp, Vector()) / len(gp); gs = max((p - q).length for p in gp for q in gp)
        f = pause(sid, f, gc, min(max(1.3 * gs + 0.08, 0.14), 0.35))
# ---------- outro
cut(f, False)
SEC_START["4.8"] = f
shot(f + 40, Vector((-0.03, 0, Z0 + 0.06)), (0.6, -0.8, 0.75), 0.42)
f_out = max(f + 70, f + int(DUR.get("4.8", 0) * FPS) + 30)
orbit(Vector((-0.03, 0, Z0 + 0.06)), f + 40, f_out, 0.42, (0.6, -0.8, 0.75)); f = f_out
sc.frame_start, sc.frame_end = 1, f
def fcurves(ob):
    ad = ob.animation_data
    if not ad or not ad.action: return []
    try:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves) if cb else []
    except Exception:
        return list(getattr(ad.action, "fcurves", []))
for ob in (cam, target):
    for fc in fcurves(ob):
        for kp in fc.keyframe_points: kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"; kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
co.bake()
print("frames:", f, " seconds:", round(f / FPS, 1))
json.dump({"fps": FPS, "frames": f, "start": {k_: (v_ - 1) / FPS for k_, v_ in SEC_START.items()}},
          open(os.path.join(AUD, "wiring_timing.json"), "w"), indent=1)
for k_, v_ in sorted(SEC_START.items()): print(f"SECTION {k_}: frame {v_}  voice {DUR.get(k_, 0):.1f} s")
for wid, (s, e) in info.items(): print(f"WIRE {wid:2d}: {s}-{e}")
bpy.ops.wm.save_as_mainfile(filepath=OUT)

if PREVIEW:
    r = sc.render; r.resolution_percentage = 50; r.fps = FPS
    try: sc.eevee.taa_render_samples = 16
    except Exception: pass
    im = r.image_settings
    try: im.media_type = "VIDEO"
    except Exception: pass
    im.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"; r.ffmpeg.codec = "H264"; r.ffmpeg.constant_rate_factor = "MEDIUM"
    r.filepath = PREVIEW
    bpy.ops.render.render(animation=True)
    print("preview written", PREVIEW)
