"""Runs INSIDE Blender 5.2: build a prop from a generated script, save it, render a preview.

Usage: Blender -b --factory-startup -P blender_runner.py -- <script.py> <out.blend> <out.png>
"""

import json
import sys

import bpy
from mathutils import Vector

script_path, blend_path, png_path = sys.argv[sys.argv.index("--") + 1 :]

# Start from an empty scene so the default cube, light and camera are not in the result.
bpy.ops.wm.read_factory_settings(use_empty=True)
with open(script_path, encoding="utf-8") as f:
    exec(compile(f.read(), script_path, "exec"), {"__name__": "__main__"})

scene = bpy.context.scene
prop = next(o for o in scene.objects if o.type == "MESH")
bpy.context.view_layer.update()
corners = [prop.matrix_world @ Vector(c) for c in prop.bound_box]

# Preview-only camera, lighting and floor.
bpy.ops.mesh.primitive_plane_add(size=200)
floor = bpy.context.active_object
floor.name = "Preview_Floor"
floor_mat = bpy.data.materials.new("Preview_Floor")
floor_bsdf = next(n for n in floor_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
floor_bsdf.inputs["Base Color"].default_value = (0.06, 0.065, 0.08, 1.0)
floor_bsdf.inputs["Roughness"].default_value = 0.9
floor.data.materials.append(floor_mat)

world = bpy.data.worlds.new("Preview_World")
scene.world = world
world.color = (0.35, 0.4, 0.5)
if world.node_tree:
    background = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if background:
        background.inputs["Color"].default_value = (0.35, 0.4, 0.5, 1.0)

sun = bpy.data.objects.new("Preview_Sun", bpy.data.lights.new("Preview_Sun", "SUN"))
sun.data.energy = 4.0
sun.rotation_euler = (0.8, 0.2, 0.6)
scene.collection.objects.link(sun)

camera = bpy.data.objects.new("Preview_Camera", bpy.data.cameras.new("Preview_Camera"))
camera.rotation_euler = Vector((-1.0, 1.6, -0.55)).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(camera)
scene.camera = camera

scene.render.resolution_x = scene.render.resolution_y = 512
scene.view_settings.view_transform = "Standard"
bpy.context.view_layer.update()
location, _ = camera.camera_fit_coords(
    bpy.context.evaluated_depsgraph_get(), [v for c in corners for v in c]
)
camera.location = location
camera.location -= camera.matrix_world.to_quaternion() @ Vector((0, 0, -1)) * prop.dimensions.length * 0.5

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = png_path
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

mesh = prop.data
mesh.calc_loop_triangles()
print(
    "BLENDER_RESULT "
    + json.dumps(
        {
            "blender_version": bpy.app.version_string,
            "object": prop.name,
            "collection": prop.users_collection[0].name,
            "dimensions_m": [round(v, 3) for v in prop.dimensions],
            "triangles": len(mesh.loop_triangles),
        }
    )
)
