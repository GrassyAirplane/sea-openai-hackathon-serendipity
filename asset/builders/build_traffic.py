"""Blender: build compact Malaysian street traffic with one shared pixel atlas."""
import bpy, math, random, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outdoor/traffic'; OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
random.seed(27)
img=bpy.data.images.new('Malaysia traffic pixel atlas',128,128,alpha=False)
colors=[(.12,.48,.58),(.72,.75,.70),(.68,.07,.09),(.10,.15,.19),(.055,.058,.06),(.85,.86,.78),(.95,.81,.38),(.95,.94,.82),(.16,.35,.29),(.3,.3,.32),(.8,.08,.055),(.03,.035,.04),(.13,.48,.58),(.72,.75,.70),(.68,.07,.09),(.3,.3,.32)]
pixels=[]
for y in range(128):
 for x in range(128):
  tile=(y//32)*4+x//32; c=colors[tile]; n=random.choice([-.025,0,0,0,.025])
  # Restrained body panel grain and stamped bumper/tyre pixels.
  if tile in (0,1,2,12,13,14) and y%32 in (3,4): n-=.06
  if tile==4 and (x+y)%7==0: n+=.055
  pixels.extend([max(0,min(1,v+n)) for v in c]+[1])
img.pixels=pixels; img.filepath_raw=str(OUT/'malaysia-traffic-atlas.png');img.file_format='PNG';img.save();img.pack()
mat=bpy.data.materials.new('Traffic • shared 128px atlas');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.86
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img;tex.interpolation='Closest';mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
parts=[]
def finish(obj,tile):
 obj.data.materials.clear();obj.data.materials.append(mat)
 uv=obj.data.uv_layers.active or obj.data.uv_layers.new(name='Pixel atlas UV')
 u=(tile%4)/4;v=(tile//4)/4
 for p in obj.data.polygons:
  for j,li in enumerate(p.loop_indices):
   a=[(.01,.01),(.24,.01),(.24,.24),(.01,.24)][j%4];uv.data[li].uv=(u+a[0],v+a[1])
 parts.append(obj);return obj
def box(name,loc,scale,tile):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(o,tile)
def car(name,body,length,taxi=False):
 global parts
 parts=[]
 box('Body', (0,0,.61),(1.7,length,.57),body)
 box('Bonnet',(0,length*.31,.94),(1.62,length*.24,.12),body)
 box('Cabin',(0,-.12,1.13),(1.42,length*.47,.65),3)
 box('Roof',(0,-.15,1.49),(1.46,length*.36,.10),body)
 for x in [-.735,.735]:
  for y in [-length*.14,length*.09]:box('Window pillar',(x,y,1.15),(.045,.065,.65),body)
  box('Door belt',(x,0,.91),(.08,length*.48,.10),body)
  box('Mirror',(x*1.22,length*.18,1.06),(.17,.18,.12),body)
  for y in [-length*.25,length*.26]:
   bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.32,depth=.18,location=(x*1.09,y,.34),rotation=(0,math.pi/2,0));finish(bpy.context.object,4)
   bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=.17,depth=.19,location=(x*1.105,y,.34),rotation=(0,math.pi/2,0));finish(bpy.context.object,9)
 for y in [-length/2-.015,length/2+.015]:
  box('Bumper',(0,y,.46),(1.62,.10,.15),9)
  box('Black registration plate',(0,y*1.025,.66),(.48,.04,.14),11)
  for x in [-.59,.59]:box('Light',(x,y,.79),(.31,.055,.17),7 if y>0 else 10)
 if taxi:
  box('Teksi roof sign',(0,-.15,1.65),(.64,.29,.22),7)
  for x in [-.86,.86]:box('Teksi cream door panel',(x,-.1,.67),(.025,1.25,.35),7)
 bpy.ops.object.select_all(action='DESELECT')
 for p in parts:p.select_set(True)
 bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join();o=bpy.context.object;o.name=name
 bpy.context.scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
 return o
cars=[car('Kompak_Hatchback',0,3.45),car('Bandar_Sedan',1,4.05),car('Teksi_Merah',2,3.85,True)]
for o in cars:
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(OUT/(o.name+'.glb')),export_format='GLB',use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysia2_Traffic.blend'))
print('TRAFFIC_READY',[(o.name,len(o.data.polygons)) for o in cars])
