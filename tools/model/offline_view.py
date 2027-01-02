"""Blender half of tools/offline_view.py."""
import sys

import bpy
import numpy as np
from mathutils import Vector

data, out = sys.argv[sys.argv.index("--") + 1:]
d = np.load(data)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {}
for n, colour in enumerate(d["colours"]):
    v, f = d[f"v{n}"], d[f"f{n}"]
    mesh = bpy.data.meshes.new("m")
    mesh.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], f.tolist())
    key = tuple(round(float(c), 3) for c in colour)
    if key not in materials:
        m = bpy.data.materials.new("c")
        m.diffuse_color = (*key, 1)
        materials[key] = m
    mesh.materials.append(materials[key])
    scene.collection.objects.link(bpy.data.objects.new("m", mesh))
scene.render.engine = "BLENDER_WORKBENCH"
look = scene.display.shading
look.light, look.color_type, look.show_shadows, look.show_cavity, look.show_backface_culling = "STUDIO", "MATERIAL", not d["caves"], True, bool(d["caves"])
scene.world = bpy.data.worlds.new("w")
look.background_type, look.background_color = "VIEWPORT", (.55, .65, .75)
scene.render.resolution_x, scene.render.resolution_y = 1000, 620
scene.render.image_settings.file_format = "JPEG"
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.angle, camera.data.clip_end = np.radians(75), 900
scene.collection.objects.link(camera)
scene.camera = camera
turn = lambda p: Vector((float(p[0]), -float(p[2]), float(p[1])))
for n, (eye, to) in enumerate(d["views"]):
    camera.location = turn(eye)
    camera.rotation_euler = (turn(to) - turn(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = out if len(d["views"]) == 1 else out.replace(".jpg", f"_{n}.jpg")
    bpy.ops.render.render(write_still=True)
