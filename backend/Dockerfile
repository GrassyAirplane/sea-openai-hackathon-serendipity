# Build context: repository root (the API serves ../asset and three.js for the city view).
FROM node:22-slim AS three
WORKDIR /three
RUN npm install --no-save --no-package-lock three@0.187.0

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /bin/uv
WORKDIR /srv
COPY backend/pyproject.toml backend/uv.lock backend/
RUN uv sync --project backend --frozen --no-dev
COPY --from=three /three/node_modules/three frontend/node_modules/three
COPY asset asset
COPY backend backend
WORKDIR /srv/backend
ENV PYTHONUNBUFFERED=1
CMD ["sh", "-c", "exec .venv/bin/uvicorn app.main:app --host :: --port ${PORT:-8000}"]
