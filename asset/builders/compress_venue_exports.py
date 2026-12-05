import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;OUT=ROOT/'venues';files=[*sorted((OUT/'interiors').glob('*.glb')),*sorted((OUT/'exteriors').glob('*.glb')),OUT/'Malaysia2_Exteriors.glb'];report=[]
for path in files:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path));before=path.stat().st_size;tmp=path.with_name(path.stem+'.optimized.glb')
 bpy.ops.export_scene.gltf(filepath=str(tmp),export_format='GLB',export_animations=False,export_image_format='WEBP',export_image_quality=85,export_image_webp_fallback=False)
 tmp.replace(path);report.append(dict(file=str(path.relative_to(OUT)),before_bytes=before,after_bytes=path.stat().st_size));print('COMPRESSED',path.name,before,path.stat().st_size,flush=True)
(OUT/'compression_report.json').write_text(json.dumps(report,indent=2));print('COMPRESSION_COMPLETE',flush=True)
