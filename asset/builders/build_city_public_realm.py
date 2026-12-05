"""Executed inside build_planned_world.py with its Blender/material helpers."""
def segment(name,a,b,width,height,material,depth=.12):
 dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
 o=box(name,((a[0]+b[0])/2,(a[1]+b[1])/2,height-depth/2),(length,width,depth),material);o.rotation_euler.z=math.atan2(dy,dx);return o
def path_strip(name,points,width,material):
 for a,b in zip(points,points[1:]):segment(name,a,b,width,(a[2]+b[2])/2,material)
def tree(x,y,h=0,scale=1):
 cyl('Rain_tree_trunk',(x,y,h+1.7*scale),.18*scale,3.4*scale,bark)
 for dx,dy,dz in [(-.8,0,0),(.8,.2,.3),(0,-.7,.6)]:
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1.75*scale,location=(x+dx*scale,y+dy*scale,h+(3.5+dz)*scale));finish(bpy.context.object,foliage)
def bench(x,y,h=0):
 for dy in [-.18,-.06,.06,.18]:box('Timber_bench_seat',(x,y+dy,h+.48),(1.9,.095,.09),bark)
 for dz in [.66,.84,1.02]:box('Timber_bench_back',(x,y+.25,h+dz),(1.9,.075,.13),bark)
 for dx in [-.72,.72]:
  box('Bench_leg',(x+dx,y,h+.24),(.09,.45,.48),steel)
  bar('Bench_back_support',(x+dx,y+.25,h+.2),(x+dx,y+.25,h+1.1),.035,steel)
  bar('Bench_arm',(x+dx,y-.2,h+.72),(x+dx,y+.27,h+.72),.035,steel)
def stair(name,x,y,width,rise,run):
 for i in range(12):box(name,(x,y+(i+.5)*run/12,(i+1)*rise/24),(width,run/12,(i+1)*rise/12),concrete)

# Raised garden terraces. Roads and paths have their own surfaces above the soil.
box('Bangsar_hill',(-38,42,1.08),(52,32,2.4),soil)
box('Bangsar_hill_lawn',(-38,42,2.33),(52,32,.1),grass)
box('Changkat_podium',(64,-37,.58),(55,28,1.4),concrete)
box('Changkat_podium_paving',(64,-37,1.33),(55,28,.1),paver)
box('Forest_and_arts_terrace',(40,45,1.08),(49,25,2.4),soil)
box('Forest_lawn',(40,45,2.33),(49,25,.1),grass)
box('Brickfields_plinth',(-39,-34,.18),(39,17,.6),concrete)

# Organic perimeter loops replace the repeated cross streets.
exec(compile((ROOT/'builders/build_city_roads.py').read_text(),'road_ribbons','exec'))

# Graph geometry and walking routes share their exact positions, including slopes.
byid={n['id']:n for n in plan['walkGraph']['nodes']}
for a,b in plan['walkGraph']['edges']:
 p,q=byid[a]['p'],byid[b]['p'];dx,dy=q[0]-p[0],-(q[2]-p[2]);length=math.sqrt(dx*dx+dy*dy+(q[1]-p[1])**2)
 # Plane-like thin box tilted to the same elevation change as the route.
 o=box('Pedestrian_route',((p[0]+q[0])/2,-(p[2]+q[2])/2,(p[1]+q[1])/2-.065),(length,1.7,.12),paver)
 o.rotation_euler=(0,-math.atan2(q[1]-p[1],math.hypot(dx,dy)),math.atan2(dy,dx))

# Station squares, shaded market lanes and riverfront walks.
for x in [-28,28]:box('Station_square',(x,-6,.04),(22,8,.16),paver)
for x in [-12,12]:
 box('Riverwalk',(x,0,-.06),(3,114,.12),paver)
 for y in range(-54,55,3):bar('Promenade_railing',(x+(1.2 if x<0 else -1.2),y,.1),(x+(1.2 if x<0 else -1.2),y,.95),.025,steel)
 for y in [-48,-26,15,37,51]:tree(x+(-3 if x<0 else 3),y,scale=.8);bench(x+(-2.6 if x<0 else 2.6),y+2)
for x,y,w,d in [(-43,9,43,8),(-40,-20,36,7),(38,12,43,8),(39,-27,38,6)]:box('Market_pedestrian_court',(x,y,.045),(w,d,.15),paver)

# Continuous two-storey Malaysian shophouse bays, five-foot ways and upper shutters.
for v in plan['venues']:
 if not v.get('upperStorey'):continue
 x,h,z=v['position'];y=-z
 # Existing individual textured ground-floor frontage remains visible.
 box('Shoplot_upper_floor',(x,y,h+3.6),(12.5,9.8,.22),concrete)
 box('Shoplot_upper_wall',(x,y,h+5.05),(12.5,9.6,2.7),ivory)
 box('Shoplot_parapet',(x,y-4.92,h+6.55),(12.5,.22,.55),concrete)
 box('Shoplot_flat_roof',(x,y,h+6.45),(12.7,10,.18),concrete)
 for dx in [-3.8,0,3.8]:
  box('Upper_window_recess',(x+dx,y-4.83,h+5.05),(2.3,.1,1.65),navy)
  for side in [-1,1]:
   box('Timber_shutter',(x+dx+side*.66,y-4.93,h+5.05),(1.08,.13,1.5),bark)
   for dz in [-.5,-.25,0,.25,.5]:box('Shutter_louvre',(x+dx+side*.66,y-5.03,h+5.05+dz),(1.04,.09,.065),concrete)
 box('Five_foot_way_roof',(x,y-5.4,h+3.15),(12.7,2.4,.16),red)
 box('Five_foot_way_floor',(x,y-5.8,h+.08),(12.7,2.4,.16),paver)
 for dx in [-6.1,6.1]:box('Arcade_column',(x+dx,y-6.25,h+1.55),(.23,.23,3.1),ivory)
 box('Aircon_compressor',(x+4.8,y-4.98,h+3.92),(1,.42,.6),concrete)
 for dy in [-.12,0,.12]:box('Aircon_grille',(x+4.8,y-5.2,h+3.92+dy),(.8,.04,.035),steel)

# Covered footbridges over local streets, one per bank; neither crosses the river.
for x1,x2,y in [(-63,-18,-23),(18,86,3)]:
 segment('Jejantas_deck',(x1,y),(x2,y),2.4,5,concrete,.23)
 segment('Jejantas_roof',(x1-1,y),(x2+1,y),3.1,7.35,red,.12)
 for x in range(x1,x2+1,7):
  for side in [-1,1]:bar('Jejantas_support',(x,y+side*1.12,0),(x,y+side*1.12,7.25),.065,steel)
 for side in [-1,1]:
  for h in [5.15,5.65,6.15]:bar('Jejantas_guardrail',(x1,y+side*1.13,h),(x2,y+side*1.13,h),.035,steel)
 for x in [x1+2,x2-2]:stair('Jejantas_stairs',x,y-8,2.2,5,8)

# Hawker courts create small destinations between the main venues.
for x,y in [(-52,2),(-38,2),(21,-8),(29,-8),(37,-8),(45,-8)]:
 box('Gerai_counter',(x,y,.65),(3.3,1.7,1.3),ivory)
 box('Gerai_roof',(x,y,2.7),(4.1,2.8,.18),red if int(x)%3 else yellow)
 for dx in [-1.6,1.6]:bar('Gerai_post',(x+dx,y,.7),(x+dx,y,2.7),.045,steel)
 text('GERAI / MAKAN',(x,y-.9,1.7),.18,navy)
 for dx in [-.65,0,.65]:cyl('Food_tray',(x+dx,y-.2,1.34),.23,.08,steel)
for x,y in [(-47,-18),(-39,-18),(24,-14),(32,-14),(40,-14),(55,12)]:
 cyl('Street_table',(x,y,.74),.68,.1,ivory);cyl('Table_stem',(x,y,.35),.07,.7,steel)
 for dx in [-1,1]:cyl('Street_stool',(x+dx,y,.45),.28,.1,red);cyl('Stool_leg',(x+dx,y,.21),.05,.42,steel)

# Compact green pockets, layered canopy and a small padang.
box('Padang',(-55,-38,.67),(13,10,.12),grass)
for x in [-60,-50]:
 for y in [-42,-34]:bar('Goalpost',(x,y,.75),(x,y,2.1),.04,ivory)
 bar('Goal_crossbar',(x,-42,2.1),(x,-34,2.1),.04,ivory)
for x,y,h in [(-61,43,2.4),(-44,48,2.4),(-22,46,2.4),(20,49,2.4),(42,50,2.4),(60,47,2.4),(63,20,0),(80,40,0),(85,18,0),(66,35,0),(-60,28,0),(-21,25,0),(-22,-40,.6),(62,-44,1.4),(85,-32,1.4),(57,5,0),(67,7,0),(-60,5,0)]:tree(x,y,h,1.15)
for x,y in [(-45,9.6),(-30,9.6),(24,12),(50,12),(68,26),(81,30.4)]:bench(x,y)
# Bilingual district totems instead of enormous labels over the scene.
for x,y,label in [(-20,9,'BANGSAR / LEPAK'),(18,9,'PASAR SENI / JALAN KAKI'),(63,-12,'CHANGKAT / BUKIT')]:
 box('District_totem',(x,y,1.4),(.2,2,2.8),navy);text(label,(x+.12,y-1.05,2.1),.2,ivory)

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

# Additional seating pockets: benches flank routes rather than block them.
for x,y,h in [(-56,9.6,.12),(-36,9.6,.12),(-24,9.6,.12),(-54,-22,.12),(-32,-22,.12),(-22,44,2.4),(-44,48,2.4),(-58,48,2.4),(22,11,.12),(42,11,.12),(54,11,.12),(65,25,.12),(81,37,.12),(70,39,.12),(42,-46,1.4),(63,-46,1.4),(84,-38,1.4),(37,49,2.4)]:
 bench(x,y,h)
 # Small municipal litter bin beside each seating pocket.
 cyl('Municipal_litter_bin',(x+1.5,y,h+.4),.22,.8,navy,8)
 box('Bin_lid',(x+1.5,y,h+.83),(.5,.5,.08),steel)
