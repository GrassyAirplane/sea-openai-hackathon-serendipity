"""Bake the ten fictional portrait tiles onto animated civilian rigs. No API calls."""
import json
import sys
from pathlib import Path
import mediapipe as mp
import numpy as np
from PIL import Image
from mediapipe.tasks.python import BaseOptions, vision
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from app.avatars.mesh import write_mesh
from app.avatars.bodies import select_body

def main():
    profiles = json.loads((ROOT / 'asset/mamak/fake-agents.json').read_text(encoding='utf8'))
    output = ROOT / 'frontend/public/characters/matches'
    output.mkdir(parents=True, exist_ok=True)
    options = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(ROOT / 'backend/.data/avatar-models/face_landmarker.task')), num_faces=2)
    with vision.FaceLandmarker.create_from_options(options) as detector:
        for profile in profiles:
            portrait = profile['portrait']
            atlas = Image.open(ROOT / 'asset/mamak' / portrait['url']).convert('RGB')
            cols, rows, index = portrait['columns'], portrait['rows'], portrait['index']
            w, h = atlas.width // cols, atlas.height // rows
            x, y = index % cols * w, index // cols * h
            rgb = np.array(atlas.crop((x, y, x + w, y + h)))
            result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
            if len(result.face_landmarks) != 1:
                raise ValueError(f"Expected one face for {profile['id']}")
            points = np.array([(p.x*w,p.y*h,p.z*w) for p in result.face_landmarks[0]])
            write_mesh(rgb, points, output / (profile['id'] + '.glb'), body_path=select_body(profile['avatarId']))
            print(profile['id'], 'baked', flush=True)

if __name__ == '__main__':
    main()
