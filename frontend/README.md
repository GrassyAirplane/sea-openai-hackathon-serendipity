# Serendipity frontend

The integrated Next.js app includes the SIA onboarding and short reflection interviews, context connectors, daily interactions, person context review, floating navigation, and a square live world view. `/demo` presents SIA’s two scripted introduction/question lines.

## Development

From the repository root:

```powershell
npm run setup
npm run dev
```

Open http://localhost:3000. Root `npm run dev` starts the live frontend and root API together. Questions, plans and simulated activity stories use the configured OpenAI key. Photo generation requires the avatar setup described in the backend README.

For frontend-only mocks, run root `npm run dev:demo`. Reflection has at most three questions and no photo requirement. All connectors remain selectable; illustrative feeds do not import account history. The world contains synthetic simulation residents.

The app no longer requires separate Zoe interview, Kyle connector, or asset servers on 8787, 8768 or 4317. Shared scene assets are served through the consolidated app. Personal directories are retained as source history.

For an independently started frontend, `npm run dev` in this directory uses the configured demo mode. Set `DEMO_MODE=false` and `BACKEND_URL=http://127.0.0.1:8000` only when running the backend separately.

## Validation

```powershell
npm run lint
npm run build
```

App routes live in `src/app/`, reusable UI in `src/components/`, and the local demo API in `src/lib/mockBackend.ts`. Browser microphone/speech support varies; typed answers remain available. OAuth linking in full mode verifies account identity; provider history ingestion remains separate.

## Current platform modes

`npm run dev` (or `npm run dev:full`) starts the root frontend on port 3000 and root backend on port 8000. `npm run dev:demo` starts only the frontend with mock APIs. No personal-folder app or standalone city server is required. Shared 3D files remain in the repository's root `asset` directory.

Server credentials load from the ignored repository-level `.env`, then `backend/.env` for additional local options such as `BLENDER_BIN`. Keep credentials out of Git. Live questions, plans and simulated activity use the configured OpenAI key; live avatar generation additionally requires the avatar dependencies, face weights and Blender described in the backend setup.

## Public context sources

Connect context supports public usernames, profile links and web pages through the root `/api/context/profiles` and `/api/context/web` endpoints. Selected source context is retained by the platform and passed to the generated question, events and matching flow.
