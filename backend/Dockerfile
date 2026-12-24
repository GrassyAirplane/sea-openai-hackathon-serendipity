# Build context: repository root (the API serves ../asset and three.js for the city view).
FROM node:24-slim AS three
WORKDIR /three
RUN npm install --no-save --no-package-lock three@0.187.0

FROM python:3.12-slim
# Blender and the face models power photo-created characters.
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates xz-utils \
      libgl1 libglib2.0-0 libegl1 libx11-6 libxext6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libxkbcommon0 libsm6 libice6 libgomp1 \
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
ENV PYTHONUNBUFFERED=1
CMD ["sh", "-c", "exec .venv/bin/uvicorn app.main:app --host :: --port ${PORT:-8000}"]
