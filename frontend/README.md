# Serendipity frontend

The integrated Next.js app includes the SIA onboarding and short reflection interviews, context connectors, daily interactions, person context review, floating navigation, and a square live world view. `/demo` presents SIA’s two scripted introduction/question lines.

## Development

From the repository root:

```powershell
npm run setup
npm run dev
```

Open http://localhost:3000. This is the default **frontend-only mock mode** (`DEMO_MODE=true`). SIA asks three questions, retains literal answers for approval, and uses browser speech where supported. Reflection has at most three questions and requires no photo. Live platform profile search requires the root API. In full mode you can preview public results, connect sources, and remove them from the list saved in this browser. Web search offers public links without fetching pages in mock mode. The world reads committed synthetic Kyle output, not personal user activity.

For the native root API, run `npm run dev:full` from the root. FastAPI listens on 8000 and the Next.js BFF forwards API requests on the app’s origin. Backend configuration belongs in `backend/.env`, including optional OpenAI, ElevenLabs and OAuth provider settings. Do not put secrets in public environment variables or browser code.

The app no longer requires separate Zoe interview, Kyle connector, or asset servers on 8787, 8768 or 4317. Shared scene assets are served through the consolidated app. Personal directories are retained as source history.

For an independently started frontend, `npm run dev` in this directory uses the configured demo mode. Set `DEMO_MODE=false` and `BACKEND_URL=http://127.0.0.1:8000` only when running the backend separately.

## Validation

```powershell
npm run lint
npm run build
```

App routes live in `src/app/`, reusable UI in `src/components/`, and the local demo API in `src/lib/mockBackend.ts`. Browser microphone/speech support varies; typed answers remain available. OAuth linking in full mode verifies account identity; provider history ingestion remains separate.
