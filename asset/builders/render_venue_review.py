import bpy,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'venues';bpy.ops.wm.open_mainfile(filepath=str(OUT/'Malaysia2_Venues.blend'));scene=bpy.context.scene
catalog=json.loads((OUT/'catalog.json').read_text());(OUT/'qa').mkdir(exist_ok=True)
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='TEXTURE';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True;scene.display.shading.cavity_type='BOTH';scene.display.shading.background_type='WORLD';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
world=bpy.data.worlds.new('Review_world');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.73,.7,1);world.node_tree.nodes['Background'].inputs[1].default_value=.8
for o in scene.objects:o.hide_render=True
lamp=bpy.data.lights.new('Review_sun','SUN');lamp.energy=2;o=bpy.data.objects.new('Review_sun',lamp);scene.collection.objects.link(o);o.rotation_euler=(.5,-.4,-.4)
fill=bpy.data.lights.new('Review_fill','AREA');fill.energy=1400;fill.size=10;fillObj=bpy.data.objects.new('Review_fill',fill);scene.collection.objects.link(fillObj);fillObj.location=(3,-8,12);fillObj.rotation_euler=(Vector((0,0,1))-fillObj.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.cameras.new('Review_camera');camera=bpy.data.objects.new('Review_camera',data);scene.collection.objects.link(camera);scene.camera=camera;data.type='ORTHO'
for v in catalog:
 for mode in ['Interior','Exterior']:
  root=bpy.data.objects.get(v['id']+'_'+mode)
  if not root:raise RuntimeError(v['id'])
  saved=root.location.copy();root.location=(0,0,0)
  for obj in [root,*root.children_recursive]:obj.hide_render=False
  tall=v['kind']=='tower' and mode=='Exterior';target=Vector((0,0,4 if tall else 1.2));camera.location=(15,-19,15) if tall else (12,-15,12);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.ortho_scale=22 if tall else 16
  scene.render.filepath=str(OUT/'qa'/(v['id']+'-'+mode.lower()+'.png'));bpy.ops.render.render(write_still=True)
  for obj in [root,*root.children_recursive]:obj.hide_render=True
  root.location=saved
  print('REVIEW_RENDERED',v['id'],mode,flush=True)
print('REVIEW_COMPLETE',len(catalog)*2,flush=True)
