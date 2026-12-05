# Serendipity

The integrated app lives in root `frontend/` (Next.js) and `backend/` (FastAPI). Shared 3D assets live in `asset/`. Personal folders preserve earlier experiments; the app no longer needs their standalone servers.

## Run locally

Requires Node.js 20.9+, Python 3.11+ and uv.

```powershell
npm run setup
npm run dev
```

Open http://localhost:3000. The default starts **only the frontend**, with local mock APIs: three-question SIA interviews and reflections, selectable platforms, and a preview of the web search interface. No API keys or backend services are needed. Web links are not fetched in this mode. The world uses the committed synthetic Kyle simulation data.

To run the native root backend and frontend together:

```powershell
npm run dev:full
```

This starts Next.js on 3000 and FastAPI on 8000. Optional service credentials belong in `backend/.env`; copy `backend/.env.example` as a starting point. Existing environment variables take precedence. Credentials from teammates’ folders are not migrated automatically. Without model or voice keys, the backend supports deterministic interview questions and browser speech.

`npm run backend` starts only FastAPI; `npm run frontend` starts only Next.js. Frontend routes proxy to the root backend in full mode. See [frontend/README.md](frontend/README.md) and [backend/README.md](backend/README.md).

## Checks

```powershell
npm run build
npm --prefix frontend run lint
npm test
```
