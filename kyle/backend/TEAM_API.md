# Interview and user-agent handoff

Kyle’s server joins Zoe’s approved interview brief and Euan’s shareable projection using one ID. Use Zoe’s `record.agentId` as Euan’s `user_id` from onboarding onward. All requests below go to `http://127.0.0.1:8767` on the machine running the intake service. A teammate's own localhost reaches their machine. Call these endpoints from a trusted backend with the intake bearer token. Provide participant-specific access in that backend.

From `kyle/backend`, start the service with `.venv/bin/python -m app.api`. It creates `data/private-intake/service-token`. For JSON files downloaded on the same machine, the included importer uses this credential.

## 1. Zoe sends the approved interview

After `POST /api/approve` succeeds on Zoe’s server, submit `PUT /v1/profiles/{agentId}/zoe-interview`. Its JSON body has two objects.

- `brief` takes `agentId`, `approvedAt`, `summary`, `requirements`, `preferences`, `flexibility`, and `unknowns` from the approved record. The importer extracts these fields from Zoe’s original download.
- `participant` carries the person’s directly declared matching fields and sharing choices. The interview export alone cannot supply age, gender, seeking or permission for matching. Here is an example `participant.json` for a fictional test resident.

```json
{
  "name": "Example A",
  "age": 29,
  "gender": "woman",
  "seeking": ["man"],
  "relationship_goal": "life_partner",
  "collection_consent": true,
  "consent_share": ["interests", "interview_preferences"]
}
```

```sh
.venv/bin/python -m app.api.import_team zoe approved-record.json participant.json
```

The draft retains the reviewable brief. `preferences` becomes `profile.interview_preferences`, available to the LLM only when selected in `consent_share`. Firm requirements enter the existing deal-breaker review queue. The integration omits the photo, transcript and raw evidence excerpts.

## 2. Euan sends the agent projection

Once the profile exists, submit `PUT /v1/profiles/{user_id}/agent-context`. Use the current active flag from the agent's permissions and the public projection. The ID in the path and the body must agree.

```json
{
  "agent_active": true,
  "shareable_projection": {
    "user_id": "same-id-as-zoes-agentId",
    "profile_revision": 3,
    "facts": [
      {"topic_tag":"interest.mamak","preference":"likes","public_evidence_id":"public-fact-001"}
    ]
  }
}
```

For a snapshot in the format of `User-agent/example-context.json`, use:

```sh
.venv/bin/python -m app.api.import_team euan agent-snapshot.json
```

Euan’s repository example is paused. Use the person’s actual permission state. This version accepts `interest.*` facts with `likes`, `dislikes`, or `neutral`. Positive facts become candidate interests. A new projection replaces all earlier agent facts, so removing a fact withdraws it from that source. Independent interview interests stay attributed to the interview. A pause clears active facts and blocks future runs for that profile. Identical retries preserve the combined revision and its confirmation. Changed projections require a higher source revision, apart from an immediate pause at the current revision. Stale or conflicting updates return HTTP 400.

## 3. Confirm both inputs and run the city

1. Read `GET /v1/profiles/{id}` and show the combined draft to the participant. Both source PUTs also return the draft. A new source version invalidates the existing confirmation.
2. Submit `POST /v1/profiles/{id}/confirm` with `{"revision":"<combined revision>","matching_opt_in":true}` after approval. Model-backed intake runs also require explicit `openai_opt_in:true`.
3. Repeat for the second participant. Submit `POST /v1/runs` with `{"engine":"offline","resident_ids":["<id-a>","<id-b>"],"days":7,"run_type":"test"}`. This saves a five-tick-per-day test run without a model call. For a model-backed run use the documented hybrid API and its scene budget.
4. Read `GET /v1/runs/test/{run_id}/matches`. For any match, take `matches[].scenes[].id` and read `GET /v1/runs/test/{run_id}/scenes/{scene_id}`. The response has the simulated day, time, venue, speakers and original lines. Use the same endpoints with `actual` for designated actual runs. Only completed, retained runs can be read back.

A missing profile, retained run or scene returns 404. The same bearer credential is required for reads and writes. Each teammate can integrate the HTTP calls directly or use the file importer during the hackathon. Euan's browser prototype currently needs an export or server-side caller to deliver its data automatically.

## Optional platform connections · Kyle

Serve the account page with the same intake process. Open `http://127.0.0.1:8767/connections` and press Connect to open the selected platform in a sign-in popup. The main page shows a pending button and an approval toast. If the browser blocks the popup, the toast asks the user to allow it and retry. Direct visitors can verify and disconnect an account in a temporary, one-hour browser session. These links stay in server memory. A participant opening their interview link instead saves verified links to their profile. Completing authorization refreshes the link on the original page. An unconfigured platform shows a fictional profile and account ID on that page, including example music tastes, video preferences, or work details for the selected platform. The provider card labels the preview as a demo. Refreshing clears previews. After an interview, the trusted backend calls `POST /v1/profiles/{id}/connection-link` with its service bearer token and an empty JSON object. Open the returned URL for that participant on the machine running intake. Treat the returned URL as private. The invitation expires after 15 minutes and is single use. The resulting browser session lasts one hour. Issue another invitation for future edits.

Register a confidential OAuth web app with each provider. For local development, register the following exact callback URLs in the respective dashboards and set the corresponding client ID and secret in `kyle/backend/.env`. Restart the intake server after updating credentials.

| Platform | Callback on the default port | Environment variable prefix |
|---|---|---|
| Spotify | `http://127.0.0.1:8767/connections/callback/spotify` | `SPOTIFY_` |
| YouTube | `http://127.0.0.1:8767/connections/callback/youtube` | `YOUTUBE_` |
| LinkedIn | `http://127.0.0.1:8767/connections/callback/linkedin` | `LINKEDIN_` |
| Instagram | `{https-origin}/connections/callback/instagram` | `INSTAGRAM_` |
| Reddit | `http://127.0.0.1:8767/connections/callback/reddit` | `REDDIT_` |
| X | `http://127.0.0.1:8767/connections/callback/x` | `X_` |
| Threads | `{https-origin}/connections/callback/threads` | `THREADS_` |
| Facebook | `{https-origin}/connections/callback/facebook` | `FACEBOOK_` |
| TikTok | `{https-origin}/connections/callback/tiktok` | `TIKTOK_` |
| Discord | `http://127.0.0.1:8767/connections/callback/discord` | `DISCORD_` |

Use `CLIENT_ID` and `CLIENT_SECRET` after each prefix. Enable YouTube Data API v3 and configure the Google OAuth consent screen. Enable LinkedIn's Sign In with LinkedIn using OpenID Connect product. Provider development-mode account allowlists or test users may also apply. This server is a loopback prototype.

For HTTPS callbacks, run `python -m app.api --port 8767 --connections-origin https://YOUR-HOST` behind your own TLS reverse proxy. Route only `/connections` and `/connections/*` to the loopback server. Open the page on that same HTTPS origin and register its exact callback for **each** provider you enable there. The example host is a placeholder.

| Platform | Developer setup and permission |
|---|---|
| Instagram | Enable Instagram Login for creator and business accounts. Use the Instagram app ID and secret with `instagram_business_basic`. Personal accounts are ineligible. |
| Reddit | Obtain Reddit Data API approval for this use case and register a web application with the `identity` scope. |
| X | Enable OAuth 2.0 for a confidential web app with access to `GET /2/users/me`. The flow uses S256 PKCE and requests `tweet.read users.read`. |
| Threads | Enable the Threads API and `threads_basic`. Use the Threads app ID and secret. |
| Facebook | Enable Facebook Login for web and request `public_profile`. |
| TikTok | Enable Login Kit for Web with `user.info.basic`. Put its client key in `TIKTOK_CLIENT_ID`. |
| Discord | Register an OAuth2 application and its redirect URI. The page requests `identify`. |

Each OAuth exchange looks up one identifier and discards tokens. SQLite retains the participant ID, provider, external account or channel ID, and link time. Disconnect removes the local record, and profile deletion removes all its links. An intake confirmation and an LLM run do not gain access to these records. A linked YouTube account must have a channel. This version provides account linking only. It does not import histories or enrich matching profiles.

## Interview video avatar preview

Kyle's local backend command maps one video frame onto the cast's photo-ready head. From the repository root, install the optional OpenCV dependency into a virtual environment and download the public YuNet detector once. The video and resulting GLB stay on the machine.

```sh
python3 -m venv /tmp/serendipity-avatar
/tmp/serendipity-avatar/bin/pip install 'opencv-python-headless>=4.10,<5'
curl -fL https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx -o /tmp/serendipity-yunet.onnx
mkdir -p kyle/backend/data/private-intake/avatar-previews
/tmp/serendipity-avatar/bin/python kyle/backend/app/interview_avatar.py \
  'Interview Videos/IMG_4832.MOV' kyle/backend/data/private-intake/avatar-previews/my-avatar.glb \
  --detector /tmp/serendipity-yunet.onnx
```

The command samples up to 16 frames, considers frames with one detected face, and uses the eyes and mouth to align the face. Add `--at 4.5` to choose the frame at 4.5 seconds. Supply a fresh output filename for each attempt. Import the GLB via Blender’s **File → Import → glTF 2.0** menu. Hair, clothing, head geometry, and animations come from the `photo_03` template.

## Interview avatars

Kyle's local studio provides two copies of the interview pages. The SIA page adds **Create my avatar** after saving a selfie. The recorder adds the same action after recording a clip. The action sends the media to Kyle, then the worker sends one cropped portrait to OpenAI. Audio, transcript and raw video are excluded from the image edit. Each completed job produces a modeling reference, a rendered preview, a packed Blender scene and an animated Worldbox GLB. All jobs use the charcoal hoodie body and wider neck. Hair below the head and side profiles are approximations.

### Start the studio

Use Python 3.12 and Blender 4.5 LTS. From the repository root:

```sh
python3.12 -m venv kyle/backend/.venv
kyle/backend/.venv/bin/pip install -r kyle/backend/avatar-requirements.txt
mkdir -p kyle/backend/data/private-intake/avatar-models
curl -fL https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx -o kyle/backend/data/private-intake/avatar-models/yunet.onnx
curl -fL https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task -o kyle/backend/data/private-intake/avatar-models/face_landmarker.task
```

Set `OPENAI_API_KEY` in `kyle/backend/.env`. If Blender is outside PATH, set `BLENDER_BIN` there to its executable, e.g. `/Applications/Blender.app/Contents/MacOS/Blender`. The default image model is `gpt-image-2`. Override it with `AVATAR_IMAGE_MODEL` when your API project uses another image-edit model. Optional `AVATAR_YUNET` and `AVATAR_LANDMARKER` override the two model paths.

Run each service in its own terminal from the repository root:

```sh
(cd kyle/backend && .venv/bin/python -m app.api)
node zoe/agent/server.mjs
node kyle/frontend/interview/server.mjs
```

Open **http://127.0.0.1:8791/** for SIA or **http://127.0.0.1:8791/recorder/** for the video recorder. The recorder works with browser speech. Start `node zoe/server.mjs` on port 8000 to use its optional ElevenLabs configuration. The local studio forwards job requests using the server-side intake token. The original Zoe pages and Render deployment keep their existing behavior.

### Server integration

`POST /v1/avatars` on Kyle’s intake API (loopback port 8767). Send raw JPEG, PNG, WebM, MP4 or MOV bytes, up to 64 MiB. Headers are `Authorization: Bearer <service token>`, the matching `Content-Type`, `X-Avatar-Consent: openai-portrait`, and a fresh UUIDv4 in `Idempotency-Key`. Reuse that UUID when retrying the same upload. A different input under the same UUID returns 409. Confirm the participant’s choice before submitting. A job makes one image edit request, with automatic provider retries disabled.

The 202 response includes `id`, `status`, and `status_url`. Use the same bearer token with `GET` on that URL. States are `queued`, `processing`, `ready` and `failed`. A ready result includes the four authenticated paths under `artifacts` and a selected frame time in seconds for video. A failed result includes `error`. The studio downloads the files through its same-origin proxy. To associate an avatar with a participant in another client, save the returned job ID alongside the participant’s approved record.

The single-process worker runs one job at a time and accepts up to four outstanding jobs. Uploads are deleted after portrait extraction. Successful artifacts stay under the Git-ignored `data/private-intake/avatar-jobs/<job-id>/` until the operator removes that job folder. Restarting the worker marks interrupted jobs as failed so a client can decide whether to spend another image edit. Keys, interview videos, photos and generated participant assets stay outside the branch.
