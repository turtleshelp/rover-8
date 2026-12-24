"""Pointer arrows for the tutorial video: when the narration names a part, an arrow with a short label points at it.
The arrow lives in camera space (parented to the camera, like the captions) and is keyed every 2 frames to the
projected screen position of the target, so it follows camera moves and moving parts.

    import callouts as CO
    co = CO.Callouts(scene, cam)
    co.point(obj_or_point_or_fn, f_on, f_off, "L298N motor driver")
    ...
    co.bake()        # after ALL camera / object animation is final
"""
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

Z = -0.00985                       # in front of captions (-0.01) and PiP (-0.0101)
HW, HH = 0.0036, 0.002025          # half frame at that depth for lens 50 / sensor 36 (scaled below)
YELLOW = (1.0, 0.72, 0.05)


def _emit(name, col, alpha=1.0, strength=1.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    else:
        nt.links.new(em.outputs[0], out.inputs[0])
    return m


def _vis(o, f, on):
    o.hide_render = o.hide_viewport = not on
    o.keyframe_insert("hide_render", frame=f); o.keyframe_insert("hide_viewport", frame=f)


class Callouts:
    def __init__(self, scene, cam):
        self.sc, self.cam, self.items = scene, cam, []
        k = cam.data.lens / 50.0                       # frame size at depth |Z| scales with 1/lens
        self.hw, self.hh = HW * abs(Z) / 0.01 / k, HH * abs(Z) / 0.01 / k
        self.m_arrow = _emit("callout_yellow", YELLOW, strength=3.0)
        self.m_edge = _emit("callout_edge", (0.02, 0.02, 0.02))
        self.m_text = _emit("callout_text", (1, 1, 1), strength=3.0)
        self.m_bg = _emit("callout_bg", (0.012, 0.012, 0.014))
        fn = "C:/Windows/Fonts/segoeuib.ttf"
        self.font = bpy.data.fonts.load(fn, check_existing=True)

    # target: Vector, object (bbox centre, or its "pin:" empty) or fn(frame) -> Vector
    def point(self, target, f_on, f_off, label="", where=None):
        self.items.append((target, int(f_on), int(f_off), label, where))

    def _world(self, target):
        if callable(target): return target(self.sc.frame_current)
        if isinstance(target, bpy.types.Object):
            if target.type == "EMPTY": return target.matrix_world.translation.copy()
            ps = [target.matrix_world @ Vector(c) for c in target.bound_box]
            return sum(ps, Vector()) / 8
        if isinstance(target, (list, tuple)) and target and isinstance(target[0], bpy.types.Object):
            ps = [o.matrix_world @ Vector(c) for o in target for c in o.bound_box]
            return sum(ps, Vector()) / len(ps)
        return Vector(target)

    def _screen(self, p):
        v = world_to_camera_view(self.sc, self.cam, p)
        return Vector(((v.x - 0.5) * 2 * self.hw, (v.y - 0.5) * 2 * self.hh)), v.z > 0

    def _arrow_mesh(self, name, L):
        # arrow along +x with the tip at the origin, dark outline behind
        def poly(s, w, hw, hl, z):
            return [(-L, -w * s, z), (-hl, -w * s, z), (-hl, -hw * s, z), (0, 0, z), (-hl, hw * s, z), (-hl, w * s, z), (-L, w * s, z)]
        me = bpy.data.meshes.new(name)
        vy = poly(1.0, 0.000032, 0.00011, 0.00016, 0.0)
        ve = [(x - 0.00002 if x < 0 else x + 0.00003, y * 1.0, -0.000002) for x, y, _ in poly(1.6, 0.000032, 0.00011, 0.00016, 0.0)]
        verts = vy + ve
        faces = [(0, 1, 5, 6), (2, 3, 4), (1, 2, 4, 5), (7, 8, 12, 13), (9, 10, 11), (8, 9, 11, 12)]
        me.from_pydata(verts, [], faces)
        me.materials.append(self.m_arrow); me.materials.append(self.m_edge)
        for i, p in enumerate(me.polygons): p.material_index = 0 if i < 3 else 1
        return me

    def bake(self, step=2):
        sc = self.sc; keep = sc.frame_current
        for n, (target, f0, f1, label, where) in enumerate(self.items):
            sc.frame_set(f0)
            if isinstance(target, (list, tuple)) and target and isinstance(target[0], bpy.types.Object):
                cp = self.cam.matrix_world.translation       # several copies: point at the one nearest the camera
                target = min(target, key=lambda o: (self._world(o) - cp).length)
            p0, _ = self._screen(self._world(target))
            # tail side: toward the frame centre horizontally, above the target (below if the target is high up)
            sx = -1.0 if p0.x > 0 else 1.0; sy = 1.0 if p0.y < self.hh * 0.35 else -1.0
            if where: sx, sy = where
            L = 0.00062
            d = Vector((sx, sy)).normalized()
            root = bpy.data.objects.new(f"Callout{n}", None); sc.collection.objects.link(root); root.parent = self.cam
            arr = bpy.data.objects.new(f"CalloutArrow{n}", self._arrow_mesh(f"callout_arrow{n}", L)); sc.collection.objects.link(arr)
            arr.parent = root; arr.location = (0, 0, 0)
            import math
            arr.rotation_euler = (0, 0, math.atan2(-d.y, -d.x))       # tip at the target, body toward the tail
            objs = [arr]
            if label:
                cu = bpy.data.curves.new(f"callout_txt{n}", "FONT"); cu.body = label; cu.size = 0.00021; cu.font = self.font
                cu.align_x = "LEFT" if sx > 0 else "RIGHT"; cu.align_y = "CENTER"; cu.materials.append(self.m_text)
                t = bpy.data.objects.new(f"CalloutText{n}", cu); sc.collection.objects.link(t); t.parent = root
                tail = d * (L + 0.00008)
                t.location = (tail.x + 0.00005 * sx, tail.y, 0.000004)
                bpy.context.view_layer.update()
                w = t.dimensions.x + 0.00012
                x0 = tail.x + 0.00005 * sx - 0.00006 * sx; x1 = x0 + w * sx
                me = bpy.data.meshes.new(f"callout_bg{n}")
                me.from_pydata([(min(x0, x1), tail.y - 0.00017, 0), (max(x0, x1), tail.y - 0.00017, 0),
                                (max(x0, x1), tail.y + 0.00017, 0), (min(x0, x1), tail.y + 0.00017, 0)], [], [(0, 1, 2, 3)])
                me.materials.append(self.m_bg)
                bg = bpy.data.objects.new(f"CalloutBG{n}", me); sc.collection.objects.link(bg); bg.parent = root
                objs += [t, bg]
            # follow the target
            # follow the target; pop in / out (scale from the tip); hidden while the target is off screen
            for f in list(range(f0, f1 + 1, step)) + [f1]:
                sc.frame_set(f); p, front = self._screen(self._world(target))
                inside = front and abs(p.x) < self.hw * 0.97 and abs(p.y) < self.hh * 0.97
                m = 0.00005
                p.x = max(-self.hw + m, min(self.hw - m, p.x)); p.y = max(-self.hh + m, min(self.hh - m, p.y))
                root.location = (p.x, p.y, Z); root.keyframe_insert("location", frame=f)
                s = min(1.0, (f - f0) / 6.0, (f1 - f) / 6.0) if inside else 0.0
                root.scale = (s, s, s); root.keyframe_insert("scale", frame=f)
            for o in objs + [root]:
                _vis(o, 1, False); _vis(o, f0, True); _vis(o, f1 + 1, False)
            ad = root.animation_data
            if ad and ad.action:
                from bpy_extras import anim_utils
                cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
                for fc in cb.fcurves:
                    if fc.data_path == "location":
                        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
        sc.frame_set(keep)
        print("callouts baked:", len(self.items))
