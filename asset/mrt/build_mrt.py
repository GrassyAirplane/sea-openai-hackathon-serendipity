"""Original Putrajaya-Line-inspired low-poly MRT kit, not an engineering replica."""
import bpy, math, json
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent
OUT=HERE if HERE.name=='mrt' else HERE.parent/'assets'/'mrt'
OUT.mkdir(exist_ok=True,parents=True);(OUT/'props').mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.unit_settings.system='METRIC'
def mat(n,c,metal=0,rough=.65):
 m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
ivory=mat('Warm_white',(.77,.79,.78));steel=mat('Brushed_steel',(.36,.43,.47),.7,.38);floor=mat('Station_granite',(.47,.50,.52));navy=mat('Sign_navy',(.015,.05,.10));red=mat('Putrajaya_red',(.65,.018,.045));yellow=mat('Tactile_yellow',(.95,.65,.025));black=mat('Rubber',(.018,.025,.03));blue=[mat('Seat_blue_'+str(i),c) for i,c in enumerate([(.025,.20,.48),(.04,.35,.68),(.22,.54,.75)])];window=mat('Tinted_window',(.035,.12,.17),.3,.19);green=mat('Exit_green',(.015,.32,.12));cyan=mat('Screen',(.03,.3,.42));light=mat('LED',(.88,.94,1));b=light.node_tree.nodes.get('Principled BSDF');b.inputs['Emission Color'].default_value=(.88,.94,1,1);b.inputs['Emission Strength'].default_value=1.5
glass=mat('Safety_glass',(.6,.79,.82),0,.12);b=glass.node_tree.nodes.get('Principled BSDF');b.inputs['Transmission Weight'].default_value=.8;b.inputs['IOR'].default_value=1.45
atlas_path=OUT/'mrt_material_atlas_v1.png'
if not atlas_path.exists():raise RuntimeError('Generate mrt_material_atlas_v1.png before rebuilding the textured kit.')
atlas=bpy.data.images.load(str(atlas_path));atlas.pack()
def textured(m,cell,metres):
 m['atlas_cell']=cell;m['tile_metres']=metres
 nt=m.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=atlas;tex.interpolation='Closest'
 nt.links.new(tex.outputs['Color'],nt.nodes.get('Principled BSDF').inputs['Base Color'])
textured(floor,0,1.0);textured(ivory,9,1.2);textured(steel,2,.8)
textured(black,3,.8);textured(red,8,1.5);textured(window,10,1.5);textured(navy,13,.8);textured(yellow,14,.8)
for m,cell in zip(blue,(4,5,6)):textured(m,cell,.6)
wall_tile=mat('Station_wall_cladding',(.77,.79,.78));textured(wall_tile,1,1.2)
vinyl=mat('Carriage_non_slip_vinyl',(.42,.45,.46));textured(vinyl,11,1)
tactile_mat=mat('Tactile_tile',(.85,.6,.02));textured(tactile_mat,12,.8)
door_mat=mat('Door_aluminium',(.4,.46,.48),.65,.4);textured(door_mat,15,1)
priority_mat=mat('Priority_seat_yellow',(.9,.65,.02));textured(priority_mat,7,.6)
lettering={}
assets=[];current=None
def asset(n):
 global current
 current=bpy.data.objects.new(n,None);scene.collection.objects.link(current);assets.append(current);return current
def finish(o,m):
 o.parent=current;o.data.materials.append(m)
 if 'atlas_cell' in m:
  if not o.data.uv_layers:raise RuntimeError('Missing UVs: '+o.name)
  row,col=divmod(m['atlas_cell'],4)
  for uv in o.data.uv_layers.active.data:
   u,v=uv.uv;uv.uv=((col+.012+u*.976)/4,(3-row+.012+v*.976)/4)
 return o
def box(n,p,s,m):
 # Subdivide at material repeat boundaries so repetition stays inside one atlas
 # cell and exports directly to glTF without unsupported shader nodes.
 if n in ('Column','Roof'):m=wall_tile
 if n=='Non_slip_floor':m=vinyl
 if n=='Yellow_base':m=tactile_mat
 if n=='Door':m=door_mat
 if current and current.name=='Priority_Seat' and n in ('Seat','Back'):m=priority_mat
 if 'atlas_cell' not in m:
  bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.scale=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(o,m)
 verts=[];faces=[];uvs=[];period=m['tile_metres']
 for axis in range(3):
  a,b=[k for k in range(3) if k!=axis];na=max(1,math.ceil(s[a]/period));nb=max(1,math.ceil(s[b]/period))
  for sign in (-1,1):
   for i in range(na):
    for j in range(nb):
     coords=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
     if (-1 if axis==1 else 1)!=sign:coords.reverse()
     face=[];face_uv=[]
     for ia,jb in coords:
      v=[0,0,0];v[axis]=sign*s[axis]/2;v[a]=-s[a]/2+ia*s[a]/na;v[b]=-s[b]/2+jb*s[b]/nb
      face.append(len(verts));verts.append(v);face_uv.append(((ia-i)*s[a]/na/period,(jb-j)*s[b]/nb/period))
     faces.append(face);uvs.append(face_uv)
 mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],faces);mesh.update();uv=mesh.uv_layers.new()
 for poly,coords in zip(mesh.polygons,uvs):
  for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
 o=bpy.data.objects.new(n,mesh);scene.collection.objects.link(o);o.location=p;return finish(o,m)
def cyl(n,p,r,d,m,v=12):
 bpy.ops.mesh.primitive_cylinder_add(vertices=v,radius=r,depth=d,location=p);o=bpy.context.object;o.name=n;return finish(o,m)
def bar(n,a,b,r,m):
 a,b=Vector(a),Vector(b);o=cyl(n,(a+b)/2,r,(b-a).length,m,8);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def text(s,p,size=.14,m=ivory,rot=(math.pi/2,0,0)):
 if 'atlas_cell' in m:
  if m.name not in lettering:
   copy=m.copy();copy.name=m.name+'_Lettering';del copy['atlas_cell'];del copy['tile_metres']
   bs=copy.node_tree.nodes.get('Principled BSDF')
   for link in list(copy.node_tree.links):
    if link.to_socket==bs.inputs['Base Color']:copy.node_tree.links.remove(link)
   lettering[m.name]=copy
  m=lettering[m.name]
 bpy.ops.object.text_add(location=p,rotation=rot);o=bpy.context.object;o.data.body=s;o.data.align_x='CENTER';o.data.size=size;o.data.extrude=.001;bpy.ops.object.convert(target='MESH');return finish(bpy.context.object,m)
def dup(root,p,n=None):
 r=root.copy();r.name=n or root.name+'_instance';scene.collection.objects.link(r);r.location=p
 for child in root.children:
  o=child.copy();o.data=child.data;scene.collection.objects.link(o);o.parent=r;o.hide_render=False;o.hide_viewport=False
 return r
asset('Platform_Tile_2m');box('Granite',(0,0,-.10),(2,2,.2),floor)
tile=assets[-1]
asset('Tactile_Strip_2m');box('Yellow_base',(0,0,.007),(2,.34,.014),yellow)
for x in range(24):
 for y in (-.11,0,.11):cyl('Tactile_dot',(-.95+x*.082,y,.02),.018,.012,yellow,6)
tactile=assets[-1]
asset('Platform_ScreenDoor_3m')
for x in (-1.45,1.45):box('Post',(x,0,.8),(.09,.12,1.6),steel)
box('Sill',(0,0,.04),(3,.18,.08),steel)
for x in (-1.05,1.05):box('Fixed_glass',(x,0,.82),(.72,.035,1.45),glass)
for x in (-.4,.4):
 box('Door_glass',(x,0,.82),(.76,.025,1.45),glass);box('Door_rail',(x,0,1.55),(.78,.08,.06),steel)
box('Warning_stripe',(0,-.026,.95),(2.9,.012,.055),yellow);text('AWAS  /  MIND THE GAP',(0,-.04,.25),.10,navy)
psd=assets[-1]
asset('Station_Column');box('Column',(0,0,1.7),(.42,.42,3.4),ivory);box('Base',(0,0,.22),(.48,.48,.44),steel)
column=assets[-1]
asset('Canopy_Bay_4m');box('Roof',(0,0,3.5),(4,1.5,.14),ivory);bar('Beam',(-2,0,3.35),(2,0,3.35),.075,steel);box('LED_strip',(0,-.45,3.37),(2.4,.07,.035),light)
canopy=assets[-1]
asset('Station_Name_Putrajaya');box('Sign',(0,0,2.3),(3.1,.12,.66),navy);box('PY_band',(-1.25,-.07,2.3),(.5,.025,.65),yellow);text('PY41',(-1.25,-.09,2.25),.16,navy);text('PUTRAJAYA SENTRAL',(.25,-.071,2.32),.18);text('LALUAN PUTRAJAYA  /  PUTRAJAYA LINE',(.25,-.071,2.12),.068)
stationSign=assets[-1]
asset('Wayfinding_Sign');box('Sign',(0,0,2.6),(2.8,.12,.6),navy);text('PERON 1  /  PLATFORM 1',(0,-.07,2.67),.14);text('Arah Putrajaya Sentral   >',(0,-.07,2.46),.105);bar('Hanger',(-1,0,2.9),(-1,0,3.5),.015,steel);bar('Hanger',(1,0,2.9),(1,0,3.5),.015,steel)
way=assets[-1]
asset('Exit_Keluar');box('Exit_sign',(0,0,2.45),(1.35,.10,.4),green);text('<  KELUAR / EXIT',(0,-.06,2.40),.13)
exitSign=assets[-1]
asset('Station_Bench')
for x in (-.55,.55):box('Leg',(x,0,.24),(.10,.45,.48),steel)
box('Bench_seat',(0,0,.48),(1.6,.48,.055),steel);box('Bench_back',(0,.20,.76),(1.6,.05,.45),steel)
for x in (-.78,0,.78):bar('Armrest',(x,-.2,.68),(x,.2,.68),.018,steel)
bench=assets[-1]
asset('Fare_Gate')
for x in (-.44,.44):box('Gate_housing',(x,0,.50),(.22,1.1,1),steel);box('Reader',(x,-.30,1.02),(.16,.20,.04),black);cyl('Touch_area',(x,-.30,1.045),.053,.008,cyan)
for x in (-.25,.25):box('Gate_flap',(x,0,.60),(.30,.018,.6),glass)
text('SENTUH / TAP',(0,-.57,.75),.09,navy)
gate=assets[-1]
asset('Ticket_Machine');box('Body',(0,0,.77),(.65,.45,1.54),ivory);box('Display',(0,-.235,1.15),(.43,.025,.40),cyan);text('TIKET / TICKETS',(0,-.25,1.43),.075,navy);box('Card_slot',(.15,-.25,.72),(.20,.05,.05),black);box('Ticket_out',(0,-.25,.40),(.4,.04,.12),black)
machine=assets[-1]
asset('Train_Exterior')
box('Carriage',(0,0,1.35),(12,2.85,2.7),ivory);box('Roof',(0,0,2.78),(12.6,2.8,.22),steel)
for y in (-1.44,1.44):
 box('Red_livery',(0,y,.55),(12,.035,.65),red)
 for x in (-4.6,-2.2,2.2,4.6):box('Window',(x,y,1.88),(1.75,.04,.80),window)
 for x in (-3.4,0,3.4):
  box('Door',(x,y,1.30),(1.15,.05,2.2),steel)
  for dx in (-.28,.28):box('Door_window',(x+dx,y*1.003,1.85),(.43,.04,.72),window)
  box('Door_seam',(x,y*1.01,1.3),(.025,.02,2.2),black)
box('Cab_red',(-6.5,0,1.28),(1,2.8,2.56),red);box('Cab_mask',(-7.01,0,1.80),(.035,2.38,1.32),window)
for y in (-1,1):box('Headlight',(-7.04,y,.61),(.04,.36,.16),light)
box('Cab_destination',(-7.04,0,2.28),(.04,1.7,.22),navy)
text('PUTRAJAYA SENTRAL',(-7.065,0,2.25),.10,ivory,(math.pi/2,0,-math.pi/2))
text('MRT  /  LALUAN PUTRAJAYA',(2,-1.48,.50),.12,ivory)
for x in (-4,4):
 box('Bogie',(x,0,-.38),(1.5,2.2,.5),black)
 for y in (-1,1):
  for dx in (-.48,.48):o=cyl('Wheel',(x+dx,y,-.42),.30,.14,steel);o.rotation_euler.x=math.pi/2
train=assets[-1]
asset('Rail_Track_4m')
for y in (-.72,.72):box('Rail',(0,y,-.46),(4,.08,.15),steel)
for x in (-1.7,-1.1,-.5,.1,.7,1.3,1.9):box('Sleeper',(x,0,-.57),(.16,2,.15),black)
track=assets[-1]
asset('Carriage_Seat_3')
for i,x in enumerate((-.53,0,.53)):
 box('Seat_pan',(x,0,.46),(.50,.47,.10),blue[i]);box('Seat_back',(x,.19,.77),(.50,.07,.57),blue[i])
box('Seat_support',(0,.12,.24),(1.6,.12,.42),steel)
seat=assets[-1]
asset('Priority_Seat');box('Seat',(0,0,.46),(.52,.48,.1),yellow);box('Back',(0,.19,.77),(.52,.07,.57),yellow);box('Support',(0,.12,.24),(.15,.12,.42),steel)
priority=assets[-1]
asset('Grab_Pole');bar('Yellow_pole',(0,0,0),(0,0,2.35),.024,yellow)
pole=assets[-1]
asset('Hanging_Grip');bar('Strap',(0,0,2.2),(0,0,1.97),.012,black)
for a,b in [((-.07,0,1.84),(0,0,1.98)),((0,0,1.98),(.07,0,1.84)),((-.07,0,1.84),(.07,0,1.84))]:bar('Handle',a,b,.015,yellow)
grip=assets[-1]
asset('Route_Map_Panel');box('Map_panel',(0,0,2.1),(2.7,.035,.34),ivory);box('PY_line',(0,-.022,2.08),(2.4,.01,.025),yellow)
for x in (-1.1,-.55,0,.55,1.1):o=cyl('Station_dot',(x,-.035,2.08),.033,.012,navy);o.rotation_euler.x=math.pi/2
text('Kwasa Damansara  >  TRX  >  Putrajaya Sentral',(0,-.03,2.18),.064,navy)
route=assets[-1]
asset('Carriage_Door_Pair')
for x in (-.33,.33):box('Door',(x,0,1.1),(.64,.065,2.2),steel);box('Window',(x,-.04,1.5),(.46,.02,.75),window)
text('STAND BEHIND THE LINE /\nBERDIRI DI BELAKANG GARISAN',(0,-.05,2.40),.05,navy)
doors=assets[-1]
asset('Interior_Cutaway_Shell');box('Non_slip_floor',(0,0,-.06),(9.6,2.9,.12),floor);box('Back_lower_wall',(0,1.43,.55),(9.6,.08,1.1),ivory);box('Back_header',(0,1.43,2.34),(9.6,.08,.32),ivory)
for x in (-3.8,-2.8,-1.8,1.8,2.8,3.8):box('Window',(x,1.43,1.62),(.85,.06,.9),window)
for x in (-4.7,-.8,.8,4.7):box('Pillar',(x,1.43,1.65),(.10,.12,1.15),ivory)
for x in (-4.8,4.8):box('End_wall',(x,0,1.25),(.10,2.9,2.5),ivory);box('Gangway',(x*1.015,0,1.1),(.08,1.1,2.2),black)
for y in (-.60,.60):bar('Overhead_rail',(-4.5,y,2.3),(4.5,y,2.3),.022,yellow)
for x,notice in [(-2.8,'PRIORITY SEAT /\nTEMPAT DUDUK KEUTAMAAN'),(2.8,'NO FOOD OR DRINK /\nDILARANG MAKAN DAN MINUM')]:
 box('Passenger_notice',(x,1.37,2.30),(1.5,.025,.28),navy)
 text(notice,(x,1.35,2.36),.055,ivory)
shell=assets[-1]

manifest=[]
for root in assets:
 bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
 for o in root.children_recursive:o.select_set(True)
 bpy.context.view_layer.objects.active=root
 bpy.ops.export_scene.gltf(filepath=str(OUT/'props'/(root.name+'.glb')),use_selection=True,export_format='GLB',export_animations=False)
 manifest.append({'name':root.name,'file':'props/'+root.name+'.glb','triangles':sum(len(p.vertices)-2 for o in root.children_recursive if o.type=='MESH' for p in o.data.polygons)})
# Move asset templates off-stage; instances compose each scene.
for root in assets:
 root.hide_render=True;root.hide_viewport=True
 for c in root.children_recursive:c.hide_render=True;c.hide_viewport=True
def instance(root,p,rot=0):
 r=dup(root,p);r.hide_render=False;r.hide_viewport=False;r.rotation_euler.z=rot;return r
station=[]
for x in (-7,-5,-3,-1,1,3,5,7):
 for y in (-2,0,2):station.append(instance(tile,(x,y,0)))
 station.append(instance(tactile,(x,2.35,0)))
for x in (-6,-3,0,3,6):station.append(instance(psd,(x,2.72,0)))
for x in (-6,-2,2,6):station.append(instance(column,(x,1.65,0)));station.append(instance(canopy,(x,1.65,0)))
station.extend([instance(stationSign,(-3,1.55,0)),instance(way,(2,1.4,0)),instance(exitSign,(6,1.5,0)),instance(bench,(-4,.4,0)),instance(gate,(6,-1.2,0)),instance(machine,(7,1,0)),instance(train,(0,4.5,0))])
for x in (-6,-2,2,6):station.append(instance(track,(x,4.5,0)))
def export_scene(roots,name):
 bpy.ops.object.select_all(action='DESELECT')
 for r in roots:
  r.select_set(True)
  for c in r.children_recursive:c.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/name),use_selection=True,export_format='GLB',export_animations=False)
export_scene(station,'MRT_Station.glb')
interior=[instance(shell,(0,0,0))]
for x in (-2.8,2.8):
 interior.append(instance(seat,(x,1.10,0)));interior.append(instance(seat,(x,-1.10,0),math.pi))
interior.extend([instance(priority,(-4,1.10,0)),instance(doors,(0,1.38,0)),instance(route,(0,1.32,0))])
for x in (-3,0,3):interior.append(instance(pole,(x,.3,0)))
for x in (-3.8,-2.5,-1.2,1.2,2.5,3.8):
 for y in (-.6,.6):interior.append(instance(grip,(x,y,0)))
export_scene(interior,'MRT_Interior.glb')
train.hide_viewport=False;train.hide_render=False
for c in train.children_recursive:c.hide_render=False;c.hide_viewport=False
export_scene([train],'MRT_Train.glb');train.hide_viewport=True;train.hide_render=True
for c in train.children_recursive:c.hide_render=True;c.hide_viewport=True
for r in interior:
 r.location.x+=22
scene['notes']='Putrajaya-Line-inspired prototype. Bilingual signs and compact demo layouts; not an exact station, train replica, or operational route map.'
(OUT/'manifest.json').write_text(json.dumps({'units':'metres','assets':manifest,'scene':'MRT_Station.glb','interior':'MRT_Interior.glb','train':'MRT_Train.glb','references':['https://www.mymrt.com.my/projects/putrajaya-line/trains/','https://www.mymrt.com.my/projects/putrajaya-line/stations/putrajaya-sentral/']},indent=2))
world=bpy.data.worlds.new('Daylight');scene.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.4,.48,.55,1);world.node_tree.nodes['Background'].inputs[1].default_value=.6
for p,power in [((0,-6,12),2200),((5,7,10),1800)]:
 d=bpy.data.lights.new('Softbox','AREA');d.energy=power;d.size=9;o=bpy.data.objects.new('Softbox',d);scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector((0,1,1))-o.location).to_track_quat('-Z','Y').to_euler()
d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);scene.collection.objects.link(cam);scene.camera=cam;cam.location=(-15,-18,13);cam.rotation_euler=(Vector((0,1,1))-cam.location).to_track_quat('-Z','Y').to_euler();d.type='ORTHO';d.ortho_scale=22
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
for screen in bpy.data.screens:
 for a in screen.areas:
  if a.type=='VIEW_3D':a.spaces.active.region_3d.view_distance=22;a.spaces.active.region_3d.view_location=(0,1,1);a.spaces.active.shading.type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'MRT_Kit.blend'))
scene.render.filepath=str(OUT/'station_preview.png');bpy.ops.render.render(write_still=True)
for r in station:
 r.hide_render=True
 for c in r.children_recursive:c.hide_render=True
cam.location=(12,-9,7);cam.rotation_euler=(Vector((22,0,1))-cam.location).to_track_quat('-Z','Y').to_euler();d.ortho_scale=12
scene.render.filepath=str(OUT/'interior_preview.png');bpy.ops.render.render(write_still=True)
print('MRT_BUILD_COMPLETE',len(assets),flush=True)
