# Serendipity backend

Root FastAPI integrates the SIA interview and voice endpoints, Kyle’s connector/session implementation, public page reader, and Kyle’s offline simulation engine. It serves shared world assets without starting personal-folder services.

## Run locally

Requires Python 3.11+ and uv. From the repository root:

```powershell
npm run setup
npm run dev:full
```

This starts the backend on http://127.0.0.1:8000 and Next.js on http://localhost:3000. `npm run backend` starts only the backend. The normal `npm run dev` starts the frontend mock mode and does **not** start this service.

For a standalone backend terminal:

```powershell
cd backend
uv sync
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Optional configuration belongs in `backend/.env` (copy `.env.example`), loaded by `app/config.py` without overriding existing environment variables. Add OpenAI, ElevenLabs, and OAuth provider credentials there only when needed. No secrets are copied from personal directories. Runtime records live under ignored `backend/.data/`, configurable with `SERENDIPITY_DATA_DIR`.

Without provider keys, interviews use local deterministic questions. Reflection uses a separate prompt, asks at most three questions, preserves self-reported answers, and does not assume a meeting occurred. The frontend supplies browser speech when external voice is unavailable.

API docs: http://127.0.0.1:8000/docs. Health: `/health`.

## Tests

```powershell
uv run pytest
```

Tests cover health/CORS, literal interview approval, reflection’s three-question cap, connector sessions and provider availability, private-address rejection in the web reader, and genuine Kyle simulation output. Model calls and provider credentials are disabled or replaced with in-process stubs; no live account access is needed.

`/world/api/kyle/day` and `/api/simulation/day` return the same synthetic offline city data. `/api/sia/*`, `/connections/*` and `/api/context/web` are accessed through the frontend’s same-origin proxy during full development.

## Photo-created characters

The root app owns `/api/avatars` and its private background worker; no personal-folder server is used. The interview advertises `avatarGeneration` only when a root OpenAI key, face models, Blender and optional Python dependencies are available. Normal demo mode keeps the existing representative character and never uploads a photo.

Enable full mode with the repository's full development command and configure `backend/.env`:

```dotenv
OPENAI_API_KEY=your-key
AVATAR_IMAGE_MODEL=gpt-image-2
BLENDER_BIN=C:/path/to/blender.exe
```

Install the optional dependencies with `cd backend; uv sync --extra avatar`. When launching manually use `uv run --extra avatar uvicorn app.main:app --host 127.0.0.1 --port 8000` so a normal dependency sync does not remove them. Alternatively install `backend/avatar-requirements.txt` into your chosen backend environment.

Place the official [OpenCV YuNet detector](https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx) at `backend/.data/avatar-models/yunet.onnx` and the [Google MediaPipe face landmarker](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task) at `backend/.data/avatar-models/face_landmarker.task`. `AVATAR_YUNET` and `AVATAR_LANDMARKER` override these paths.

After the person chooses **Create my character with OpenAI**, one JPEG/PNG (up to 5 MiB) is sent to the root backend, then OpenAI to create a front-facing reference. Kyle's UV mesh pipeline fits the reference to the animated shared civilian and Blender renders a preview. The viewer polls the root job and swaps in the completed GLB. A private HttpOnly browser cookie owns each job; other browsers cannot read the status or artifacts. Only the generated GLB and preview remain after completion. The uploaded photo, generated reference and intermediate Blender file are deleted before either ready or failed is published. Source photos are not added to interview records, browser storage, or the user agent. Generated files live in ignored `backend/.data/avatar-jobs/`; they are served through the authenticated job routes, never public assets.

Tests use fake workers and synthetic signatures to exercise job ownership, cleanup, invalid uploads and private artifacts. They do not call OpenAI or validate the likeness of a real generated character.
