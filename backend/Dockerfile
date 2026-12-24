# Build context: repository root (the API serves ../asset and three.js for the city view).
FROM node:24-slim AS three
WORKDIR /three
RUN npm install --no-save --no-package-lock three@0.187.0

FROM python:3.12-slim
# Blender and the face models power photo-created characters.
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates xz-utils \
      libgl1 libgles2 libglib2.0-0 libegl1 libx11-6 libxext6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libxkbcommon0 libsm6 libice6 libgomp1 \
  && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/blender \
  && curl -fsSL https://download.blender.org/release/Blender4.5/blender-4.5.9-linux-x64.tar.xz | tar -xJ --strip-components=1 -C /opt/blender \
  && /opt/blender/blender --background --version
ENV BLENDER_BIN=/opt/blender/blender
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /bin/uv
WORKDIR /srv
RUN mkdir -p backend/.data/avatar-models \
  && curl -fsSL -o backend/.data/avatar-models/yunet.onnx https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx \
  && curl -fsSL -o backend/.data/avatar-models/face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
COPY backend/pyproject.toml backend/uv.lock backend/
RUN uv sync --project backend --frozen --no-dev --extra avatar
COPY --from=three /three/node_modules/three frontend/node_modules/three
COPY asset asset
COPY backend backend
WORKDIR /srv/backend
RUN .venv/bin/python -c "import cv2, mediapipe, scipy, PIL; from app.avatars.bodies import compatible_bodies; assert compatible_bodies(), 'no bodies'"
# Load the face mapper and render one body, so a missing system library fails the build instead of a visitor's photo.
RUN .venv/bin/python -c "from mediapipe.tasks.python import BaseOptions, vision; vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path='.data/avatar-models/face_landmarker.task'))).close()" \
  && mkdir /tmp/smoke && cp "$(.venv/bin/python -c 'from app.avatars.bodies import compatible_bodies; b=compatible_bodies(); print(next(iter(b.values())) if isinstance(b,dict) else b[0])')" /tmp/smoke/avatar.glb \
  && "$BLENDER_BIN" --background --factory-startup --python-exit-code 1 --python app/avatars/render.py -- /tmp/smoke \
  && test -s /tmp/smoke/preview.png && rm -rf /tmp/smoke
ENV PYTHONUNBUFFERED=1
CMD ["sh", "-c", "exec .venv/bin/uvicorn app.main:app --host :: --port ${PORT:-8000}"]
