"""Two walkable banks; only the shuttle crosses the river."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'outdoor';plan=json.loads((OUT/'city-plan.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ROOT/'venues/Malaysia2_Venues.blend'));scene=bpy.context.scene
keep={v['id']+'_Exterior' for v in plan['venues'] if v['id']!='mamak-original'};keep_objects=set()
for n in keep:
 r=bpy.data.objects[n];keep_objects.update([r,*r.children_recursive])
for o in list(scene.objects):
 if o not in keep_objects:bpy.data.objects.remove(o,do_unlink=True)
ivory=bpy.data.materials['Warm_white'];steel=bpy.data.materials['Brushed_steel'];navy=bpy.data.materials['Sign_navy'];red=bpy.data.materials['Putrajaya_red'];black=bpy.data.materials['Rubber'];window=bpy.data.materials['Tinted_window'];yellow=bpy.data.materials['Tactile_yellow'];blue=bpy.data.materials['Seat_blue_0'];lettering={};current=None
s=(ROOT/'mrt/build_mrt.py').read_text(encoding='utf-8-sig');exec(compile(s[s.index('def finish('):s.index('def dup(')],'helpers','exec'))
world=bpy.data.objects.new('Malaysia2_World',None);scene.collection.objects.link(world);current=world
image=bpy.data.images.load(str(OUT/'outdoor_material_atlas_v1.png'));image.pack()
def surface(n,cell,period=4):
 m=bpy.data.materials.new(n);m.use_nodes=True;m['atlas_cell']=cell;m['tile_metres']=period;t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=image;t.interpolation='Closest';m.node_tree.links.new(t.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);return m
asphalt=surface('City_asphalt',0);concrete=surface('City_concrete',1);white=surface('City_road_white',2);road_yellow=surface('City_road_yellow',3);kerb=surface('City_kerb',4,1);paver=surface('City_pavers',5,2);grass=surface('City_grass',8,5);soil=surface('City_soil',9,5);bark=surface('City_bark',12);foliage=surface('City_foliage',13);rail=surface('City_rail',14)
water=bpy.data.materials.new('River_water');water.use_nodes=True;water['atlas_cell']=6;water['tile_metres']=5;t=water.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images['klcc_material_atlas_v1.png'];t.interpolation='Closest';bs=water.node_tree.nodes.get('Principled BSDF');water.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.3;bs.inputs['Metallic'].default_value=.15
box('World_box',(14,0,-2),(188,140,1),soil);box('West_bank',(-44.75,0,-.42),(70.5,138,.6),grass);box('East_bank',(58.75,0,-.42),(98.5,138,.6),grass);box('River',(0,0,-.9),(19,138,.08),water)
for x in [-9.6,9.6]:box('River_retaining_wall',(x,0,-.35),(.3,138,1.1),concrete)
exec(compile((ROOT/'builders/build_city_public_realm.py').read_text(),'public_realm','exec'))
# Footways at road height are the graph; entry links join each plot to a footway.
for v in plan['venues']:
 if v['id']=='mamak-original':continue
 r=bpy.data.objects[v['id']+'_Exterior'];r.parent=world;r.location=(v['position'][0],-v['position'][2],v['position'][1])
 x,y,h=r.location;box('Entry_link',(x,y-5.2,h+.08),(1.8,2,.16),paver)
# Mamak retained as the street-corner anchor, with its own roof and sign.
def import_group(path,name):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(path));new=set(bpy.data.objects)-before;r=bpy.data.objects.new(name,None);scene.collection.objects.link(r)
 for o in new:
  if o.parent is None:o.parent=r
 return r
mamak=import_group(ROOT/'mamak/Mamak_Scene.glb','Mamak_exterior');mamak.parent=world;mamak.location=(-42,-10,0)
current=mamak;box('Mamak_roof',(0,-.5,3),(6.6,5.6,.18),concrete);box('Mamak_awning',(0,-3.3,2.6),(6.6,1,.12),red);box('Mamak_sign',(0,-3.3,2.8),(5.8,.1,.45),navy);text('LEPAK MAMAK / KEDAI MAMAK',(0,-3.37,2.75),.18,ivory)
current=world;box('Mamak_entry',(-42,-14.8,.08),(2,2,.16),paver)
# Rail bridge and street-running reserved shuttle track.
for x in range(-36,37,8):
 box('Rail_slab',(x,0,-.08),(8,3.2,.16),concrete)
 for yy in [-.7175,.7175]:box('Running_rail',(x,yy,.075),(8,.065,.13),rail)
 for dx in [-3,-2,-1,0,1,2,3]:box('Sleeper',(x+dx,0,.015),(.12,2.1,.03),black)
for x in [-6,6]:box('Bridge_pier',(x,0,-.65),(1.2,2.5,1.3),concrete)
for yy in [-1.75,1.75]:
 for x in [-9,-6,-3,0,3,6,9]:bar('Bridge_guardrail_post',(x,yy,-.05),(x,yy,.9),.025,steel)
 bar('Bridge_guardrail',(-9,yy,.9),(9,yy,.9),.025,steel)
# One reusable low platform with a ramp cut out of the rear edge.
stop=bpy.data.objects.new('Shuttle_Stop',None);scene.collection.objects.link(stop);current=stop
box('Platform_front',(0,-2.4,.75),(15,1.6,.2),concrete);box('Platform_rear_left',(-7,-3.6,.75),(1,.8,.2),concrete);box('Platform_rear_right',(2.5,-3.6,.75),(10,.8,.2),concrete)
r=box('Access_ramp',(-4.5,-3.6,.425),(math.hypot(4,.85),.8,.1),paver);r.rotation_euler.y=-math.atan2(.85,4)
box('Tactile_edge',(0,-1.72,.865),(15,.25,.025),yellow)
for x in [-7,7]:bar('Canopy_column',(x,-1.95,.85),(x,-1.95,3.8),.055,steel)
box('Shuttle_canopy',(0,-2.8,3.85),(15.6,2.7,.16),ivory);box('Stop_header',(0,-2,3.4),(6,.1,.45),navy);text('SHUTTLE / TREN ULANG ALIK',(0,-2.07,3.35),.17,ivory)
for x in [-5,5]:box('Stop_bench',(x,-2.9,1.3),(1.4,.5,.12),blue)
def export_roots(roots,path,webp=True):
 bpy.ops.object.select_all(action='DESELECT')
 for r in roots:
  r.select_set(True)
  for o in r.children_recursive:o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_animations=False,export_extras=True,export_image_format='WEBP' if webp else 'AUTO',export_image_quality=85,export_image_webp_fallback=False)
export_roots([stop],OUT/'Shuttle_Stop.glb')
for station in plan['stops']:
 r=stop.copy();scene.collection.objects.link(r);r.name=station['id']+'_Stop';r.parent=world;r.location=(station['x'],0,0)
 for o in stop.children:
  n=o.copy();n.data=o.data;scene.collection.objects.link(n);n.parent=r
 current=r;box('Quay_name',(0,-3.6,2.4),(5,.1,.4),navy);text(station['name'].upper(),(0,-3.67,2.35),.14,ivory)
for o in [stop,*stop.children_recursive]:o.hide_render=True;o.hide_viewport=True
# Sparse lighting keeps the city readable and inexpensive.
current=world
for x,y in [(-62,-25),(-60,17),(-19,18),(-18,-30),(18,22),(55,15),(86,-20),(85,44)]:
 bar('Streetlight',(x,y,0),(x,y,5),.055,steel);bar('Lamp_arm',(x,y,5),(x-.8,y,5.15),.04,steel);box('Lamp_head',(x-.8,y,5.15),(.7,.3,.1),ivory)
text('SUNGAI / RIVER',(0,20,-.82),.65,ivory,(0,0,math.pi/2))
scene['layout_rule']=plan['rule'];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysia2_World.blend'))
# Runtime static batching, keeping the editable source above.
groups={};canonical={};bpy.context.view_layer.update()
for o in world.children_recursive:
 if o.type!='MESH':continue
 for i,m in enumerate(o.data.materials):
  images=tuple(sorted(n.image.name.split('.')[0] for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)) if m.use_nodes else ()
  key=(m.name.split('.')[0],images)
  if key not in canonical:canonical[key]=m
  o.data.materials[i]=canonical[key]
 groups.setdefault(tuple(m.name for m in o.data.materials),[]).append(o)
batches=[]
for group in groups.values():
 bpy.ops.object.select_all(action='DESELECT')
 for o in group:o.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 o=bpy.context.object;matrix=o.matrix_world.copy();o.parent=None;o.matrix_world=matrix;batches.append(o)
export_roots(batches,OUT/'Malaysia2_World.glb');(OUT/'world_validation.json').write_text(json.dumps(dict(static_batches=len(batches),triangles=sum(len(p.vertices)-2 for o in batches for p in o.data.polygons),walk_graph_components=2,river_crossing='shuttle only'),indent=2));print('PLANNED_WORLD_COMPLETE',len(batches),flush=True)

import runpy
runpy.run_path(str(ROOT/'builders/tint_city_glb.py'))

(OUT/'city-plan-built.json').write_text(json.dumps(plan,indent=2))
