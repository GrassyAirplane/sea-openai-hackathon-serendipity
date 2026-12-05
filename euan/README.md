# Euan's Serendipity prototype

Run `npm ci`, then `npm run dev -- --port 3001` from this folder. `npm run build` and `npm run lint` verify the application.

## Routes

- `/`: the complete clickable platform walkthrough. The intentions phase has been removed; onboarding moves from welcome to Meet Cupid, then context connection, then profile review. The main platform uses a soft lavender/pink background.
- `/daily`: a minimal, Cupid-led personal-context demo, with one of each interaction: feeling slider, resonance multi-select, social scenario with optional nuance, priority sorting (drag/drop or accessible selection), swipe statement, daily moment reflection, correction of a clearly labelled sample impression, and an original abstract inkblot with typed reflection.
- `/orchestrator`: the preserved activity, energy, and availability flow for exploring potential plans.

The daily page has no persistent session: refresh clears answers, drafts, swipes, sorting, confirmation and progress. All eight interactions appear for demonstration; ordinary check-ins would use fewer. The collapsed “Explore the demo” menu can jump to any interaction and shows prior answers. Sources and explanation are kept out of the main question view.

At the end the user can remove records, confirm a private context draft, and download JSON containing the original question, literal answer, interaction type and provenance. The integrated walkthrough can also append confirmed records to its local demo profile. No psychological conclusions or personality scores are derived from the inkblot; its answer is a subjective reflection, marked `reflection_only` with no interpretation. Temporary state stays distinct from contextual preferences.

## Scope

All people, invitations, and world behavior are seeded or templated. No live AI extraction, authentication, cross-device memory, calendar writes, notification schedule, external messages, or bookings run. The main walkthrough still has local browser persistence; the daily interaction itself resets on reload.

## Shared visual reference and Cupid

The daily experience follows `frontend/index.html` and `frontend/style.css`: centered serif prompt, one active response component, minimal controls, and the existing silver winged Cupid. The platform background is lavender/rose throughout. Longer interactions scroll naturally on small screens; answering advances back to the companion and next prompt.

`public/cupid.glb`, `public/cupid-preview.png`, and `public/cupid/cupid-view.bundle.js` are local copies from `zoe/agent/`. The local iframe wrapper preserves Zoe's renderer and receives same-origin speaking/idle messages. `TalkingCupid.tsx` reads fixed prompts with browser speech synthesis after “Hear Cupid” is enabled; mute, replay, and a visible text fallback are available. It does not record a microphone, send answers to a voice model, or connect to Kyle's interview API. Refresh these copies when Zoe updates the model or renderer until shared asset serving is agreed.

## SIA platform update

The platform opens directly on Meet SIA, using Zoe's floating companion interview. The bottom floating island opens every phase. The review, quick question, opening, and plans also show SIA. The interview shares the platform background; occasional figure-eight flight respects reduced-motion preferences.

Start the interview service from euan with `npm run sia` alongside the Next.js development server. This reuses `zoe/agent/server.mjs` and stores local records in ignored `.sia-data/`. It supports the upstream model and voice configuration. Approved literal interview answers become private profile notes in the walkthrough. Continue with the sample profile when the service is unavailable. Daily questions retain their existing local demo behavior.
