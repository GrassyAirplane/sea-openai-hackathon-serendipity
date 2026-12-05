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
