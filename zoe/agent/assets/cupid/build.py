"""Build the Cupid orb GLB with an embedded, two-column texture atlas."""
from pathlib import Path
import json
import math
import struct

ROOT = Path(__file__).parent
buffer = bytearray()
views, accessors, meshes, nodes = [], [], [], []

def view(data, target=None):
    buffer.extend(bytes((-len(buffer)) % 4))
    entry = dict(buffer=0, byteOffset=len(buffer), byteLength=len(data))
    if target:
        entry['target'] = target
    views.append(entry)
    buffer.extend(data)
    return len(views) - 1

def attribute(values, index=False):
    width = len(values[0]) if not index else 1
    flat = values if index else [n for row in values for n in row]
    signed = 'H' if index else 'f'
    data = struct.pack('<' + signed * len(flat), *flat)
    entry = dict(bufferView=view(data, 34963 if index else 34962),
                 componentType=5123 if index else 5126, count=len(values),
                 type={1:'SCALAR', 2:'VEC2', 3:'VEC3'}[width])
    if not index and width == 3:
        entry.update(min=[min(c) for c in zip(*values)], max=[max(c) for c in zip(*values)])
    accessors.append(entry)
    return len(accessors) - 1

def surface(name, material, point, translation=None, rings=20, slices=28, reverse=False):
    vertices, uv, triangles = [], [], []
    for i in range(rings+1):
        for j in range(slices+1):
            u, v = j/slices, i/rings
            vertices.append(point(u,v))
            lo, hi = (.515,.985) if material == 1 else (.015,.485)
            tex_u = (1 + math.cos(u * math.tau)) / 2 if material == 1 else u
            uv.append((lo+(hi-lo)*tex_u,v))
    span = slices+1
    accumulated = [[0,0,0] for _ in vertices]
    for i in range(rings):
        for j in range(slices):
            a = i*span+j
            for tri in [(a,a+span,a+1),(a+1,a+span,a+span+1)]:
                if reverse:
                    tri = tri[::-1]
                p,q,r = (vertices[k] for k in tri)
                ab,ac = ([b-a for a,b in zip(p,other)] for other in (q,r))
                cross = [ab[(k+1)%3]*ac[(k+2)%3]-ab[(k+2)%3]*ac[(k+1)%3] for k in range(3)]
                triangles.extend(tri)
                for k in tri:
                    for axis in range(3):
                        accumulated[k][axis] += cross[axis]
    for i in range(1,rings):
        a,b = i*span,(i+1)*span-1
        averaged = [x+y for x,y in zip(accumulated[a],accumulated[b])]
        accumulated[a] = accumulated[b] = averaged
    for i in (0,rings):
        group = accumulated[i*span:(i+1)*span]
        normal = [sum(axis) for axis in zip(*group)]
        for j in range(span):
            accumulated[i*span+j] = normal
    normals = [tuple(x/(math.hypot(*n) or 1) for x in n) for n in accumulated]
    meshes.append(dict(name=name, primitives=[dict(
        material=material, indices=attribute(triangles,True),
        attributes=dict(POSITION=attribute(vertices),NORMAL=attribute(normals),TEXCOORD_0=attribute(uv)))]))
    entry = dict(name=name, mesh=len(meshes)-1)
    if translation:
        entry['translation'] = translation
    nodes.append(entry)
    return len(nodes)-1

def ellipsoid(name, radii, position, material, resolution=24):
    def point(u,v):
        az, el = u*math.tau, v*math.pi
        return (radii[0]*math.sin(el)*math.cos(az),radii[1]*math.cos(el),
                radii[2]*math.sin(el)*math.sin(az))
    return surface(name,material,point,position,resolution,resolution,reverse=True)

ellipsoid('Orb', (1,1,1),(0,0,0),0,48)
for side in (-1,1):
    ellipsoid('EyeL' if side < 0 else 'EyeR',(.043,.078,.035),(side*.16,.015,.987),2)

def heart(u,v):
    a = u*math.tau
    x = 16*math.sin(a)**3
    y = 13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a)
    ring = math.sin(v*math.pi)
    return (.007*x*ring,.0065*y*ring,.018*math.cos(v*math.pi))

surface('HeartMouth',3,heart,(0,-.249,.974),12,40,reverse=True)
# The handedness of the feather frame stays constant when mirroring the wings.
for sign, label in ((-1,'L'),(1,'R')):
    inner, outer = [], []
    elbow = (sign*.91, .83, -.08)
    # Primaries sweep out from the raised wrist. Secondaries hang from the inner arc.
    for layer, count in enumerate((10, 11, 13)):
        for i in range(count):
            f = i/(count-1)
            if layer == 0:
                start = (1.12-.54*f, 1.08-.62*f, -.15)
                tip = (2.96-1.16*f, 1.76-2.02*f, -.02)
                width = .19-.029*f
            elif layer == 1:
                start = (.17+.99*f, .32+.64*f, -.02)
                tip = (.26+1.96*f, -.76+.84*f, .10)
                width = .14+.035*f
            else:
                start = (.12+1.41*f, .35+.78*f, .09)
                tip = (.30+1.63*f, -.23+.93*f, .23)
                width = .116+.019*f
            rx, ry = sign*(tip[0]-start[0]), tip[1]-start[1]
            length = math.hypot(rx,ry)
            sx, sy, sz = sign*start[0], start[1], start[2]
            if layer == 0:
                sx, sy, sz = sx-elbow[0], sy-elbow[1], sz-elbow[2]
            def feather(u,v):
                az = u*math.tau
                shape = math.sin(math.pi*v)**.48 * (1-.34*v)
                edge = math.cos(az)*width*shape
                sweep = math.sin(math.pi*v)*(.12 if layer == 0 else .07)
                return (sx+rx*v+ry*(edge+sweep)/length,
                        sy+ry*v-rx*(edge+sweep)/length,
                        sz+.047*math.sin(az)*shape+(tip[2]-start[2])*v)
            node = surface(f'Feather{label}{layer}{i}',1,feather,rings=16,slices=14)
            (outer if layer == 0 else inner).append(node)
    inner.append(ellipsoid('WingRoot'+label,(.36,.24,.15),(sign*.16,.16,.01),1))
    nodes.append(dict(name='Wrist'+label,translation=elbow,children=outer))
    inner.append(len(nodes)-1)
    nodes.append(dict(name='Wing'+label,translation=[sign*.73,-.04,-.19],children=inner))

materials = []
def material(name,color,metal,rough,texture=False,emission=None):
    pbr = dict(baseColorFactor=color,metallicFactor=metal,roughnessFactor=rough)
    if texture:
        pbr['baseColorTexture'] = dict(index=0)
    item = dict(name=name,pbrMetallicRoughness=pbr)
    if emission:
        item['emissiveFactor'] = emission
    materials.append(item)

atlas = ROOT/'cupid-textures.jpg'
material('Brushed silver',[.93,.95,.99,1],.91,.29,atlas.exists())
material('Pearl white feathers',[.98,.975,1,1],.01,.63,atlas.exists())
material('Obsidian eyes',[.045,.038,.055,1],.05,.32)
material('Pearl heart',[1,.83,.76,1],.05,.37,emission=[.29,.17,.13])
# Keep the face and wing pivots independently addressable for avatar animation.
children = {child for node in nodes for child in node.get('children',[])}
doc = dict(asset=dict(version='2.0',generator='Serendipity Cupid builder'),
           scene=0,scenes=[dict(nodes=[i for i in range(len(nodes)) if i not in children])],
           nodes=nodes,meshes=meshes,materials=materials,bufferViews=views,accessors=accessors)
if atlas.exists():
    doc.update(images=[dict(bufferView=view(atlas.read_bytes()),mimeType='image/jpeg')],
               textures=[dict(source=0)])
buffer.extend(bytes((-len(buffer))%4))
doc['buffers'] = [dict(byteLength=len(buffer))]
header = json.dumps(doc,separators=(',',':')).encode()
header += b' '*((-len(header))%4)
out = struct.pack('<4sII',b'glTF',2,28+len(header)+len(buffer))
out += struct.pack('<I4s',len(header),b'JSON')+header
out += struct.pack('<I4s',len(buffer),b'BIN\0')+buffer
(ROOT/'cupid.glb').write_bytes(out)
