# -*- coding: utf-8 -*-
"""مشهد 3D كامل: هرم الجيزة بكاميرا مدارية — يعمل محلياً وعلى Colab GPU.
التشغيل (بعد تثبيت Blender 4.x):
    blender -b -P blender/pyramid_scene.py
على Colab GPU (خلايا):
    !wget -q https://download.blender.org/release/Blender4.2/blender-4.2.14-linux-x64.tar.xz
    !tar -xf blender-4.2.14-linux-x64.tar.xz
    !blender-4.2.14-linux-x64/blender -b -P pyramid_scene.py
الناتج: output/blender_pyramid.mp4 (60 إطاراً، كاميرا تدور فعلياً حول الهرم = حركة 3D حقيقية)."""
import bpy, math, os

# 1) تنظيف المشهد الافتراضي
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

# 2) الهرم (مخروط رباعي القمة = هرم حقيقي بوجوه مثلثية)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.2, radius2=0, depth=2.9, location=(0, 0, 1.45))
pyr = bpy.context.object
pyr.rotation_euler[2] = math.radians(45)
mat = bpy.data.materials.new("sand")
mat.use_nodes = True
b = mat.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.78, 0.55, 0.28, 1)
b.inputs["Roughness"].default_value = 0.92
pyr.data.materials.append(mat)

# 3) الأرضية الصحراوية
bpy.ops.mesh.primitive_plane_add(size=26, location=(0, 0, 0))
ground = bpy.context.object
gm = bpy.data.materials.new("ground")
gm.use_nodes = True
gb = gm.node_tree.nodes["Principled BSDF"]
gb.inputs["Base Color"].default_value = (0.72, 0.52, 0.30, 1)
gb.inputs["Roughness"].default_value = 1.0
ground.data.materials.append(gm)

# 4) الشمس + سماء
bpy.ops.object.light_add(type="SUN", location=(5, -7, 9))
sun = bpy.context.object
sun.data.energy = 3.0
sun.data.angle = math.radians(12)
world = bpy.data.worlds.new("World"); bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.55, 0.85, 1)

# 5) كاميرا مدارية متتبعة للهرم (حركة كاميرا حقيقية 3D)
bpy.ops.object.camera_add(location=(8, 0, 4.2))
cam = bpy.context.object
bpy.context.scene.camera = cam
tc = cam.constraints.new(type="TRACK_TO")
tc.target = pyr
tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
for f in range(0, 61, 10):
    ang = math.radians(f * 5)          # دوران 300 درجة خلال المشهد
    r = 8.0 - f * 0.02                  # تقريب بطيء (dolly-in)
    cam.location = (r * math.cos(ang), r * math.sin(ang), 4.2 - f * 0.015)
    cam.keyframe_insert(data_path="location", frame=f)

# 6) رندر فيديو
scn = bpy.context.scene
scn.render.engine = "CYCLES"
try:
    scn.cycles.device = "CUDA"          # على Colab GPU؛ محلياً يعود للـ CPU تلقائياً
except Exception:
    pass
scn.cycles.samples = 64
scn.render.resolution_x, scn.render.resolution_y = 1280, 720
scn.render.fps = 30
scn.frame_start, scn.frame_end = 1, 60
scn.render.image_settings.file_format = "FFMPEG"
scn.render.ffmpeg.format = "MPEG4"
scn.render.ffmpeg.constant_rate_factor = "HIGH"
scn.render.filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                   "output", "blender_pyramid.mp4")
bpy.ops.render.render(animation=True)
print("تم الرندر:", scn.render.filepath)
