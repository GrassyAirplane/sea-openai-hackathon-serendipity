"""Build a boxed Malaysian-inspired neighborhood and reusable transport modules."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
BUILD_HERE=Path(__file__).resolve().parent
WORLD_OUT=BUILD_HERE if BUILD_HERE.name=='outdoor' else BUILD_HERE.parent/'assets'/'outdoor'
MRT_SOURCE=(BUILD_HERE.parent/'mrt'/'build_mrt.py') if BUILD_HERE.name=='outdoor' else BUILD_HERE/'build_mrt.py'
# Reuse the tested image-atlas material and tiled-face UV builders.
header=MRT_SOURCE.read_text(encoding='utf-8-sig').split("asset('Platform_Tile_2m')")[0]
header=header.replace('HERE=Path(__file__).resolve().parent','HERE=Path('+repr(str(MRT_SOURCE.parent))+')')
exec(compile(header,str(MRT_SOURCE),'exec'))
OUT=WORLD_OUT;(OUT/'props').mkdir(parents=True,exist_ok=True)
atlas=bpy.data.images.load(str(OUT/'outdoor_material_atlas_v1.png'));atlas.pack()
def outdoor(n,cell,period=1,metal=0):
 m=mat('Outdoor_'+n,(.5,.5,.5),metal);textured(m,cell,period);return m
asphalt=outdoor('Asphalt',0,2);concrete=outdoor('Deck_concrete',1,2);paint=outdoor('White_paint',2,1);road_yellow=outdoor('Yellow_paint',3,1);curb=outdoor('Kerb_black_white',4,1);paver=outdoor('Red_pavers',5,1.2);grate=outdoor('Drain_grate',6,.6);ballast=outdoor('Ballast',7,1);grass=outdoor('Grass',8,4);earth=outdoor('Soil',9,4);piermat=outdoor('Pier_concrete',10,2);lampmat=outdoor('Lamp_metal',11,1,.55);bark=outdoor('Tree_bark',12,1);leaves=outdoor('Tree_foliage',13,2);railmat=outdoor('Rail_steel',14,1,.7)
assets=[]
def road(n,length=10,junction=False):
 asset(n);box('Asphalt',(0,0,-.075),(length,9,.15),asphalt)
 if not junction:
  box('Median',(0,0,.12),(length,.9,.24),concrete)
  for y in (-4.15,4.15):box('Edge_line',(0,y,.013),(length,.09,.014),paint)
  for x in (-length*.3,0,length*.3):
   for y in (-.65,.65):box('Dashed_line',(x,y,.014),(.9,.08,.015),paint)
  for y,sign in [(-2.5,-1),(2.5,1)]:
   box('Arrow_stem',(-sign*.25,y,.019),(1.1,.10,.017),paint)
   for sy in (-1,1):bar('Arrow_head',(sign*.35,y,.028),(0,y+sy*.30,.028),.045,paint)
 else:
  for x in (-3,-1,1,3):
   for sign in (-1,1):o=box('Yellow_box',(x,0,.02),(.07,7,.015),road_yellow);o.rotation_euler.z=sign*.55
 return assets[-1]
straight=road('Road_Straight_10m');junction=road('Junction_10m',10,True);link=road('Road_Link_6_3m',6.3)
asset('Sidewalk_10m');box('Footpath',(0,0,.09),(10,1.6,.18),paver);box('Kerb',(0,-.78,.13),(10,.16,.26),curb);sidewalk=assets[-1]
asset('Storm_Drain_2m');box('Channel',(0,0,-.06),(2,.5,.12),black);box('Grate',(0,0,.005),(2,.5,.025),grate);drain=assets[-1]
asset('Zebra_Crossing')
for y in (-3.6,-2.8,-2,-1.2,-.4,.4,1.2,2,2.8,3.6):box('Stripe',(0,y,.018),(1.8,.38,.018),paint)
crossing=assets[-1]
asset('Street_Lamp');bar('Pole',(0,0,0),(0,0,5.5),.065,lampmat);bar('Arm',(0,0,5.5),(0,-1.4,5.7),.045,lampmat);box('Luminaire',(0,-1.4,5.67),(.32,.75,.13),lampmat);box('LED',(0,-1.4,5.59),(.25,.60,.015),light);lamp=assets[-1]
asset('MRT_T_Pier');box('Footing',(0,0,.15),(2,2,.3),piermat);box('Shaft',(0,0,2.45),(1.2,1.2,4.6),piermat);box('Pier_cap',(0,0,4.8),(2.0,7.1,.4),piermat);pier=assets[-1]
asset('MRT_Double_Track_8m');box('Box_girder',(0,0,-.3),(8,7.4,.6),concrete)
for y in (-3.55,3.55):box('Parapet',(0,y,.32),(8,.22,.64),concrete)
for center in (-1.8,1.8):
 box('Track_bed',(0,center,.03),(8,2.4,.10),ballast)
 for x in [-3.7+i*.6 for i in range(13)]:box('Sleeper',(x,center,.10),(.18,2.2,.10),concrete)
 for dy in (-.7175,.7175):box('Running_rail',(0,center+dy,.20),(8,.08,.16),railmat)
 box('Third_rail_cover',(0,center+1.0,.26),(8,.16,.16),ivory)
deck=assets[-1]
asset('MRT_Curve_30deg')
radius=24;angle=math.pi/6;N=12
for i in range(N):
 t=(i+.5)*angle/N;x=radius*math.sin(t);y=radius*(1-math.cos(t));o=box('Deck_segment',(x,y,-.3),(radius*angle/N+.025,7.4,.6),concrete);o.rotation_euler.z=t
 for track_y in (-1.8,1.8):
  for dy in (-.7175,.7175,1.0):
   rr=radius-track_y-dy;xx=rr*math.sin(t);yy=radius-rr*math.cos(t);o=box('Curve_rail',(xx,yy,.20),(rr*angle/N+.025,.09,.16),railmat);o.rotation_euler.z=t
curve=assets[-1]
asset('Station_Stair_6m')
for i in range(30):box('Step',((i+.5)*.3,0,(i+1)*.1),(.3,1.8,(i+1)*.2),concrete)
for y in (-.85,.85):bar('Handrail',(0,y,1),(9,y,7),.035,lampmat)
stairs=assets[-1]
asset('Roadside_Tree');bar('Trunk',(0,0,0),(0,0,3),.18,bark)
for p,r in [((0,0,3.4),1.5),((-.8,0,3.1),1),((.8,.1,3.5),1.1)]:
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=r,location=p);finish(bpy.context.object,leaves)
tree=assets[-1]
asset('Mamak_Exterior_Sign');box('Signboard',(0,0,2.7),(4,.1,.65),navy);text('MAMAK SERENDIPITI',(0,-.06,2.75),.24,ivory);text('MAKAN / EAT    MINUM / DRINK',(0,-.06,2.49),.10,ivory);sign=assets[-1]
asset('Demo_Station_Sign');box('Sign',(0,0,2.3),(3.1,.12,.66),navy);text('STESEN TAMAN / TAMAN STATION',(0,-.07,2.36),.13);text('MRT   LALUAN DEMO / DEMO LINE',(0,-.07,2.14),.085);demoSign=assets[-1]
manifest=[]
for r in assets:
 bpy.ops.object.select_all(action='DESELECT');r.select_set(True)
 for c in r.children_recursive:c.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/'props'/(r.name+'.glb')),use_selection=True,export_format='GLB',export_animations=False)
 manifest.append({'name':r.name,'file':'props/'+r.name+'.glb'})
 for c in [r,*r.children_recursive]:c.hide_render=True;c.hide_viewport=True
world=[]
def put(r,p,rot=0):
 n=dup(r,p);n.hide_render=False;n.hide_viewport=False;n.rotation_euler.z=rot;world.append(n);return n
for x in (-35,-25,-15,-5,5,15,25,35):
 for y in (-3,12.3):
  put(junction if x in (-25,25) else straight,(x,y,0))
  put(sidewalk,(x,y+5.3,0));put(sidewalk,(x,y-5.3,0),math.pi)
for x in (-25,25):put(link,(x,4.65,0),math.pi/2)
put(crossing,(8,-3,0))
for x in (-32,-16,0,16,32):put(pier,(x,12.3,0))
for x in (-36,-28,-20,-12,-4,4,12,20,28,36):put(deck,(x,12.3,5))
for x in range(-35,40,10):
 put(lamp,(x,-8.4,.18),math.pi);put(lamp,(x,18,.18))
for x in (-35,-15,5,15,35):
 put(tree,(x,-15,0));put(tree,(x,21,0))
for x in (-35,-15,5,15,35):put(drain,(x,-7.9,0))
current=None
base=box('Boxed_world_base',(0,2,-.6),(82,44,1),earth);world.append(base)
top=box('Grass_lots',(0,2,-.11),(80,42,.02),grass);world.append(top)
def import_venue(file,n,p,rot=0,station=False):
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(file));new=set(bpy.data.objects)-before
 if station:
  remove_roots=[r for r in new if r.type=='EMPTY' and r.name.startswith(('Train_Exterior','Rail_Track','Station_Name_Putrajaya'))]
  for r in remove_roots:
    for c in list(r.children_recursive):new.discard(c);bpy.data.objects.remove(c,do_unlink=True)
    new.discard(r);bpy.data.objects.remove(r,do_unlink=True)
 r=bpy.data.objects.new(n,None);scene.collection.objects.link(r)
 for o in new:
  if o.parent is None:o.parent=r
 r.location=p;r.rotation_euler.z=rot;world.append(r);return r
import_venue(OUT.parent/'mamak'/'Mamak_Scene.glb','Venue_Mamak',(0,-11,0),math.pi)
put(sign,(0,-7.95,0),math.pi)
for x in (-20,20):
 import_venue(OUT.parent/'mrt'/'MRT_Station.glb','Venue_Station',(x,6,6),station=True)
 put(demoSign,(x-3,7.55,6))
 put(stairs,(x+17,5,0),math.pi)
 current=None;world.append(box('Platform_support',(x,6,5.5),(16,6,.6),concrete))
 for dx in (-4,4):p=put(pier,(x+dx,6,0));p.scale.z=1.1

# Save the editable assembly, then merge the runtime export by material.
scene['note']='Fictional boxed Malaysian-inspired demo district, not a map of actual station locations. Metre scale. Train movement and clickable interiors are supplied by viewer.'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Neighborhood_Kit.blend'))
bpy.ops.object.select_all(action='DESELECT')
meshes=[o for r in world for o in ([r] if r.type=='MESH' else list(r.children_recursive)) if o.type=='MESH']
canonical={};groups={}
for o in meshes:
 for i,m in enumerate(o.data.materials):
  if not m:continue
  b=m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
  images=tuple(sorted(n.image.name.split('.')[0] for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image)) if m.use_nodes else ()
  key=(m.name.split('.')[0],tuple(b.inputs['Base Color'].default_value) if b else (),images)
  if key not in canonical:canonical[key]=m
  o.data.materials[i]=canonical[key]
 key=tuple(m.name for m in o.data.materials);groups.setdefault(key,[]).append(o)
for index,group in enumerate(groups.values()):
 bpy.ops.object.select_all(action='DESELECT')
 for o in group:o.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 o=bpy.context.object;o.name='Static_batch_%02d'%index;matrix=o.matrix_world.copy();o.parent=None;o.matrix_world=matrix
runtime=[o for o in scene.objects if o.name.startswith('Static_batch_')]
bpy.ops.object.select_all(action='DESELECT')
for o in runtime:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'Neighborhood.glb'),use_selection=True,export_format='GLB',export_animations=False)
triangles=sum(len(p.vertices)-2 for o in runtime for p in o.data.polygons)
(OUT/'manifest.json').write_text(json.dumps({'units':'metres','modules':manifest,'static_batches':len(runtime),'static_triangles':triangles,'train_route':[[-20,6,-10.5],[20,6,-10.5]],'venues':{'mamak':[0,0,11],'stations':[[-20,6,-6],[20,6,-6]]},'note':scene['note']},indent=2))
worldlight=bpy.data.worlds.new('City_day');scene.world=worldlight;worldlight.use_nodes=True;worldlight.node_tree.nodes['Background'].inputs[1].default_value=.6
d=bpy.data.lights.new('Sun','SUN');d.energy=2;o=bpy.data.objects.new('Sun',d);scene.collection.objects.link(o);o.rotation_euler=(.5,-.4,-.4)
d=bpy.data.cameras.new('Camera');camera=bpy.data.objects.new('Camera',d);scene.collection.objects.link(camera);scene.camera=camera;camera.location=(52,-60,48);camera.rotation_euler=(Vector((0,2,3))-camera.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=100
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Neighborhood_Optimized.blend'))
scene.render.filepath=str(OUT/'neighborhood_preview.png');bpy.ops.render.render(write_still=True)
print('NEIGHBORHOOD_COMPLETE',len(runtime),triangles,flush=True)
