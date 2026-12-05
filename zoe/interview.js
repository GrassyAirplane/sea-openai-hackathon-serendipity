import { questions, voiceSample } from "./questions.js";

const byId = (id) => document.getElementById(id);
const preview = byId("preview");
const primary = byId("primary");
const repeat = byId("secondary");
const finish = byId("finish");
const download = byId("download");
const metadata = byId("metadata");
const timer = byId("timer");
const status = byId("status");
const error = byId("error");
const badge = byId("camera-status");
const avatar = byId("placeholder");
const orb = avatar.querySelector(".orb");
const prompt = byId("prompt");
const togglePreview = byId("toggle-preview");
const voiceSettings = byId("voice-settings");
const voice = byId("voice");
const rate = byId("rate");
const pitch = byId("pitch");
const testVoice = byId("test-voice");
const provider = byId("voice-provider");
const providerSetting = byId("provider-setting");
let cloudEnabled = false;
let cloudPlayback;

function updateVoiceControls() {
  providerSetting.hidden = !cloudEnabled;
  for (const control of document.querySelectorAll("[data-browser-voice]")) {
    control.hidden = cloudEnabled && provider.value === "elevenlabs";
  }
}

fetch("./api/voice")
  .then((response) => response.ok ? response.json() : null)
  .then((config) => {
    cloudEnabled = config?.enabled === true;
    updateVoiceControls();
  })
  .catch(() => {});
provider.addEventListener("change", () => {
  stopSpeaking();
  updateVoiceControls();
});
const speech = window.speechSynthesis;

let stream, recorder, startedAt, tick, utterance, videoUrl, metadataUrl;
let state = "setup";
let questionIndex = 0;
let chunks = [];
let answers = [];
let captionWords = [];
let currentWord;
let wordAnimation;

function clearSpeechMotion() {
  avatar.classList.remove("speaking");
  currentWord?.classList.remove("spoken-word");
  currentWord = null;
  wordAnimation?.cancel();
}

function setCaption(text) {
  let offset = 0;
  captionWords = [];
  const pieces = text.split(/(\s+)/).map((piece) => {
    const start = offset;
    offset += piece.length;
    if (!piece || /^\s+$/.test(piece)) return document.createTextNode(piece);
    const element = document.createElement("span");
    element.textContent = piece;
    captionWords.push({ start, end: offset, element });
    return element;
  });
  prompt.replaceChildren(...pieces);
}

function animateWord(event) {
  const word = captionWords.find(({ start, end }) => event.charIndex >= start && event.charIndex < end);
  if (word) {
    currentWord?.classList.remove("spoken-word");
    currentWord = word.element;
    currentWord.classList.add("spoken-word");
  }
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const length = event.charLength || word?.element.textContent.length || 3;
  const emphasis = Math.min(length, 12) / 12;
  wordAnimation?.cancel();
  wordAnimation = orb.animate([
    { scale: 1, rotate: "0deg" },
    { scale: 1.025 + emphasis * 0.07, rotate: event.charIndex % 2 ? "2deg" : "-2deg", offset: 0.3 },
    { scale: 1, rotate: "0deg" },
  ], { duration: 200 + emphasis * 260, easing: "ease-out" });
}

function showError(message = "") {
  error.textContent = message;
  error.hidden = !message;
}

function cameraBadge(label, className = "") {
  badge.lastChild.textContent = " " + label;
  badge.className = "pill " + className;
}

function setPrimary(label) {
  primary.firstChild.textContent = label + " ";
}

function stopSpeaking() {
  if (cloudPlayback) {
    cloudPlayback.controller.abort();
    cloudPlayback.audio?.pause();
    cancelAnimationFrame(cloudPlayback.frame);
    cloudPlayback = null;
  }
  utterance = null;
  speech?.cancel();
  clearSpeechMotion();
}

function preferredVoice(voices) {
  const language = document.documentElement.lang.split("-")[0].toLowerCase();
  const localVoices = voices.filter((item) =>
    item.localService && item.lang.split(/[-_]/)[0].toLowerCase() === language);
  const qualityLabels = [/\b(natural|premium|neural)\b/i, /\benhanced\b/i];
  for (const label of qualityLabels) {
    const match = localVoices.find((item) => label.test(item.name));
    if (match) return match;
  }

  // Prefer ordinary conversational voices over novelty voices in the system list.
  for (const name of ["Samantha", "Daniel", "Karen", "Moira"]) {
    const match = localVoices.find((item) => item.name === name);
    if (match) return match;
  }
  return localVoices.find((item) => item.default) ?? localVoices[0];
}

function loadVoices() {
  const selectedVoice = voice.value;
  const available = speech?.getVoices() ?? [];
  const preferred = preferredVoice(available);
  const automaticLabel = preferred ? `Automatic · ${preferred.name}` : "Automatic · Browser default";
  voice.replaceChildren(new Option(automaticLabel, ""));
  for (const item of available) {
    voice.add(new Option(`${item.name} (${item.lang})`, item.voiceURI));
  }
  if (available.some((item) => item.voiceURI === selectedVoice)) voice.value = selectedVoice;
}

function speakBrowser(text, sample = false) {
  stopSpeaking();
  const restingStatus = state === "ready"
    ? "Camera and microphone ready" : "Waiting for camera and microphone";
  const unavailable = sample ? "Voice playback unavailable." : "Voice unavailable. Read the question on screen.";
  if (!speech || !window.SpeechSynthesisUtterance) {
    status.textContent = unavailable;
    return;
  }
  const message = new SpeechSynthesisUtterance(text);
  const available = speech.getVoices();
  const selected = available.find((item) => item.voiceURI === voice.value) ?? preferredVoice(available);
  if (selected) message.voice = selected;
  message.lang = selected?.lang ?? document.documentElement.lang;
  message.rate = Number(rate.value);
  message.pitch = Number(pitch.value);
  utterance = message;
  message.onstart = () => {
    if (utterance !== message) return;
    avatar.classList.add("speaking");
    status.textContent = sample ? "Playing voice sample" : "Interviewer speaking";
  };
  message.onboundary = (event) => {
    if (utterance === message && !sample && event.name === "word") animateWord(event);
  };
  message.onend = message.onerror = (event) => {
    if (utterance !== message) return;
    utterance = null;
    clearSpeechMotion();
    status.textContent = event.type === "error"
      ? unavailable
      : sample ? restingStatus : "Recording your answer";
  };
  speech.speak(message);
}

async function speak(text, index) {
  const sample = index === 0;
  if (!cloudEnabled || provider.value !== "elevenlabs") {
    return speakBrowser(text, sample);
  }

  stopSpeaking();
  const playback = { controller: new AbortController() };
  cloudPlayback = playback;
  status.textContent = "Preparing ElevenLabs voice";
  try {
    const response = await fetch(`./api/speech?prompt=${index}`, {
      method: "POST",
      headers: { "X-Fieldwork-Voice": "1" },
      signal: playback.controller.signal,
    });
    if (!response.ok) throw new Error("Voice unavailable");
    const { audio_base64, alignment } = await response.json();
    if (cloudPlayback !== playback) return;

    const audio = new Audio("data:audio/mpeg;base64," + audio_base64);
    playback.audio = audio;
    const times = alignment?.characters?.join("") === text
      ? alignment.character_start_times_seconds : null;
    let nextWord = 0;
    function syncWords() {
      if (cloudPlayback !== playback) return;
      if (times && !sample) {
        const previous = nextWord;
        while (nextWord < captionWords.length && times[captionWords[nextWord].start] <= audio.currentTime) {
          nextWord++;
        }
        if (nextWord > previous) animateWord({ charIndex: captionWords[nextWord - 1].start });
      }
      playback.frame = requestAnimationFrame(syncWords);
    }

    audio.addEventListener("ended", () => {
      if (cloudPlayback !== playback) return;
      stopSpeaking();
      status.textContent = sample ? "Voice sample finished" : "Recording your answer";
    }, { once: true });
    function useBrowserFallback() {
      if (cloudPlayback !== playback) return;
      showError("ElevenLabs audio is unavailable. Using the browser voice for this prompt.");
      speakBrowser(text, sample);
    }
    audio.addEventListener("error", useBrowserFallback, { once: true });
    await audio.play();
    if (cloudPlayback !== playback) return;
    avatar.classList.add("speaking");
    status.textContent = sample ? "Playing voice sample" : "Interviewer speaking";
    syncWords();
  } catch {
    if (cloudPlayback !== playback) return;
    showError("ElevenLabs audio is unavailable. Using the browser voice for this prompt.");
    speakBrowser(text, sample);
  }
}

function speakQuestion() {
  speak(questions[questionIndex], questionIndex + 1);
}

function showLivePreview(visible) {
  preview.hidden = !visible;
  togglePreview.textContent = visible ? "Hide preview" : "Show preview";
}

function releaseMedia() {
  const previousStream = stream;
  stream = null;
  previousStream?.getTracks().forEach((track) => track.stop());
  preview.srcObject = null;
  preview.classList.remove("live");
  togglePreview.hidden = true;
}

function renderSetup() {
  state = "setup";
  voiceSettings.hidden = false;
  preview.removeAttribute("src");
  preview.controls = false;
  preview.muted = true;
  preview.hidden = true;
  byId("placeholder").hidden = false;
  prompt.textContent = "";
  byId("guidance").textContent = "Your camera and mic record when you start.";
  for (const link of [download, metadata]) {
    link.hidden = true;
    link.removeAttribute("href");
  }
  for (const url of [videoUrl, metadataUrl]) if (url) URL.revokeObjectURL(url);
  videoUrl = metadataUrl = null;
  primary.disabled = false;
  setPrimary("Enable camera & mic");
  cameraBadge("Camera off");
  status.textContent = "Waiting for camera and microphone";
}

async function enableDevices() {
  if (!questions.length || questions.some((question) => typeof question !== "string" || !question.trim())) {
    showError("Add at least one valid question in questions.js before starting.");
    return;
  }
  if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
    showError("Camera recording requires localhost or HTTPS and a browser with camera recording support.");
    return;
  }
  stopSpeaking();
  primary.disabled = true;
  status.textContent = "Waiting for browser permissions";
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "user" },
      audio: { echoCancellation: true, noiseSuppression: true },
    });
    const activeStream = stream;
    for (const track of activeStream.getTracks()) {
      track.addEventListener("ended", () => {
        if (stream !== activeStream) return;
        if (state === "recording") {
          endInterview("A camera or microphone disconnected. You can save the recording captured so far.");
        } else if (state === "ready") {
          releaseMedia();
          renderSetup();
          showError("A camera or microphone disconnected. Reconnect it and try again.");
        }
      });
    }
    preview.autoplay = true;
    preview.srcObject = stream;
    preview.classList.add("live");
    showLivePreview(false);
    togglePreview.hidden = false;
    state = "ready";
    cameraBadge("Camera ready", "live");
    status.textContent = "Camera and microphone ready";
    setPrimary("Start interview");
  } catch (problem) {
    releaseMedia();
    renderSetup();
    showError(problem.name === "NotAllowedError"
      ? "Allow camera and microphone access in your browser, then try again."
      : "Could not open both devices. Check that your camera and microphone are connected and available.");
  } finally {
    primary.disabled = false;
  }
}

function elapsed() {
  return Math.round(performance.now() - startedAt);
}

function updateTimer() {
  const seconds = Math.floor(elapsed() / 1000);
  timer.textContent = [Math.floor(seconds / 60), seconds % 60]
    .map((part) => String(part).padStart(2, "0")).join(":");
}

function displayQuestion() {
  answers.push({ question: questions[questionIndex], promptShownMs: elapsed() });
  setCaption(questions[questionIndex]);
  byId("guidance").textContent = "Answer out loud, then continue when you’re ready.";
  setPrimary(questionIndex + 1 === questions.length ? "Finish interview" : "Next question");
  repeat.hidden = false;
  finish.hidden = questionIndex + 1 === questions.length;
  status.textContent = "Recording";
  speakQuestion();
}

function startInterview() {
  stopSpeaking();
  showError();
  const mimeType = ["video/webm;codecs=vp8,opus", "video/mp4", "video/webm"]
    .find((type) => MediaRecorder.isTypeSupported?.(type));
  chunks = [];
  answers = [];
  questionIndex = 0;
  try {
    recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
    recorder.ondataavailable = ({ data }) => {
      if (data.size) chunks.push(data);
    };
    recorder.onstop = reviewInterview;
    recorder.onerror = () => {
      if (state === "recording") endInterview("Recording stopped unexpectedly. You can save any video captured so far.");
    };
    recorder.start(1000);
  } catch {
    showError("Could not start recording. Close other apps using your camera or try another browser.");
    return;
  }
  state = "recording";
  document.body.classList.add("immersive");
  voiceSettings.hidden = true;
  startedAt = performance.now();
  timer.hidden = false;
  updateTimer();
  tick = setInterval(updateTimer, 250);
  cameraBadge("Recording", "recording");
  displayQuestion();
}

function endInterview(message = "") {
  if (state !== "recording") return;
  state = "saving";
  answers.at(-1).segmentEndedMs = elapsed();
  stopSpeaking();
  clearInterval(tick);
  updateTimer();
  primary.disabled = true;
  repeat.hidden = finish.hidden = true;
  status.textContent = "Preparing recording";
  showError(message);
  if (recorder.state !== "inactive") recorder.stop();
}

function reviewInterview() {
  if (state === "recording") endInterview("Recording stopped before the interview ended.");
  if (state !== "saving") return;
  state = "review";
  document.body.classList.remove("immersive");
  releaseMedia();
  timer.hidden = true;
  primary.disabled = false;
  setPrimary("Start a new interview");
  const type = chunks[0]?.type || recorder.mimeType;
  const file = new Blob(chunks, { type });
  chunks = [];
  recorder = null;
  if (!file.size) {
    preview.hidden = true;
    byId("placeholder").hidden = false;
    cameraBadge("Camera off");
    byId("prompt").textContent = "No recording was captured.";
    byId("guidance").textContent = "Check your devices and start a new interview to try again.";
    status.textContent = "Recording unavailable";
    return;
  }

  const filename = "fieldwork-" + new Date().toISOString().replace(/[:.]/g, "-");
  videoUrl = URL.createObjectURL(file);
  preview.autoplay = false;
  preview.src = videoUrl;
  preview.hidden = false;
  avatar.hidden = true;
  preview.controls = true;
  preview.muted = false;
  const extension = type.includes("mp4") ? "mp4" : "webm";
  download.href = videoUrl;
  download.download = filename + "." + extension;
  download.hidden = false;

  const notes = new Blob([JSON.stringify({ recording: download.download, answers }, null, 2)], {
    type: "application/json",
  });
  metadataUrl = URL.createObjectURL(notes);
  metadata.href = metadataUrl;
  metadata.download = filename + ".json";
  metadata.hidden = false;
  cameraBadge("Playback");
  byId("prompt").textContent = "Your recording is ready.";
  byId("guidance").textContent = "Review your video and download it before leaving. Session notes include the questions and their timestamps.";
  status.textContent = "Camera and microphone off";
}

primary.addEventListener("click", () => {
  if (state !== "review") showError();
  switch (state) {
    case "setup": return enableDevices();
    case "ready": return startInterview();
    case "recording":
      if (questionIndex + 1 === questions.length) return endInterview();
      answers.at(-1).segmentEndedMs = elapsed();
      questionIndex++;
      return displayQuestion();
    case "review":
      showError();
      return renderSetup();
  }
});
loadVoices();
speech?.addEventListener("voiceschanged", loadVoices);
for (const input of [rate, pitch]) {
  input.addEventListener("input", () => {
    byId(input.id + "-value").textContent = Number(input.value).toFixed(2) + (input === rate ? "×" : "");
  });
}
testVoice.addEventListener("click", () => {
  if (state === "setup" || state === "ready") {
    showError();
    speak(voiceSample, 0);
  }
});
togglePreview.addEventListener("click", () => {
  if (state === "ready" || state === "recording") showLivePreview(preview.hidden);
});
repeat.addEventListener("click", () => {
  showError();
  speakQuestion();
});
finish.addEventListener("click", () => endInterview());
window.addEventListener("beforeunload", (event) => {
  if (state !== "recording" && state !== "saving" && !videoUrl) return;
  event.preventDefault();
  event.returnValue = "";
});
window.addEventListener("pagehide", () => {
  stopSpeaking();
  releaseMedia();
});
