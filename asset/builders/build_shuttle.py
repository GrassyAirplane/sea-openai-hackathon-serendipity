import bpy,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'outdoor';source=ROOT/'mrt/build_mrt.py';header=source.read_text(encoding='utf-8-sig').split("asset('Platform_Tile_2m')")[0].replace('HERE=Path(__file__).resolve().parent','HERE=Path('+repr(str(source.parent))+')');exec(compile(header,'mrt_helpers','exec'));OUT=ROOT/'outdoor'
train=asset('Malaysia2_Shuttle');box('Car_floor',(0,0,.03),(12,2.85,.12),vinyl);box('Shuttle_roof',(0,0,2.74),(13.5,2.95,.2),ivory)
for yy in [-1.44,1.44]:
 for a,b in [(-6,-4),(-2.8,-.6),(.6,2.8),(4,6)]:
  x=(a+b)/2;w=b-a;box('Lower_panel',(x,yy,.55),(w,.07,1.05),ivory);box('Red_livery',(x,yy*1.01,.5),(w,.025,.55),red);box('Window_band',(x,yy,1.8),(w-.15,.055,1.15),window);box('Upper_panel',(x,yy,2.5),(w,.07,.35),ivory)
 for center in [-3.4,0,3.4]:
  box('Door_header',(center,yy,2.5),(1.2,.08,.35),ivory)
  for sign in [-1,1]:
   leaf=bpy.data.objects.new('DoorLeaf_'+str(center)+'_'+str(yy)+'_'+str(sign),None);scene.collection.objects.link(leaf);leaf.parent=train;leaf.location=(center+sign*.3,yy,0);leaf['slide']=sign*.64;current=leaf;box('Leaf_panel',(0,0,1.22),(.59,.07,2.28),door_mat);box('Leaf_window',(0,yy*.015,1.8),(.42,.03,.7),window)
  current=train
for sign in [-1,1]:
 x=sign*6.5;box('Cab',(x,0,1.28),(1,2.8,2.56),red);box('Cab_windshield',(sign*7.01,0,1.8),(.03,2.35,1.15),window)
 for y in [-1,1]:box('Headlamp',(sign*7.04,y,.6),(.04,.32,.14),light)
for x in [-4,4]:
 box('Bogie',(x,0,-.3),(1.5,2.2,.4),black)
 for yy in [-1,1]:
  for dx in [-.48,.48]:o=cyl('Wheel',(x+dx,yy,-.42),.3,.14,steel);o.rotation_euler.x=math.pi/2
for x,yy in [(-2.8,1.1),(2.8,-1.1)]:box('Seat',(x,yy,.46),(2,.5,.12),blue[0]);box('Seat_back',(x,yy*1.15,.8),(2,.1,.7),blue[0])
text('MALAYSIA 2 / TREN ULANG ALIK',(1.4,-1.49,.45),.10,ivory)
bpy.ops.object.select_all(action='DESELECT');train.select_set(True)
for o in train.children_recursive:o.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysia2_Shuttle.blend'));bpy.ops.export_scene.gltf(filepath=str(OUT/'Malaysia2_Shuttle.glb'),use_selection=True,export_format='GLB',export_animations=False,export_extras=True,export_image_format='WEBP',export_image_quality=85,export_image_webp_fallback=False);print('SHUTTLE_COMPLETE',flush=True)

