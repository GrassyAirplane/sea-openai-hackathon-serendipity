"""Apply generated textile images to clothing faces, retaining face/hair UVs and rigs."""
import bpy,json,math,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'assets'/'people'
source=json.loads((ROOT/'output'/'manifest.json').read_text())
catalog=json.loads((ROOT/'output'/'worldbox'/'catalog.json').read_text())
atlas=bpy.data.images.load(str(OUT/'malaysian_clothing_atlas_v1.png'));atlas.pack()
materials=[]
for i in range(16):
 m=bpy.data.materials.new('Malaysian_textile_%02d'%i);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Roughness'].default_value=.90
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=atlas;tex.interpolation='Closest';m.node_tree.links.new(tex.outputs['Color'],b.inputs['Base Color']);materials.append(m)
# Top/bottom choices intentionally mix everyday urban clothing with local textiles.
outfits=[(0,4),(8,6),(14,7),(6,7),(10,6),(3,3),(12,7),(0,7),(9,6),(11,7),(1,7),(1,7),(13,7),(3,4),(2,7),(11,7),(9,5),(12,7),(0,7),(12,7)]
scene=bpy.context.scene;report=[]
for idx,entry in enumerate(source['characters']):
 name=entry['name'];arm=bpy.data.objects[name+'_Rig'];mesh=bpy.data.objects[name]
 top,bottom=outfits[idx];original=mesh.data.uv_layers.active
 skin_before={};changed=0
 for m in materials:mesh.data.materials.append(m)
 material_start=len(mesh.data.materials)-len(materials)
 for poly in mesh.data.polygons:
  avg=sum((original.data[li].uv.x for li in poly.loop_indices))/len(poly.loop_indices),sum((original.data[li].uv.y for li in poly.loop_indices))/len(poly.loop_indices)
  col=min(3,int(avg[0]*4));row=min(3,int(avg[1]*4));old=row*4+col
  cell=top if old in (1,9,11) else bottom if old in (2,10) else (top if entry['style']=='shirt' else 8) if old==6 else 15 if old==4 and idx in (6,10,11,12,17,18,19) else None
  if cell is None:
   for li in poly.loop_indices:skin_before[li]=tuple(original.data[li].uv)
   continue
  for li in poly.loop_indices:
   uv=original.data[li].uv;u=(uv.x*256-col*64-1)/62;v=(uv.y*256-row*64-1)/62
   nr,nc=divmod(cell,4);original.data[li].uv=((nc+.012+u*.976)/4,(3-nr+.012+v*.976)/4)
  poly.material_index=material_start+cell;changed+=1
 assert changed>0
 assert all(tuple(original.data[li].uv)==co for li,co in skin_before.items())
 oldloc=arm.location.copy();oldscale=arm.scale.copy();arm.animation_data.action=None
 for track in arm.animation_data.nla_tracks:track.mute=True
 for pb in arm.pose.bones:pb.location=(0,0,0);pb.rotation_quaternion=(1,0,0,0)
 scene.frame_set(1);lo=min(v.co.z for v in mesh.data.vertices);hi=max(v.co.z for v in mesh.data.vertices);scale=1.75/(hi-lo);arm.scale=(scale,scale,scale);arm.location=(0,0,-lo*scale)
 bpy.ops.object.select_all(action='DESELECT');arm.select_set(True);mesh.select_set(True);bpy.context.view_layer.objects.active=arm
 for track in arm.animation_data.nla_tracks:track.mute=False
 f=OUT/'models'/('civilian_%02d.glb'%(idx+1))
 bpy.ops.export_scene.gltf(filepath=str(f),use_selection=True,export_format='GLB',export_animations=True,export_animation_mode='NLA_TRACKS',export_nla_strips=True,export_force_sampling=True,export_anim_slide_to_zero=True)
 data=f.read_bytes();length=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+length]);assert len(g['animations'])==23;assert len(g['skins'][0]['joints'])==20
 assert len(g.get('images',[]))>=2
 report.append({'id':'civilian_%02d'%(idx+1),'top_cell':top,'bottom_cell':bottom,'textured_faces':changed,'preserved_face_hair_skin_uvs':True,'animation_count':len(g['animations'])})
 for track in arm.animation_data.nla_tracks:track.mute=True
 arm.animation_data.action=bpy.data.actions['Idle_Breathe'];arm.animation_data.action_slot=bpy.data.actions['Idle_Breathe'].slots[0];arm.location=oldloc;arm.scale=oldscale
 print('TEXTURED_CIVILIAN',idx+1,flush=True)
catalog['clothing_atlas']='malaysian_clothing_atlas_v1.png';catalog['note']='Original generated Malaysian textile-inspired textures on existing civilian silhouettes; not traditional garment reconstructions.'
(OUT/'catalog.json').write_text(json.dumps(catalog,indent=2));(OUT/'texture_validation.json').write_text(json.dumps({'passed':True,'avatars':report},indent=2))
scene.frame_set(1);scene['clothing_note']=catalog['note'];scene.render.resolution_x=2400;scene.render.resolution_y=1300;scene.cycles.samples=16
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysian_Civilians.blend'))
scene.render.filepath=str(OUT/'clothing_cast_preview.png');bpy.ops.render.render(write_still=True)
print('MALAYSIAN_CLOTHING_COMPLETE',flush=True)
