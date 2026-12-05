# Serendipity interview agent

Run `node server.mjs` with Node 22 or later, then open http://127.0.0.1:8787. The server uses the page and shared stylesheet in [frontend](../../frontend). There is no install step for the Zoe server. Set `OPENAI_API_KEY` in the server environment for model-led interviews and structured drafts. `OPENAI_MODEL` optionally overrides the default. Without a key, the local demo uses guide prompts and a deterministic follow-up to exercise the flow.

1. Paste guiding topics or sample prompts into **Question guide** and save.
2. In **Interview**, consent and start. The browser reads questions aloud. Allow microphone access to answer hands-free. Cupid opens the microphone after its question and submits recognized speech when the browser detects the end of the answer. You can pause the microphone or type instead. Speech recognition requires browser support, and the browser may use its speech service.
3. Choose **Finish** to review the transcript and take a still selfie. The camera opens on the photo step with browser permission and closes after capture. Finishing saves the brief, the text transcript, and the photo. The participant can download their profile. The interview does not save audio or video. Each interview creates a distinct person ID and context record, ready to use in a future matching agent.
4. Run `node --test e2e.test.mjs` for the local HTTP end-to-end test.

The model targets five to ten minutes and may wrap up after five. The server closes question generation after ten minutes or fifteen answers. A person can finish early. The interview happens before any candidate exists. The model receives the guide and conversation as data and chooses its own next question in AI mode.

Draft sessions are in memory. Approved briefs are saved as local JSON files in `.data`, or in the folder specified by `INTERVIEW_DATA`. The app binds to loopback and is a single-machine prototype. Guide editing is available to anyone on that local instance. Add identity, access controls and data lifecycle controls before deploying for real participants.

The current voice path uses browser dictation and spoken questions with automatically managed turns. For continuous speech-to-speech and interruption handling, use the [OpenAI WebRTC voice guide](https://developers.openai.com/api/docs/guides/voice-webrtc) while keeping human approval and persistent agent context in the application backend.

## Use Kyle’s interview API

Start Kyle’s backend from `kyle/backend` with `python3 -m app.api` after installing its requirements. Set the interview API key in its ignored `app/api/.env` file as described in [Kyle’s intake guide](../../kyle/backend/INTAKE.md). Use the service token file for server-to-server authentication.

From `zoe/agent`:

```sh
KYLE_INTERVIEW_URL=http://127.0.0.1:8767 \
KYLE_INTERVIEW_TOKEN_FILE=../../kyle/backend/data/private-intake/service-token \
node server.mjs
```

In this mode Kyle generates questions and the final summary. Zoe keeps the transcript and optional selfie in its own approved context record. The selfie is never sent in interview API requests. Local demo and direct OpenAI modes are still available when Kyle’s URL is unset.


## ElevenLabs voice

Set `ELEVENLABS_API_KEY` when launching this server to speak Cupid’s questions with ElevenLabs. `ELEVENLABS_VOICE_ID` optionally overrides Talia (Warm Soft Guide). The server sends the current question text to ElevenLabs and reuses generated audio for replays within that interview. Browser speech is used when ElevenLabs is unavailable. Keep the API key in the server environment.
