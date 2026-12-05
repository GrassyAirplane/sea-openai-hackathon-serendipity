# Serendipity frontend

This directory is the final Next.js frontend. Team experiments belong in the personal directories; integrate approved frontend work here.

Stack: Next.js App Router, TypeScript, Tailwind CSS, and ESLint. Requires Node.js 20.9+ and npm.

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local
npm run dev
```

Open http://localhost:3000. Run the FastAPI backend in a separate terminal on port 8000. `NEXT_PUBLIC_API_URL` configures the API base URL for browser requests and is embedded at build time. It must not contain secrets.

```powershell
npm run lint
npm run build
npm start
```

App routes live in `src/app/`.

## SIA platform

The root Next.js frontend now includes the SIA platform walkthrough, floating navigation, daily interactions, orchestrator demo, and embedded interview. Start with `npm run dev -- --port 3000`; in a second terminal run `npm run sia` for Zoe's interview service on port 8787. The Next.js API forwards interview requests locally. Interview records stay in ignored `.sia-data/`. The earlier static `index.html` remains for Zoe's standalone server; the platform entry point is `src/app/page.tsx`.

