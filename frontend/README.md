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

## Presentation demo and context feed

Open `/demo`, click Start demo, and allow the microphone. Say “Everyone, meet SIA. SIA, can you introduce yourself?” for the short introduction, then “SIA, what’s an example of a question you’d use to get to know someone?” for the example question. Presenter controls trigger both lines without speech recognition and reset the scene. The demo uses the configured ElevenLabs voice, falling back to browser speech; recognition depends on browser support. Only the two fixed scripted lines can be synthesized by the demo endpoint.

Connect context now reveals a progressive visual feed for selected preview sources, with illustrated artwork, music/channel titles and fictional social posts. These previews are not imported account activity or actual album/video artwork. Web search accepts a name or public profile and retrieves public pages; selecting a result reads its public text. The reader rejects private addresses and validates redirects, pins the resolved address, and limits fetch time and size. The fetched page preview stays local to this screen.

Daily now starts with icon-led priority sorting, then swiping. The initial feeling slider and resonance prompts were removed from the active flow. Six interactions remain; refresh still resets the session. The review and quick-question eyebrow labels were removed.

Web search now accepts a name or public profile, retrieves public search results, filters for relevance, and offers “This is me · read page” before fetching a result. It does not infer identity from a name match. The primary search feed falls back to public HTML search when no relevant results are returned; providers may rate-limit automated requests. Visible Preview badges were removed; illustrative social-feed provenance remains under About this feed.


## Malaysia 2 simulation recap

After the daily check-in, Your World Box now shows `SimulationOutcomes`. Open `/world` directly to review one synthetic resident's day: Kyle's actual schedule, recorded encounters and original dialogue, an evidence-linked opening, and local save/pass controls. Saving never sends an invitation or makes a booking. This preview does not associate the fictional resident with the person who completed onboarding.

Start the Malaysia 2 asset service on port 4317. The read-only `/api/malaysia/day?day=1` adapter reads its fresh offline simulation with 100 residents and seed 42. It accepts days 1–7 and rejects non-offline responses. The separate `/api/simulation/day` route belongs to the shared platform backend and is preserved. Configure `MALAYSIA_CITY_ORIGIN` for the server adapter and `NEXT_PUBLIC_MALAYSIA_CITY_ORIGIN` for the optional browser map. No intake token or private participant data is used. The optional map loads only when requested and follows the selected resident. Playback timing is independent of the day recap.

The current Next.js app-shell options are disabled because they stalled client hydration in this installed version. Development uses Webpack through `npm run dev`.
