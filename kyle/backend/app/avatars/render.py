"""Run inside Blender with --background --python render.py -- JOB_DIR."""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(folder / "avatar.glb"))
(rig,) = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
tracks = rig.animation_data.nla_tracks
assert len(rig.data.bones) == 20 and len(tracks) == 39
rig.animation_data.action = None
for track in tracks:
    track.mute = track.name != "Idle_Breathe"
assert any(not t.mute for t in tracks)
for bone in rig.pose.bones:
    bone.matrix_basis.identity()
scene = bpy.context.scene
scene.frame_set(1)
bpy.ops.object.camera_add(location=(0, -3.5, 1.54), rotation=(math.pi / 2, 0, 0))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 0.56
scene.world = bpy.data.worlds.new("Portrait studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.62,
    0.67,
    0.69,
    1,
)
for loc, energy in [((-1.5, -2.8, 3.8), 110), ((2, -1, 2.1), 50)]:
    bpy.ops.object.light_add(type="AREA", location=loc)
    light = bpy.context.object
    light.data.energy = energy
    light.data.size = 2.5
    light.rotation_euler = (
        (Vector((0, 0, 1.55)) - light.location).to_track_quat("-Z", "Y").to_euler()
    )
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.render.filepath = "//preview.png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "TEXTURE"
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder / "avatar.blend"), compress=True)
bpy.ops.render.render(write_still=True)
