"""Venue-specific placement and objects. Coordinates in metres; open front is -Y.
Entry aisle: x -0.7..0.7, y -3.8..0.2, kept free except authored court/path views.
"""
def remove_parts(prefixes):
 for o in list(current.children_recursive):
  if o.type=='MESH' and o.name.startswith(tuple(prefixes)):bpy.data.objects.remove(o,do_unlink=True)
def fan(x,y,z=2.7):
 cyl('Fan_motor',(x,y,z),.12,.18,steel)
 for a in [0,2.094,4.189]:
  o=box('Fan_blade',(x+.4*math.cos(a),y+.4*math.sin(a),z),(.9,.15,.025),ivory);o.rotation_euler.z=a

def framed(n,p,w,h,m):
 box(n+'_frame',p,(w+.12,.10,h+.12),wood);box(n,(p[0],p[1]-.065,p[2]),(w,.025,h),m)
def bottle(x,y,z,m=green):cyl('Bottle',(x,y,z+.12),.055,.24,m);cyl('Cap',(x,y,z+.25),.035,.035,ivory)
def plant(x,y):
 cyl('Pot',(x,y,.25),.22,.5,base_materials[3]);
 for a in [0,1.25,2.5,3.75,5]:
  bar('Plant_stem',(x,y,.45),(x+.25*math.cos(a),y+.25*math.sin(a),1),.018,green);o=box('Leaf',(x+.2*math.cos(a),y+.2*math.sin(a),.9),(.12,.4,.025),green);o.rotation_euler.z=a

def dress_exterior(kind,name,local):
 if kind=='home':
  for o in current.children:
   if o.name.startswith('Entrance'):o.location.x=3.5
  remove_parts(['Roof_cap','Awning','Sign_board','Window'])
  for x,sign in [(-2.5,-1),(2.5,1)]:
   o=box('Pitched_terracotta_roof',(x,0,4.25),(5.4,7.8,.15),local[2]);o.rotation_euler.y=sign*.28
  box('Front_porch',(0,-4,.08),(10,2,.16),local[1])
  for x in [-4.5,4.5]:box('Gate_pier',(x,-5,.7),(.3,.3,1.4),plaster)
  for x in [-4+i*.4 for i in range(21)]:bar('Metal_gate',(x,-5,.2),(x,-5,1.1),.025,local[3])
  for x in [-3,3]:
   box('Louvre_window',(x,-3.55,1.7),(1.7,.06,1.4),window)
   for z in [1.2,1.5,1.8,2.1]:box('Security_grille',(x,-3.62,z),(1.8,.04,.025),local[3])
  box('Address_plaque',(-4,-3.62,1.7),(.5,.08,.35),ivory);text('12',(-4,-3.68,1.6),.22,navy)
 elif kind=='tower':
  remove_parts(['Awning'])
  for z in [2.8,5.8,8.8]:
   box('Balcony_slab',(0,-4,z),(9,1,.15),tiles)
   for x in [-4,-2,0,2,4]:bar('Balcony_rail',(x,-4.4,z),(x,-4.4,z+1),.025,local[2] if 'Brickfields' in name else steel)
   bar('Handrail',(-4,-4.4,z+1),(4,-4.4,z+1),.035,steel)
  if 'Brickfields' in name:
   for x in [-3,0,3]:box('AC_compressor',(x,-3.8,5),(1,.5,.6),ivory)
   for x in [-2.5,-1.8,-1.1]:box('Laundry',(x,-4,7),(.45,.05,.65),blue[0])
  else:
   box('Entrance_canopy',(0,-4.7,3),(6,2.5,.2),steel)
   for x in [-3,3]:box('Lobby_glazing',(x,-3.6,1.5),(2.5,.05,2.7),window)
 elif kind=='print':
  for w,z in [(9,3.9),(7,4.3),(4,4.7)]:box('Art_deco_pediment',(0,-3.45,z),(w,.4,.4),plaster)
  for x in [-4,-2,2,4]:box('Facade_flute',(x,-3.65,2),(.16,.18,2.8),ivory)
 elif kind=='office':
  for x in [-4,-2,0,2,4]:box('Office_glass_front',(x,-3.6,1.6),(1.8,.05,2.7),window)
  box('Office_canopy',(0,-4,3.3),(10,1.2,.15),steel)
 elif kind=='grocery':
  box('Glazed_shopfront',(0,-3.6,1.5),(9,.04,2.5),window)
  for x in [-3,3]:
   box('Produce_display',(x,-4.4,.4),(1.5,.7,.8),wood)
   for dx in [-.4,0,.4]:cyl('Fruit',(x+dx,-4.4,.9),.13,.15,green)
 elif kind=='clinic':
  box('Ramp',(0,-4.5,.1),(2,2,.15),tiles)
  for x in [-1,1]:bar('Access_handrail',(x,-5.3,.8),(x,-3.8,1),.03,steel)
  box('Clinic_cross_h',(-3,-3.7,2),(.8,.07,.2),green);box('Clinic_cross_v',(-3,-3.71,2),(.2,.07,.8),green)
 elif kind=='gym':
  remove_parts(['Window','Awning'])
  for x in [-3,3]:box('Gym_glass',(x,-3.62,1.6),(3.7,.06,2.5),window)
  box('Purple_portal',(0,-3.8,2.9),(3,.5,.4),purple)
  text('24/7',(3.5,-3.7,2.3),.35,ivory)
 elif kind=='badminton':
  remove_parts(['Roof_cap','Awning']);box('Sports_hall_roof',(0,0,4.4),(11,8,.3),local[2])
  for x in [-4,-2,0,2,4]:box('High_vent',(x,-3.6,2.9),(1.2,.06,.45),shutter)
 elif kind=='grill':
  remove_parts(['Facade','Roof_cap','Window','Door','Entrance','Awning'])
  box('Striped_stall_canopy',(0,0,3),(10,7,.15),local[2])
  for x in [-4.5,4.5]:
   for y in [-3,3]:bar('Stall_pole',(x,y,0),(x,y,3),.04,steel)
  box('Steel_food_cart',(0,-2,.6),(4,1,1.2),local[0])
  for x in range(-4,5,2):
   cyl('Red_lantern',(x,-3.2,2.5),.2,.35,red)
 elif kind=='jazz':
  remove_parts(['Awning']);box('Jazz_marquee',(0,-4,2.8),(6,1.3,.2),black)
  for x in [-2.5,-1.5,-.5,.5,1.5,2.5]:cyl('Marquee_bulb',(x,-4.5,2.7),.05,.08,light)
 elif kind=='books':
  for x in [-4,4]:box('Cinema_pilaster',(x,-3.7,2.2),(.45,.35,4.4),local[0])
  box('Old_cinema_marquee',(0,-4,3),(8,1.4,.3),wood)
 elif kind=='art':
  box('Gallery_glazing',(0,-3.62,1.5),(8,.06,2.6),window);framed('Original_art_panel',(-3,-3.75,1.5),1,1.5,local[2])
 elif kind=='food':
  if 'Pavilion' in name or 'Suria' in name:
   remove_parts(['Roof_cap','Awning']);box('Mall_portal',(0,-3.8,3.6),(11,1,.5),local[0])
   for x in [-4,-2,2,4]:box('Mall_glass',(x,-3.65,1.6),(1.8,.05,2.8),window)
  elif 'Banana' in name:
   for x in [-4,4]:box('Canteen_shutter',(x,-3.7,1.5),(1.3,.08,2.6),green)
  else:
   for x in [-3,3]:box('Timber_shutter',(x,-3.65,1.6),(1.6,.10,1.8),green)
   for x in [-4.5,4.5]:box('Five_footway_column',(x,-4.5,1.4),(.3,.3,2.8),plaster)

 refine_exterior_architecture(kind,name,local)

def dress_interior(kind,name,local):
 if kind=='gym':
  # Replace the placeholder arrangement: cardio left, free weights rear/right,
  # stretching front/right, and a continuous 1.4m entry aisle down the centre.
  remove_parts(['Bench','Barbell','Weight','Treadmill','Purple_feature_wall','Text','Anytime_Fitness_official_artwork'])
  box('Feature_wall',(0,3.76,1.7),(9.6,.06,2.2),gym[0]);logo((0,3.68,2.25),3.5)
  text('FREE WEIGHTS / BEBAN BEBAS',(2.7,3.66,1.3),.16,ivory)
  for y in [-1.7,1]:
   x=-3.4;box('Treadmill_base',(x,y,.14),(1.35,2,.28),gym[7]);box('Running_belt',(x,y,.3),(1.05,1.6,.025),gym[4])
   for dx in [-.5,.5]:bar('Treadmill_arm',(x+dx,y-.65,.3),(x+dx,y-.65,1.25),.035,gym[5])
   box('Treadmill_display',(x,y-.65,1.27),(1.1,.25,.25),gym[7]);box('Display_screen',(x,y-.8,1.3),(.45,.015,.14),cyan)
  for x in [1.4,3.7]:
   for z in [.35,.8]:box('Dumbbell_rack',(x,2.7,z),(1.6,.5,.1),gym[7])
   for dx in [-.5,0,.5]:
    bar('Dumbbell_handle',(x+dx-.12,2.7,.95),(x+dx+.12,2.7,.95),.03,gym[5])
    for end in [-.16,.16]:cyl('Dumbbell',(x+dx+end,2.7,.95),.1,.1,gym[15]).rotation_euler.y=math.pi/2
  box('Adjustable_bench',(2.8,.7,.5),(.65,1.6,.18),gym[6]);bar('Bench_frame',(2.8,0,.1),(2.8,1.3,.5),.06,gym[5])
  box('Stretching_mat',(2.8,-2,.025),(1,1.8,.05),gym[14])
  framed('Wall_mirror',(-4.72,.7,1.7),.05,1.8,mirror) if False else None
  box('Mirror',(-4.75,.5,1.8),(.04,4,1.8),mirror)
  for x in [-3.8,-3,-2.2]:
   box('Locker',(x,3.3,1),( .7,.7,2),gym[10]);box('Locker_handle',(x+.2,2.91,1),(.035,.04,.25),gym[5])
  box('Sanitiser_station',(-1.5,-3,.8),(.5,.45,1.6),gym[9]);bottle(-1.5,-3,1.6,ivory)
  gym_strength_detail()
  return
 if kind=='home':
  box('TV_cabinet',(0,-2.8,.4),(2.6,.5,.8),wood);box('Television',(0,-2.8,1.25),(1.7,.07,.9),black)
  box('Shoe_rack',(-3.6,-2.8,.4),(1.3,.5,.8),wood);box('Doormat',(0,-3.3,.015),(1.1,.6,.03),base_materials[13]);fan(0,.3);plant(4,2.5)
  framed('Batik_wall_art',(2.5,3.72,1.7),1.3,.9,base_materials[6])
 elif kind=='tower':
  if 'Brickfields' in name:
   box('Kitchen_counter',(-4,0,.5),(1,3,1),local[3]);box('Rice_cooker',(-4,1,1.2),(.5,.5,.35),ivory);fan(0,0)
   box('Balcony_window',(1,3.73,1.7),(3,.04,1.5),window)
  else:
   box('Panoramic_window',(1,3.73,1.6),(6,.05,2.4),window);box('Dining_table',(2,-1,.77),(2,1,.12),wood)
   for x in [1.4,2.6]:chair(x,-.1)
   box('Kitchen_island',(-3,-1,.5),(1.6,2,1),wood);plant(4,-3)
 elif kind=='grocery':
  for x in [-3,3]:
   box('Chiller',(x,-.2,1),(1.7,.8,2),steel);box('Chiller_glass',(x,-.65,1),(1.5,.025,1.7),window)
   for z in [.4,.9,1.4]:
    for dx in [-.5,0,.5]:bottle(x+dx,-.4,z,ivory)
  for x in [-3,3]:
   box('Fruit_crate',(x,1.2,.35),(1.5,.8,.7),wood)
   for dx in [-.5,0,.5]:
    for y in [1,1.4]:cyl('Dragonfruit_orange',(x+dx,y,.8),.13,.16,red if dx<0 else yellow)
  text('FRESH / SEGAR',(0,3.73,2.3),.25,green);box('Checkout_screen',(3,-2.5,1.35),(.6,.15,.4),black)
 elif kind=='clinic':
  remove_parts(['Privacy_curtain']);box('Privacy_curtain',(.6,1.9,1.65),(.06,3.2,2.3),local[2])
  box('Reception',(-2.5,-2.9,.55),(1.8,.7,1.1),wood);box('Patient_monitor',(-2.5,-2.9,1.25),(.5,.1,.35),black)
  for y in [-1.5,-.6,.3]:chair(-4,y)
  box('Handwash_sink',(4,3.3,.9),(1.1,.7,.2),ivory);bar('Tap',(4,3.3,1),(4,3.3,1.25),.03,steel)
  box('Medicine_cabinet',(3,3.5,1.9),(1.3,.5,.9),wood);box('Examination_stool',(2,-.6,.4),(.45,.45,.8),curtain)
  text('RECEPTION / KAUNTER',(-3.5,3.72,2.1),.16,navy)
 elif kind=='badminton':
  for y in [-2,-1,0,1,2]:bar('Net_vertical',(y*1.4,0,1),(y*1.4,0,1.55),.008,ivory)
  for x in [-1.5,1.5]:box('Service_line',(x,0,.02),(.04,6,.02),ivory)
  for y in [-1.9,1.9]:box('Service_line',(0,y,.02),(6,.04,.02),ivory)
  box('Spectator_bench',(-4,1,.45),(.6,4,.15),wood);box('Sports_bag',(-4,-1.5,.3),(.5,.8,.5),blue[0]);fan(-3,2);fan(3,2)
  text('COURT 1 / GELANGGANG 1',(0,3.72,2),.22,ivory)
 elif kind=='print':
  remove_parts(['Printing_press','Ink_roller'])
  for x in [-2.5,2.5]:
   box('Batik_frame',(x,0,.9),(1.3,.7,.06),wood);box('Batik_canvas',(x,0,.94),(1.1,.6,.012),local[2])
   for dx in [-.5,0,.5]:cyl('Dye_pot',(x+dx,-.3,1),.06,.12,red if dx<0 else cyan)
  for x in [-3,-1,1,3]:framed('Drying_batik',(x,3.72,1.8),1,.8,local[2])
  text('PRINT / CETAK',(0,3.72,2.2),.18,navy)
 elif kind=='office':
  box('Meeting_table',(0,2.4,.75),(3.5,1,.1),wood)
  for x in [-1.2,0,1.2]:chair(x,3.2)
  framed('Planning_board',(-3,3.72,1.8),2,1.1,ivory);plant(4,-2.8)
  for x in [-2.5,2.5]:box('Laptop',(x,-.2,.88),(.6,.4,.04),steel);bottle(x+.6,0,.85)
 elif kind=='books':
  # Pull right reading desk and chair away from the entry aisle.
  for o in current.children:
   if o.type=='MESH' and .05<o.location.x<1.9 and o.location.y<1.3:o.location.x+=1
  for x in [-3,3]:shelf(x,1.8,books)
  framed('Community_notice',(-3.5,3.72,2.3),1.2,.7,base_materials[13]);text('BOOK EXCHANGE / TUKAR BUKU',(0,3.72,2.15),.18,navy)
 elif kind=='jazz':
  for x in [-4,-3,3,4]:box('Acoustic_curtain',(x,3.72,1.6),(.8,.12,2.8),local[0])
  for x in [-2,0,2]:cyl('Cymbal',(x,2.5,1.3),.28,.025,steel)
  for y in [-2,0,2]:framed('Jazz_poster',(-4.72,y,1.7),.05,1,local[3])
  box('Bar_counter',(4,0,.6),(.8,3,1.2),wood)
 elif kind in ['park','trail']:
  remove_parts(['Walking_path'])
  for x,y,angle in [(-.5,-2,-.35),(.2,0,.4),(-.4,2,-.4)]:
   o=box('Curving_path',(x,y,.06),(1.4,2.7,.08),local[0] if kind=='park' else local[1]);o.rotation_euler.z=angle
  for x,y in [(-2.5,-2),(2.6,2.6)]:box('Park_bench',(x,y,.5),(1.8,.5,.15),wood);box('Bench_back',(x,y+.25,.85),(1.8,.08,.6),wood)
  if kind=='park':
   remove_parts(['Pond']);box('Lake_edge',(2.8,0,.02),(3,3,.12),local[1]);box('Water',(2.8,0,.1),(2.7,2.7,.04),local[2])
   for y in [-.6,0,.6]:bar('Fountain',(2.8,y,.1),(2.8,y,.8),.02,cyan)
   for x in [-3.7,-2.8]:box('Play_tower',(x,2,.65),(.6,.6,1.3),red);box('Play_roof',(x,2,1.4),(.9,.9,.15),yellow)
  else:
   for x,y in [(-4,0),(4,1),(-3.5,3),(3,-3)]:
    for a in [0,1.5,3,4.5]:
     o=box('Fern_frond',(x+.3*math.cos(a),y+.3*math.sin(a),.4),(.15,.8,.035),local[3]);o.rotation_euler.z=a
   box('Trail_waymarker',(-1.8,-2.5,.6),(.2,.2,1.2),wood);text('TRAIL / DENAI',(-1.8,-2.65,1.2),.11,ivory)
 elif kind=='art':
  for x in [-3,0,3]:framed('Original_Malaysian_abstract',(x,3.72,1.8),1.7,1.1,local[2])
  for x in [-2.5,2.5]:
   for dx in [-.6,.6]:cyl('Brush_pot',(x+dx,0,.95),.07,.18,steel);bar('Brush',(x+dx,0,.95),(x+dx+.03,0,1.2),.01,wood)
  box('Washup_station',(-4.2,2.5,.6),(1,1,1.2),ivory);plant(4,-2.5)
 elif kind in ['food','grill']:
  remove_parts(['Food_leaf'])
  if 'Banana' in name:
   for x in [-2,0,2]:
    box('Banana_leaf',(x,2.7,1.36),(.45,.38,.015),local[2]);cyl('Rice',(x,2.7,1.4),.1,.09,ivory)
   for x in [-2,2]:box('Leaf_place_setting',(x,-.5,.85),(.6,.45,.015),local[2]);cyl('Rice_mound',(x,-.5,.92),.14,.12,ivory)
   for x in [-2.5,-1.5,-.5,.5,1.5,2.5]:cyl('Curry_pot',(x,3.1,1.45),.18,.25,steel)
   fan(-2,1);fan(2,1)
  elif 'Pavilion' in name or 'Suria' in name:
   for x,label in [(-3,'NASI CAMPUR'),(0,'MEE / NOODLES'),(3,'MINUMAN / DRINKS')]:
    box('Stall_header',(x,3.6,2.15),(2.6,.3,.6),wood);text(label,(x,3.4,2.1),.14,ivory)
    box('Menu_board',(x,3.55,1.6),(1.7,.08,.5),navy);text('RM 8 / RM 12',(x,3.48,1.55),.12,ivory)
   box('Tray_return',(-4,-2.8,.6),(1.2,.7,1.2),steel);text('TRAYS / DULANG',(-4,-3.2,1.05),.11,navy)
   if 'Suria' in name:box('Park_view_window',(-4.74,0,1.7),(.04,5,2.3),window)
  elif kind=='grill':
   for x in [-2,-1,0,1,2]:bar('Satay_skewer',(x*.3,2.4,1.6),(x*.3,3,1.6),.018,wood);box('Satay',(x*.3,2.7,1.63),(.09,.25,.06),base_materials[3])
   box('Gas_cylinder',(4,2,.4),(.5,.5,.8),yellow);box('Cooler',(-4,2,.45),(1,.7,.9),red)
   for x in [-3,0,3]:cyl('Lantern',(x,2,2.5),.18,.3,red)
  elif 'Kopitiam' in name:
   remove_parts(['Table_top']);
   for x in [-2,2]:
    cyl('Round_marble_table',(x,-.5,.78),.7,.1,local[3]);cyl('Kopi_cup',(x,-.5,.94),.09,.18,local[2]);cyl('Saucer',(x,-.5,.85),.15,.02,ivory)
    box('Kaya_toast',(x+.3,-.5,.87),(.22,.18,.04),base_materials[13])
   fan(0,1);box('Kopi_boiler',(-2,2.8,1.65),(.6,.6,.6),steel)
  else:
   for x in [-2,2]:
    cyl('Noodle_bowl',(x,-.5,.95),.22,.18,local[3]);cyl('Broth',(x,-.5,1.05),.18,.015,base_materials[13]);bar('Chopsticks',(x-.2,-.6,1.08),(x+.2,-.4,1.08),.012,wood)
   box('Stockpot',(2,2.8,1.5),(.6,.6,.5),steel);box('Exhaust_hood',(2,2.9,2.4),(2,1,.3),steel)

 refine_interior_architecture(kind,name,local)

def review_layout(root,kind):
 bpy.context.view_layer.update();bounds=[];issues=[]
 zones=[(2.7,4.6,-3.8,-2.1)] if kind=='home' else [(-.7,.7,-3.8,-2.2),(-2.1,.7,-2.2,-1.65),(-2.1,-.95,-1.65,.2)] if kind=='tower' else [(-.7,.7,-3.8,-2.2),(-.7,.7,-2.2,.2)]
 prefixes=('Table_top','Service_counter','Shelf','Stock','Sofa','Bed','Wardrobe','Checkout','Reception','Chiller','Treadmill_base','Adjustable_bench','Kitchen_island','Privacy_curtain','TV_cabinet')
 inverse=root.matrix_world.inverted()
 for o in root.children_recursive:
  if o.type!='MESH' or not o.name.startswith(prefixes):continue
  corners=[inverse @ o.matrix_world @ Vector(c) for c in o.bound_box];lo=[min(p[i] for p in corners) for i in range(3)];hi=[max(p[i] for p in corners) for i in range(3)];bounds.append(dict(name=o.name,min=lo,max=hi))
  for x0,x1,y0,y1 in zones:
   if hi[2]>.1 and lo[2]<2 and lo[0]<x1-.01 and hi[0]>x0+.01 and lo[1]<y1-.01 and hi[1]>y0+.01:issues.append(o.name)
 return dict(venue=root.name,entry_aisles=zones,furniture=bounds,issues=sorted(set(issues)))

def gym_strength_detail():
 # Bench press bay at the right, with access from the centre and rear rack aisle.
 for x in [2,3.6]:
  for y in [-.1,1.5]:bar('Power_rack_upright',(x,y,0),(x,y,2.2),.045,gym[7])
  bar('Power_rack_top',(x,-.1,2.2),(x,1.5,2.2),.045,gym[7])
 bar('Pullup_bar',(2,-.1,2.2),(3.6,-.1,2.2),.035,gym[5]);bar('Olympic_bar',(1.7,1.1,1.45),(3.9,1.1,1.45),.035,gym[5])
 for x in [1.9,3.7]:cyl('Weight_plate',(x,1.1,1.45),.25,.10,gym[15]).rotation_euler.y=math.pi/2
 # Compact cable station behind the central circulation space.
 for x in [-1.6,-.4]:
  bar('Cable_tower',(x,1.5,0),(x,1.5,2.15),.055,gym[5]);bar('Cable_top',(x,1.5,2.15),(-1,1.5,2.15),.04,gym[7])
 box('Weight_stack',(-1,1.85,.5),(.45,.35,1),gym[7])
 for z in [.15,.3,.45,.6,.75,.9]:box('Stack_division',(-1,1.65,z),(.43,.025,.018),gym[5])
 for x in [-1.5,-.5]:bar('Pulley_cable',(x,1.5,2),(x,1,1.1),.01,gym[7]);bar('Cable_handle',(x-.1,1,1.1),(x+.1,1,1.1),.025,gym[5])

def atlas_material(n,image_name,cell):
 existing=bpy.data.materials.get(n)
 if existing:return existing
 m=bpy.data.materials.new(n);m.use_nodes=True;m['atlas_cell']=cell;m['tile_metres']=2.5;node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images[image_name];node.interpolation='Closest';m.node_tree.links.new(node.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color']);return m

def retarget_material(o,m):
 previous=o.data.materials[0]
 if 'atlas_cell' in previous:
  ro,co=divmod(previous['atlas_cell'],4);rn,cn=divmod(m['atlas_cell'],4)
  for uv in o.data.uv_layers.active.data:uv.uv.x+=(cn-co)/4;uv.uv.y-=(rn-ro)/4
 o.data.materials.clear();o.data.materials.append(m)

def refine_exterior_architecture(kind,name,local):
 if kind in ['gym','office','art','books','tower']:
  remove_parts(['Roof_cap'])
  if kind!='tower':
   cap=gym[3] if kind=='gym' else local[0]
   box('Flat_roof',(0,0,3.7),(10.4,7.4,.2),cap)
   for x in [-5,5]:box('Parapet',(x,0,3.95),(.2,7.4,.4),cap)
   for y in [-3.6,3.6]:box('Parapet',(0,y,3.95),(10,.2,.4),cap)
   if kind in ['gym','office']:
    for x in [-2.5,2.5]:box('Roof_AC',(x,1,4.1),(1.3,1,.6),steel)
  elif 'Brickfields' in name:
   box('Flat_concrete_roof',(0,0,11.2),(10.5,7.5,.3),ivory);box('Stair_core',(3,1.3,12),(2,2.5,1.6),local[0]);cyl('Water_tank',(-3,1,12),.65,1.5,blue[0])
  else:
   remove_parts(['Facade','Window','Balcony_slab','Balcony_rail','Handrail'])
   box('Residence_podium',(0,0,1),(10,7,2),local[0])
   for x,height in [(-2.6,14),(2.6,11.5)]:
    box('Residence_tower',(x,0,height/2),(4.3,6,height),local[0]);box('Crown',(x,0,height+.15),(4.5,6.2,.3),ivory)
    for z in [3,5,7,9,11]:
     if z>height-.5:continue
     box('Glazing_band',(x,-3.05,z),(3.7,.04,1.4),window);box('Balcony',(x,-3.5,z-.6),(4.2,1,.15),steel);bar('Balcony_handrail',(x-2,-3.9,z+.1),(x+2,-3.9,z+.1),.025,steel)
 if kind in ['park','trail']:
  bark=atlas_material('Trail_bark' if kind=='trail' else 'Park_bark','pasarseni_material_atlas_v1.png' if kind=='trail' else 'venue_material_atlas_v1.png',14 if kind=='trail' else 2)
  for o in current.children:
   if o.type=='MESH' and o.name.startswith('Trunk'):retarget_material(o,bark)

def refine_interior_architecture(kind,name,local):
 if kind=='grill':
  remove_parts(['Rear_wall','Side_wall'])
  box('Stall_menu_panel',(0,3.9,2.55),(9,.12,1.1),navy)
  for x in [-4.2,4.2]:bar('Menu_support',(x,3.9,0),(x,3.9,3.1),.04,steel)
 if kind in ['park','trail']:
  bark=atlas_material('Trail_bark' if kind=='trail' else 'Park_bark','pasarseni_material_atlas_v1.png' if kind=='trail' else 'venue_material_atlas_v1.png',14 if kind=='trail' else 2)
  for o in current.children:
   if o.type=='MESH' and o.name.startswith('Tree'):retarget_material(o,bark)
 if kind=='art':
  for o in current.children:
   if o.type=='MESH' and o.name.startswith('Canvas'):retarget_material(o,local[2])
