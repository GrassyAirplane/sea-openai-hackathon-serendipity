# Serendipity

The integrated app lives in root `frontend/` (Next.js) and `backend/` (FastAPI). Shared 3D assets live in `asset/`. Personal folders preserve earlier experiments; the app no longer needs their standalone servers.

## Run locally

Requires Node.js 20.9+, Python 3.11+ and uv.

```powershell
npm run setup
npm run dev
```

Open http://localhost:3000. This starts the root Next.js frontend on 3000 and FastAPI backend on 8000. If a port is taken, the next free one is used and the address is printed. Server credentials load from the ignored repo-level `.env`, with additional options in `backend/.env`. Without an OpenAI key, the backend uses local deterministic fallbacks.

`npm run dev:demo` starts only the frontend with mock APIs. Mock interviews/reflections ask three questions, connectors use illustrative feeds, and photo capture does not upload a portrait. The world uses committed synthetic Kyle simulation data.

`npm run backend` starts only FastAPI; `npm run frontend` starts only Next.js. Frontend routes proxy to the root backend in full mode. See [frontend/README.md](frontend/README.md) and [backend/README.md](backend/README.md).

## Checks

```powershell
npm run build
npm --prefix frontend run lint
npm test
```

## Current platform modes

`npm run dev` (or `npm run dev:full`) starts the root frontend on port 3000 and root backend on port 8000. `npm run dev:demo` starts only the frontend with mock APIs. No personal-folder app or standalone city server is required. Shared 3D files remain in the repository's root `asset` directory.

Server credentials load from the ignored repository-level `.env`, then `backend/.env` for additional local options such as `BLENDER_BIN`. Keep credentials out of Git. Live questions, plans and simulated activity use the configured OpenAI key; live avatar generation additionally requires the avatar dependencies, face weights and Blender described in the backend setup.

## Public context sources

Connect context supports public usernames, profile links and web pages through the root `/api/context/profiles` and `/api/context/web` endpoints. Selected source context is retained by the platform and passed to the generated question, events and matching flow.
