"""Keep plaster tint factors explicit across Blender glTF exporter versions."""
import json,struct
from pathlib import Path
p=Path(__file__).resolve().parent.parent/'outdoor/Malaysia2_World.glb'
raw=p.read_bytes();length,kind=struct.unpack_from('<II',raw,12)
data=json.loads(raw[20:20+length])
colors={'Butter':[.88,.69,.39,1],'Jade':[.4,.67,.58,1],'Blush':[.83,.52,.43,1],'Blue':[.46,.64,.72,1]}
for m in data['materials']:
 if m['name'].startswith('Shoplot_plaster_'):
  m.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=colors[m['name'].split('_')[-1]]
body=json.dumps(data,separators=(',',':')).encode();body+=b' '*((-len(body))%4)
tail=raw[20+length:];total=20+len(body)+len(tail)
p.write_bytes(struct.pack('<III',0x46546c67,2,total)+struct.pack('<II',len(body),kind)+body+tail)
print('V3_PLASTER_TINTS',len(colors))
