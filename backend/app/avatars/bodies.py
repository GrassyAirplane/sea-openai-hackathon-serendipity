"""Choose a compatible shared civilian rig without mutating a global body."""
import json
import secrets
import struct
from functools import lru_cache
from pathlib import Path
MODELS=Path(__file__).resolve().parents[3]/'asset/civilians/models'
@lru_cache(maxsize=1)
def compatible_bodies():
    choices=[]
    for path in sorted(MODELS.glob('civilian_*.glb')):
        try:
            with path.open('rb') as file:
                header=file.read(20)
                if header[:4]!=b'glTF':continue
                doc=json.loads(file.read(struct.unpack_from('<I',header,12)[0]))
            joints=[doc['nodes'][i]['name'] for i in doc['skins'][0]['joints']]
            primitives=doc['meshes'][0]['primitives']
            if len(joints)==20 and {'Head','Neck'}.issubset(joints) and len(doc.get('animations',[]))==39 and doc.get('images') and all({'POSITION','JOINTS_0','WEIGHTS_0'}.issubset(p['attributes']) and 'indices' in p for p in primitives):
                choices.append(path)
        except (OSError,ValueError,KeyError,IndexError,struct.error):continue
    return tuple(choices)
@lru_cache(maxsize=1)
def presentations():
    return {a['id']:a.get('presentation') for a in json.loads((MODELS.parent/'catalog.json').read_text(encoding='utf8'))['avatars']}
def select_body(body_id=None,gender=None):
    choices=compatible_bodies()
    if not choices:raise ValueError('No compatible character body is installed.')
    if body_id is not None:
        selected=next((path for path in choices if path.stem==body_id),None)
        if selected is None:raise ValueError('Choose a compatible character body.')
        return selected
    wanted={'man':'masculine','woman':'feminine'}.get(gender) if isinstance(gender,str) else None
    return secrets.choice([path for path in choices if presentations().get(path.stem)==wanted] or choices)
