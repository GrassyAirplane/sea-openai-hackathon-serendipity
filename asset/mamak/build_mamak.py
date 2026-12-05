"""Build original low-poly mamak props, using the generated diffuse atlas."""
import bpy, math, json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(__file__).resolve().parent
(OUT/'props').mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
image=bpy.data.images.load(str(OUT/'mamak_material_atlas_v1.png')); image.pack()
materials=[]
names=['Ivory_tile','Mint_tile','Plaster','Blue_tile','Terrazzo','Checker_floor','Cement_pattern','Pavement','Table_steel','Orange_laminate','Marble','Kitchen_steel','Red_plastic','Green_plastic','Floral_ceramic','Shutter']
for i,n in enumerate(names):
 m=bpy.data.materials.new(n); m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.interpolation='Closest'
 m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 bs.inputs['Roughness'].default_value=.42 if i in (8,11) else .72
 bs.inputs['Metallic'].default_value=.65 if i in (8,11,15) else 0
 materials.append(m)
def solid(n,c,metal=0,rough=.7):
 m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
tea=solid('Teh_tarik',(.48,.25,.105));foam=solid('Tea_foam',(.75,.58,.36))
amber=solid('Teh_O_ais',(.30,.10,.018));dark=solid('Griddle_iron',(.055,.047,.04),.6)
bread=solid('Roti_golden',(.65,.36,.13));char=solid('Roti_toasted',(.22,.09,.025));curry=solid('Curry',(.46,.12,.025));dhal=solid('Dhal',(.62,.43,.035));white=solid('Warm_white',(.8,.81,.7));blue=solid('Fan_blue',(.04,.19,.34));green=solid('Sign_green',(.015,.11,.055))
glass=solid('Glass',(.72,.88,.88),0,.12)
g=glass.node_tree.nodes.get('Principled BSDF');g.inputs['Transmission Weight'].default_value=.85;g.inputs['IOR'].default_value=1.45
light=solid('Fluorescent',(.9,.91,.71));b=light.node_tree.nodes.get('Principled BSDF');b.inputs['Emission Color'].default_value=(1,.94,.72,1);b.inputs['Emission Strength'].default_value=2
assets=[];current=None
def asset(n):
 global current
 current=bpy.data.objects.new(n,None);scene.collection.objects.link(current);assets.append(current);return current
def finish(o,mat):
 o.parent=current
 if isinstance(mat,int):
  o.data.materials.append(materials[mat]);r,c=divmod(mat,4)
  if not o.data.uv_layers:
   uv=o.data.uv_layers.new()
   for p in o.data.polygons:
    for li in p.loop_indices:
     v=o.data.vertices[o.data.loops[li].vertex_index].co;uv.data[li].uv=((v.x+1)*.5,(v.z+1)*.5)
  for uv in o.data.uv_layers.active.data:
   u,v=uv.uv;uv.uv=((c+.012+u*.976)/4,(3-r+.012+v*.976)/4)
 else:o.data.materials.append(mat)
 return o
def box(n,p,s,m):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 # Each face fills its own atlas cell, rather than using Blender's cube-net UVs.
 for poly in o.data.polygons:
  axis=max(range(3),key=lambda k:abs(poly.normal[k]));axes=[k for k in range(3) if k!=axis]
  for li in poly.loop_indices:
   v=o.data.vertices[o.data.loops[li].vertex_index].co
   u=v[axes[0]]/s[axes[0]]+.5;w=v[axes[1]]/s[axes[1]]+.5
   if n=='Floral_border':w=.76+w*.19
   o.data.uv_layers.active.data[li].uv=(u,w)
 return finish(o,m)
def cyl(n,p,r,d,m,v=12):
 bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=p);o=bpy.context.object;o.name=n;return finish(o,m)
def bar(n,a,b,r,m,v=8):
 a,b=Vector(a),Vector(b);o=cyl(n,(a+b)/2,r,(b-a).length,m,v);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def ring(n,p,r,t,m,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_segments=16,minor_segments=6,location=p,major_radius=r,minor_radius=t,rotation=rot);o=bpy.context.object;o.name=n;return finish(o,m)
def vessel(n,p,r,h,m):
 # Closed cross-section: outer base, outer wall, inner lip, inner floor.
 profile=[(r*.82,0),(r,h),(r-.005,h),(r*.82-.005,.007),(0,.007),(0,0)]
 verts=[];faces=[];N=12
 for rad,z in profile:
  for j in range(N):
   t=j*2*math.pi/N;verts.append((p[0]+rad*math.cos(t),p[1]+rad*math.sin(t),p[2]+z))
 for k in range(len(profile)-1):
  for j in range(N):faces.append((k*N+j,k*N+(j+1)%N,(k+1)*N+(j+1)%N,(k+1)*N+j))
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(n,mesh);scene.collection.objects.link(o);return finish(o,m)
def label(text,p,size,mat):
 bpy.ops.object.text_add(location=p,rotation=(math.pi/2,0,0));o=bpy.context.object;o.data.body=text;o.data.align_x='CENTER';o.data.size=size;o.data.extrude=.0005
 bpy.ops.object.convert(target='MESH');return finish(bpy.context.object,mat)
def table(n,top):
 asset(n);box('Tabletop',(0,0,.745),(.8,.8,.045),top)
 for x in (-.32,.32):
  for y in (-.32,.32):bar('Tube_leg',(x,y,.025),(x,y,.72),.019,8)
 for y in (-.32,.32):bar('Brace',(-.32,y,.23),(.32,y,.23),.012,8)
table('Table_Steel',8);table('Table_Orange',9);table('Table_Marble',10)
def chair(n,mat):
 asset(n);box('Seat',(0,0,.445),(.44,.43,.045),mat)
 for x in (-.17,.17):
  for y in (-.16,.16):bar('Leg',(x*1.15,y*1.15,.02),(x,y,.43),.022,mat)
 for x in (-.19,.19):bar('Back_post',(x,.17,.45),(x,.23,.91),.026,mat)
 box('Back_top',(0,.23,.88),(.40,.055,.10),mat)
 for x in (-.11,0,.11):bar('Back_slat',(x,.19,.53),(x,.23,.86),.018,mat)
chair('Chair_Red',12);chair('Chair_Green',13);chair('Chair_Metal',8)
asset('Mug_TehTarik');vessel('Glass_mug',(0,0,0),.043,.12,glass);ring('Handle',(.055,0,.064),.033,.007,glass,(math.pi/2,0,0));cyl('Tea',(0,0,.053),.037,.095,tea);cyl('Foam',(0,0,.103),.037,.008,foam)
asset('Glass_TehOAis');vessel('Glass',(0,0,0),.04,.16,glass);cyl('Tea',(0,0,.065),.034,.12,amber)
for x,y,z in [(-.014,0,.12),(.012,.008,.13),(0,-.009,.14)]:box('Ice',(x,y,z),(.025,.025,.025),glass)
bar('Straw',(.015,.01,.04),(.033,.01,.23),.003,12)
asset('Tumbler_Steel');vessel('Tumbler',(0,0,0),.04,.12,8)
asset('Cup_Kopi_Floral');vessel('Cup',(0,0,.012),.044,.065,14);cyl('Saucer',(0,0,.006),.073,.012,14);ring('Handle',(.052,0,.05),.023,.006,14,(math.pi/2,0,0));cyl('Kopi',(0,0,.068),.036,.004,dark)
asset('Roti_Plate');cyl('Orange_plate',(0,0,.009),.145,.018,9);cyl('Roti',(0,-.025,.025),.095,.012,bread,16)
for j in range(13):
 t=j*2.399;r=.02+.06*(j%4)/3;cyl('Toast_patch',(r*math.cos(t),-.025+r*math.sin(t),.032),.01+.005*(j%3),.001,char,6)
for x,m in [(-.06,curry),(.06,dhal)]:vessel('Curry_bowl',(x,.10,.02),.043,.024,8);cyl('Curry',(x,.10,.039),.036,.003,m)
asset('Tray_Steel');box('Tray_base',(0,0,.008),(.32,.24,.016),8)
for y in (-.115,.115):box('Rim',(0,y,.02),(.32,.01,.025),8)
for x in (-.155,.155):box('Rim',(x,0,.02),(.01,.24,.025),8)
box('Divider',(0,0,.02),(.01,.24,.025),8)
asset('Wall_Tiled_2m');box('Lower_tiles',(0,0,.6),(2,.12,1.2),0);box('Upper_mint',(0,0,2),(2,.12,1.6),1);box('Floral_border',(0,-.065,1.17),(2,.015,.15),14)
asset('Floor_Terrazzo_2m');box('Floor',(0,0,-.04),(2,2,.08),4)
asset('Floor_Checker_2m');box('Floor',(0,0,-.04),(2,2,.08),5)
asset('Shutter_2m');box('Shutter',(0,0,1.35),(2,.08,2.7),15)
asset('Fluorescent_Tube');box('Housing',(0,0,.025),(1.2,.12,.05),8);bar('Tube',(-.55,0,.065),(.55,0,.065),.023,light)
asset('Wall_Fan');box('Mount',(0,.06,.18),(.12,.1,.35),8);bar('Neck',(0,.03,.22),(0,-.12,.35),.025,8)
for rad in (.12,.19,.245):ring('Cage',(0,-.16,.40),rad,.005,8,(math.pi/2,0,0))
for j in range(12):
 t=j*math.pi/6;bar('Cage_spoke',(0,-.18,.40),(.245*math.cos(t),-.16,.4+.245*math.sin(t)),.003,8,6)
for j in range(3):
 t=j*2*math.pi/3;o=box('Blade',(.1*math.cos(t),-.14,.4+.1*math.sin(t)),(.20,.015,.075),blue);o.rotation_euler.y=-t
o=cyl('Hub',(0,-.19,.4),.045,.04,8);o.rotation_euler.x=math.pi/2
asset('Sign_PayAtCounter');box('Sign',(0,0,.15),(.65,.025,.30),green);label('SILA BAYAR\nDI KAUNTER',(0,-.014,.18),.065,white)
asset('Table_Number_07');box('Number_card',(0,0,.08),(.12,.02,.16),green);label('07',(0,-.012,.04),.09,white)
asset('Counter_NasiKandar');box('Counter',(0,0,.48),(1.8,.65,.96),11);box('Top',(0,0,.97),(1.85,.7,.05),8)
for x in (-.7,-.23,.23,.7):
 box('Pan',(x,0,1.005),(.39,.45,.04),8);box('Food',(x,0,1.03),(.34,.4,.015),curry if x<0 else dhal)
for x in (-.87,.87):bar('Display_post',(x,.29,.99),(x,.29,1.55),.018,8)
box('Glass_front',(0,-.28,1.29),(1.75,.008,.50),glass);box('Glass_roof',(0,0,1.55),(1.8,.65,.008),glass)
asset('Roti_Griddle');box('Griddle',(0,0,.91),(1.2,.65,.07),dark)
for x in (-.52,.52):
 for y in (-.25,.25):bar('Leg',(x,y,.02),(x,y,.88),.025,8)
box('Shelf',(0,0,.28),(1.12,.56,.035),8)
for x,y in [(-.30,-.1),(.05,.05),(.32,-.1)]:cyl('Roti',(x,y,.952),.115,.012,bread)
vessel('Pot',(.25,0,.30),.16,.25,8)
asset('Booth_Bench');box('Seat',(0,0,.44),(1.2,.5,.12),13);box('Back',(0,.22,.76),(1.2,.1,.65),13)
for x in (-.45,.45):box('Support',(x,0,.2),(.08,.35,.4),8)

# Every asset is modeled in metres, at its floor/base origin, then exported.
manifest=[]
for root in assets:
 bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
 meshes=list(root.children_recursive)
 for o in meshes:o.select_set(True)
 bpy.context.view_layer.objects.active=root
 bpy.ops.export_scene.gltf(filepath=str(OUT/'props'/(root.name+'.glb')),use_selection=True,export_format='GLB',export_animations=False)
 tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes if o.type=='MESH')
 manifest.append({'name':root.name,'file':'props/'+root.name+'.glb','triangles':tris})

# Assembled example room. Original roots stay editable and separately named.
positions={'Table_Steel':(-1.6,-1.4,0),'Table_Orange':(0,-1.4,0),'Table_Marble':(1.6,-1.4,0),'Chair_Red':(-1.6,-2.1,0),'Chair_Green':(0,-2.1,0),'Chair_Metal':(1.6,-2.1,0),'Mug_TehTarik':(-1.75,-1.4,.77),'Glass_TehOAis':(0,-1.4,.77),'Tumbler_Steel':(1.4,-1.4,.77),'Cup_Kopi_Floral':(1.7,-1.4,.77),'Roti_Plate':(-1.45,-1.4,.77),'Tray_Steel':(.2,-1.4,.77),'Wall_Tiled_2m':(-2,1.8,0),'Shutter_2m':(2,1.8,0),'Fluorescent_Tube':(0,1.5,2.6),'Wall_Fan':(-1.7,1.65,1.5),'Sign_PayAtCounter':(.1,1.7,1.9),'Table_Number_07':(-1.6,-1.15,.77),'Counter_NasiKandar':(.95,.7,0),'Roti_Griddle':(-1.25,.8,0),'Booth_Bench':(1.6,-.55,0),'Floor_Terrazzo_2m':(-2,0,0),'Floor_Checker_2m':(0,0,0)}
for a in assets:a.location=positions.get(a.name,(0,0,0))
def duplicate(root,n,p,rot=0):
 new=root.copy();new.name=n;scene.collection.objects.link(new);new.location=p;new.rotation_euler.z=rot
 for child in root.children:
  o=child.copy();o.data=child.data;scene.collection.objects.link(o);o.parent=new
 return new
wall=next(a for a in assets if a.name=='Wall_Tiled_2m');duplicate(wall,'Wall_Center',(0,1.8,0));duplicate(wall,'Wall_Left',(-3,.8,0),math.pi/2)
floor=next(a for a in assets if a.name=='Floor_Terrazzo_2m')
for x in (-2,0,2):
 for y in (-2,0):
  if (x,y)==(-2,0):continue
  duplicate(floor,'Floor_instance',(x,y,-.005))
current=None
for x in (-2,0,2):box('Rear_floor',(x,1.4,-.045),(2,.8,.08),4)
chair=next(a for a in assets if a.name=='Chair_Red');duplicate(chair,'Chair_steel_table_opposite',(-1.6,-.7,0),math.pi)
duplicate(next(a for a in assets if a.name=='Chair_Green'),'Chair_orange_opposite',(0,-.7,0),math.pi)
scene['notes']='Original procedural mamak kit using generated atlas. Static props, metre units, separate GLB per prop, packed texture. No civilian files modified.'
(OUT/'manifest.json').write_text(json.dumps({'assets':manifest,'units':'metres','texture':'mamak_material_atlas_v1.png','notes':'Glass uses transmission; engine appearance depends on renderer. Texture atlas seams not guaranteed.'},indent=2))
bpy.ops.object.select_all(action='DESELECT')
for o in scene.objects:
 if o.type in ('MESH','EMPTY'):o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'Mamak_Scene.glb'),use_selection=True,export_format='GLB',export_animations=False)
world=bpy.data.worlds.new('Mamak_studio');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.28,.3,1);world.node_tree.nodes['Background'].inputs[1].default_value=.5
for p,power,size in [((-3,-4,7),1300,6),((4,0,6),900,5)]:
 d=bpy.data.lights.new('Softbox','AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new('Softbox',d);scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,0.8))-o.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);scene.collection.objects.link(cam);scene.camera=cam;cam.location=(7,-10,7);cam.rotation_euler=(Vector((0,-.3,1))-cam.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=8.7
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1200;scene.render.resolution_percentage=100;scene.view_settings.view_transform='AgX'
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_distance=9;a.spaces.active.region_3d.view_location=(0,0,1);a.spaces.active.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Mamak_Kit.blend'))
scene.render.filepath=str(OUT/'mamak_scene_preview.png');bpy.ops.render.render(write_still=True)
print('MAMAK_BUILD_COMPLETE',len(assets),flush=True)

