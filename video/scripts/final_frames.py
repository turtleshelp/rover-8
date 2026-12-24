"""Final render settings: 1920x1080 at 100 %, full Eevee samples, PNG frames.
Existing frames are skipped (placeholders), so a stopped render resumes where it left off.
Run: blender -b build/<chapter>.blend -P final_frames.py -o <dir>/f_#### -a"""
import bpy
sc = bpy.context.scene; r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = 1920, 1080, 100
try: sc.eevee.taa_render_samples = 64
except Exception: pass
im = r.image_settings
try: im.media_type = "IMAGE"
except Exception: pass
im.file_format = "PNG"; im.color_mode = "RGB"; im.color_depth = "8"; im.compression = 15
r.use_overwrite = False; r.use_placeholder = True
