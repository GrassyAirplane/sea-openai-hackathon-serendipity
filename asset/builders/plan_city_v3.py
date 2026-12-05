"""Compact neighbourhoods around pedestrian streets; coordinates in metres."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
path=ROOT/'outdoor/city-plan.json'
plan=json.loads(path.read_text())
# Blender x, y, elevation. Closely spaced bays share a five-foot-way.
placements={
 'terraces':(-54,40,2.4),'flats':(-31,40,2.4),
 'grocer':(-56,20,0),'clinic':(-43,20,0),'gym':(-30,20,0),
 'office':(-28,-31,.6),'mamak':(-41,-31,.6),'court':(-56,-10,0),
 'mamak-original':(-42,-10,0),
 'market':(24,23,0),'kopi':(37,23,0),'books':(50,23,0),
 'pavilion':(39,-18,0),'alor':(24,-18,0),'music':(53,-35,1.4),
 'noodles':(40,-35,1.4),'suria':(75,-25,1.4),'pool':(76,-43,1.4),
 'park':(76,30,0),'trail':(27,43,2.4),'studio':(52,43,2.4)}
for v in plan['venues']:
 x,y,h=placements[v['kyleId']];v['position']=[x,h,-y];v['entry']=[x,h+.18,-y+6.2]
 v['upperStorey']=v['kyleId'] in ['grocer','clinic','gym','mamak','office','market','kopi','books','music','noodles']
nodes=[];edges=[]
def node(ident,zone,x,y,h=.18):
 nodes.append(dict(id=ident,zone=zone,p=[x,h,-y]));return ident
def link(a,b):edges.append([a,b])
for zone,inner,outer,rows in [('west',-16,-61,[(-45,.78),(-37.2,.78),(-20,.18),(-16.2,.18),(7,.18),(13.8,.18),(30,1.38),(33.8,2.58),(51,2.58)]),('east',15,83.5,[(-51,1.58),(-41.2,1.58),(-31.2,1.58),(-24.2,.18),(-9,.18),(8,.18),(16.8,.18),(33,1.38),(36.8,2.58),(52,2.58)])]:
 # Inner and outer lanes form loops; row fronts branch from them.
 prev=None
 for i,(y,h) in enumerate(rows):
  a=node(f'{zone}-inner-{i}',zone,inner,y,h);b=node(f'{zone}-outer-{i}',zone,outer,y,h)
  link(a,b)
  if prev:link(prev[0],a);link(prev[1],b)
  prev=(a,b)
 for v in [v for v in plan['venues'] if v['zone']==zone]:
  x,h,z=v['entry'];y=-z;i=min(range(len(rows)),key=lambda i:abs(rows[i][0]-y))
  ident=node('entry-'+v['id'],zone,x,y,h)
  # Insert entrance in the row instead of a diagonal across another shop.
  a=f'{zone}-inner-{i}';b=f'{zone}-outer-{i}'
  link(a,ident);link(ident,b)
 s=next(s for s in plan['stops'] if s['zone']==zone)
 ident=node('stop-'+zone,zone,s['entry'][0],-s['entry'][2],s['entry'][1]);link(ident,f'{zone}-inner-4')
# Replace overlapping row shortcuts with ordered, consecutive links.
for zone in ['west','east']:
 rows=[n for n in nodes if n['zone']==zone and '-inner-' in n['id']]
 for row in rows:
  i=row['id'].rsplit('-',1)[1];outer=f'{zone}-outer-{i}'
  entries=[n for n in nodes if n['zone']==zone and n['id'].startswith('entry-') and min(rows,key=lambda r:abs(r['p'][2]-n['p'][2]))['id']==row['id']]
  ids={row['id'],outer,*[n['id'] for n in entries]}
  edges[:]=[e for e in edges if not (e[0] in ids and e[1] in ids)]
  ordered=sorted([n for n in nodes if n['id'] in ids],key=lambda n:n['p'][0])
  for a,b in zip(ordered,ordered[1:]):link(a['id'],b['id'])
plan['roads']=[[[-62,-55],[-68,-40],[-69,-18],[-69,8],[-69,30],[-69,51]],[[18,-61],[40,-61],[65,-61],[99,-57],[97,-31],[97,-4],[97,22],[97,47]]]
plan.update(revision=3,buildId='v3-roads2-20261205',bounds=[[-80,-2,-70],[108,15,70]],walkGraph=dict(nodes=nodes,edges=edges),layout='Kaki lima market rows, terraced neighbourhoods, riverside promenades and two independent station precincts.')
path.write_text(json.dumps(plan,indent=2))
print('V3_PLAN',len(nodes),len(edges),len(plan['venues']))
