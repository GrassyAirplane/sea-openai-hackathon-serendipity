import bpy,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent
source=ROOT/'mrt/build_mrt.py'
exec(compile(source.read_text(encoding='utf-8-sig').split("asset('Platform_Tile_2m')")[0].replace('HERE=Path(__file__).resolve().parent','HERE=Path('+repr(str(source.parent))+')'),str(source),'exec'))
OUT=ROOT/'venues';(OUT/'interiors').mkdir(exist_ok=True);(OUT/'exteriors').mkdir(exist_ok=True)
atlas=bpy.data.images.load(str(OUT/'venue_material_atlas_v1.png'));atlas.pack()
materials=[]
for i,n in enumerate(['Plaster','Roof_tiles','Timber','Brick','Turquoise_tiles','Floor_tiles','Rattan','Velvet','Books','Produce','Curtain','Court','Shutter','Bamboo','Kitchen_tiles','Terrazzo']):
 m=mat('Venue_'+n,(.6,.6,.6));textured(m,i,1.2 if i not in [0,1,3] else 2);materials.append(m)
plaster,roof,wood,brick,tile,tiles,rattan,velvet,books,produce,curtain,court,shutter,bamboo,kitchen,terrazzo=materials
purple=mat('Anytime_purple',(.25,.055,.45))
rows=[
['Telawi Terraces','Brickfields Flats','Central Market Print Studio','Pavilion Food Court','Suria Food Hall'],
['Village Grocery Aisle','Sentral Design Office','Chinatown Kopitiam','Alor Grill Stall','KLCC Park'],
['Telawi Clinic','Banana-leaf Canteen','Petaling Book Exchange','Changkat Jazz Room','KLCC Residences'],
['Bangsar Badminton Hall','Anytime Fitness','Forest Loop Trail','Wok & Broth','Community Arts Studio']]
kinds=[['home','tower','print','food','food'],['grocery','office','food','grill','park'],['clinic','food','books','jazz','tower'],['badminton','gym','trail','food','art']]
malay={'home':'Rumah teres','tower':'Kediaman','print':'Studio cetakan','food':'Kedai makan','grocery':'Kedai runcit','office':'Pejabat reka bentuk','grill':'Gerai panggang','park':'Taman','clinic':'Klinik','books':'Kedai buku','jazz':'Ruang muzik','badminton':'Dewan badminton','gym':'Gim kejiranan','trail':'Denai hutan','art':'Studio seni'}
districts=['Bangsar','Brickfields','Pasar Seni','Bukit Bintang','KLCC'];catalog=[];shells=[];reviews=[]
district_images={key:bpy.data.images.load(str(OUT/(key+'_material_atlas_v1.png'))) for key in ['bangsar','brickfields','pasarseni','bukitbintang','klcc']}
for image in district_images.values():image.pack()
gym_image=bpy.data.images.load(str(OUT/'gym_material_atlas_v1.png'));gym_image.pack()
def surface(n,image,cell,period=2):
 global atlas
 previous=atlas;atlas=image;m=mat(n,(.6,.6,.6));textured(m,cell,period);atlas=previous;return m
gym=[surface('Gym_'+str(i),gym_image,i,2) for i in range(16)]
mirror=mat('Gym_mirror',(.7,.75,.8),1,.08)
logo_image=bpy.data.images.load(str(OUT/'anytime-logo-white.png'));logo_image.pack()
logo_mat=mat('Official_Anytime_Logo',(1,1,1));node=logo_mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=logo_image;bs=logo_mat.node_tree.nodes.get('Principled BSDF');logo_mat.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color']);logo_mat.node_tree.links.new(node.outputs['Alpha'],bs.inputs['Alpha']);logo_mat.surface_render_method='DITHERED'
def logo(p,w):
 h=w*44/161;mesh=bpy.data.meshes.new('Official_logo');mesh.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)]);mesh.uv_layers.new()
 for uv,coord in zip(mesh.uv_layers.active.data,[(0,0),(1,0),(1,1),(0,1)]):uv.uv=coord
 o=bpy.data.objects.new('Anytime_Fitness_official_artwork',mesh);scene.collection.objects.link(o);o.location=p;finish(o,logo_mat)
base_materials=materials[:]

def objects(root):return [root,*root.children_recursive]
def export(root,path):
 saved=root.location.copy();root.location=(0,0,0);bpy.context.view_layer.update();groups={};temps=[]
 for o in root.children_recursive:
  if o.type!='MESH':continue
  n=o.copy();n.data=o.data.copy();scene.collection.objects.link(n);n.parent=None;n.matrix_world=o.matrix_world.copy();temps.append(n);groups.setdefault(tuple(m.name for m in n.data.materials),[]).append(n)
 batches=[]
 for group in groups.values():
  bpy.ops.object.select_all(action='DESELECT')
  for o in group:o.select_set(True)
  bpy.context.view_layer.objects.active=group[0]
  if len(group)>1:bpy.ops.object.join()
  batches.append(bpy.context.object)
 bpy.ops.object.select_all(action='DESELECT')
 for o in batches:o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_animations=False,export_image_format='WEBP',export_image_quality=85,export_image_webp_fallback=False)
 for o in batches:bpy.data.objects.remove(o,do_unlink=True)
 root.location=saved
def chair(x,y,yaw=0):
 before=set(current.children)
 box('Rattan_seat',(x,y,.46),(.5,.5,.1),rattan);box('Back',(x,y+.23,.8),(.5,.08,.6),wood)
 for dx in [-.2,.2]:
  for dy in [-.2,.2]:bar('Leg',(x+dx,y+dy,0),(x+dx,y+dy,.43),.025,steel)
 if yaw:
  for o in set(current.children)-before:
   dx,dy=o.location.x-x,o.location.y-y;o.location.x=x+dx*math.cos(yaw)-dy*math.sin(yaw);o.location.y=y+dx*math.sin(yaw)+dy*math.cos(yaw);o.rotation_euler.z+=yaw
def table(x,y):box('Table_top',(x,y,.78),(1.8,1,.1),wood);bar('Table_base',(x,y,0),(x,y,.75),.07,steel)
def shelf(x,y,m):
 for z in [.2,.8,1.4,2]:box('Shelf',(x,y,z),(1.7,.5,.08),wood)
 for z in [.5,1.1,1.7]:box('Stock',(x,y,z),(1.55,.35,.45),m)
exec(compile((ROOT/'builders/venue_details.py').read_text(encoding='utf-8-sig'),str(ROOT/'builders/venue_details.py'),'exec'))
for row in range(4):
 for col in range(5):
  name=rows[row][col];kind=kinds[row][col];ident=name.lower().replace(' ','-')
  local=[surface(ident+'_surface_'+str(i),district_images[['bangsar','brickfields','pasarseni','bukitbintang','klcc'][col]],row*4+i,2.5) for i in range(4)]
  plaster=local[0];tiles=local[1];tile=plaster;wood=local[3];rattan=local[3];velvet=local[3];brick=plaster
  roof=local[2] if kind in ['home','badminton'] else base_materials[1];court=(local[3] if kind=='park' else local[0]) if kind in ['park','trail'] else local[1] if kind=='badminton' else base_materials[11]
  books=local[2] if kind=='books' else base_materials[8];produce=local[3] if kind=='trail' else base_materials[9];curtain=local[2] if kind=='clinic' else base_materials[10];kitchen=local[0] if kind=='food' else base_materials[14]
  if kind=='gym':plaster=gym[3];tiles=gym[1];velvet=gym[6];wood=gym[9];steel=gym[5];black=gym[7];purple=gym[0]
  else:steel=bpy.data.materials.get('Brushed_steel');black=bpy.data.materials.get('Rubber');purple=bpy.data.materials.get('Anytime_purple')
  pos=((col-2)*16,[32,48,-30,-46][row],0)
  ext=asset(ident+'_Exterior');shells.append(ext);ext.location=pos
  outdoor=kind in ['park','trail']
  if not outdoor:
   height=11 if kind=='tower' else 3.6
   box('Facade',(0,0,height/2),(10,7,height),plaster);box('Roof_cap',(0,0,height+.1),(10.5,7.5,.3),roof)
   box('Entrance',(0,-3.52,1.2),(1.7,.06,2.4),wood)
   for x in [-3,3]:
    for z in ([1.7,4.7,7.7] if kind=='tower' else [1.7]):box('Window',(x,-3.54,z),(1.8,.06,1.4),window)
   box('Awning',(0,-4,2.8),(10,1.5,.16),bamboo);box('Sign_board',(0,-3.65,3.3),(9,.12,.55),purple if kind=='gym' else navy)
   if kind=='gym':logo((0,-3.74,3.3),2)
   else:text(name.upper(),(0,-3.73,3.27),.21)
   text(malay[kind],(0,-3.74,3.05),.12)
  else:
   box('Garden',(0,0,.02),(11,9,.08),court);box('Path',(0,0,.09),(2,9,.08),bamboo);text(name,(0,-4.6,.2),.35,navy)
   for x,y in [(-4,-2),(4,2),(-4,3),(4,-2)]:
    cyl('Trunk',(x,y,1),.16,2,wood);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.4,location=(x,y,2.7));finish(bpy.context.object,produce)
  dress_exterior(kind,name,local)
  export(ext,OUT/'exteriors'/(ident+'.glb'))
  interior=asset(ident+'_Interior');interior.location=(col*20,row*20,30)
  box('Tiled_floor',(0,0,-.1),(10,8,.2),court if outdoor or kind=='badminton' else tiles)
  if not outdoor:
   box('Rear_wall',(0,3.9,1.65),(10,.2,3.3),tile if kind in ['food','clinic','grill'] else plaster);box('Side_wall',(-4.9,0,1.65),(.2,8,3.3),plaster);text(name,(0,3.75,2.8),.3,navy)
   text(malay[kind],(0,3.74,2.45),.2,navy)
  if kind in ['food','grill']:
   box('Service_counter',(0,2.8,.65),(6,.8,1.3),kitchen)
   for x in [-2,0,2]:
    cyl('Serving_plate',(x,2.7,1.33),.24,.025,ivory);box('Food_leaf',(x,2.7,1.36),(.33,.3,.015),produce)
   for x in [-2,2]:
    table(x,-.5);chair(x,-1.5,math.pi);chair(x,.4)
    cyl('Tea_glass',(x,-.5,.95),.08,.22,window)
   box('Grill',(3,2.7,1.4),(1.3,.6,.15),steel);cyl('Wok',(3,2.7,1.52),.32,.12,black)
  elif kind in ['books','grocery']:
   for x in [-3,0,3]:shelf(x,2.7,books if kind=='books' else produce)
   box('Checkout',(3,-2.5,.6),(1.5,.8,1.2),wood)
   if kind=='books':
    for x in [-2,1]:
     table(x,-.8);chair(x,.25)
     box('Open_book_left',(x-.18,-.8,.85),(.33,.45,.025),ivory);box('Open_book_right',(x+.18,-.8,.85),(.33,.45,.025),ivory)
     bar('Reading_lamp',(x+.6,-.5,.85),(x+.6,-.5,1.3),.02,steel);box('Lamp_shade',(x+.6,-.5,1.32),(.3,.2,.08),green)
    text('READ / BACA',(-2,3.74,2.1),.17,navy)
  elif kind in ['office','print','art']:
   for x in [-2.5,2.5]:
    table(x,0);chair(x,.8)
    if kind=='office':box('Monitor',(x,0,1.18),(.7,.12,.5),black);box('Keyboard',(x,-.3,.86),(.6,.22,.04),steel)
    elif kind=='print':box('Printing_press',(x,0,1.1),(1,.7,.5),steel);cyl('Ink_roller',(x,0,1.5),.16,.5,black)
    else:box('Canvas',(x,0,1.5),(1,.08,1.1),bamboo);bar('Easel',(x,0,0),(x,0,2.2),.05,wood)
   shelf(0,3,books)
  elif kind=='clinic':
   box('Bed_frame',(2,1,.5),(1.4,2.4,.2),steel);box('Mattress',(2,1,.67),(1.3,2.3,.2),ivory);box('Pillow',(2,1.8,.83),(1,.5,.12),curtain);box('Privacy_curtain',(0,1,1.7),(.07,3,2.5),curtain);table(-2,-1);chair(-2,0)
   box('Medical_cross_h',(0,3.72,1.8),(.8,.05,.22),red);box('Medical_cross_v',(0,3.71,1.8),(.22,.05,.8),red)
  elif kind in ['home','tower']:
   box('Sofa',(0,1,.45),(3,1,.7),velvet);box('Sofa_back',(0,1.5,.9),(3,.2,1),velvet);table(0,-1);box('Bed',(-3,2,.45),(1.5,2.5,.7),curtain);box('Wardrobe',(3,3,1.1),(1.6,.8,2.2),wood)
  elif kind=='badminton':
   for x in [-3,3]:box('Court_line',(x,0,.015),(.06,6,.02),ivory)
   for y in [-3,3]:box('Court_line',(0,y,.015),(6,.06,.02),ivory)
   for x in [-3,3]:bar('Net_post',(x,0,0),(x,0,1.55),.04,steel)
   for z in [1,1.2,1.4,1.55]:bar('Net',(-3,0,z),(3,0,z),.01,ivory)
  elif kind=='gym':
   box('Purple_feature_wall',(0,3.77,1.5),(9,.05,1.7),purple);logo((0,3.69,1.95),3.5);text('TRAIN TOGETHER / BERSENAM BERSAMA',(0,3.68,1.45),.17)
   for x in [-2.5,0,2.5]:
    box('Treadmill_deck',(x,-2,.18),(1.2,2,.25),gym[4]);bar('Treadmill_upright',(x,-2.8,.25),(x,-2.8,1.3),.05,steel);box('Treadmill_console',(x,-2.8,1.3),(.8,.3,.18),purple)
   for x in [-3,0,3]:
    box('Bench',(x,0,.5),(1,2,.2),velvet);bar('Barbell',(x-1,0,1),(x+1,0,1),.04,steel)
    for dx in [-.8,.8]:cyl('Weight',(x+dx,0,1),.3,.15,gym[15]).rotation_euler.y=math.pi/2
  elif kind=='jazz':
   box('Stage',(0,2,.2),(7,3,.4),wood);box('Piano',(-2,2,1),(2,1,.9),black);box('Keys',(-2,1.45,1.1),(1.7,.15,.08),ivory);cyl('Drum',(1,2,.8),.5,.6,red);bar('Microphone',(0,1,0),(0,1,1.8),.025,steel);table(-2,-2);table(2,-2);chair(-2,-2.8,math.pi);chair(2,-2.8,math.pi)
  elif outdoor:
   for x,y in [(-3,-2),(3,2),(-3,2),(3,-2)]:
    cyl('Tree',(x,y,1),.15,2,wood);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.5,location=(x,y,2.8));finish(bpy.context.object,produce)
   box('Walking_path',(0,0,.03),(1.5,8,.06),bamboo)
   if kind=='park':box('Pond',(2,0,.05),(2,3,.05),cyan)
  dress_interior(kind,name,local)
  reviews.append(review_layout(interior,kind))
  original=interior.location.copy();interior.location=(0,0,0);export(interior,OUT/'interiors'/(ident+'.glb'));interior.location=original
  catalog.append(dict(id=ident,name=name,district=districts[col],malay=malay[kind],kind=kind,position=[pos[0],2,-pos[1]],interior='interiors/'+ident+'.glb',exterior='exteriors/'+ident+'.glb'))
# Runtime city shells: join static meshes by material, retaining world transforms.
current=None;ground=box('District_ground',(0,0,-.65),(86,116,.2),court)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysia2_Venues.blend'))
groups={}
for o in [ground,*[o for r in shells for o in r.children_recursive if o.type=='MESH']]:
 groups.setdefault(tuple(m.name for m in o.data.materials),[]).append(o)
batches=[]
for group in groups.values():
 bpy.ops.object.select_all(action='DESELECT')
 for o in group:o.select_set(True)
 bpy.context.view_layer.objects.active=group[0]
 if len(group)>1:bpy.ops.object.join()
 o=bpy.context.object;matrix=o.matrix_world.copy();o.parent=None;o.matrix_world=matrix;batches.append(o)
bpy.ops.object.select_all(action='DESELECT')
for o in batches:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'Malaysia2_Exteriors.glb'),use_selection=True,export_format='GLB',export_animations=False,export_image_format='WEBP',export_image_quality=85,export_image_webp_fallback=False)
(OUT/'layout_review.json').write_text(json.dumps({'venues':reviews,'issues':sum(len(r['issues']) for r in reviews)},indent=2))
(OUT/'catalog.json').write_text(json.dumps(catalog,indent=2))
print('VENUES_COMPLETE',len(catalog),flush=True)
