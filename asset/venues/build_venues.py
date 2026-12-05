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
districts=['Bangsar','Brickfields','Pasar Seni','Bukit Bintang','KLCC'];catalog=[];shells=[]
def objects(root):return [root,*root.children_recursive]
def export(root,path):
 bpy.ops.object.select_all(action='DESELECT')
 for o in objects(root):o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(path),use_selection=True,export_format='GLB',export_animations=False)
def chair(x,y):
 box('Rattan_seat',(x,y,.46),(.5,.5,.1),rattan);box('Back',(x,y+.23,.8),(.5,.08,.6),wood)
 for dx in [-.2,.2]:
  for dy in [-.2,.2]:bar('Leg',(x+dx,y+dy,0),(x+dx,y+dy,.43),.025,steel)
def table(x,y):box('Table_top',(x,y,.78),(1.8,1,.1),wood);bar('Table_base',(x,y,0),(x,y,.75),.07,steel)
def shelf(x,y,m):
 for z in [.2,.8,1.4,2]:box('Shelf',(x,y,z),(1.7,.5,.08),wood)
 for z in [.5,1.1,1.7]:box('Stock',(x,y,z),(1.55,.35,.45),m)
for row in range(4):
 for col in range(5):
  name=rows[row][col];kind=kinds[row][col];ident=name.lower().replace(' ','-');pos=((col-2)*16,[32,48,-30,-46][row],0)
  ext=asset(ident+'_Exterior');shells.append(ext);ext.location=pos
  outdoor=kind in ['park','trail']
  if not outdoor:
   height=11 if kind=='tower' else 3.6
   box('Facade',(0,0,height/2),(10,7,height),plaster);box('Roof_cap',(0,0,height+.1),(10.5,7.5,.3),roof)
   box('Entrance',(0,-3.52,1.2),(1.7,.06,2.4),wood)
   for x in [-3,3]:
    for z in ([1.7,4.7,7.7] if kind=='tower' else [1.7]):box('Window',(x,-3.54,z),(1.8,.06,1.4),window)
   box('Awning',(0,-4,2.8),(10,1.5,.16),bamboo);box('Sign_board',(0,-3.65,3.3),(9,.12,.55),purple if kind=='gym' else navy);text(name.upper(),(0,-3.73,3.27),.21);text(malay[kind],(0,-3.74,3.05),.12)
  else:
   box('Garden',(0,0,.02),(11,9,.08),court);box('Path',(0,0,.09),(2,9,.08),bamboo);text(name,(0,-4.6,.2),.35,navy)
   for x,y in [(-4,-2),(4,2),(-4,3),(4,-2)]:
    cyl('Trunk',(x,y,1),.16,2,wood);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.4,location=(x,y,2.7));finish(bpy.context.object,produce)
  export(ext,OUT/'exteriors'/(ident+'.glb'))
  interior=asset(ident+'_Interior');interior.location=(col*20,row*20,30)
  box('Tiled_floor',(0,0,-.1),(10,8,.2),court if outdoor or kind=='badminton' else tiles)
  if not outdoor:
   box('Rear_wall',(0,3.9,1.65),(10,.2,3.3),tile if kind in ['food','clinic','grill'] else plaster);box('Side_wall',(-4.9,0,1.65),(.2,8,3.3),brick);text(name,(0,3.75,2.8),.3,navy)
   text(malay[kind],(0,3.74,2.45),.2,navy)
  if kind in ['food','grill']:
   box('Service_counter',(0,2.8,.65),(6,.8,1.3),kitchen)
   for x in [-2,0,2]:
    cyl('Serving_plate',(x,2.7,1.33),.24,.025,ivory);box('Food_leaf',(x,2.7,1.36),(.33,.3,.015),produce)
   for x in [-2,2]:
    table(x,-.5);chair(x,-1.5);chair(x,.4)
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
   box('Purple_feature_wall',(0,3.77,1.5),(9,.05,1.7),purple);text('ANYTIME FITNESS',(0,3.69,1.9),.4);text('TRAIN TOGETHER / BERSENAM BERSAMA',(0,3.68,1.45),.17)
   for x in [-2.5,0,2.5]:
    box('Treadmill_deck',(x,-2,.18),(1.2,2,.25),black);bar('Treadmill_upright',(x,-2.8,.25),(x,-2.8,1.3),.05,steel);box('Treadmill_console',(x,-2.8,1.3),(.8,.3,.18),purple)
   for x in [-3,0,3]:
    box('Bench',(x,0,.5),(1,2,.2),velvet);bar('Barbell',(x-1,0,1),(x+1,0,1),.04,steel)
    for dx in [-.8,.8]:cyl('Weight',(x+dx,0,1),.3,.15,black)
  elif kind=='jazz':
   box('Stage',(0,2,.2),(7,3,.4),wood);box('Piano',(-2,2,1),(2,1,.9),black);box('Keys',(-2,1.45,1.1),(1.7,.15,.08),ivory);cyl('Drum',(1,2,.8),.5,.6,red);bar('Microphone',(0,1,0),(0,1,1.8),.025,steel);table(-2,-2);table(2,-2);chair(-2,-2.8);chair(2,-2.8)
  elif outdoor:
   for x,y in [(-3,-2),(3,2),(-3,2),(3,-2)]:
    cyl('Tree',(x,y,1),.15,2,wood);bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.5,location=(x,y,2.8));finish(bpy.context.object,produce)
   box('Walking_path',(0,0,.03),(1.5,8,.06),bamboo)
   if kind=='park':box('Pond',(2,0,.05),(2,3,.05),cyan)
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
bpy.ops.export_scene.gltf(filepath=str(OUT/'Malaysia2_Exteriors.glb'),use_selection=True,export_format='GLB',export_animations=False)
(OUT/'catalog.json').write_text(json.dumps(catalog,indent=2))
print('VENUES_COMPLETE',len(catalog),flush=True)
