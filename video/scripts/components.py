"""Realistic, self-modelled electronics for the ROVER-8 tutorial video (no downloaded CAD).
Every builder works in millimetres in the SAME local frame as the SolidWorks part, so the
SolidWorks assembly transform places it exactly. Each pin / terminal gets an Empty named
'pin:<TAG>.<PIN>' (parented to the component) that the wiring animation uses as start/end point.
Pin layouts: Arduino UNO R3 reference design (0.1" grid), standard L298N red module, HC-SR04, SG90, TT motor."""
import bpy, bmesh, math
from mathutils import Matrix, Vector

MM = 0.001
IN = 2.54

# ------------------------------------------------------------------ materials
def M(name, rgb, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 3.0
    return m

def mats():
    return dict(
        pcb_blue=M("pcb_blue", (0.0, 0.18, 0.42), 0.35),
        pcb_red=M("pcb_red", (0.45, 0.02, 0.02), 0.35),
        pcb_dark=M("pcb_dark", (0.02, 0.03, 0.06), 0.35),
        silk=M("silk", (0.95, 0.95, 0.95), 0.6),
        black=M("plastic_black", (0.015, 0.015, 0.015), 0.45),
        hole=M("hole_dark", (0.0, 0.0, 0.0), 0.9),
        gold=M("gold", (0.9, 0.7, 0.3), 0.25, 1.0),
        tin=M("tin", (0.8, 0.8, 0.8), 0.25, 1.0),
        alu=M("alu", (0.75, 0.76, 0.78), 0.35, 1.0),
        chip=M("chip", (0.04, 0.04, 0.045), 0.5),
        term_blue=M("terminal_blue", (0.02, 0.25, 0.75), 0.4),
        yellow=M("tt_yellow", (0.95, 0.65, 0.02), 0.45),
        white=M("plastic_white", (0.92, 0.92, 0.9), 0.5),
        servo_blue=M("servo_blue", (0.05, 0.2, 0.75), 0.35),
        cap_blue=M("cap_blue", (0.05, 0.15, 0.6), 0.35),
        mesh=M("hc_mesh", (0.55, 0.56, 0.58), 0.6, 1.0),
        led_red=M("led_red", (1, 0.05, 0.02), 0.2, 0, emit=(1, 0.05, 0.02)),
        led_green=M("led_green", (0.1, 1, 0.1), 0.2, 0, emit=(0.1, 1, 0.1)),
        bb_white=M("breadboard_white", (0.93, 0.93, 0.9), 0.6),
        cell_wrap=M("cell_wrap", (0.9, 0.35, 0.02), 0.35),
        cell_9v=M("cell_9v", (0.06, 0.06, 0.07), 0.35),
        brass=M("brass", (0.85, 0.65, 0.25), 0.3, 1.0),
        pla=M("pla_black", (0.012, 0.012, 0.013), 0.55),
    )

# ------------------------------------------------------------------ builder
class B:
    """Collects geometry (mm) per material into one bmesh; finish() makes one object."""
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.mats = []; self.pins = {}

    def _mi(self, mat):
        if mat not in self.mats: self.mats.append(mat)
        return self.mats.index(mat)

    def _add(self, geom_verts, mat):
        mi = self._mi(mat)
        for f in {f for v in geom_verts for f in v.link_faces}:
            f.material_index = mi

    def box(self, x0, y0, z0, x1, y1, z1, mat):
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r["verts"]
        for v in vs:
            v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
        self._add(vs, mat); return vs

    def cyl(self, c, r, h, axis, mat, seg=24, r2=None):
        """cylinder from point c along axis ('x','y','z' or '-x'..) with length h"""
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
        vs = res["verts"]
        rot = {"z": Matrix(), "-z": Matrix.Rotation(math.pi, 4, "X"),
               "x": Matrix.Rotation(math.pi / 2, 4, "Y"), "-x": Matrix.Rotation(-math.pi / 2, 4, "Y"),
               "y": Matrix.Rotation(-math.pi / 2, 4, "X"), "-y": Matrix.Rotation(math.pi / 2, 4, "X")}[axis]
        d = rot @ Vector((0, 0, h / 2))
        bmesh.ops.transform(self.bm, matrix=Matrix.Translation(Vector(c) + d) @ rot, verts=vs)
        self._add(vs, mat); return vs

    def text(self, s, x, y, z, size, mat, rot_z=0.0, align="CENTER", rot_x=0.0):
        cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"
        ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
        tm = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot_z, 4, "Z") @ Matrix.Rotation(rot_x, 4, "X")
        me.transform(tm)
        n0 = len(self.bm.verts); self.bm.from_mesh(me); bpy.data.meshes.remove(me)
        self.bm.verts.ensure_lookup_table()
        self._add(self.bm.verts[n0:], mat)

    def pin(self, tag, x, y, z, direction=(0, 0, 1)):
        """wire attach point; direction = the way a wire leaves this pin"""
        self.pins[tag] = (Vector((x, y, z)), Vector(direction).normalized())

    def header_f(self, x0, y, n, z0, mats, h=8.5, along="x", tag=None, names=None):
        """female header: n positions from x0 (pin centres) along x (or y)"""
        for i in range(n):
            cx, cy = (x0 + i * IN, y) if along == "x" else (y, x0 + i * IN)
            self.box(cx - 1.27, cy - 1.27, z0, cx + 1.27, cy + 1.27, z0 + h, mats["black"])
            self.box(cx - 0.45, cy - 0.45, z0 + h, cx + 0.45, cy + 0.45, z0 + h + 0.02, mats["hole"])
            if names and names[i]:
                self.pin(f"{tag}.{names[i]}", cx, cy, z0 + h, (0, 0, 1))

    def header_m(self, x0, y, n, z0, mats, h=6.0, along="x", tag=None, names=None, axis="z"):
        for i in range(n):
            cx, cy = (x0 + i * IN, y) if along == "x" else (y, x0 + i * IN)
            self.box(cx - 1.27, cy - 1.27, z0, cx + 1.27, cy + 1.27, z0 + 2.5, mats["black"])
            self.box(cx - 0.32, cy - 0.32, z0, cx + 0.32, cy + 0.32, z0 + h + 2.5, mats["gold"])
            if names and names[i]:
                self.pin(f"{tag}.{names[i]}", cx, cy, z0 + h + 2.5, (0, 0, 1))

    def finish(self, parent_coll, bevel=0.15):
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        me.transform(Matrix.Scale(MM, 4))
        ob = bpy.data.objects.new(self.name, me); parent_coll.objects.link(ob)
        if bevel:
            bv = ob.modifiers.new("bevel", "BEVEL"); bv.width = bevel * MM; bv.segments = 2
            bv.limit_method = "ANGLE"; bv.harden_normals = False
        for tag, (p, d) in self.pins.items():
            e = bpy.data.objects.new("pin:" + tag, None); parent_coll.objects.link(e)
            e.empty_display_size = 0.002; e.parent = ob
            e.location = p * MM
            e["dir"] = list(d)
        return ob

# ------------------------------------------------------------------ Arduino UNO R3 (origin board lower-left, USB at -x)
UNO_TOP = [("SCL", 18.796), ("SDA", 21.336), ("AREF", 23.876), ("GND", 26.416), ("D13", 28.956), ("D12", 31.496),
           ("D11", 34.036), ("D10", 36.576), ("D9", 39.116), ("D8", 41.656),
           ("D7", 45.72), ("D6", 48.26), ("D5", 50.8), ("D4", 53.34), ("D3", 55.88), ("D2", 58.42), ("D1", 60.96), ("D0", 63.5)]
UNO_BOT = [("NC", 27.94), ("IOREF", 30.48), ("RESET", 33.02), ("3V3", 35.56), ("5V", 38.1), ("GND1", 40.64), ("GND2", 43.18), ("VIN", 45.72),
           ("A0", 50.8), ("A1", 53.34), ("A2", 55.88), ("A3", 58.42), ("A4", 60.96), ("A5", 63.5)]
UNO_LABEL = {"SCL": "SCL", "SDA": "SDA", "AREF": "AREF", "GND": "GND", "D13": "13", "D12": "12", "D11": "~11", "D10": "~10",
             "D9": "~9", "D8": "8", "D7": "7", "D6": "~6", "D5": "~5", "D4": "4", "D3": "~3", "D2": "2", "D1": "TX 1", "D0": "RX 0",
             "NC": "", "IOREF": "IOREF", "RESET": "RESET", "3V3": "3.3V", "5V": "5V", "GND1": "GND", "GND2": "GND", "VIN": "VIN",
             "A0": "A0", "A1": "A1", "A2": "A2", "A3": "A3", "A4": "A4", "A5": "A5"}

def uno_outline(b, z0, z1, mat):
    # board 68.58 x 53.34 with the typical chamfered right edge
    pts = [(0, 0), (66.04, 0), (68.58, 2.54), (68.58, 38.1), (66.04, 40.64), (66.04, 51.82), (64.52, 53.34), (0, 53.34)]
    vs_b = [b.bm.verts.new((x, y, z0)) for x, y in pts]
    vs_t = [b.bm.verts.new((x, y, z1)) for x, y in pts]
    fs = [b.bm.faces.new(vs_b[::-1]), b.bm.faces.new(vs_t)]
    n = len(pts)
    for i in range(n):
        fs.append(b.bm.faces.new((vs_b[i], vs_b[(i + 1) % n], vs_t[(i + 1) % n], vs_t[i])))
    mi = b._mi(mat)
    for f in fs: f.material_index = mi

def build_uno(coll, mats, name="UNO_R3"):
    b = B(name)
    uno_outline(b, 0, 1.6, mats["pcb_blue"])
    # USB-B and barrel jack
    b.box(-6.35, 32.0, 1.6, 9.9, 44.0, 12.6, mats["alu"])
    b.box(-6.4, 34.5, 4.0, -6.0, 41.5, 10.0, mats["hole"])
    b.box(-1.8, 3.3, 1.6, 12.0, 12.3, 12.6, mats["black"])
    b.cyl((-1.9, 7.8, 7.6), 3.1, 0.2, "x", mats["hole"])
    # headers (they are under the shield, still modelled)
    b.header_f(18.796, 50.8, 10, 1.6, mats); b.header_f(45.72, 50.8, 8, 1.6, mats)
    b.header_f(27.94, 2.54, 8, 1.6, mats); b.header_f(50.8, 2.54, 6, 1.6, mats)
    # ATmega328P DIP-28 with socket and legs
    b.box(29.0, 18.5, 1.6, 63.5, 27.0, 3.0, mats["black"])
    b.box(29.5, 19.0, 3.0, 63.0, 26.5, 6.3, mats["chip"])
    for i in range(14):
        x = 30.5 + i * IN
        b.box(x - 0.3, 18.2, 2.4, x + 0.3, 19.0, 4.8, mats["tin"]); b.box(x - 0.3, 26.5, 2.4, x + 0.3, 27.3, 4.8, mats["tin"])
    b.text("ATMEGA328P", 46.2, 22.75, 6.31, 1.6, mats["silk"])
    # 16U2, crystal, regulator, caps, reset button, ICSP, LEDs
    b.box(15.0, 36.0, 1.6, 22.0, 43.0, 2.6, mats["chip"])
    b.box(21.0, 26.0, 1.6, 26.0, 28.5, 3.5, mats["tin"])
    b.box(4.0, 14.5, 1.6, 10.5, 18.5, 4.0, mats["chip"])
    for x, y in ((14.0, 9.0), (18.0, 9.0)):
        b.cyl((x, y, 1.6), 3.0, 6.5, "z", mats["alu"]); b.cyl((x, y, 8.1), 2.9, 0.1, "z", mats["chip"])
    b.box(2.5, 47.5, 1.6, 8.5, 52.5, 3.2, mats["alu"]); b.cyl((5.5, 50, 3.2), 1.6, 1.2, "z", mats["chip"])
    for r in range(2):
        for c in range(3):
            b.box(63.4 + r * IN - 1.27, 25.2 + c * IN - 1.27, 1.6, 63.4 + r * IN + 1.27, 25.2 + c * IN + 1.27, 4.1, mats["black"])
            b.box(63.4 + r * IN - 0.32, 25.2 + c * IN - 0.32, 1.6, 63.4 + r * IN + 0.32, 25.2 + c * IN + 0.32, 9.6, mats["gold"])
    b.box(28.0, 41.0, 1.6, 29.6, 41.8, 2.2, mats["led_green"])
    b.text("UNO", 50.0, 33.0, 1.61, 5.0, mats["silk"]); b.text("ARDUINO", 50.0, 38.5, 1.61, 2.6, mats["silk"])
    return b.finish(coll)

# ------------------------------------------------------------------ ESP8266 (ESP-12F) UNO shield, same x/y frame, PCB z 0..1.6
def build_shield(coll, mats, name="ESP8266_Shield"):
    b = B(name)
    b.box(0.0, 0.0, 0.0, 66.0, 53.34, 1.6, mats["pcb_blue"])
    # stacking headers: long male pins down into the UNO, female sockets on top -> wires plug in here
    for x0, y, n, names in ((18.796, 50.8, 10, [p for p, _ in UNO_TOP[:10]]), (45.72, 50.8, 8, [p for p, _ in UNO_TOP[10:]]),
                            (27.94, 2.54, 8, [p for p, _ in UNO_BOT[:8]]), (50.8, 2.54, 6, [p for p, _ in UNO_BOT[8:]])):
        b.header_f(x0, y, n, 1.6, mats, tag="UNO", names=names)
        for i in range(n):
            cx = x0 + i * IN
            b.box(cx - 0.32, y - 0.32, -10.0, cx + 0.32, y + 0.32, 0.0, mats["tin"])
    for p, x in UNO_TOP:
        b.text(UNO_LABEL[p], x, 46.6, 1.61, 1.15, mats["silk"], rot_z=math.pi / 2, align="CENTER")
    for p, x in UNO_BOT:
        if UNO_LABEL[p]:
            b.text(UNO_LABEL[p], x, 7.4, 1.61, 1.15, mats["silk"], rot_z=math.pi / 2, align="CENTER")
    b.text("POWER", 37.0, 12.0, 1.61, 1.5, mats["silk"])
    b.text("ANALOG IN", 57.2, 12.0, 1.61, 1.5, mats["silk"])
    # ESP-12F module: black PCB, metal can, meander antenna
    b.box(8.0, 16.0, 1.6, 24.0, 40.0, 2.4, mats["pcb_dark"])
    b.box(9.0, 17.0, 2.4, 23.0, 32.0, 5.0, mats["alu"])
    b.text("ESP-12F", 16.0, 24.5, 5.01, 1.6, mats["chip"])
    for i in range(6):
        b.box(9.5 + i * 2.2, 34.0, 2.4, 10.3 + i * 2.2, 39.0, 2.45, mats["gold"])
    # jumper block 3 rows x 8 columns (ESP_TX / DIGITAL / ESP_RX), caps on col 0 (top+middle) and col 1 (middle+bottom)
    # as on the real shield (photo docs/img/upload_prep_annotated.jpg): block right under header pins 7..0,
    # column c under pin Dc, ESP_TX row nearest the header; column numbers below, row names to the left
    JY = 38.6                                    # ESP_RX row; DIGITAL = JY + IN, ESP_TX = JY + 2 IN
    for c in range(8):
        x = 63.5 - c * IN
        for r in range(3):
            y = JY + r * IN
            b.box(x - 1.27, y - 1.27, 1.6, x + 1.27, y + 1.27, 4.1, mats["black"])
            b.box(x - 0.32, y - 0.32, 1.6, x + 0.32, y + 0.32, 9.6, mats["gold"])
        b.pin(f"SHJ.c{c}", x, JY + IN, 9.6)
        b.text(str(c), x, JY - 2.9, 1.61, 1.1, mats["silk"], align="CENTER")
    # caps: column 0 = ESP_TX + DIGITAL (ESP TX -> D0), column 1 = DIGITAL + ESP_RX (D1 -> ESP RX)
    b.box(63.5 - 1.27, JY + 1.5 * IN - 2.54, 4.1, 63.5 + 1.27, JY + 1.5 * IN + 2.54, 10.0, mats["black"])
    b.box(63.5 - IN - 1.27, JY + 0.5 * IN - 2.54, 4.1, 63.5 - IN + 1.27, JY + 0.5 * IN + 2.54, 10.0, mats["black"])
    for r, t in enumerate(("ESP_RX", "DIGITAL", "ESP_TX")):
        b.text(t, 43.6, JY + r * IN - 0.45, 1.61, 1.0, mats["silk"], align="RIGHT")
    # reset buttons, LEDs, regulator
    for x, y, t in ((30.0, 33.0, "RST"), (30.0, 18.0, "NRST")):
        b.box(x - 3, y - 3, 1.6, x + 3, y + 3, 3.2, mats["alu"]); b.cyl((x, y, 3.2), 1.6, 1.0, "z", mats["chip"])
        b.text(t, x, y - 4.6, 1.61, 1.1, mats["silk"])
    b.box(36.0, 13.0, 1.6, 42.5, 17.5, 3.4, mats["chip"])
    b.box(26.0, 40.5, 1.6, 27.6, 41.3, 2.2, mats["led_red"])
    b.text("ESP8266 WiFi Shield", 44.0, 31.0, 1.61, 1.7, mats["silk"])
    return b.finish(coll)

# ------------------------------------------------------------------ L298N red module, centred, PCB z 0..1.6, heatsink at local +y
def build_l298n(coll, mats, name="L298N_Module"):
    b = B(name)
    b.box(-21.5, -21.5, 0.0, 21.5, 21.5, 1.6, mats["pcb_red"])
    for x in (-18.5, 18.5):
        for y in (-18.5, 18.5):
            b.cyl((x, y, -0.01), 1.6, 1.64, "z", mats["hole"])
    # heatsink with fins + L298 multiwatt in front of it
    b.box(-11.5, 14.0, 1.6, 11.5, 15.5, 25.0, mats["chip"])
    for i in range(8):
        x = -11.0 + i * 3.1
        b.box(x, 15.5, 1.6, x + 1.2, 21.5, 25.0, mats["chip"])
    b.box(-10.0, 11.5, 3.0, 10.0, 14.0, 22.0, mats["chip"])
    b.text("L298N", 0.0, 11.49, 15.0, 2.2, mats["silk"], rot_x=math.pi / 2)
    for i in range(15):
        x = -9.0 + i * 1.27
        b.box(x - 0.25, 10.0, 1.6, x + 0.25, 11.6, 4.0, mats["tin"])
    # screw terminals: motor A (OUT1/OUT2) on -x edge, motor B (OUT3/OUT4) on +x edge, power (12V GND 5V) at front (-y)
    def term(cx, cy, n, along, face, names, tag):
        pitch = 5.0
        for i in range(n):
            off = (i - (n - 1) / 2) * pitch
            x, y = (cx, cy + off) if along == "y" else (cx + off, cy)
            b.box(x - 3.8 if along == "y" else x - 2.5, y - 2.5 if along == "y" else y - 3.8, 1.6,
                  x + 3.8 if along == "y" else x + 2.5, y + 2.5 if along == "y" else y + 3.8, 11.0, mats["term_blue"])
            b.cyl((x, y, 11.0), 1.5, 0.2, "z", mats["tin"])
            b.box(x - 1.3, y - 0.2, 11.2, x + 1.3, y + 0.2, 11.25, mats["hole"])
            fx, fy = face
            ox, oy = x + fx * 3.81, y + fy * 3.81
            b.box(ox - 1.5 if fx == 0 else ox - 0.05, oy - 1.5 if fy == 0 else oy - 0.05, 3.0,
                  ox + 1.5 if fx == 0 else ox + 0.05, oy + 1.5 if fy == 0 else oy + 0.05, 6.0, mats["hole"])
            b.pin(f"{tag}.{names[i]}", ox, oy, 4.5, (fx, fy, 0))
    term(-17.7, 7.0, 2, "y", (-1, 0), ["OUT1", "OUT2"], "L298N")
    term(17.7, 7.0, 2, "y", (1, 0), ["OUT4", "OUT3"], "L298N")
    term(-9.0, -17.7, 3, "x", (0, -1), ["12V", "GND", "5V"], "L298N")
    b.text("OUT1", -12.2, 9.5, 1.61, 1.2, mats["silk"]); b.text("OUT2", -12.2, 4.5, 1.61, 1.2, mats["silk"])
    b.text("OUT4", 12.2, 9.5, 1.61, 1.2, mats["silk"]); b.text("OUT3", 12.2, 4.5, 1.61, 1.2, mats["silk"])
    for i, t in enumerate(("12V", "GND", "+5V")):
        b.text(t, -14.0 + i * 5.0, -12.7, 1.61, 1.4, mats["silk"])
    # logic header as on the real module: ENA IN1 IN2 IN3 IN4 ENB along the front edge, a +5V pin behind ENA and ENB
    # (the ENA/ENB jumpers bridge front pin -> 5V pin). Row kept 3 mm in from the corner peg (18.5, -18.5).
    names = ["ENA", "IN1", "IN2", "IN3", "IN4", "ENB"]
    x0 = 1.5
    b.header_m(x0, -18.5, 6, 1.6, mats, tag="L298N", names=names)
    for i, t in enumerate(names):
        b.text(t, x0 + i * IN, -11.6, 1.61, 1.3, mats["silk"], rot_z=math.pi / 2)
    b.header_m(x0, -15.96, 1, 1.6, mats); b.header_m(x0 + 5 * IN, -15.96, 1, 1.6, mats)
    # 5V-EN jumper pair behind the GND / +5V terminals (along x)
    b.header_m(-6.3, -9.4, 2, 1.6, mats)
    b.text("5V-EN", -5.03, -6.9, 1.61, 0.9, mats["silk"])
    for tag, (x, y) in {"J_ENA": (x0, -17.23), "J_ENB": (x0 + 5 * IN, -17.23), "J_5VEN": (-6.3 + 0.5 * IN, -9.4)}.items():
        b.pin("L298N." + tag, x, y, 10.1)    # 78M05, two electrolytics, LED, resistors
    b.box(-6.0, -4.5, 1.6, 0.0, -1.5, 3.8, mats["chip"])
    b.cyl((-15.0, -6.0, 1.6), 3.2, 8.5, "z", mats["cap_blue"]); b.cyl((-15.0, -6.0, 10.1), 3.0, 0.1, "z", mats["alu"])
    b.cyl((15.0, -6.0, 1.6), 3.2, 8.5, "z", mats["cap_blue"]); b.cyl((15.0, -6.0, 10.1), 3.0, 0.1, "z", mats["alu"])
    b.box(4.0, -5.0, 1.6, 5.6, -4.2, 2.2, mats["led_red"])
    for i in range(4):
        b.box(-5.0 + i * 2.5, 2.0, 1.6, -4.0 + i * 2.5, 4.0, 2.2, mats["chip"])
    return b.finish(coll)

# ------------------------------------------------------------------ breadboard: looks like the half-size board (rows a-j,
# centre channel, a red + / blue - rail pair on both long edges), shortened to 15 columns for the animation.
# Local: columns along x, rows along y; the -y rail pair ("bottom") is the one facing the battery.
BB_COLS = 15
RAIL_COLS = [0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 12, 13, 14]
def bb_x(col): return -17.78 + col * IN
def bb_hole(col, row):
    """row 0..9 = a..j; a is next to the bottom rails"""
    y = (-15.24 + row * IN) if row < 5 else (5.08 + (row - 5) * IN)
    return bb_x(col), y

def build_breadboard(coll, mats, name="Breadboard_Mini"):
    b = B(name)
    red = M("rail_red", (0.85, 0.05, 0.05), 0.6); blue = M("rail_blue", (0.1, 0.45, 0.95), 0.6)
    b.box(-22.0, -27.5, 0.0, 22.0, 27.5, 8.5, mats["bb_white"])
    b.box(-22.0, -1.4, 6.5, 22.0, 1.4, 8.51, mats["hole"])                 # centre channel
    for s in (-1, 1):                                                     # grooves between rails and strips
        b.box(-22.0, s * 19.2 - 0.5, 7.6, 22.0, s * 19.2 + 0.5, 8.51, mats["hole"])
    for c in range(BB_COLS):
        for r in range(10):
            x, y = bb_hole(c, r)
            b.box(x - 0.55, y - 0.55, 8.5, x + 0.55, y + 0.55, 8.52, mats["hole"])
            b.pin(f"BB.{c + 1}{'abcdefghij'[r]}", x, y, 8.5)
        b.text(str(c + 1), bb_x(c), -17.4, 8.52, 0.9, mats["chip"]); b.text(str(c + 1), bb_x(c), 17.4, 8.52, 0.9, mats["chip"])
    for r in range(10):
        x, y = bb_hole(0, r)
        b.text("abcdefghij"[r], -20.3, y, 8.52, 1.0, mats["chip"]); b.text("abcdefghij"[r], 20.3, y, 8.52, 1.0, mats["chip"])
    # rails: bottom pair (+ inner, - outer, like the photo), top pair mirrored
    for side, (yp, yn) in (("", (-21.6, -24.1)), ("T", (21.6, 24.1))):
        for i, c in enumerate(RAIL_COLS):
            x = bb_x(c)
            b.box(x - 0.55, yp - 0.55, 8.5, x + 0.55, yp + 0.55, 8.52, mats["hole"]); b.pin(f"BB.{side}P+{i + 1}", x, yp, 8.5)
            b.box(x - 0.55, yn - 0.55, 8.5, x + 0.55, yn + 0.55, 8.52, mats["hole"]); b.pin(f"BB.{side}P-{i + 1}", x, yn, 8.5)
        s = 1 if yp > 0 else -1
        b.box(-20.5, yp - s * 1.9 - 0.25, 8.5, 20.5, yp - s * 1.9 + 0.25, 8.53, red)     # red line next to + row
        b.box(-20.5, yn + s * 1.9 - 0.25, 8.5, 20.5, yn + s * 1.9 + 0.25, 8.53, blue)    # blue line next to - row
        b.text("+", -21.0, yp, 8.53, 1.8, red); b.text("−", -21.0, yn, 8.53, 1.8, blue)
    return b.finish(coll, bevel=0.4)

# ------------------------------------------------------------------ 4 x AA holder with cells (x along cells, 4 side by side in y)
def build_aa_pack(coll, mats, name="Battery_4xAA"):
    b = B(name)
    b.box(-31.0, -29.0, 0.0, 31.0, 29.0, 1.5, mats["black"])
    for y in (-29.0, 27.5): b.box(-31.0, y, 0.0, 31.0, y + 1.5, 9.0, mats["black"])
    for x in (-31.0, 29.5): b.box(x, -29.0, 0.0, x + 1.5, 29.0, 12.0, mats["black"])
    for i in range(4):
        y = -21.75 + i * 14.5
        b.cyl((-25.25, y, 8.2), 7.0, 47.5, "x", mats["cell_wrap"])
        b.cyl((22.25, y, 8.2), 6.9, 2.5, "x", mats["tin"])
        b.cyl((24.75, y, 8.2), 2.6, 1.2, "x", mats["tin"])
        b.text("AA 1.5V", -2.0, y, 15.21, 3.0, mats["silk"], rot_z=0)
        b.box(-29.6, y - 3, 3.0, -29.0, y + 3, 13.0, mats["tin"])
    b.pin("BAT4.+", -31.0, 10.0, 6.0, (-1, 0, 0)); b.pin("BAT4.-", -31.0, -10.0, 6.0, (-1, 0, 0))
    return b.finish(coll)

# ------------------------------------------------------------------ 9 V block with snap (local: lying flat, terminals at +x)
def build_9v(coll, mats, name="Battery_9V"):
    b = B(name)
    b.box(-24.0, -13.25, 0.0, 22.0, 13.25, 17.5, mats["cell_9v"])
    b.box(22.0, -13.25, 0.0, 24.0, 13.25, 17.5, mats["alu"])
    b.text("9V", -2.0, 0.0, 17.51, 8.0, mats["silk"])
    b.box(24.0, -9.0, 3.0, 33.0, 9.0, 14.5, mats["black"])       # snap clip
    b.pin("BAT9.+", 33.0, 3.5, 8.75, (1, 0, 0)); b.pin("BAT9.-", 33.0, -3.5, 8.75, (1, 0, 0))
    return b.finish(coll)

# ------------------------------------------------------------------ KCD11 rocker switch (flange on top, tabs below)
def build_switch(coll, mats, name="KCD11_Rocker_Switch"):
    b = B(name)
    b.box(-7.5, -5.25, 0.0, 7.5, 5.25, 1.8, mats["black"])
    b.box(-6.5, -4.25, -11.0, 6.5, 4.25, 0.0, mats["black"])
    v = b.box(-5.8, -3.8, 1.8, 5.8, 3.8, 5.0, mats["black"])
    for vv in v:
        if vv.co.z > 3 and vv.co.x > 0: vv.co.z = 4.0
    b.text("I", -3.0, 0.0, 5.0, 3.0, mats["silk"]); b.text("O", 3.0, 0.0, 4.4, 2.6, mats["silk"])
    for x in (-3.0, 3.0):
        b.box(x - 1.5, -0.4, -16.0, x + 1.5, 0.4, -11.0, mats["brass"])
    b.pin("SW.in", -3.0, 0.0, -16.0, (0, 0, -1)); b.pin("SW.out", 3.0, 0.0, -16.0, (0, 0, -1))
    return b.finish(coll)

# ------------------------------------------------------------------ TT gear motor (shaft along y at origin, motor towards -z)
def build_tt(coll, mats, name="TT_Motor", tag="MOT"):
    b = B(name)
    b.box(-11.2, -9.4, -34.0, 11.2, 9.4, 4.0, mats["yellow"])
    b.cyl((0, -9.4, 4.0), 11.2, 18.8, "y", mats["yellow"], seg=32)
    b.box(-2.0, -9.4, 11.0, 2.0, 9.4, 16.0, mats["yellow"])   # mounting nub
    b.cyl((0, -18.3, 0), 2.7, 36.6, "y", mats["white"], seg=16)
    for x in (-6.0, 6.0):
        b.cyl((x, -9.6, -28.0), 1.6, 19.2, "y", mats["hole"], seg=12)
    b.cyl((0, 0, -34.0), 10.0, 17.0, "-z", mats["alu"], seg=32)
    b.cyl((0, 0, -51.0), 9.0, 3.6, "-z", mats["black"], seg=32)
    for x in (-5.0, 5.0):
        b.box(x - 1.0, -0.3, -54.6, x + 1.0, 0.3, -52.0, mats["brass"])
    b.pin(f"{tag}.+", -5.0, 0.0, -54.6, (0, 0, -1)); b.pin(f"{tag}.-", 5.0, 0.0, -54.6, (0, 0, -1))
    return b.finish(coll)

# ------------------------------------------------------------------ SG90 micro servo (body y 0..22.8, ears, shaft near y=5.9)
def build_sg90(coll, mats, name="SG90_Servo"):
    b = B(name)
    b.box(-5.9, 0.0, 0.0, 5.9, 22.8, 22.7, mats["servo_blue"])
    b.box(-5.9, -4.7, 15.8, 5.9, 27.5, 18.3, mats["servo_blue"])
    b.cyl((0, 5.9, 22.7), 5.9, 4.0, "z", mats["servo_blue"], seg=32)
    b.cyl((0, 14.0, 22.7), 2.6, 3.0, "z", mats["servo_blue"])
    b.cyl((0, 5.9, 26.7), 2.4, 3.2, "z", mats["white"], seg=16)
    b.text("SG90", 5.91, 11.4, 9.0, 3.2, mats["silk"], rot_z=math.pi / 2, rot_x=math.pi / 2)
    # lead: brown / red / orange ribbon leaving the bottom of the far end
    b.pin("SERVO.sig", 1.2, 22.8, 3.0, (0, 1, 0)); b.pin("SERVO.+", 0.0, 22.8, 3.0, (0, 1, 0)); b.pin("SERVO.-", -1.2, 22.8, 3.0, (0, 1, 0))
    return b.finish(coll)

# ------------------------------------------------------------------ HC-SR04 (PCB in xy, transducers +z, pins along -y)
def build_hcsr04(coll, mats, name="HC_SR04"):
    b = B(name)
    b.box(-22.5, -9.5, 0.0, 22.5, 10.5, 1.6, mats["pcb_blue"])
    for x in (-13.0, 13.0):
        b.cyl((x, 0.5, 1.6), 8.0, 11.4, "z", mats["alu"], seg=40)
        b.cyl((x, 0.5, 13.0), 7.2, 0.05, "z", mats["mesh"], seg=40)
        b.cyl((x, 0.5, 12.0), 6.0, 1.06, "z", mats["hole"], seg=40)
    b.text("T", -13.0, -8.4, 1.61, 1.4, mats["silk"]); b.text("R", 13.0, -8.4, 1.61, 1.4, mats["silk"])
    b.text("HC-SR04", 0.0, 8.0, 1.61, 1.6, mats["silk"])
    b.box(-2.0, 7.5, 1.6, 2.0, 10.0, 2.8, mats["alu"])  # crystal
    for x, n in zip((-3.81, -1.27, 1.27, 3.81), ("VCC", "TRIG", "ECHO", "GND")):
        b.box(x - 1.27, -9.5, 0.0, x + 1.27, -7.0, 1.6 + 0.01, mats["black"])
        b.box(x - 0.32, -15.5, 0.48, x + 0.32, -7.0, 1.12, mats["gold"])
        b.text({"VCC": "Vcc", "TRIG": "Trig", "ECHO": "Echo", "GND": "Gnd"}[n], x, -5.2, 1.61, 0.9, mats["silk"], rot_z=math.pi / 2)
        b.pin("HC." + n, x, -15.5, 0.8, (0, -1, 0))
    for x in (-15.0, 0.0, 15.0):
        b.box(x - 3.5, -6.0, -3.3, x + 3.5, 2.0, 0.0, mats["chip"])
    return b.finish(coll)

BUILDERS = {
    "UNO_R3": build_uno, "ESP8266_Shield": build_shield, "L298N_Module": build_l298n, "Breadboard_Mini": build_breadboard,
    "Battery_4xAA": build_aa_pack, "KCD11_Rocker_Switch": build_switch, "TT_Motor": build_tt, "SG90_Servo": build_sg90,
    "HC_SR04": build_hcsr04,
}
