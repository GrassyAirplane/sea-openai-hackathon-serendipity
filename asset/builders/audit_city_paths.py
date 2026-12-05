"""Check the physical plan for unintended road/pedestrian corridor overlaps."""
import json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
out=ROOT/'outdoor';plan=json.loads((out/'city-plan-built.json').read_text())
nodes={n['id']:n for n in plan['walkGraph']['nodes']}
def point_distance(p,a,b):
 d=[b[i]-a[i] for i in range(2)];length=sum(x*x for x in d)
 t=max(0,min(1,sum((p[i]-a[i])*d[i] for i in range(2))/length)) if length else 0
 return math.dist(p,[a[i]+t*d[i] for i in range(2)])
def orient(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def segment_distance(a,b,c,d):
 if orient(a,b,c)*orient(a,b,d)<0 and orient(c,d,a)*orient(c,d,b)<0:return 0
 return min(point_distance(a,c,d),point_distance(b,c,d),point_distance(c,a,b),point_distance(d,a,b))
overlaps=[];minimum=math.inf
for a,b in plan['walkGraph']['edges']:
 p,q=nodes[a]['p'],nodes[b]['p'];u=[p[0],-p[2]];v=[q[0],-q[2]]
 for road in plan['roads']:
  for c,d in zip(road,road[1:]):
   clearance=segment_distance(u,v,c,d)-3.2-.85;minimum=min(minimum,clearance)
   if clearance<0:overlaps.append(dict(path=[a,b],road=[c,d],overlap_metres=-clearance))
report=dict(build=plan['buildId'],road_width_m=6.4,path_width_m=1.7,unintended_road_path_overlaps=overlaps,minimum_corridor_clearance_m=round(minimum,3),road_join='continuous mitred ribbons',path_road_height_m=[.175,.015],benches=34)
(out/'road-path-audit.json').write_text(json.dumps(report,indent=2))
assert not overlaps,overlaps
print('PASS: road/path corridor audit',report['minimum_corridor_clearance_m'],'m minimum separation; no overlaps')
