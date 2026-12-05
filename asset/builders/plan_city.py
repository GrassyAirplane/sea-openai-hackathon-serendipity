"""Malaysia 2 layout v3: curved roads, terrain levels, shoplot rows and an elevated shuttle.

Plain Python + numpy. Writes outdoor/city-plan.json (layout, heightfield, walking graph)
and mamak/city-residents.json. World coordinates are x east, y up, z south, in metres.
"""
import json,math,re
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'outdoor'
X0,X1,Z0,Z1=-72,96,-60,60
PLAT=6.15;DECK=5.3;UPPER=4.0;KERB=.16

# ---------- curves ----------
def bez(d,step=1.0):
 toks=re.findall(r'[MCSL]|-?\d+\.?\d*',d);pts=[];i=0;cur=None;prev=None;cmd=None
 def num(k):
  nonlocal i;out=[float(toks[i+j]) for j in range(k)];i+=k;return out
 while i<len(toks):
  if toks[i] in 'MCSL':cmd=toks[i];i+=1
  if cmd=='M':cur=tuple(num(2));pts.append(cur);prev=None;cmd='L'
  elif cmd=='L':cur=tuple(num(2));pts.append(cur);prev=None
  else:
   if cmd=='C':a=num(6);c1=(a[0],a[1]);c2=(a[2],a[3]);end=(a[4],a[5])
   else:a=num(4);c1=(2*cur[0]-prev[0],2*cur[1]-prev[1]) if prev else cur;c2=(a[0],a[1]);end=(a[2],a[3])
   for k in range(1,25):
    t=k/24;u=1-t;pts.append(tuple(u**3*cur[j]+3*u*u*t*c1[j]+3*u*t*t*c2[j]+t**3*end[j] for j in range(2)))
   prev=c2;cur=end
 return resample(pts,step)
def resample(pts,step):
 pts=[tuple(p) for p in pts];dim=len(pts[0]);seg=[math.dist(a[:2] if dim==2 else a,b[:2] if dim==2 else b) for a,b in zip(pts,pts[1:])];total=sum(seg);n=max(1,round(total/step));out=[];k=0;acc=0
 for i in range(n+1):
  s=total*i/n
  while k<len(seg)-1 and acc+seg[k]<s:acc+=seg[k];k+=1
  t=0 if seg[k]==0 else min(1,(s-acc)/seg[k]);out.append(tuple(pts[k][j]+(pts[k+1][j]-pts[k][j])*t for j in range(dim)))
 return out
def normals(pts):
 out=[]
 for i in range(len(pts)):
  a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)];dx,dz=b[0]-a[0],b[1]-a[1];m=math.hypot(dx,dz) or 1;out.append((-dz/m,dx/m))
 return out
def offset(pts,d):return [(p[0]+n[0]*d,p[1]+n[1]*d) for p,n in zip(pts,normals(pts))]
def rot(v,deg):
 r=math.radians(deg);return (v[0]*math.cos(r)+v[1]*math.sin(r),-v[0]*math.sin(r)+v[1]*math.cos(r))
def front(deg):return (math.sin(math.radians(deg)),math.cos(math.radians(deg)))
def place(c,deg,lx,lz):
 x,z=rot((lx,lz),deg);return (c[0]+x,c[1]+z)

# ---------- river ----------
WEST_BANK=bez('M -8,-60 C -13,-48 -13,-38 -11,-28 S -5,-10 -7,2 S -12,22 -11,34 S -8,52 -7,60',2)
EAST_BANK=bez('M 10,-60 C 11,-50 5,-42 6,-32 S 13,-10 12,0 S 6,20 7,30 S 8,50 9,60',2)
RIVER=WEST_BANK+EAST_BANK[::-1]

# ---------- roads ----------
def road(i,name,zone,d,width=8,walk=True):return dict(id=i,name=name,zone=zone,width=width,sidewalk=walk,pts=bez(d,1))
ROADS=[
 road('telawi','Jalan Telawi','west','M -72,8 C -58,6 -50,12 -40,12 S -22,18 -19,32 S -20,50 -18,60'),
 road('sentral','Jalan Sentral','west','M -42,11.6 C -41,0 -37,-14 -29,-24 S -20,-46 -22,-60'),
 road('bukit','Lorong Bukit','west','M -35,-15 C -43,-19 -50,-25 -64,-31',4.5,False),
 road('belakang','Lorong Belakang','west','M -71,-10.5 L -43,-10.5',3.5,False),
 road('padang','Lorong Padang','west','M -50,11 C -49,22 -42,24 -39.5,30 L -39.5,58',4.5,False),
 road('bintang','Jalan Bukit Bintang','east','M 96,-6 C 80,-8 70,-2 58,2 S 46,18 43,28 S 38,48 40,60'),
 road('petaling','Jalan Petaling','east','M 20,-60 C 22,-44 26,-34 34,-26 S 52,-12 58,2'),
 road('klcc','Persiaran KLCC','east','M 70,-60 C 68,-48 64,-40 62,-30 S 60,-10 58,2'),
 road('changkat','Jalan Changkat','east','M 39.6,43.4 C 50,46 60,36 72,34 S 88,38 96,36'),
]
ROUNDABOUT=dict(centre=(58,2),radius=8.5,island=3.6)

# ---------- rail ----------
THETA=math.degrees(math.atan2(11.6,80));RD=(math.cos(math.radians(THETA)),math.sin(math.radians(THETA)));RN=(-RD[1],RD[0])
def rail(u,v=0):return (u*RD[0]+v*RN[0],u*RD[1]+v*RN[1])
UC=27;RAIL_END=36.6
PIERS=[-33,-29,-25,-21,-12.5,2.5,17.5,21,25,29,33]

# ---------- buildings ----------
def row(i,centre,deg,bays,storeys=2,veranda=False):return dict(id=i,centre=centre,rotation=deg,bays=bays,storeys=storeys,depth=10,veranda=veranda)
ROWS=[
 row('telawi-row',(-59,-3.3),0,[dict(venue='telawi-clinic',tint='mint'),dict(venue='village-grocery-aisle',tint='cream',span=2),dict(venue='mamak-original',tint='salmon',open=True)]),
 row('riverside-row',(-30.6,39),90,veranda=True,bays=[dict(venue='sentral-design-office',tint='white',storeys=3),dict(label='KEDAI KOPI',tint='salmon'),dict(label='DOBI',tint='sky'),dict(venue='banana-leaf-canteen',tint='mint'),dict(label='KEDAI RUNCIT',tint='cream',upper='anytime-fitness')]),
 row('petaling-row',(38,-7.7),135,[dict(venue='chinatown-kopitiam',tint='cream'),dict(label='KEDAI EMAS',tint='salmon'),dict(venue='petaling-book-exchange',tint='sky')]),
 row('changkat-row',(59.7,50.2),-155.4,[dict(venue='changkat-jazz-room',tint='plum'),dict(venue='wok-&-broth',tint='cream'),dict(label='KEDAI BUNGA',tint='mint')]),
]
# Standalone exteriors reuse the venue kit. footprint is the kit shell scaled.
SOLO={
 'telawi-terraces':dict(p=(-49,-37.5),r=-28.4,copies=3),
 'brickfields-flats':dict(p=(-33.5,-50),r=90),
 'bangsar-badminton-hall':dict(p=(-59,27),r=180,scale=1.35),
 'central-market-print-studio':dict(p=(18.5,-22),r=90),
 'pavilion-food-court':dict(p=(69,12.5),r=180,scale=1.25),
 'suria-food-hall':dict(p=(75,-21.5),r=0,scale=1.15),
 'klcc-residences':dict(p=(88.5,-22),r=0),
 'alor-grill-stall':dict(p=(55,26.5),r=150),
 'klcc-park':dict(p=(84,-39),r=0),
 'forest-loop-trail':dict(p=(23,38),r=0),
 'community-arts-studio':dict(p=(90.3,-53.6),r=-90),
}
FILLERS=[
 dict(kind='wakaf',p=(-67,48),r=90),dict(kind='playground',p=(-67,41),r=0),dict(kind='bus-stop',p=(-66,14.6),r=180),
 dict(kind='stalls',p=rail(-27,-4.2),r=-THETA,count=4),dict(kind='stalls',p=rail(27,-4.4),r=-THETA,count=4),
 dict(kind='pasar-malam',p=(19,15.5),r=0),dict(kind='medan-selera',p=(67,28),r=-8),
 dict(kind='kampung',p=(80,48),r=170),dict(kind='kampung',p=(88,52),r=-160),dict(kind='kampung',p=(82,56),r=185),
 dict(kind='surau',p=(92,45.5),r=180),dict(kind='jetty',p=(-10.6,10),r=90),dict(kind='jetty',p=(8,46),r=-90),
 dict(kind='padang',p=(-53.5,47.5),size=(19,17)),dict(kind='lake',p=(81,-48),size=(12,9)),dict(kind='fountain',p=(58,2)),
]

# ---------- terrain ----------
xs=np.arange(X0,X1+1);zs=np.arange(Z0,Z1+1);GX,GZ=np.meshgrid(xs,zs)
def smooth(t):t=np.clip(t,0,1);return t*t*(3-2*t)
def ellipse(c,rx,rz,deg=0):
 r=math.radians(deg);dx=GX-c[0];dz=GZ-c[1];a=dx*math.cos(r)+dz*math.sin(r);b=-dx*math.sin(r)+dz*math.cos(r);return np.sqrt((a/rx)**2+(b/rz)**2)
def seg_dist(px,pz,poly,closed=False):
 best=np.full(px.shape,1e9);n=len(poly)
 for i in range(n if closed else n-1):
  ax,az=poly[i];bx,bz=poly[(i+1)%n];dx,dz=bx-ax,bz-az;L=dx*dx+dz*dz or 1;t=np.clip(((px-ax)*dx+(pz-az)*dz)/L,0,1);best=np.minimum(best,np.hypot(px-ax-t*dx,pz-az-t*dz))
 return best
def inside(px,pz,poly):
 c=np.zeros(px.shape,bool);n=len(poly)
 for i in range(n):
  ax,az=poly[i];bx,bz=poly[(i+1)%n]
  if az==bz:continue
  c^=((az>pz)!=(bz>pz))&(px<(bx-ax)*(pz-az)/(bz-az)+ax)
 return c
H=np.zeros(GX.shape)
H+=3.0*smooth((1-ellipse((-52,-37),19,17,20))/.42)
H+=5.0*smooth((1-ellipse((23,38),10,17))/.75)
H+=1.5*smooth((1-ellipse((60,51),15,9.5,-24.6))/.4)
pod=np.maximum(np.maximum(67.5-GX,GX-95),np.maximum(-30-GZ,GZ+13));H+=1.5*smooth(-pod/1.6)
lake=ellipse((81,-48),6,4.5);H-=.9*smooth((1-lake)/.35)
RIVER_SD=seg_dist(GX,GZ,RIVER,True)*np.where(inside(GX,GZ,RIVER),-1,1)
def apply_river(h):
 h=np.where(RIVER_SD<6.5,-1.2+(h+1.2)*smooth((RIVER_SD-4.5)/2),h);return np.where(RIVER_SD<=0,-1.2-1.2*smooth(-RIVER_SD/.8),h)
def sample(h,x,z):
 fx=min(max(x-X0,0),X1-X0-1e-6);fz=min(max(z-Z0,0),Z1-Z0-1e-6);i=int(fx);j=int(fz);a=fx-i;b=fz-j
 return float(h[j,i]*(1-a)*(1-b)+h[j,i+1]*a*(1-b)+h[j+1,i]*(1-a)*b+h[j+1,i+1]*a*b)
H=apply_river(H)
# Roads ramp along their length and are level across; the ground is cut or filled to meet them.
for r in ROADS:
 raw=np.array([sample(H,x,z) for x,z in r['pts']]);k=9;pad=np.pad(raw,k,mode='edge');r['y']=[float(v) for v in np.convolve(pad,np.ones(2*k+1)/(2*k+1),'valid')]
def flatten(h,pts,ys,half,fade):
 pts=np.array(pts);d=np.full(GX.shape,1e9);target=np.zeros(GX.shape)
 for (x,z),y in zip(pts,ys):
  dd=np.hypot(GX-x,GZ-z);m=dd<d;d=np.where(m,dd,d);target=np.where(m,y,target)
 w=smooth(1-(d-half)/fade);return h*(1-w)+target*w
for r in ROADS:H=flatten(H,r['pts'][::2],r['y'][::2],r['width']/2+(2.2 if r['sidewalk'] else .6),3)
def rect_pts(c,deg,w,d,step=2):return [place(c,deg,x,z) for x in np.arange(-w/2,w/2+.01,step) for z in np.arange(-d/2,d/2+.01,step)]
PADS=[]
for r in ROWS:
 n=sum(b.get('span',1) for b in r['bays']);y=sample(H,*r['centre']);r['y']=round(max(y,0),2);PADS.append((rect_pts(r['centre'],r['rotation'],n*6,12),r['y']))
for k,s in SOLO.items():
 if k in('klcc-park','forest-loop-trail'):s['y']=round(sample(H,*s['p']),2);continue
 sc=s.get('scale',1);w=10.6*sc*s.get('copies',1);s['y']=round(sample(H,*s['p']),2);PADS.append((rect_pts(s['p'],s['r'],w,9.4*sc),s['y']))
for f in FILLERS:
 if f['kind'] in('kampung','surau','medan-selera','wakaf'):PADS.append((rect_pts(f['p'],f['r'],8,7),sample(H,*f['p'])))
for pts,y in PADS:H=flatten(H,pts,[y]*len(pts),1.2,2.5)
for u in (-UC,UC):H=flatten(H,[rail(u+du,dv) for du in range(-9,14,2) for dv in (-5,-2,1,4,7)],[0]*60,1.5,2.5)
H=np.round(apply_river(H),3)
def ground(x,z):return sample(H,x,z)
for r in ROADS:r['y']=[round(ground(x,z),3) for x,z in r['pts']]
# surface class per 1 m cell: 0 grass, 1 bed, 2 quay concrete, 3 podium tiles, 4 plaza pavers
CX=GX[:-1,:-1]+.5;CZ=GZ[:-1,:-1]+.5;sd=(RIVER_SD[:-1,:-1]+RIVER_SD[1:,1:]+RIVER_SD[:-1,1:]+RIVER_SD[1:,:-1])/4;SURF=np.zeros(CX.shape,int)
SURF[(sd<4.6)]=2;SURF[sd<=.3]=1;SURF[np.sqrt(((CX-81)/6)**2+((CZ+48)/4.5)**2)<.92]=1
SURF[(CX>68)&(CX<94.5)&(CZ>-29.5)&(CZ<-13.5)]=3
LU=CX*RD[0]+CZ*RD[1];LV=CX*RN[0]+CZ*RN[1]
for u in(-UC,UC):SURF[(np.abs(LU-u-1.5)<11)&(LV>-7)&(LV<8.5)&(sd>4.6)]=4

# ---------- walking graph ----------
nodes=[];edges=set();crossings=[]
def node(p,zone=None,y=None,kind='walk'):
 x,z=p[0],p[1];yy=ground(x,z)+KERB if y is None else y;nodes.append(dict(id=f'n{len(nodes)}',zone=zone or ('west' if x<0 else 'east'),p=[round(x,2),round(yy,2),round(z,2)],kind=kind));return len(nodes)-1
def link(a,b):
 if a!=b:edges.add((min(a,b),max(a,b)))
def chain(pts,ys=None,kind='walk',step=5):
 ids=[];last=None
 for i,p in enumerate(pts):
  if i in(0,len(pts)-1) or last is None or math.dist(p[:2],last)>=step:ids.append(node(p,y=None if ys is None else ys[i],kind=kind));last=p[:2]
 for a,b in zip(ids,ids[1:]):link(a,b)
 return ids
def nearest(p,zone,kinds=('walk',),skip=()):
 best=None;d=1e9
 for i,n in enumerate(nodes):
  if n['zone']==zone and n['kind'] in kinds and i not in skip:
   k=math.hypot(n['p'][0]-p[0],n['p'][2]-p[1])
   if k<d:d=k;best=i
 return best,d
road_arrays={r['id']:np.array(r['pts']) for r in ROADS}
def road_clear(p,own,margin=.4):
 for r in ROADS:
  if r['id']==own:continue
  if np.min(np.hypot(road_arrays[r['id']][:,0]-p[0],road_arrays[r['id']][:,1]-p[1]))<r['width']/2+margin:return False
 return math.dist(p,ROUNDABOUT['centre'])>ROUNDABOUT['radius']+.4
sidewalks=[];ends=[]
for r in ROADS:
 if not r['sidewalk']:
  ids=chain([p for p in r['pts'] if road_clear(p,r['id'],-1) and X0+1<p[0]<X1-1 and Z0+1<p[1]<Z1-1],kind='walk',step=6);ends+=[ids[0],ids[-1]];r['lane_nodes']=ids;continue
 for side in(-1,1):
  line=offset(r['pts'],side*(r['width']/2+.9));run=[]
  for i,p in enumerate(line+[None]):
   ok=p is not None and road_clear(p,r['id']) and X0+.5<p[0]<X1-.5 and Z0+.5<p[1]<Z1-.5
   if ok:run.append((i,p))
   elif run:
    if len(run)>3:
     sidewalks.append(dict(road=r['id'],side=side,pts=[q for _,q in run]));ids=chain([q for _,q in run],step=5);ends+=[ids[0],ids[-1]];sidewalks[-1]['nodes']=ids
    run=[]
# ring footway round the bulatan
ring=[(ROUNDABOUT['centre'][0]+math.cos(a)*(ROUNDABOUT['radius']+.9),ROUNDABOUT['centre'][1]+math.sin(a)*(ROUNDABOUT['radius']+.9)) for a in np.linspace(0,2*math.pi,49)[:-1]]
ring_ok=[all(np.min(np.hypot(road_arrays[r['id']][:,0]-p[0],road_arrays[r['id']][:,1]-p[1]))>r['width']/2+.4 for r in ROADS if r['sidewalk']) for p in ring]
ring_runs=[];run=[]
start=ring_ok.index(False)
for k in range(len(ring)+1):
 i=(start+k)%len(ring)
 if ring_ok[i] and k<len(ring):run.append(ring[i])
 elif run:
  if len(run)>1:ids=chain(run,step=3);ends+=[ids[0],ids[-1]];ring_runs.append(run)
  run=[]
# corners and crossings: chain ends meet nearby ends
for a in ends:
 for b in ends:
  if a<b and nodes[a]['zone']==nodes[b]['zone']:
   d=math.dist(nodes[a]['p'][::2],nodes[b]['p'][::2])
   if d<13.5 and abs(nodes[a]['p'][1]-nodes[b]['p'][1])<1:
    link(a,b)
    if d>4.5:crossings.append([nodes[a]['p'],nodes[b]['p']])
# mid-block zebra crossings
for r in ROADS:
 if not r['sidewalk']:continue
 sides=[s for s in sidewalks if s['road']==r['id']]
 for i in range(14,len(r['pts'])-14,30):
  p=r['pts'][i]
  if not road_clear(p,r['id'],6):continue
  pair=[]
  for side in(-1,1):
   q=offset(r['pts'],side*(r['width']/2+.9))[i];best=None;d=6
   for s in sides:
    if s['side']!=side:continue
    for n in s['nodes']:
     k=math.dist(nodes[n]['p'][::2],q)
     if k<d:d=k;best=n
   pair.append(best)
  if None not in pair:link(*pair);crossings.append([nodes[pair[0]]['p'],nodes[pair[1]]['p']])
def attach(i,zone=None,skip=(),limit=40):
 j,d=nearest(nodes[i]['p'][::2],zone or nodes[i]['zone'],skip=set(skip)|{i})
 if j is None or d>limit:raise SystemExit(f'cannot attach node {i} {nodes[i]["p"]}')
 link(i,j);return j

# ground paths: pedestrian streets, stairs up hills, promenades
PATHS=[]
def path(i,name,pts,width=3,kind='ped',attach_ends=(True,True),step=4):
 pts=resample(pts,1);ids=chain(pts,step=step);PATHS.append(dict(id=i,name=name,kind=kind,width=width,pts=[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in pts]))
 own=set(ids)
 if attach_ends[0]:attach(ids[0],skip=own)
 if attach_ends[1]:attach(ids[-1],skip=own)
 return ids
kasturi=path('kasturi','Kasturi Walk',bez('M 39,11.5 L 32,10.5 C 29,8 27,2 26,-4 S 25,-18 28,-27'),3.2)
alor=path('alor','Jalan Alor',bez('M 53,13 C 58,19 62,22 70,22 S 76,26 78,33'),4)
tangga=path('tangga-bukit','Tangga Bukit',[(-58,-27.5),(-58,-12.5)],2,'steps')
denai=path('denai','Denai Hutan',bez('M 30,24 C 27,25 25,29 23.5,35'),1.6,'trail',(True,False))
loop=resample(bez('M 23.5,35 C 20,32 18,40 19,46 S 26,50 27,43 S 26,36 23.5,35'),1);loop_ids=chain(loop,step=4);link(loop_ids[0],loop_ids[-1]);link(denai[-1],loop_ids[0]);PATHS.append(dict(id='forest-loop',name='Forest loop',kind='trail',width=1.4,pts=[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in loop]))
park=resample(bez('M 77,-36 C 76,-46 78,-55 85,-55 S 93,-46 91,-38 S 80,-34 77,-36'),1);park_ids=chain(park,step=5);link(park_ids[0],park_ids[-1]);attach(park_ids[0],skip=set(park_ids));PATHS.append(dict(id='park-loop',name='Laluan Taman',kind='ped',width=1.8,pts=[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in park]))
for name,bank,side,steps in(('west',WEST_BANK,-1,[(-36,-15.2),(10,-15),(44,-14.6)]),('east',EAST_BANK,1,[(-40,13),(-8,16.2),(22,12.6),(52,14)])):
 line=[p for p in offset(bank,-side*2.3) if Z0+2<p[1]<Z1-2];ids=chain(resample(line,1),step=5);PATHS.append(dict(id='promenade-'+name,name='Tebing Sungai',kind='promenade',width=2.6,pts=[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in resample(line,1)]))
 for z,x in steps:
  j,_=nearest((x,z),name,skip=());k=min(ids,key=lambda n:math.dist(nodes[n]['p'][::2],(x,z)));a=nodes[k]['p'];target=(a[0]+side*5.5,a[2]);top=node(target);link(k,top);attach(top,skip=set(ids)|{top});PATHS.append(dict(id=f'steps-{name}-{z}',name='Tangga sungai',kind='steps',width=2.4,pts=[[a[0],round(ground(a[0],a[2]),3),a[2]],[round(target[0],2),round(ground(*target),3),round(target[1],2)]]))

# stations: platform on the +v side of the rail, stair along the rear, jejantas from the ends
stops=[];DECKS=[];STAIRS=[]
def deck(i,name,pts,width=2.4,roof=True):
 pts=resample(pts,1);ids=chain([p[:2] for p in pts],[p[2] for p in pts],kind='deck',step=4);DECKS.append(dict(id=i,name=name,width=width,roof=roof,pts=[[round(v,2) for v in (p[0],p[2],p[1])] for p in pts]));return ids
def stair(i,top,foot,width=1.8):
 a=node(top[:2],y=top[2],kind='deck');b=node(foot[:2]);link(a,b);STAIRS.append(dict(id=i,width=width,top=[round(top[0],2),round(top[2],2),round(top[1],2)],foot=[round(foot[0],2),round(ground(*foot[:2])+KERB,2),round(foot[1],2)]));return a,b
for zone,name,uc in(('west','West Quay / Jeti Barat',-UC),('east','East Quay / Jeti Timur',UC)):
 gate=node(rail(uc,3.4),zone,PLAT,'deck');west_end=node(rail(uc-6.3,3.0),zone,PLAT,'deck');east_end=node(rail(uc+6.3,3.0),zone,PLAT,'deck');landing=node(rail(uc+2.1,5.3),zone,PLAT,'deck')
 link(gate,west_end);link(gate,east_end);link(gate,landing)
 top,foot=stair(zone+'-station-stair',(*rail(uc+3,5.3),PLAT),rail(uc+12,5.3));link(landing,top)
 e=nodes[gate]['p'];stops.append(dict(id=zone,name=name,zone=zone,u=uc,x=round(rail(uc)[0],2),position=[round(rail(uc,3)[0],2),PLAT,round(rail(uc,3)[1],2)],entry=e,rampFoot=e,rampTop=e,gate=gate,west_end=west_end,east_end=east_end,foot=foot))
W,E=stops
plaza=path('plaza-west','Laman Stesen',[tuple(nodes[W['foot']]['p'][::2]),(-22,7),(-31,9.5)],2.6,attach_ends=(False,True));link(plaza[0],W['foot'])
link(E['foot'],kasturi[0]);attach(E['foot'],skip={E['foot']})
# west jejantas 1: platform end, over Jalan Sentral, down beside the Telawi row
a=rail(-UC-7.5,3.0);ids=deck('jejantas-telawi','Jejantas Telawi',[(*a,PLAT),(-37.5,-1.6,PLAT),(-45.2,.7,UPPER),(-46.4,.7,UPPER)]);link(ids[0],W['west_end'])
t,f=stair('telawi-stair',(-46.4,-.6,UPPER),(-46.4,-8.2));link(ids[-1],t);attach(f,skip={f})
# west jejantas 2: platform rear, over Jalan Telawi, onto the riverside row veranda (gym upstairs)
a=rail(-UC-3,4.4);ids=deck('jejantas-sungai','Jejantas Sungai',[(*a,PLAT),(-30.6,6,PLAT),(-27.6,20.5,4.3),(-26.6,23.4,UPPER)]);link(ids[0],W['gate'])
veranda=chain([(-26.6,z) for z in range(24,55,5)],[UPPER]*7,kind='deck');link(ids[-1],veranda[0])
t,f=stair('riverside-stair',(-28.6,23.1,UPPER),(-36,23.1));link(ids[-1],t);attach(f,skip={f})
# east covered walkway: platform end, over Jalan Bukit Bintang, down onto Jalan Alor
a=rail(UC+7.5,3.0);ids=deck('walkway-bintang','Laluan Bukit Bintang',[(*a,PLAT),(44,9.6,PLAT),(55,11.2,PLAT),(58.5,11.6,PLAT)]);link(ids[0],E['east_end'])
t,f=stair('alor-stair',(58.5,12.6,PLAT),(58.5,20.4));link(ids[-1],t);attach(f,skip={f})
# KLCC link: stair by the Pavilion, over the road, ramp onto the podium
t,f=stair('pavilion-stair',(78.5,4.2,5.6),(78.5,11.5));ids=deck('walkway-klcc','Laluan KLCC',[(78.5,4.2,5.6),(78.8,-9.5,5.6),(79,-13.2,ground(79,-13.2)+KERB+2.2),(79,-17,ground(79,-17)+KERB)]);link(ids[0],t);attach(f,skip={f})
nodes[ids[-1]]['kind']='walk';attach(ids[-1],skip=set(ids))

# ---------- venues ----------
catalog=json.loads((ROOT/'venues/catalog.json').read_text());canonical=['terraces','flats','market','pavilion','suria','grocer','office','kopi','alor','park','clinic','mamak','books','music','pool','court','gym','trail','noodles','studio']
venues=[]
by_id={v['id']:dict(v,kyleId=canonical[i]) for i,v in enumerate(catalog)}
by_id['mamak-original']=dict(id='mamak-original',name='Lepak Mamak',malay='Kedai mamak',district='Bangsar',kind='food',kyleId='mamak-original',interior=None,exterior=None)
def add_venue(v,p,deg,y,footprint,entry,entry_y=None,**extra):
 ex,ez=entry;ey=ground(ex,ez)+KERB if entry_y is None else entry_y
 v.update(zone='west' if p[0]<0 else 'east',position=[round(p[0],2),round(y,2),round(p[1],2)],rotation=round(deg,1),footprint=footprint,entry=[round(ex,2),round(ey,2),round(ez,2)],**extra);venues.append(v)
 n=node(entry,v['zone'],ey,'deck' if entry_y else 'walk');v['_node']=n
for r in ROWS:
 n=sum(b.get('span',1) for b in r['bays']);k=0
 for b in r['bays']:
  span=b.get('span',1);lx=-n*3+k*6+span*3;k+=span;b['centre']=[round(v,2) for v in place(r['centre'],r['rotation'],lx,0)];b['span']=span
  for key in('venue','upper'):
   if b.get(key) and by_id[b[key]].get('exterior'):by_id[b[key]]['exterior']='exteriors/v3/'+b[key]+'.glb'
  if b.get('venue'):add_venue(by_id[b['venue']],b['centre'],r['rotation'],r['y'],[span*6,10],place(r['centre'],r['rotation'],lx,5.9),housing='row',row=r['id'])
  if b.get('upper'):add_venue(by_id[b['upper']],b['centre'],r['rotation'],r['y']+UPPER,[span*6,10],place(r['centre'],r['rotation'],lx,4),UPPER+r['y'],housing='row-upper',row=r['id'])
for k,s in SOLO.items():
 sc=s.get('scale',1);v=by_id[k];out=front(s['r']);park=v['kind'] in('park','trail')
 add_venue(v,s['p'],s['r'],s['y'],[round(10.6*sc*s.get('copies',1),1),round(9.4*sc,1)],(s['p'][0]+out[0]*(1 if park else 5.6*sc),s['p'][1]+out[1]*(1 if park else 5.6*sc)),housing='solo',scale=sc,copies=s.get('copies',1))
order={v['id']:i for i,v in enumerate(catalog)};venues.sort(key=lambda v:order.get(v['id'],99))
for v in venues:
 n=v.pop('_node')
 if v['housing']=='row-upper':link(n,min(veranda,key=lambda i:math.dist(nodes[i]['p'],nodes[n]['p'])))
 elif v['id']=='forest-loop-trail':link(n,loop_ids[0])
 elif v['id']=='klcc-park':link(n,min(park_ids,key=lambda i:math.dist(nodes[i]['p'],nodes[n]['p'])))
 else:attach(n,skip={n})

# ---------- connectivity: one component per bank ----------
def components(zone):
 ids=[i for i,n in enumerate(nodes) if n['zone']==zone];adj={i:[] for i in ids}
 for a,b in edges:
  if nodes[a]['zone']!=nodes[b]['zone']:raise SystemExit(f'edge crosses the river: {nodes[a]["p"]} {nodes[b]["p"]}')
  if a in adj:adj[a].append(b);adj[b].append(a)
 seen={};out=[]
 for i in ids:
  if i in seen:continue
  comp=[];stack=[i];seen[i]=1
  while stack:
   u=stack.pop();comp.append(u)
   for w in adj[u]:
    if w not in seen:seen[w]=1;stack.append(w)
  out.append(comp)
 return sorted(out,key=len,reverse=True)
for zone in('west','east'):
 while True:
  comps=components(zone)
  if len(comps)==1:break
  main=[i for i in comps[0] if nodes[i]['kind']=='walk'];best=None
  for i in comps[1]:
   if nodes[i]['kind']!='walk':continue
   for j in main:
    d=math.dist(nodes[i]['p'],nodes[j]['p'])
    if best is None or d<best[0]:best=(d,i,j)
  if best is None or best[0]>30:raise SystemExit(f'{zone}: unreachable walking component of {len(comps[1])} nodes near {nodes[comps[1][0]]["p"]}')
  link(best[1],best[2]);print('joined',zone,round(best[0],1),nodes[best[1]]['p'],nodes[best[2]]['p'])
for a,b in edges:
 assert nodes[a]['zone']==nodes[b]['zone']
 for t in np.linspace(0,1,9):
  p=[nodes[a]['p'][k]+(nodes[b]['p'][k]-nodes[a]['p'][k])*t for k in range(3)]
  assert sample(RIVER_SD,p[0],p[2])>0,('walking edge enters the river',nodes[a]['p'],nodes[b]['p'])

# ---------- street furniture ----------
def blocked(p,r=1.5):
 x,z=p
 if not(X0+2<x<X1-2 and Z0+2<z<Z1-2) or sample(RIVER_SD,x,z)<7:return True
 for rd in ROADS:
  if np.min(np.hypot(road_arrays[rd['id']][:,0]-x,road_arrays[rd['id']][:,1]-z))<rd['width']/2+(2.2 if rd['sidewalk'] else .6)+r:return True
 if math.dist(p,ROUNDABOUT['centre'])<ROUNDABOUT['radius']+2.4+r:return True
 for rw in ROWS:
  n=sum(b['span'] for b in rw['bays']);lx,lz=rot((x-rw['centre'][0],z-rw['centre'][1]),-rw['rotation'])
  if abs(lx)<n*3+r+1 and -5-r-2<lz<5+r+1.5:return True
 for v in venues:
  if v['housing']!='solo':continue
  lx,lz=rot((x-v['position'][0],z-v['position'][2]),-v['rotation']);park=v['kind'] in('park','trail')
  if abs(lx)<v['footprint'][0]/2+r+(0 if park else .6) and abs(lz)<v['footprint'][1]/2+r+(0 if park else 2):return True
 for f in FILLERS:
  size=f.get('size',(9,8))
  if abs(x-f['p'][0])<size[0]/2+r and abs(z-f['p'][1])<size[1]/2+r:return True
 for pth in PATHS:
  if min(math.hypot(q[0]-x,q[2]-z) for q in pth['pts'][::2])<pth['width']/2+r:return True
 for d in DECKS:
  if min(math.hypot(q[0]-x,q[2]-z) for q in d['pts'][::2])<1.6+r:return True
 for s in STAIRS:
  if min(math.hypot(s['top'][0]+(s['foot'][0]-s['top'][0])*t-x,s['top'][2]+(s['foot'][2]-s['top'][2])*t-z) for t in(0,.25,.5,.75,1))<1.4+r:return True
 lu=x*RD[0]+z*RD[1];lv=x*RN[0]+z*RN[1]
 return abs(lu)<RAIL_END+2 and -3-r<lv<8+r
rng=np.random.default_rng(42);trees=[];lamps=[]
for r in ROADS:
 if not r['sidewalk']:continue
 for side in(-1,1):
  outer=offset(r['pts'],side*(r['width']/2+3.6));inner=offset(r['pts'],side*(r['width']/2+.45));nrm=normals(r['pts'])
  for i in range(6,len(r['pts'])-4,11):
   if not blocked(outer[i],.9):trees.append(dict(p=outer[i],kind='rain' if (i//11)%3 else 'palm',s=round(float(rng.uniform(.85,1.2)),2)))
  for i in range(8+(11 if side>0 else 0),len(r['pts'])-4,22):
   if road_clear(inner[i],r['id'],2.5) and X0+1<inner[i][0]<X1-1 and Z0+1<inner[i][1]<Z1-1:lamps.append(dict(p=inner[i],r=round(math.degrees(math.atan2(-nrm[i][0]*side,-nrm[i][1]*side)),1)))
def scatter(c,rx,rz,n,kinds,gap=2.6):
 tries=0;made=0
 while made<n and tries<n*40:
  tries+=1;a=rng.uniform(0,2*math.pi);d=math.sqrt(rng.uniform(0,1));p=(c[0]+math.cos(a)*d*rx,c[1]+math.sin(a)*d*rz)
  if blocked(p,1) or any(math.dist(p,t['p'])<gap for t in trees):continue
  trees.append(dict(p=p,kind=kinds[made%len(kinds)],s=round(float(rng.uniform(.8,1.35)),2)));made+=1
scatter((23,39),8.5,15.5,46,['forest','forest','rain'],2.2);scatter((-56,-45),13,6,14,['rain','forest']);scatter((-62,-22),7,5,6,['rain','palm']);scatter((85,-45),9.5,11.5,18,['rain','palm','forest'])
scatter((46,-44),16,12,14,['rain','forest']);scatter((86,16),8,8,9,['rain','palm']);scatter((84,52),10,7,8,['palm','rain']);scatter((-56,36),14,4,6,['rain']);scatter((48,34),6,5,5,['palm']);scatter((-64,-50),6,6,5,['forest'])
for side,bank in((-1,WEST_BANK),(1,EAST_BANK)):
 line=resample(offset(bank,-side*5.4),1)
 for i in range(5,len(line)-4,9):
  p=line[i]
  if Z0+3<p[1]<Z1-3 and abs(p[0]*RD[0]+p[1]*RD[1])<60 and not(abs(p[0]*RN[0]+p[1]*RN[1])<5) and not any(math.hypot(q[0]-p[0],q[2]-p[1])<2.5 for pth in PATHS if pth['kind']=='steps' for q in pth['pts']):trees.append(dict(p=p,kind='palm' if (i//9)%2 else 'rain',s=round(float(rng.uniform(.8,1.1)),2)))
for t in trees:t['p']=[round(t['p'][0],2),round(ground(*t['p']),2),round(t['p'][1],2)]
for l in lamps:l['p']=[round(l['p'][0],2),round(ground(*l['p'])+KERB,2),round(l['p'][1],2)]

# ---------- write ----------
def pts3(r):return [[round(x,2),y,round(z,2)] for (x,z),y in zip(r['pts'],r['y'])]
plan=dict(name='Malaysia 2',revision=3,units='metres',bounds=[[X0,-3,Z0],[X1,26,Z1]],
 river=dict(xMin=-13,xMax=13,polygon=[[round(x,2),round(z,2)] for x,z in RIVER],waterY=-1.55),
 terrain=dict(x0=X0,z0=Z0,step=1,cols=len(xs),rows=len(zs),heights=[round(float(v),2) for v in H.ravel()],surface=[int(v) for v in SURF.ravel()]),
 roads=[dict(id=r['id'],name=r['name'],zone=r['zone'],width=r['width'],sidewalk=r['sidewalk'],points=pts3(r)) for r in ROADS],
 roundabout=dict(centre=list(ROUNDABOUT['centre']),radius=ROUNDABOUT['radius'],island=ROUNDABOUT['island'],ring=[[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in run] for run in ring_runs]),
 sidewalks=[dict(road=s['road'],points=[[round(x,2),round(ground(x,z),3),round(z,2)] for x,z in s['pts']]) for s in sidewalks],
 crossings=crossings,paths=PATHS,decks=DECKS,stairs=STAIRS,
 rows=[dict(id=r['id'],centre=list(r['centre']),y=r['y'],rotation=r['rotation'],storeys=r['storeys'],veranda=r['veranda'],bays=r['bays']) for r in ROWS],
 fillers=[dict(f,p=[round(f['p'][0],2),round(ground(*f['p']),2),round(f['p'][1],2)],r=round(f.get('r',0),2)) for f in FILLERS],
 trees=trees,lamps=lamps,venues=venues,
 stops=[{k:v for k,v in s.items() if k not in('gate','west_end','east_end','foot')} for s in stops],
 walkGraph=dict(nodes=[dict(id=n['id'],zone=n['zone'],p=n['p']) for n in nodes],edges=[[nodes[a]['id'],nodes[b]['id']] for a,b in sorted(edges)]),
 rail=dict(y=PLAT,deckY=DECK,z=0,angle=round(THETA,4),direction=[round(RD[0],6),round(RD[1],6)],end=RAIL_END,piers=PIERS,platform=dict(length=15,front=1.6,rear=4.4),travelSeconds=20,dwellSeconds=14),
 levels=dict(promenade=-1.2,street=0,podium=1.5,hill=3,forest=5,upperFloor=UPPER,walkway=PLAT),
 rule='Walking graphs are disconnected across the river. Only the shuttle transports residents between banks.',
 references='Kyle KLCity venue IDs and synthetic fixture roster; original fictional layout.')
(OUT/'city-plan.json').write_text(json.dumps(plan,separators=(',',':')),encoding='utf-8')
# Only synthetic display identity fields, no profile/consent data.
repo=Path(__file__).resolve().parents[2];npcs=json.loads((repo/'kyle/backend/data/fixtures/npcs.json').read_text());avatars=['civilian_02','civilian_05','civilian_08','civilian_12','civilian_14','civilian_18'];roster=[dict(id=p['id'],name=p['name'],avatarId=avatars[i%6]) for i,p in enumerate(npcs) if not p.get('is_real_user',False)]
(ROOT/'mamak/city-residents.json').write_text(json.dumps(roster,indent=2),encoding='utf-8');print('CITY_PLAN',len(venues),len(nodes),len(edges),len(roster),len(trees),len(lamps))
