"""Generate a Blender-importable photo avatar locally from an interview clip."""

import argparse
import json
import math
import struct
from pathlib import Path

import cv2
import numpy as np

TEMPLATE = Path(__file__).resolve().parents[3] / "asset/civilians/models/photo_03.glb"


def single_face(frame, detector):
    height, width = frame.shape[:2]
    scale = min(1.0, 960 / max(width, height))
    small = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    detector.setInputSize((small.shape[1], small.shape[0]))
    _, faces = detector.detect(small)
    if faces is None or len(faces) != 1:
        return None
    face = faces[0]
    landmarks = face[4:14].reshape(5, 2) / scale
    left, right, nose, mouth_l, mouth_r = landmarks
    span = right[0] - left[0]
    if (
        span < 28
        or not left[0] < nose[0] < right[0]
        or (mouth_l[1] + mouth_r[1]) / 2 <= nose[1]
    ):
        return None
    x, y, w, h = np.round(face[:4] / scale).astype(int)
    crop = frame[max(0, y) : min(height, y + h), max(0, x) : min(width, x + w)]
    if not crop.size:
        return None
    gray = cv2.cvtColor(cv2.resize(crop, (120, 120)), cv2.COLOR_BGR2GRAY)
    sharpness = cv2.Laplacian(gray, cv2.CV_32F).var()
    frontality = 1 - 2 * abs(nose[0] - (left[0] + right[0]) / 2) / span
    return float(face[-1]) * span * (0.2 + frontality) * math.log1p(
        sharpness
    ), landmarks


def best_frame(video, detector, at_seconds=None):
    capture = cv2.VideoCapture(str(video))
    best = None
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        if not capture.isOpened():
            raise ValueError("Could not decode this recording.")
        if not math.isfinite(fps) or fps <= 0:
            fps = 30
        count = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        if at_seconds is not None:
            if at_seconds < 0 or (0 < count < 1e8 and at_seconds >= count / fps):
                raise ValueError("Selected time is outside the clip.")
            indices = [round(at_seconds * fps)]
        elif 0 < count < 1e8:
            indices = np.unique(
                np.linspace(0, int(count) - 1, min(16, int(count)), dtype=int)
            )
        else:
            indices = []

        def consider(index, frame):
            nonlocal best
            found = single_face(frame, detector)
            if found and (best is None or found[0] > best[0]):
                best = (found[0], frame, found[1], index / fps)

        for index in indices:
            capture.set(cv2.CAP_PROP_POS_FRAMES, int(index))
            ok, frame = capture.read()
            if ok:
                consider(index, frame)
        # MediaRecorder WebM often has no duration or seek table.
        if best is None and at_seconds is None:
            capture.release()
            capture = cv2.VideoCapture(str(video))
            step = max(1, min(100, round(fps * 2)))
            for i in range(step * 32):
                if not capture.grab():
                    break
                if i % step == 0:
                    ok, frame = capture.retrieve()
                    if ok:
                        consider(i, frame)
    finally:
        capture.release()
    if best is None:
        raise ValueError("No clear single face found. Choose a well-lit front view.")
    return best[1:]


def face_texture(frame, landmarks):
    # The photo_03 UV layout uses the left 384 pixels for the front of the head.
    # Fit eyes and mouth to their locations on the template's original texture.
    left, right, _, mouth_l, mouth_r = landmarks
    anchors = np.float32([left, right, (mouth_l + mouth_r) / 2])
    target = np.float32([[110, 245], [275, 241], [189, 413]])
    transform = cv2.getAffineTransform(anchors, target)
    front = cv2.warpAffine(
        frame, transform, (384, 512), borderMode=cv2.BORDER_REPLICATE
    )
    cheek = np.median(front[295:325, 255:285], axis=(0, 1))
    atlas = np.full((512, 512, 3), cheek, dtype=np.uint8)
    # Taper the crop towards the side of the head to keep background off the UV seam.
    y, x = np.ogrid[:512, :384]
    edge = ((x - 191) / 193) ** 2 + ((y - 265) / 273) ** 2
    alpha = np.clip((1.12 - edge) / 0.22, 0, 1)[..., None]
    atlas[:, :384] = alpha * front + (1 - alpha) * cheek
    ok, png = cv2.imencode(".png", atlas)
    if not ok:
        raise ValueError("Could not encode face texture.")
    return png.tobytes()


def textured_glb(png):
    source = TEMPLATE.read_bytes()
    json_length = struct.unpack_from("<I", source, 12)[0]
    doc = json.loads(source[20 : 20 + json_length])
    payload = source[28 + json_length :][: doc["buffers"][0]["byteLength"]]
    face_image = next(i for i in doc["images"] if i["name"] == "photo_03_face")
    face_view = doc["bufferViews"][face_image["bufferView"]]
    start = face_view["byteOffset"]
    old_end = start + face_view["byteLength"]
    # Make the replacement an equal modulo-four length so subsequent views stay aligned.
    padding = (face_view["byteLength"] - len(png)) % 4
    binary = payload[:start] + png + bytes(padding) + payload[old_end:]
    delta = len(binary) - len(payload)
    for view in doc["bufferViews"]:
        if view.get("byteOffset", 0) >= old_end:
            view["byteOffset"] += delta
    face_view["byteLength"] = len(png)
    doc["buffers"][0]["byteLength"] = len(binary)
    binary += bytes(-len(binary) % 4)
    metadata = json.dumps(doc, separators=(",", ":")).encode()
    metadata += b" " * (-len(metadata) % 4)
    return (
        struct.pack(
            "<4sIIII",
            b"glTF",
            2,
            28 + len(metadata) + len(binary),
            len(metadata),
            0x4E4F534A,
        )
        + metadata
        + struct.pack("<I4s", len(binary), b"BIN\0")
        + binary
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path, help="New .glb file to create")
    parser.add_argument(
        "--detector", type=Path, required=True, help="OpenCV YuNet 2023mar ONNX model"
    )
    parser.add_argument(
        "--at", type=float, help="Use a specific time in seconds instead of scanning"
    )
    args = parser.parse_args()
    if args.output.suffix.lower() != ".glb" or args.output.exists():
        parser.error("Choose a new .glb output path.")
    detector = cv2.FaceDetectorYN.create(str(args.detector), "", (320, 320), 0.85)
    frame, landmarks, seconds = best_frame(args.video, detector, args.at)
    avatar = textured_glb(face_texture(frame, landmarks))
    with args.output.open("xb") as dest:
        dest.write(avatar)
    print(f"{args.output.name} created using the frame at {seconds:.2f}s")


if __name__ == "__main__":
    main()
