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


## Context connectors

Run `npm run connectors` in another frontend terminal (Python with `python-dotenv` installed). This runs Kyle's existing `Connections` and `handle_page` implementation on loopback port 8768, using temporary in-memory browser sessions. The frontend proxies `/connections/*` on the same origin so OAuth cookies and popup completion signals work. The default public origin is `http://localhost:3000`; set `CONNECTIONS_PUBLIC_ORIGIN` when running on another origin. `KYLE_CONNECTIONS_URL` configures the private upstream URL for the Next.js proxy. Production must run this service alongside Next.js and register the public callback URLs with each configured provider.

Connect context presents selectable source chips and SIA-led progress. Unconfigured providers offer explicitly fictional sample previews. Configured providers use Kyle's authorization and disconnect flow. The current connector contract verifies account identity only; it does not import posts/history or add connected records to matching or AI prompts. Sample previews are temporary and are never added to the person's memories. OAuth credentials remain in Kyle's existing server configuration.
