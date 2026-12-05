"""Continuous mitred roads and pavements; no overlapping rectangle joins."""
road_image=bpy.data.images.load(str(OUT/'pixel_asphalt_v2.png'));road_image.pack()
pixel_asphalt=bpy.data.materials.new('Pixel_asphalt_v2');pixel_asphalt.use_nodes=True
nt=pixel_asphalt.node_tree;tex=nt.nodes.new('ShaderNodeTexImage');tex.image=road_image;tex.interpolation='Closest';tex.extension='REPEAT'
bs=nt.nodes.get('Principled BSDF');nt.links.new(tex.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=1

def offset_points(points,offset):
 result=[]
 tangents=[Vector((b[0]-a[0],b[1]-a[1])).normalized() for a,b in zip(points,points[1:])]
 for i,p in enumerate(points):
  before=tangents[max(0,i-1)];after=tangents[min(i,len(tangents)-1)]
  n1=Vector((-before.y,before.x));n2=Vector((-after.y,after.x));bisector=(n1+n2).normalized()
  miter=offset/max(.5,bisector.dot(n2));result.append(Vector(p)+bisector*miter)
 return result

def ribbon(name,points,offset,width,top,depth,material):
 left=offset_points(points,offset+width/2);right=offset_points(points,offset-width/2)
 verts=[];faces=[];face_uv=[];distance=0
 for i,(a,b) in enumerate(zip(points,points[1:])):
  length=math.dist(a,b);pieces=max(1,math.ceil(length/2))
  for k in range(pieces):
   t0=k/pieces;t1=(k+1)/pieces
   corners=[left[i].lerp(left[i+1],t0),right[i].lerp(right[i+1],t0),right[i].lerp(right[i+1],t1),left[i].lerp(left[i+1],t1)]
   index=len(verts);verts.extend([(p.x,p.y,top) for p in corners]);faces.append(tuple(range(index,index+4)))
   if 'atlas_cell' in material:
    u0=0;u1=length/pieces/material['tile_metres'];v=width/material['tile_metres']
   else:u0=(distance+length*t0)/3;u1=(distance+length*t1)/3;v=width/3
   face_uv.append([(u0,v),(u0,0),(u1,0),(u1,v)])
  distance+=length
 # Solid edges make curb heights readable from a low camera.
 for edge in [left,right]:
  for a,b in zip(edge,edge[1:]):
   index=len(verts);verts.extend([(a.x,a.y,top),(b.x,b.y,top),(b.x,b.y,top-depth),(a.x,a.y,top-depth)])
   faces.append(tuple(range(index,index+4)));face_uv.append([(0,0),(1,0),(1,.1),(0,.1)])
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();uv=mesh.uv_layers.new()
 for polygon,coords in zip(mesh.polygons,face_uv):
  for li,value in zip(polygon.loop_indices,coords):uv.data[li].uv=value
 o=bpy.data.objects.new(name,mesh);scene.collection.objects.link(o);finish(o,material)
 return o

roads=plan['roads']
for points in roads:
 ribbon('Neighbourhood_road',points,0,6.4,.015,.08,pixel_asphalt)
 for side in [-1,1]:
  ribbon('Roadside_footway',points,side*4.1,1.4,.16,.18,paver)
  ribbon('Road_kerb',points,side*3.3,.3,.18,.22,kerb)
 for a,b in zip(points,points[1:]):
  dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
  for k in range(int(length/4)):
   t=(k+.5)*4/length;x=a[0]+dx*t;y=a[1]+dy*t
   segment('Lane_mark',(x-dx/length*.65,y-dy/length*.65),(x+dx/length*.65,y+dy/length*.65),.10,.032,road_yellow,.008)
