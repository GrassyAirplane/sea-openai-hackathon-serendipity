"""Re-export the editable v3 scene after route and palette refinement."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'outdoor'
plan=json.loads((OUT/'city-plan.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Malaysia2_World.blend'))
scene=bpy.context.scene;current=world=bpy.data.objects['Malaysia2_World'];lettering={}
ivory=bpy.data.materials['Warm_white'];concrete=bpy.data.materials['City_concrete'];paver=bpy.data.materials['City_pavers']
s=(ROOT/'mrt/build_mrt.py').read_text(encoding='utf-8-sig');exec(compile(s[s.index('def finish('):s.index('def dup(')],'helpers','exec'))
for o in list(world.children_recursive):
 if o.name.startswith('Pedestrian_route'):bpy.data.objects.remove(o,do_unlink=True)
source=(ROOT/'builders/build_city_public_realm.py').read_text()
exec(compile(source[source.index('byid='):source.index('# Station squares')],'routes','exec'))
# Soft tropical plaster colours multiply the existing wall texture.
palette=[]
for name,color in [('Butter',(.88,.69,.39,1)),('Jade',(.40,.67,.58,1)),('Blush',(.83,.52,.43,1)),('Blue',(.46,.64,.72,1))]:
 m=ivory.copy();m.name='Shoplot_plaster_'+name
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=color
 incoming=list(bs.inputs['Base Color'].links)
 if incoming:nt.links.new(incoming[0].from_socket,mix.inputs[1])
 else:mix.inputs[1].default_value=bs.inputs['Base Color'].default_value
 nt.links.new(mix.outputs[0],bs.inputs['Base Color']);palette.append(m)
for i,o in enumerate(sorted([o for o in world.children_recursive if o.name.startswith('Shoplot_upper_wall')],key=lambda o:o.location.x)):
 o.data.materials.clear();o.data.materials.append(palette[i%4])
# Editable source and same material-batched export pipeline as the main builder.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Malaysia2_World.blend'))
builder=(ROOT/'builders/build_planned_world.py').read_text()
exec(compile(builder[builder.index('def export_roots('):builder.index('export_roots([stop]')],'export','exec'))
exec(compile(builder[builder.index('# Runtime static batching'):],'batch','exec'))
