# Fieldwork voice interviewer

From this directory, run `python3 -m http.server 8000` and open http://localhost:8000 in a browser. Use localhost for local development or HTTPS when hosting the app so the browser can grant camera and microphone access.

1. Choose **Enable camera & mic** and allow both permissions.
2. Choose **Start interview** to begin recording. The browser reads each question aloud and shows it on screen.
3. Answer aloud and choose **Next question** when ready. You can repeat a question or end the interview early.
4. Review the recording and download the video and optional JSON session notes before leaving or starting over.

Edit the exported array in `questions.js` to replace the sample questions. The interviewer reads the questions in order using the browser's speech synthesis. The video includes the participant's microphone audio. The JSON file gives each prompt's display time and segment end in milliseconds relative to recording start.

The app keeps recordings in memory within the browser session and provides local downloads. No account, backend, model API key, or build step is required.

The live camera preview starts hidden. **Show preview** opens a small self-view without changing the recording. **Voice settings** lets you select a voice exposed by the browser, adjust speed and pitch, and play a sample before recording. Voice names, languages and accents depend on the browser and device.

The automatic voice setting prefers a natural, premium, or enhanced on-device voice that matches the interview language when one is available. You can override the automatic choice and audition any voice exposed by your browser.

## ElevenLabs voice

Put your Text to Speech key in an ignored `.env` file in this directory with the line `ELEVENLABS_API_KEY=your_text_to_speech_key`. Then run `node server.mjs` from this directory. The server loads the file automatically, and an existing environment variable takes precedence. The product server in `zoe/agent` uses the same file.

Open http://127.0.0.1:8000 and use **Voice settings → Play sample**. Stop any previous server on port 8000 first, or start this one with `PORT=8001` and use that port in the browser. Set `ELEVENLABS_VOICE_ID` before launching to choose another ElevenLabs voice available to your account. The server defaults to the Multilingual v2 model and the Bella voice.

With a key configured, ElevenLabs is the default. You can select **Browser voice** in Voice settings or run the local server without a key. The server sends ElevenLabs only the selected script prompt or the voice-sample text. Webcam and microphone recordings stay in the browser. Each successfully generated line is reused until the server restarts, so replaying it does not spend credits again. Restart the server after editing the question list.
