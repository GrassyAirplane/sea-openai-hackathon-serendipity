import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'outdoor';venues=json.loads((ROOT/'venues/catalog.json').read_text());xs=[-52,-28,28,52,76];ys=[40,20,-20,-40]
canonical=['terraces','flats','market','pavilion','suria','grocer','office','kopi','alor','park','clinic','mamak','books','music','pool','court','gym','trail','noodles','studio']
for i,v in enumerate(venues):
 row,col=divmod(i,5);x,y=xs[col],ys[row];v.update(kyleId=canonical[i],zone='west' if col<2 else 'east',position=[x,0,-y],entry=[x,.16,-y+4.7],footprint=[12,10],rotation=0)
venues.append(dict(id='mamak-original',name='Lepak Mamak',malay='Kedai mamak',district='Bangsar',kind='food',kyleId='mamak-original',zone='west',position=[-52,0,-1],entry=[-52,.16,4.7],footprint=[7,6],interior=None,exterior=None))
roads_y=[-50,-30,-10,10,30,50];walk_y=[y+5.3 for y in roads_y];walk_x={'west':[-58.7,-45.3,-34.7,-21.3,-10.7],'east':[10.7,21.3,34.7,45.3,58.7,69.3,82.7,93.3]};nodes=[];edges=[]
for zone,xx in walk_x.items():
 ids={}
 for ix,x in enumerate(xx):
  for iy,y in enumerate(walk_y):
   ident=f'{zone}-{ix}-{iy}';ids[ix,iy]=ident;nodes.append(dict(id=ident,zone=zone,p=[x,.16,-y]))
 for ix in range(len(xx)):
  for iy in range(len(walk_y)):
   if ix+1<len(xx):edges.append([ids[ix,iy],ids[ix+1,iy]])
   if iy+1<len(walk_y):edges.append([ids[ix,iy],ids[ix,iy+1]])
stops=[dict(id=zone,name=name,zone=zone,x=x,position=[x,.85,2.8],entry=[x-6.5,.16,4.7],rampFoot=[x-6.5,0,3.6],rampTop=[x-2.5,.85,3.6]) for zone,name,x in [('west','West Quay / Jeti Barat',-28),('east','East Quay / Jeti Timur',28)]]
plan=dict(name='Malaysia 2',revision=2,units='metres',bounds=[[-72,-2,-60],[96,15,60]],river=dict(xMin=-9.5,xMax=9.5),venues=venues,stops=stops,walkGraph=dict(nodes=nodes,edges=edges),rail=dict(y=.85,z=0,travelSeconds=18,dwellSeconds=14),rule='Walking graphs are disconnected across the river. Only the shuttle transports residents between banks.',references='Kyle KLCity venue IDs and synthetic fixture roster; original fictional layout.')
(OUT/'city-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
# Only synthetic display identity fields, no profile/consent data.
repo=Path(__file__).resolve().parents[2];npcs=json.loads((repo/'kyle/backend/data/fixtures/npcs.json').read_text());avatars=['civilian_02','civilian_05','civilian_08','civilian_12','civilian_14','civilian_18'];roster=[dict(id=p['id'],name=p['name'],avatarId=avatars[i%6]) for i,p in enumerate(npcs) if not p.get('is_real_user',False)]
(ROOT/'mamak/city-residents.json').write_text(json.dumps(roster,indent=2),encoding='utf-8');print('CITY_PLAN',len(venues),len(nodes),len(edges),len(roster))
