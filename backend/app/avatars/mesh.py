"""Fit a portrait to the animated Worldbox civilian using a cylindrical UV surface."""

import io
import json
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d
from scipy.spatial import cKDTree

BODY = Path(__file__).resolve().parents[3] / "asset/civilians/models/civilian_03.glb"
OVAL = [
    10,
    338,
    297,
    332,
    284,
    251,
    389,
    356,
    454,
    323,
    361,
    288,
    397,
    365,
    379,
    378,
    400,
    377,
    152,
    148,
    176,
    149,
    150,
    136,
    172,
    58,
    132,
    93,
    234,
    127,
    162,
    21,
    54,
    103,
    67,
    109,
]


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def grid(rows, cols):
    return np.meshgrid(np.linspace(0, 1, cols), np.linspace(0, 1, rows))


def sample(image, x, y):
    x, y = np.broadcast_arrays(x, y)
    return cv2.remap(
        image,
        x.astype("float32"),
        y.astype("float32"),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REPLICATE,
    )


def write_mesh(reference, landmarks, output, body_path=None):
    """reference is RGB; landmark coordinates and depth use its pixel scale."""
    lm = landmarks[:468]
    h, w = reference.shape[:2]
    oval = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(oval, cv2.convexHull(np.int32(lm[OVAL, :2])), 1)
    face = oval.astype(bool)
    red, green, blue = reference.astype("int16").transpose(2, 0, 1)
    backdrop = (green > red + 45) & (green > blue + 40)
    forehead = int(lm[10, 1])
    chin = int(lm[152, 1])
    eye = int(lm[33, 1])
    cx = int(lm[1, 0])
    if chin - forehead < 50 or not 0 <= forehead < eye < chin < h:
        raise ValueError(
            "The modeling reference needs a larger, upright front-facing head."
        )
    face_height = chin - forehead
    top = max(1, forehead - int(face_height * 0.32))
    # References made in earlier sessions have a neutral studio backdrop.
    if backdrop.mean() < 0.12:
        corners = np.concatenate(
            (reference[:12, :24].reshape(-1, 3), reference[:12, -24:].reshape(-1, 3))
        )
        background = np.median(corners, axis=0)
        backdrop = np.max(np.abs(reference.astype(float) - background), axis=2) < 24
    subject = None
    if backdrop.mean() > 0.12:
        _, labels = cv2.connectedComponents((~backdrop).astype("uint8"))
        label = labels[eye, cx]
        if label:
            subject = labels == label
            upper_rows = np.flatnonzero(subject[:eye, cx])
            if upper_rows.size:
                top = max(1, int(upper_rows.min()) + 1)
            oval[top:eye] |= subject[top:eye].astype("uint8")
            for row in range(eye, chin):
                outer = np.flatnonzero(subject[row])
                inner = np.flatnonzero(oval[row])
                if not len(outer) or not len(inner):
                    continue
                influence = 1 - ease((row - eye) / (0.65 * (chin - eye)))
                lo = round(inner[0] + (outer[0] - inner[0]) * influence)
                hi = round(inner[-1] + (outer[-1] - inner[-1]) * influence)
                oval[row, lo : hi + 1] = 1
            nearest = distance_transform_edt(
                ~subject, return_distances=False, return_indices=True
            )
            reference = reference[tuple(nearest)]
            # Strands blend with the green backdrop; neutralise that spill but keep eye colour.
            spill = np.minimum(reference[..., 1], reference[..., [0, 2]].max(-1))
            reference[..., 1] = np.where(face, reference[..., 1], spill)
    # Complete the scalp when the reference has no keyed background.
    scalp_radius = max(1, int((lm[454, 0] - lm[234, 0]) * 0.47))
    cv2.ellipse(oval, (cx, eye), (scalp_radius, max(1, eye - top)), 0, 180, 360, 1, -1)
    rows = np.arange(top, chin + 1)
    widths = [np.flatnonzero(oval[y]) for y in rows]
    valid = np.array([len(xs) > 1 for xs in widths])
    ys = rows[valid]
    left = gaussian_filter1d([float(xs[0]) for xs in widths if len(xs) > 1], 2)
    right = gaussian_filter1d([float(xs[-1]) for xs in widths if len(xs) > 1], 2)
    top, chin = ys[0], ys[-1]
    left[0], right[0] = cx - 1, cx + 1
    left[-1], right[-1] = lm[152, 0] - 1, lm[152, 0] + 1
    bounds = PchipInterpolator(ys, np.column_stack((left, right)), axis=0)
    scale = 0.277 / (chin - top)
    depth_map = LinearNDInterpolator(lm[:, :2], lm[:, 2])
    tree = cKDTree(lm[:, :2])

    def head_coordinates(u, v):
        angle = (u - 0.5) * 2 * np.pi
        y = top + (chin - top) * v
        sides = bounds(y)
        radius = (sides[..., 1] - sides[..., 0]) * 0.5
        return angle, y, sides.mean(-1) + radius * np.sin(angle), radius

    angle, y, x, radius = head_coordinates(*grid(115, 161))
    xy = np.stack((x, y), -1)
    depth = depth_map(xy)
    distance, indices = tree.query(xy, k=8)
    weights = 1 / (distance + 3) ** 2
    inside = np.isfinite(depth)
    depth = np.where(
        inside, depth, (weights * lm[indices, 2]).sum(-1) / weights.sum(-1)
    )
    front = np.cos(angle)
    rear = -0.023 + radius * scale * np.where(front >= 0, 1.13, 1.25) * front
    blend = (
        ease((front - 0.12) / 0.57)
        * (1 - ease(np.where(inside, 0, distance[..., 0]) / (face_height * 0.22)))
        * ease((y - top) / (face_height * 0.14))
    )
    z = gaussian_filter(
        rear * (1 - blend) + (0.060 - (depth - lm[1, 2] * 0.12) * scale * 0.93) * blend,
        (1.45, 1.15),
        mode=("nearest", "wrap"),
    )
    head = np.stack(((x - cx) * scale, 1.477 + (chin - y) * scale, z), -1)
    angle, y, x, _ = head_coordinates(*grid(560, 1024))
    front_color = sample(reference, x, y)
    hair = sample(
        reference,
        cx + face_height * (0.045 * np.sin(angle * 5) - 0.06),
        top + (chin - top) * (0.09 + 0.035 * np.cos(angle * 3)),
    )
    mix = ease((np.cos(angle) + 0.1) / 0.28)[..., None]
    head_texture = front_color * mix + hair * (1 - mix)
    cheek = np.int32(lm[205, :2])
    skin = np.median(
        reference[
            max(0, cheek[1] - 3) : cheek[1] + 4, max(0, cheek[0] - 3) : cheek[0] + 4
        ],
        axis=(0, 1),
    )

    u, v = grid(16, 65)
    angle = (u - 0.5) * 2 * np.pi
    radius = 0.046 - 0.004 * np.sin(v * np.pi) + 0.008 * v**3
    height = 1.538 - 0.145 * v
    flare = (
        ease((1.525 - height) / 0.047)
        * (0.84 + 0.23 * ease((1.469 - height) / 0.039))
        * (1 - ease((1.423 - height) / 0.028))
    )
    collar = ease((1.492 - height) / 0.033)
    neck = np.stack(
        (
            radius * np.sin(angle) * (1 + 0.31 * flare),
            height,
            -0.015
            + 0.85 * radius * np.cos(angle) * (1 + 0.10 * flare) * (1 - 0.14 * collar)
            - 0.014 * collar,
        ),
        -1,
    )
    neck_texture = np.broadcast_to(
        skin * (0.91 + 0.09 * np.linspace(0, 1, 32)[:, None, None]), (32, 64, 3)
    )
    model = RiggedModel(body_path or BODY)
    model.replace_head(skin)
    model.surface("Fitted head", "Head", head, head_texture)
    model.surface("Wider neck", "Neck", neck, neck_texture)
    if subject is not None:
        fit_side_hair(model, reference, subject, lm, top, chin, scale)
    model.save(output)


def fit_side_hair(model, image, subject, lm, top, chin, scale):
    # A projecting sheet follows hair visible beside the cheeks and neck;
    # leave the face and the gap under the chin open.
    cx = float(lm[1, 0])
    span = float(lm[454, 0] - lm[234, 0])
    start = float(lm[10, 1] + 0.35 * (lm[33, 1] - lm[10, 1]))
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB).astype(float)
    crown = int(top + 0.12 * (chin - top))
    skin_color = lab[int(lm[205, 1]), int(lm[205, 0])]
    crown_band = np.arange(
        max(0, int(cx - 0.43 * span)), min(image.shape[1], int(cx + 0.43 * span))
    )
    samples = lab[crown, crown_band[subject[crown, crown_band]]]
    if len(samples) < 5:
        return
    distance = np.linalg.norm(samples - skin_color, axis=1)
    hair_color = np.median(samples[distance >= np.median(distance)], axis=0)
    hair = subject & (
        np.linalg.norm(lab - hair_color, axis=2) + 8
        < np.linalg.norm(lab - skin_color, axis=2)
    )
    ys = []
    edges = []
    for row in range(
        int(start), min(image.shape[0] - 1, int(chin + 0.50 * (chin - start))), 3
    ):
        sides = []
        for sign in (-1, 1):
            cols = np.arange(
                max(0, int(cx - span)), min(image.shape[1], int(cx + span))
            )
            band = cols[
                (sign * (cols - cx) > 0.32 * span)
                & (sign * (cols - cx) < 0.93 * span)
                & hair[row, cols]
            ]
            if len(band) < max(4, 0.025 * span):
                break
            sides.append(np.percentile(band, [6, 94]))
        if len(sides) == 2:
            ys.append(row)
            edges.append(np.concatenate(sides))
        elif row > chin and ys and row - ys[-1] > 12:
            break
    if not ys or ys[-1] < chin + 0.095 * (chin - start):
        return
    edges = gaussian_filter1d(edges, 2, axis=0)

    def coordinates(u, v):
        y = ys[0] + (ys[-1] - ys[0]) * v
        left, inner_left, inner_right, right = [
            np.interp(y, ys, column) for column in edges.T
        ]
        middle = (left + right) / 2
        radius = (right - left) / 2
        opening = np.arcsin(
            np.clip((inner_right - inner_left) / (2 * np.maximum(radius, 1)), 0.3, 0.97)
        )
        angle = opening + u * (2 * np.pi - 2 * opening)
        x = middle + radius * np.sin(angle)
        side = np.sin(angle) < 0
        outer = np.where(side, left, right)
        inner = np.where(side, inner_left, inner_right)
        tex_x = outer + (inner - outer) * np.maximum(np.cos(angle), 0) ** 1.4
        return y, x, angle, tex_x

    u, v = grid(61, 115)
    y, x, t, _ = coordinates(u, v)
    # Bury the upper rim inside the scalp; let the strands emerge at the temples.
    join = ease(v / 0.32)
    positions = np.stack(
        (
            (x - cx) * scale * (0.76 + 0.24 * join),
            1.477 + (chin - y) * scale,
            -0.025 + 0.088 * np.cos(t) - 0.027 * (1 - join),
        ),
        axis=-1,
    )
    y, _, _, tex_x = coordinates(*grid(400, 800))
    model.surface("Side and back hair", "Head", positions, sample(image, tex_x, y))


class RiggedModel:
    def __init__(self, path):
        raw = path.read_bytes()
        size = struct.unpack_from("<I", raw, 12)[0]
        self.doc = json.loads(raw[20 : 20 + size])
        self.binary = bytearray(
            raw[28 + size :][: self.doc["buffers"][0]["byteLength"]]
        )
        self.joints = [
            self.doc["nodes"][i]["name"] for i in self.doc["skins"][0]["joints"]
        ]
        self.primitives = self.doc["meshes"][0]["primitives"]
        self.sampler = len(self.doc["samplers"])
        self.doc["samplers"].append(
            {"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 33071}
        )

    def append(self, key, item):
        self.doc[key].append(item)
        return len(self.doc[key]) - 1

    def buffer(self, data, target=None):
        self.binary.extend(bytes(-len(self.binary) % 4))
        view = {"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(data)}
        if target:
            view["target"] = target
        self.binary.extend(data)
        return self.append("bufferViews", view)

    def read(self, index, columns):
        acc = self.doc["accessors"][index]
        view = self.doc["bufferViews"][acc["bufferView"]]
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[
            acc["componentType"]
        ]
        return (
            np.frombuffer(
                self.binary,
                dtype,
                acc["count"] * columns,
                view.get("byteOffset", 0) + acc.get("byteOffset", 0),
            )
            .reshape(-1, columns)
            .copy()
        )

    def accessor(self, array, kind, dtype, component, target=34962, bounds=False):
        array = np.ascontiguousarray(array, dtype=dtype)
        acc = {
            "bufferView": self.buffer(array.tobytes(), target),
            "type": kind,
            "componentType": component,
            "count": len(array),
        }
        if bounds:
            acc.update(min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist())
        return self.append("accessors", acc)

    def replace_head(self, skin):
        for p in self.primitives:
            attrs = p["attributes"]
            weights = self.read(attrs["WEIGHTS_0"], 4)
            joints = self.read(attrs["JOINTS_0"], 4)[
                np.arange(len(weights)), weights.argmax(1)
            ]
            tris = self.read(p["indices"], 1).reshape(-1, 3)
            retained = tris[
                ~np.isin(
                    joints[tris], [self.joints.index("Head"), self.joints.index("Neck")]
                ).any(axis=1)
            ]
            p["indices"] = self.accessor(retained.ravel(), "SCALAR", "<u2", 5123, 34963)
        body = self.doc["images"][0]
        view = self.doc["bufferViews"][body["bufferView"]]
        start = view.get("byteOffset", 0)
        atlas = np.array(
            Image.open(
                io.BytesIO(self.binary[start : start + view["byteLength"]])
            ).convert("RGB")
        )
        tile = atlas[192:256, :64].astype(float)
        atlas[192:256, :64] = np.clip(
            skin * 0.92 + (tile - np.median(tile, axis=(0, 1))) * 0.12, 0, 255
        )
        encoded = io.BytesIO()
        Image.fromarray(atlas).save(encoded, format="PNG")
        body.update(bufferView=self.buffer(encoded.getvalue()), mimeType="image/png")

    def surface(self, name, bone, positions, pixels):
        rows, cols = positions.shape[:2]
        u, v = grid(rows, cols)
        normals = np.cross(
            np.gradient(positions, axis=0), np.gradient(positions, axis=1)
        )
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-12)
        ids = np.arange(rows * cols).reshape(rows, cols)
        a = ids[:-1, :-1].ravel()
        tris = np.stack((a, a + cols, a + cols + 1, a, a + cols + 1, a + 1), axis=1)
        joints = np.zeros((rows * cols, 4), np.uint8)
        joints[:, 0] = self.joints.index(bone)
        weights = np.zeros_like(joints, dtype=np.float32)
        weights[:, 0] = 1
        encoded = io.BytesIO()
        Image.fromarray(np.uint8(np.clip(pixels, 0, 255))).save(
            encoded, format="JPEG", quality=93
        )
        image = self.append(
            "images",
            {
                "name": name,
                "bufferView": self.buffer(encoded.getvalue()),
                "mimeType": "image/jpeg",
            },
        )
        texture = self.append("textures", {"source": image, "sampler": self.sampler})
        mat = self.append(
            "materials",
            {
                "name": name,
                "doubleSided": True,
                "pbrMetallicRoughness": {
                    "baseColorTexture": {"index": texture},
                    "metallicFactor": 0,
                    "roughnessFactor": 0.95,
                },
            },
        )
        self.primitives.append(
            {
                "material": mat,
                "indices": self.accessor(tris.ravel(), "SCALAR", "<u2", 5123, 34963),
                "attributes": {
                    "POSITION": self.accessor(
                        positions.reshape(-1, 3), "VEC3", "<f4", 5126, bounds=True
                    ),
                    "NORMAL": self.accessor(
                        normals.reshape(-1, 3), "VEC3", "<f4", 5126
                    ),
                    "TEXCOORD_0": self.accessor(
                        np.stack((u, v), -1).reshape(-1, 2), "VEC2", "<f4", 5126
                    ),
                    "JOINTS_0": self.accessor(joints, "VEC4", "u1", 5121),
                    "WEIGHTS_0": self.accessor(weights, "VEC4", "<f4", 5126),
                },
            }
        )

    def save(self, output):
        self.doc["buffers"][0]["byteLength"] = len(self.binary)
        self.binary.extend(bytes(-len(self.binary) % 4))
        header = json.dumps(self.doc, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        output.write_bytes(
            struct.pack(
                "<4sIIII",
                b"glTF",
                2,
                28 + len(header) + len(self.binary),
                len(header),
                0x4E4F534A,
            )
            + header
            + struct.pack("<I4s", len(self.binary), b"BIN\0")
            + self.binary
        )
