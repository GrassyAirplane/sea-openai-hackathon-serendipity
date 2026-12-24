"""Create one avatar in a private job directory."""

import base64
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision
from PIL import Image, ImageOps

from .face import best_frame, single_face
from .mesh import write_mesh
from .bodies import select_body

BACKEND = Path(__file__).resolve().parents[2]
MODELS = BACKEND / ".data/avatar-models"
PROMPT = (
    "Produce a single straight-on modeling reference of this same person for a realistic game avatar. "
    "One centered upright head, full hair visible, ears where visible, jaw and a little neck. "
    "Square composition with 12% clearance above the hair. Use a perfectly flat chroma-green background. "
    "Keep face shape, hairstyle, facial hair, glasses, natural skin color and asymmetry. Lips gently closed. "
    "Use even diffuse lighting, no labels, grids, other views, accessories added, or beauty retouching."
)


def config():
    from dotenv import dotenv_values

    env = {**dotenv_values(BACKEND / ".env", interpolate=False), **os.environ}
    key = env.get("OPENAI_API_KEY")
    if not key:
        raise ValueError("Configure OPENAI_API_KEY in Kyle’s backend environment.")
    detector = Path(env.get("AVATAR_YUNET") or MODELS / "yunet.onnx")
    landmarker = Path(env.get("AVATAR_LANDMARKER") or MODELS / "face_landmarker.task")
    blender = shutil.which(env.get("BLENDER_BIN") or "blender")
    if not detector.is_file() or not landmarker.is_file() or not blender:
        raise ValueError(
            "Install the avatar face models and configure BLENDER_BIN on Kyle’s backend."
        )
    return (
        detector,
        landmarker,
        blender,
        key,
        env.get("AVATAR_IMAGE_MODEL") or "gpt-image-2.6-flare",
    )


def portrait(path, media, detector):
    if media.startswith("video/"):
        frame, landmarks, seconds = best_frame(path, detector)
    else:
        with Image.open(path) as im:
            if im.format not in {"JPEG", "PNG"} or im.width * im.height > 16_000_000:
                raise ValueError("Choose a JPEG or PNG portrait up to 16 megapixels.")
            im = ImageOps.exif_transpose(im)
            im.thumbnail((1800, 1800))
            frame = cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2BGR)
        detected = single_face(frame, detector)
        if not detected:
            raise ValueError("Choose a clear photo with one front-facing person.")
        _, landmarks = detected
        seconds = None
    left, right = landmarks[:2]
    center = (left + right) / 2
    span = np.linalg.norm(right - left)
    x, y = center
    region = frame[
        max(0, int(y - 1.8 * span)) : int(y + 2.3 * span),
        max(0, int(x - 1.85 * span)) : int(x + 1.85 * span),
    ]
    crop = Image.fromarray(cv2.cvtColor(region, cv2.COLOR_BGR2RGB))
    crop.thumbnail((1024, 1024))
    buf = io.BytesIO()
    crop.save(buf, format="JPEG", quality=92)
    return buf.getvalue(), seconds


def edit_reference(crop, key, model):
    from openai import APIError, OpenAI

    try:
        with OpenAI(
            api_key=key,
            base_url="https://api.openai.com/v1",
            timeout=180,
            max_retries=0,
        ) as client:
            result = client.images.edit(
                model=model,
                image=("portrait.jpg", crop, "image/jpeg"),
                prompt=PROMPT,
                size="1024x1024",
                quality="medium",
                background="opaque",
                n=1,
            )
    except APIError as exc:
        code = getattr(exc, "status_code", None)
        raise ValueError(
            f"OpenAI image editing failed ({code or 'connection error'}). Check the image model and API account."
        ) from None
    if not result.data or not result.data[0].b64_json:
        raise ValueError("OpenAI returned an empty modeling reference.")
    return base64.b64decode(result.data[0].b64_json, validate=True)


def build(folder, media, settings, reference_editor=edit_reference):
    yunet, task, blender, key, model = settings
    state_file = folder / "status.json"
    body_id = json.loads(state_file.read_text(encoding="utf8")).get("bodyId") if state_file.is_file() else None
    body = select_body(body_id)
    source = folder / "upload"
    detector = cv2.FaceDetectorYN.create(str(yunet), "", (320, 320), 0.85)
    try:
        crop, seconds = portrait(source, media, detector)
    finally:
        source.unlink(missing_ok=True)
    edited = reference_editor(crop, key, model)
    with Image.open(io.BytesIO(edited)) as decoded:
        image = decoded.convert("RGB")
        image.thumbnail((768, 768))
        image.save(folder / "reference.png")
        rgb = np.array(image)
    options = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(task)), num_faces=2
    )
    with vision.FaceLandmarker.create_from_options(options) as detector:
        result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if len(result.face_landmarks) != 1:
        raise ValueError("The modeling reference did not yield a single usable face.")
    h, w = rgb.shape[:2]
    points = np.array([(p.x * w, p.y * h, p.z * w) for p in result.face_landmarks[0]])
    write_mesh(rgb, points, folder / "avatar.glb", body_path=body)
    subprocess.run(
        [
            blender,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).with_name("render.py")),
            "--",
            str(folder),
        ],
        check=True,
        timeout=180,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return {"frame_seconds": seconds, "image_model": model, "bodyId": body.stem}
