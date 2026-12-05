# Serendipity intake API

Zoe's interview service and Ryan's collection service share an opaque participant ID. They send structured, participant-approved fields to a trusted local backend. The participant must see the assembled draft and confirm its revision before the city can use it. Use a random ID such as a UUID. IDs appear beside dialogue, so keep email addresses and phone numbers out of them.

For Zoe’s approved search brief, Euan’s versioned user-agent projection and match replay, follow the [team API handoff](TEAM_API.md).

## Start locally

From `kyle/backend`, run `python3 -m app.api`. The base URL is `http://127.0.0.1:8767`. The first launch creates a service credential in `data/private-intake/service-token`, beside a private SQLite database. Both are excluded from Git. Send the credential as `Authorization: Bearer <token>` from a trusted server. Keep it out of browser bundles. Each teammate can run a local instance with synthetic data. A shared hosted deployment needs its own authenticated transport, service credentials, participant authorization, privacy notice and retention arrangements.

## Zoe’s live interview chat

Start the API from `kyle/backend` with `.venv/bin/python -m app.api`. First startup creates `app/api/.env` with a blank `OPENAI_API_KEY=` field. Paste Zoe’s OpenAI project key there on the machine running the API. Each interview turn reads this file. Worldbox simulation uses its own backend configuration.

From Zoe’s backend, send `POST /v1/interview/chat` with the intake bearer token. Send an empty messages list for the opening question:

```sh
curl -sS http://127.0.0.1:8767/v1/interview/chat \
  -H "Authorization: Bearer $(cat data/private-intake/service-token)" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[]}'
```

The response is an assistant message, for example `{"role":"assistant","content":"What does a typical Saturday look like for you?"}`. For the next turn, send the conversation history with the participant’s new answer last:

```json
{"messages":[{"role":"assistant","content":"What does a typical Saturday look like for you?"},{"role":"user","content":"I usually play badminton with friends."}]}
```

Keep each participant’s history in their own session. Tell participants their messages are sent to OpenAI before starting. This endpoint uses one GPT call per turn and returns only the reply. Use the profile endpoint below to save the completed interview draft. A blank interview key returns HTTP 503.

## Connect the two services

| Method and path | Caller | Result |
|---|---|---|
| PUT /v1/profiles/{id}/interview | Zoe | Create or replace interview fields. Returns the merged draft and revision. |
| PUT /v1/profiles/{id}/signals | Ryan | Replace the selected source's interest list. Send an empty list to remove that source's contributions. |
| GET /v1/profiles/{id} | Participant-facing backend | Read the current draft, source interests, and revision for review. |
| POST /v1/profiles/{id}/confirm | Participant-facing backend | Relay the participant's explicit confirmation of this revision. |
| POST /v1/runs | Kyle's trusted orchestrator client | Run the offline city or select GPT for profile-conditioned decisions and dialogue. |
| DELETE /v1/profiles/{id} | Participant-facing backend | Withdraw and delete this participant's stored profile and signals. |

Every write with a body uses `Content-Type: application/json`. Validation and stale confirmations return HTTP 400, missing records return 404, and missing or invalid service credentials return 401. Draft and run endpoints contain private information. The trusted caller must scope any response it shows to the authenticated participant.

### Interview

Use self-declared values for identity, preferences and intent. Ask separately for collection permission, permission to use the confirmed profile for matching, and which fields simulated dialogue may reveal. `consent_share` accepts `name`, `interests`, and `values`. The optional interview fields `bio`, `humour`, `conversation_style`, and `daily_rhythm` accept up to 400 characters each and can also be selected in `consent_share` for GPT simulation.

```json
{
  "collection_consent": true,
  "name": "Example resident",
  "age": 29,
  "gender": "woman",
  "seeking": ["man"],
  "relationship_goal": "life_partner",
  "interests": ["books"],
  "values": ["kindness"],
  "deal_breakers": [],
  "consent_share": ["interests"]
}
```

### Collection

```json
{"source":"self_report","interests":["jazz","coffee"],"collection_consent":true}
```

`self_report` covers hobbies or music tastes typed by the participant. `instagram_export` covers interests the participant selects from their own export. Send only those selected labels. The API does not accept account passwords, platform tokens, raw posts, DMs, contact lists or Spotify-derived listening data. Participant edits invalidate the previous matching confirmation.

Direct social-account OAuth is a separate integration. Spotify's developer policy prohibits using its content to build profiles. Meta's Instagram API targets professional accounts. [Spotify policy](https://developer.spotify.com/policy) · [Meta Instagram API documentation](https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api)

### Confirm and simulate

After displaying the complete draft, submit the exact revision from the response.

```json
{"revision":"revision-from-the-draft","matching_opt_in":true}
```

Then submit the run request.

```json
{"resident_ids":["example-a","example-b"],"days":7}
```

`matches[].summary` explains eligibility and scoring. `matches[].scenes[]` identifies up to three positive changes, sorted largest first. Each includes before/after scores, the numerical change, simulated day, time, venue, two quotes, and an encounter ID. Look up that ID in the response's `scenes` object for the full simulated transcript. The API returns the result to the trusted caller. Use the run type below to retain its replay.

## Test and actual runs

Use `"run_type":"test"` for development and `"run_type":"actual"` for a designated experiment or presentation run. Both use the same logging code. The engine (`offline` or `gpt`) and profile source (synthetic or intake) are separate choices. An actual run can use synthetic residents.

A retained request returns `run_id`, `run_type` and `retained:true`. Its directory is `data/runs/<run_type>/<run_id>/`. API calls receive fresh IDs. Without an explicit type, demo runs go to `test`; existing intake callers receive a temporary test result with `retained:false`. The presentation viewer serves synthetic runs. Retained intake transcripts are private, outlive profile deletion, and must be included in the operator’s retention/deletion process. Generated archives are Git-ignored.

| File | What it records |
|---|---|
| `manifest.json` | Run type, engine, seed, profile source, resident-to-chat-file mapping, status, completed ticks, timestamps and final model usage. |
| `events.jsonl` | Canonical chronological replay. Each completed tick includes actions, positions, memory updates, encounters with all turns and directional affinity. KL runs add journeys, routine changes, invitation evidence and bookings. |
| `chats/*.jsonl` | One file per resident, one full conversation per encounter they attended, including group conversations. Each entry includes the encounter ID, day, time, venue and speakers. |
| `metrics.jsonl` | Per-tick chance and scheduled encounters, first chance meetings of eligible pairs, coverage, bookings, signed score changes with reasons and quotes, cumulative calls, elapsed time and GPT token usage. A chance encounter is one without a prior booking. |
| `relationships.json`, `graph.json`, `matches.json` | Final pair histories, directional graph and shortlist, linked to source encounters. |
| `days.jsonl`, `season.json` | Multi-tick season replay index, daily metrics and checkpoints. |

The world log is flushed first on each completed tick. Chat and metric files provide views of the same encounters. For cross-run analysis, identify an encounter by run type, run ID and encounter ID together. A failed run keeps the ticks already written and has a failed manifest. A process killed before finalization can leave a running manifest. The completed count records the last fully indexed tick.

From `kyle/backend`, generate and view a designated offline run:

```sh
.venv/bin/python -m app.kl_city --run-type actual --run-id presentation-01 --days 365
.venv/bin/python -m app.viewer --run-type actual --run-id presentation-01
```

For a GPT run, send the same type in the authenticated POST body:

```json
{"run_type":"actual","engine":"gpt","source":"demo","resident_ids":["priya","jin"],"ticks":1}
```

## GPT-driven Worldbox

Select the hackathon project and choose **Create new secret key** on the [OpenAI API keys page](https://platform.openai.com/api-keys). In `kyle/backend/.env`, paste the secret after `OPENAI_API_KEY=`. On a fresh checkout, copy `.env.example` to `.env` first. Git ignores the local key file. The backend reads it at the start of each GPT run. An exported `OPENAI_API_KEY` takes precedence.

From `kyle/backend`, install the dependencies and start the intake server.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m app.api
```

From a second terminal in `kyle/backend`, run one tick with two fictional residents. Omit `resident_ids` in demo mode to use all ten.

```sh
curl --fail-with-body -sS http://127.0.0.1:8767/v1/runs \
  -H "Authorization: Bearer $(cat data/private-intake/service-token)" \
  -H 'Content-Type: application/json' \
  -d '{"engine":"gpt","source":"demo","resident_ids":["priya","jin"],"ticks":1}'
```

For real participants, explain that the selected profile fields and simulated dialogue will be processed by OpenAI. After the participant agrees, send `{"revision":"…","matching_opt_in":true,"openai_opt_in":true}` to their confirmation endpoint. Editing the interview or signals clears both grants. Confirming again with `openai_opt_in:false` turns off GPT for that profile. Submit `{"engine":"gpt","source":"intake","resident_ids":["example-a","example-b"],"ticks":5}` to simulate one day. Each real resident's prompt receives only the fields in their `consent_share` selection. Speaker labels sent to OpenAI are local to the run.

Every request starts a fresh world. Each tick has one model decision per resident. Movement and venue capacity determine who meets. Residents at the same venue can exchange three lines per pair, with each speaker conditioned on their own profile, the current scene and their latest exchange with that partner. Eligible pairs get a separate transcript-only evidence check. A routine exchange can appear in the timeline without changing affinity.

The synchronous response includes `events[].agents` for movement, `events[].encounters[].turns` for dialogue, `relationships[].events` for score changes and cited quotes, and `matches` for the shortlist. It also includes the model name, call count and token usage. Results go to the authenticated caller. The public year replay is generated separately.

`MODEL_FAST` defaults to `gpt-4.1-mini`. `MAX_LLM_CALLS_PER_RUN` defaults to 400. Before contacting OpenAI the server checks whether even the busiest possible grouping fits the budget. The two-resident, one-tick example uses two to six calls. SDK retries are disabled and requests set `store=false`. Missing configuration returns 503; a provider error or unusable output returns 502. A failed run can have incurred charges for requests already sent. [OpenAI structured outputs](https://developers.openai.com/api/docs/guides/structured-outputs)

## Three-minute year replay

From `kyle/backend`, run `.venv/bin/python -m app.hybrid` for a retained test year with ten demo residents. Use `--run-type actual` to designate an experiment, or `--max-scenes 0` for a fully local timing baseline. The equivalent authenticated request to `POST /v1/runs` is:

```json
{"engine":"hybrid","source":"demo","days":365,"run_type":"test","max_scenes":50}
```

The city plans the season and samples up to 50 two-person encounters. One window in every four prioritizes a friend giving relationship advice when a suitable conversation occurs. For each selected encounter, the model writes the complete six-line exchange from the residents’ profiles, activities, venue, time, prior meeting facts and scheduled outing, if any. Scores cite the generated transcript. The viewer marks its first line. Other encounters in sampled mode use city dialogue.

To generate every conversation in a short synthetic run, including groups, run `.venv/bin/python -m app.hybrid --provider codex --days 1 --dialogue all --max-scenes 20` from `kyle/backend`. Each encounter uses one request. A preflight check rejects runs exceeding the scene cap before sending requests. If generation fails or time runs out, this mode reports an incomplete run. Attempts already sent may consume allowance. Intake profiles require the same current OpenAI opt-in as GPT runs.

The runner uses at most four simultaneous requests, single attempts, a 20-second per-request timeout and a shared deadline. It reserves at least 35 seconds of the 180-second target for replay and disk writes. Missing, late or unusable replies keep their baseline encounters. Total wall time can vary with machine load and disk speed.

Budgeted model requests use standard GPT-4.1 mini pricing ($0.40 input and $1.60 output per million tokens). Before sending each request, the runner reserves for the serialized request size plus 1,024 framing tokens and all 512 allowed output tokens. It limits input reservations to 16,384 tokens. The shared $1 limit includes in-flight reservations. Failed or unmetered calls keep their full reservation. At 50 calls the maximum hybrid reservation is below $0.37. The separate interview endpoint has its own configuration and billing. [Model pricing](https://developers.openai.com/api/docs/models/gpt-4.1-mini)

`manifest.json` records runtime, GPT scene count, provider issues, token usage, known cost at standard rates, and cost including unresolved reservations. The HTTP response and CLI also provide elapsed time, retained run ID and costs. Use `.venv/bin/python -m app.viewer --run-type test --run-id <id>` to replay a synthetic run.

### Use your Codex allowance for a local synthetic run

From `kyle/backend`, use a recent Codex CLI signed in with ChatGPT. Run `codex login status` to check the sign-in. If your terminal cannot find the CLI bundled with your IDE, set `CODEX_BIN` to its executable path.

```sh
.venv/bin/python -m app.hybrid --provider codex --days 365 --max-scenes 1
```

The city simulates five ticks per day. Each selected encounter requests six lines and a relationship assessment through the local CLI. The default is one selected encounter per run. Increase `--max-scenes` to request more, up to 50. Requests run sequentially until the time reserved for replay. The remaining encounters use the city simulation. The manifest records completed GPT scenes, provider errors and CLI-reported tokens. Codex usage counts against the signed-in account. Dollar cost fields are null because the CLI does not return a credit charge. Check your ChatGPT usage settings for the remaining allowance. This option is available from the synthetic simulation command. The interview and HTTP endpoints use their configured API credentials.

### Friendship and relationship advice in synthetic replays

After a one-to-one encounter at a public activity, a resident may ask another resident for perspective on meeting that person again. The advisor can mention a mutual acquaintance if they also met that person at a public activity. At a later one-to-one meeting, the seeker can recall the advisor’s words. Each note links to its source encounter. Resident view shows the private reminder to the seeker. Only the participants’ direct exchange can supply romantic evidence. This feature uses simulated residents and public activities in the KL city.

## Matching policy

Both residents must be adults, explicitly opt in to life-partner matching, declare mutually compatible preferences, and form a man–woman pair. The demo compares self-declared `man` and `woman` values. Unknown fields fail closed for introductions. Any free-text deal-breaker sends a candidate for review. Ordinary city conversation can occur among any residents. Quotes are generated agent dialogue and scores are simulation measurements.

These are product eligibility rules. Act 164 section 69(d) addresses civil marriage validity. Section 3 sets limits on the Act's scope. This implementation does not determine legal eligibility to marry. Review the applicable personal data rules and production deployment with Malaysian counsel before collecting live participant data at scale. [Act 164](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1908313_BI/Act%20164%20%28online%202026%29.pdf) · [Malaysia Personal Data Protection Commissioner](https://www.pdp.gov.my/en/principles-of-personal-data-protection/)
