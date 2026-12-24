const interviewParams = new URLSearchParams(location.search);
const reflection = interviewParams.get('purpose') === 'reflection';
const reflectionContext = (interviewParams.get('context') || '').slice(0,2000);
const $ = id => document.getElementById(id);
let personName = (interviewParams.get('name') || '').trim().slice(0,80);
let personGender = interviewParams.get('gender') === 'woman' ? 'woman' : 'man';
$('person-name').value = personName;

function updateName() {
  personName = $('person-name').value.trim().slice(0,80);
  $('gender-man').setAttribute('aria-pressed', String(personGender === 'man'));
  $('gender-woman').setAttribute('aria-pressed', String(personGender === 'woman'));
  $('start').disabled = !reflection && (!personName || !personGender);
  $('person-name').style.width = Math.min(20, Math.max(4, personName.length + .5)) + 'ch';
}
$('person-name').addEventListener('input', updateName);
$('gender-man').onclick = () => { personGender = 'man'; updateName(); };
$('gender-woman').onclick = () => { personGender = 'woman'; updateName(); };
updateName();
if (reflection) { $('name-entry').hidden = true; $('person-name').required = false; $('gender-entry').hidden = true; $('gender-entry').style.display = 'none'; }

let session;
let started;
let timer;
let recognition;
let waiting = false;
let activeSpeech;
let elevenLabs = false;
let revealTimers = [];
let microphonePaused = false;
let listenRetry;
const END_OF_SPEECH_GRACE_MS = 450;
const RECOGNITION_FALLBACK_MS = 2500;
let answerPause;
let voiceTranscript = [];
let interimTranscript = '';
let answerFlush;
let flushingAnswer = false;
let emptyTurns = 0;
let draftBrief;
let camera;
let cameraRequest = 0;
let selfie;
let avatarResult;
let avatarGeneration = 0;
let demoMode = true;
let avatarGenerationEnabled = false;
function clearAvatar() {
  avatarGeneration++;
  avatarResult = undefined;
  $('avatar-status').textContent = '';
}
async function createAvatar(photo) {
  clearAvatar();
  const generation = avatarGeneration;
  if (!demoMode && !avatarGenerationEnabled) {
    avatarResult = {status:'representative',source:'representative'};
    $('avatar-status').textContent = 'Continue with a representative character. No likeness was generated.';
    return;
  }
  const id = crypto.randomUUID();
  avatarResult = {jobId:id,status:'queued'};
  $('avatar-status').textContent = demoMode ? 'Preparing a representative character…' : 'Creating your character…';
  try {
    let response = await fetch('/api/avatars',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...(demoMode?{}:{photo}),consent:true,id,gender:personGender})});
    let job = await response.json();
    if (!response.ok) throw new Error(job.error || 'Your character could not be created.');
    const deadline = Date.now() + 240000;
    while (generation === avatarGeneration && ['queued','processing'].includes(job.status) && Date.now() < deadline) {
      avatarResult = {...job,jobId:job.jobId || id};
      $('avatar-status').textContent = job.status === 'queued' ? 'Your character is queued…' : 'Fitting your character…';
      await new Promise(resolve => setTimeout(resolve,2000));
      if (generation !== avatarGeneration) return;
      response = await fetch('/api/avatars/'+encodeURIComponent(id),{cache:'no-store'});
      job = await response.json();
      if (!response.ok) throw new Error(job.error || 'Your character could not be created.');
    }
    if (generation !== avatarGeneration) return;
    avatarResult = {...job,jobId:job.jobId || id};
    $('avatar-status').textContent = job.status === 'ready' ? 'Your character is ready.' : job.status === 'representative' ? 'A representative character is ready. No likeness was generated.' : job.status === 'failed' ? (job.error || 'You can continue with a representative character.') : 'Your character is still being created. You can continue.';
  } catch (error) {
    if (generation !== avatarGeneration) return;
    avatarResult = {jobId:id,status:'failed',error:error.message};
    $('avatar-status').textContent = 'Continue with a representative character, or retake your photo to try again.';
  }
}
window.addEventListener('pagehide',()=>{avatarGeneration++});
function cupidState(state) {
  $('cupid-stage').dataset.state = state;
  $('cupid-state').textContent = { idle: 'Take your time', speaking: 'SIA is speaking', listening: 'SIA is listening', thinking: 'SIA is thinking', preparing: 'SIA is about to speak' }[state];
}
function finishReveal() {
  revealTimers.forEach(clearTimeout);
  revealTimers = [];
  $('question').querySelectorAll('.cupid-word').forEach(word => { word.dataset.visible = 'true'; });
}
function startReveal() {
  let elapsed = 0;
  for (const word of $('question').querySelectorAll('.cupid-word')) {
    revealTimers.push(setTimeout(() => { word.dataset.visible = 'true'; }, elapsed));
    elapsed += Math.max(145, word.textContent.length * 43);
  }
}
function stopSpeech() {
  finishReveal();
  $('question').querySelector('.cupid-word[data-spoken]')?.removeAttribute('data-spoken');
  const speech = activeSpeech;
  activeSpeech = undefined;
  speech?.controller?.abort();
  speech?.audio?.pause();
  window.speechSynthesis?.cancel();
  if (speech) cupidState('idle');
}
function showComposer(visible) {
  $('composer').hidden = !visible;
  $('type').setAttribute('aria-expanded', String(visible));
}
$('type').onclick = () => {
  showComposer($('composer').hidden);
  if (!$('composer').hidden) { stopListening(); $('answer').focus(); }
  else resumeListening();
};
const Recognizer = window.SpeechRecognition || window.webkitSpeechRecognition;
$('mic').disabled = !Recognizer;
$('read').disabled = !window.speechSynthesis;
if (!Recognizer) $('mic').hidden = $('done-speaking').hidden = true;
const report = message => { $('error').textContent = message; };
async function api(path, payload, options = {}) {
  const response = await fetch('/api/sia/' + path, payload === undefined ? undefined : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...options.headers },
    body: JSON.stringify(payload),
    signal: options.signal
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}
function action(button, work) {
  return async event => {
    event.preventDefault();
    if (waiting) return;
    waiting = true;
    const wasDisabled = button.disabled;
  button.disabled = true;
    report('');
    try { await work(); } catch (error) { report(error.message); }
    finally { waiting = false; button.disabled = wasDisabled; resumeListening(); }
  };
}
function tab(guide) {
  $('interview').hidden = guide;
  $('guide-panel').hidden = !guide;
  if (guide) {
    closeCamera();
    stopListening();
    stopSpeech();
  } else {
    resumeListening();
    if (!$('review').hidden && !selfie && !camera && !document.hidden) void openCamera();
  }
}
$('interview-tab').onclick = () => tab(false);
$('guide-tab').onclick = () => tab(true);
$('save-guide').onclick = action($('save-guide'), async () => {
  await api('guide', { guide: $('guide').value });
  $('status').textContent = 'Question guide saved.';
});
async function speak() {
  const caption = $('question');
  const text = caption.getAttribute('aria-label');
  if (!text) return;
  stopListening();
  stopSpeech();
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    caption.replaceChildren(...Array.from(text.matchAll(/\S+|\s+/g), match => {
      if (!match[0].trim()) return document.createTextNode(match[0]);
      const word = document.createElement('span');
      word.className = 'cupid-word';
      word.dataset.offset = String(match.index);
      word.setAttribute('aria-hidden', 'true');
      word.textContent = match[0];
      return word;
    }));
  }

  if (elevenLabs && session) {
    const playback = { controller: new AbortController() };
    activeSpeech = playback;
    finishReveal();
    cupidState('preparing');
    try {
      const { audio_base64, alignment } = await api('speech', { id: session.id, question: text }, {
        signal: playback.controller.signal,
        headers: { 'X-Fieldwork-Voice': '1' }
      });
      if (activeSpeech !== playback) return;
      const audio = new Audio('data:audio/mpeg;base64,' + audio_base64);
      playback.audio = audio;
      const words = [...caption.querySelectorAll('.cupid-word')];
      const times = alignment?.characters?.join('') === text ? alignment.character_start_times_seconds : null;
      let next = 0;
      const fallback = () => {
        if (activeSpeech !== playback) return;
        stopSpeech();
        report('');
        speakInBrowser(text, caption);
      };
      audio.addEventListener('error', fallback, { once: true });
      audio.addEventListener('ended', () => {
        if (activeSpeech !== playback) return;
        stopSpeech();
        resumeListening();
      }, { once: true });
      audio.addEventListener('timeupdate', () => {
        if (activeSpeech !== playback || !times) return;
        const previous = next;
        while (words[next] && times[Number(words[next].dataset.offset)] <= audio.currentTime) next++;
        if (next > previous) {
          words[previous - 1]?.removeAttribute('data-spoken');
          words[next - 1].dataset.spoken = 'true';
        }
      });
      await audio.play();
      if (activeSpeech !== playback) return;
      cupidState('speaking');
      return;
    } catch {
      if (activeSpeech !== playback) return;
      stopSpeech();
      report('');
    }
  }
  speakInBrowser(text, caption);
}
function speakInBrowser(text, caption) {
  if (!window.speechSynthesis) {
    finishReveal();
    cupidState('idle');
    resumeListening();
    return;
  }
  const speech = new SpeechSynthesisUtterance(text);
  activeSpeech = speech;
  let startedReveal = false;
  const reveal = () => {
    if (activeSpeech !== speech || startedReveal) return;
    startedReveal = true;
    startReveal();
  };
  revealTimers.push(setTimeout(reveal, 350));
  speech.onstart = () => {
    if (activeSpeech !== speech) return;
    cupidState('speaking');
    reveal();
  };
  speech.onboundary = event => {
    if (activeSpeech !== speech) return;
    for (const word of caption.querySelectorAll('.cupid-word')) {
      if (Number(word.dataset.offset) <= event.charIndex) word.dataset.visible = 'true';
    }
  };
  speech.onend = speech.onerror = () => {
    if (activeSpeech !== speech) return;
    activeSpeech = undefined;
    finishReveal();
    cupidState('idle');
    resumeListening();
  };
  window.speechSynthesis.speak(speech);
}
function question(text) {
  const caption = $('question');
  caption.textContent = text;
  caption.setAttribute('aria-label', text);
  $('question-announcement').textContent = text;
  speak();
  caption.focus({ preventScroll: true });
}
$('read').onclick = speak;
$('start').onclick = action($('start'), async () => {
  if (!reflection && (!personName || !personGender)) { $('person-name').focus(); return; }
  if (personName) parent.postMessage({type:'sia-name-updated',name:personName,gender:personGender},location.origin);
  session = await api('start', { consent: true, name:personName, gender:personGender, purpose: reflection ? 'reflection' : 'onboarding', context: reflectionContext });
  $('welcome').hidden = true;
  $('conversation').hidden = false;
  started = Date.now();
  timer = setInterval(() => {
    const seconds = Math.floor((Date.now() - started) / 1000);
    $('timer').textContent = [Math.floor(seconds / 60), seconds % 60].map(n => String(n).padStart(2, '0')).join(':');
  }, 1000);
  question(session.question);
});
function stopListening() {
  clearTimeout(listenRetry);
  clearTimeout(answerPause);
  answerPause = undefined;
  clearTimeout(answerFlush);
  flushingAnswer = false;
  voiceTranscript = [];
  interimTranscript = '';
  const current = recognition;
  recognition = undefined;
  current?.abort();
  if ($('cupid-stage').dataset.state === 'listening') cupidState('idle');
}
function pauseMicrophone() {
  microphonePaused = true;
  $('mic').textContent = 'Resume microphone';
  $('mic').setAttribute('aria-pressed', 'true');
  stopListening();
}
function submitVoiceTranscript() {
  const answer = [...voiceTranscript, interimTranscript].filter(Boolean).join(' ').slice(0, 4000);
  stopListening();
  if (answer) {
    void sendVoiceAnswer(answer);
  } else {
    report('No speech was transcribed. Try speaking again or type your answer.');
    resumeListening();
  }
}

function finishVoiceAnswer() {
  if (flushingAnswer || waiting || activeSpeech || microphonePaused) return;
  clearTimeout(listenRetry);
  clearTimeout(answerPause);
  if (!recognition) return submitVoiceTranscript();
  flushingAnswer = true;
  // Give Chrome a chance to finalize its last partial result.
  answerFlush = setTimeout(submitVoiceTranscript, 1200);
  try { recognition.stop(); }
  catch { submitVoiceTranscript(); }
}

function scheduleAnswer(delay) {
  if (flushingAnswer) return;
  clearTimeout(answerPause);
  answerPause = setTimeout(finishVoiceAnswer, delay);
}

$('done-speaking').onclick = finishVoiceAnswer;

function resumeListening() {
  clearTimeout(listenRetry);
  if (!Recognizer || microphonePaused || waiting || recognition || activeSpeech ||
      document.hidden || $('interview').hidden || $('conversation').hidden ||
      !$('composer').hidden || $('send').disabled) return;

  const current = new Recognizer();
  recognition = current;
  current.lang = document.documentElement.lang || 'en';
  current.continuous = true;
  current.interimResults = true;
  let lastFinalResult = -1;
  let speechEnded = false;
  current.onstart = () => {
    if (recognition === current) cupidState('listening');
  };
  current.onspeechstart = () => {
    if (recognition !== current) return;
    speechEnded = false;
    scheduleAnswer(RECOGNITION_FALLBACK_MS);
  };
  current.onspeechend = () => {
    if (recognition !== current || speechEnded) return;
    speechEnded = true;
    scheduleAnswer(END_OF_SPEECH_GRACE_MS);
  };
  current.onresult = event => {
    if (recognition !== current) return;
    const previousLength = voiceTranscript.length;
    const previousPartial = interimTranscript;
    const partial = [];
    for (let index = lastFinalResult + 1; index < event.results.length; index++) {
      const result = event.results[index];
      const text = result[0].transcript.trim();
      if (result.isFinal === false) {
        if (text) partial.push(text);
        continue;
      }
      lastFinalResult = index;
      if (text) {
        voiceTranscript.push(text);
        emptyTurns = 0;
      }
    }
    interimTranscript = partial.join(' ');
    if (!speechEnded && (previousLength !== voiceTranscript.length || previousPartial !== interimTranscript)) {
      scheduleAnswer(RECOGNITION_FALLBACK_MS);
    }
  };
  current.onerror = event => {
    if (recognition !== current || ['aborted', 'no-speech'].includes(event.error)) return;
    pauseMicrophone();
    report('Microphone unavailable (' + event.error + '). You can type your answer.');
  };
  current.onend = () => {
    if (recognition !== current) return;
    recognition = undefined;
    cupidState('idle');
    if (flushingAnswer) return submitVoiceTranscript();
    if (interimTranscript) voiceTranscript.push(interimTranscript);
    interimTranscript = '';
    if (voiceTranscript.length) {
      // Reopen the mic briefly so the participant can continue the same answer.
      if (!speechEnded) scheduleAnswer(END_OF_SPEECH_GRACE_MS);
      listenRetry = setTimeout(resumeListening, 100);
    } else {
      clearTimeout(answerPause);
      answerPause = undefined;
      emptyTurns++;
      if (emptyTurns < 12) listenRetry = setTimeout(resumeListening, 350);
      else pauseMicrophone();
    }
  };
  try { current.start(); }
  catch (error) { pauseMicrophone(); report(error.message); }
}
async function sendVoiceAnswer(answer) {
  if (waiting) return;
  waiting = true;
  $('answer').value = answer;
  report('');
  try { await turn(answer); }
  catch (error) {
    showComposer(true);
    report(error.message);
  } finally {
    waiting = false;
    resumeListening();
  }
}
$('mic').onclick = () => {
  if (!microphonePaused) { pauseMicrophone(); return; }
  microphonePaused = false;
  emptyTurns = 0;
  $('mic').textContent = 'Pause microphone';
  $('mic').setAttribute('aria-pressed', 'false');
  showComposer(false);
  report('');
  resumeListening();
};
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { closeCamera(); stopListening(); }
  else {
    resumeListening();
    if (!$('interview').hidden && !$('review').hidden && !selfie && !camera) void openCamera();
  }
});
function closeCamera() {
  cameraRequest++;
  camera?.getTracks().forEach(track => track.stop());
  camera = undefined;
  $('camera-preview').srcObject = null;
  $('camera-preview').hidden = true;
  $('capture-photo').hidden = true;
  $('photo-frame').hidden = !selfie;
  $('selfie-preview').hidden = !selfie;
}
window.addEventListener('pagehide', closeCamera);
async function openCamera() {
  if (reflection) return;
  closeCamera();
  const request = cameraRequest;
  $('open-camera').hidden = true;
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('Camera access is unavailable here.');
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: false, video: { facingMode: 'user', width: { ideal: 900 }, height: { ideal: 900 } }
    });
    if (request !== cameraRequest || document.hidden || $('review').hidden || $('interview').hidden) {
      stream.getTracks().forEach(track => track.stop());
      return;
    }
    camera = stream;
    $('photo-frame').hidden = false;
    $('selfie-preview').hidden = true;
    $('camera-preview').hidden = false;
    $('camera-preview').srcObject = stream;
    $('capture-photo').hidden = false;
  } catch (error) {
    if (request !== cameraRequest) return;
    $('open-camera').textContent = selfie ? 'Retake photo' : 'Retry camera';
    $('open-camera').hidden = false;
    report(error.name === 'NotAllowedError' ? 'Allow camera access to take your photo.' : error.message);
  }
}
$('open-camera').onclick = () => { report(''); void openCamera(); };
$('capture-photo').onclick = () => {
  const video = $('camera-preview');
  const size = Math.min(video.videoWidth, video.videoHeight);
  if (!camera || !size) { report('The camera is warming up. Try again in a moment.'); return; }
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = Math.min(size, 480);
  const ctx = canvas.getContext('2d');
  ctx.translate(canvas.width, 0);
  ctx.scale(-1, 1);
  ctx.drawImage(video, (video.videoWidth - size) / 2, (video.videoHeight - size) / 2, size, size, 0, 0, canvas.width, canvas.height);
  selfie = canvas.toDataURL('image/jpeg', 0.82);
  closeCamera();
  $('selfie-preview').src = selfie;
  $('selfie-preview').hidden = false;
  $('remove-photo').hidden = false;
  $('open-camera').textContent = 'Retake photo';
  $('open-camera').hidden = false;
  $('approve').hidden = false;
  report('');
  void createAvatar(selfie);
};
$('remove-photo').onclick = () => {
  clearAvatar();
  selfie = undefined;
  closeCamera();
  $('selfie-preview').removeAttribute('src');
  $('selfie-preview').hidden = true;
  $('remove-photo').hidden = true;
  $('approve').hidden = false;
  void openCamera();
};
async function review() {
  stopListening();
  stopSpeech();
  const { draft, transcript } = await api('review', { id: session.id });
  draftBrief = draft;
  clearInterval(timer);
  $('conversation').hidden = true;
  $('review').hidden = false;
  $('cupid-stage').classList.add('epilogue');
  $('transcript').replaceChildren(...transcript.map(turn => {
    const entry = document.createElement('li');
    const question = document.createElement('strong');
    const answer = document.createElement('p');
    question.textContent = turn.question;
    answer.textContent = turn.answer || 'Skipped';
    entry.append(question, answer);
    return entry;
  }));
  if (!transcript.length) $('transcript').textContent = 'No answers submitted.';
  $('approve').hidden = false;
  if (reflection) { $('review-title').textContent = 'What you shared.'; $('open-camera').hidden = true; }
  $('review-title').focus({ preventScroll: true });
  if (!$('interview').hidden && !document.hidden) void openCamera();
}
async function turn(answer) {
  stopListening();
  stopSpeech();
  cupidState('thinking');
  let result;
  try { result = await api('turn', { id: session.id, answer }); }
  catch (error) { cupidState('idle'); throw error; }
  $('answer').value = '';
  showComposer(false);
  if (result.question) question(result.question);
  else {
    cupidState('idle');
    $('send').disabled = true;
    $('skip').disabled = true;
    await review();
  }
}
$('turn').onsubmit = action($('send'), async () => {
  const answer = $('answer').value.trim();
  if (!answer) throw new Error('Enter an answer or choose Skip.');
  await turn(answer);
});
$('skip').onclick = action($('skip'), () => turn(''));
$('finish').onclick = action($('finish'), review);
$('approve').onclick = action($('approve'), async () => {
  closeCamera();
  const { record } = await api('approve', { id: session.id, brief: JSON.stringify(draftBrief) });
  selfie = undefined;
  $('selfie-preview').removeAttribute('src');
  $('review').hidden = true;
  $('saved').hidden = false;
  parent.postMessage({type:'sia-interview-approved',transcript:record.transcript,avatar:reflection?undefined:(avatarResult||{status:'representative',source:'demo'})},location.origin);
  $('agent-id').textContent = 'Agent ID ' + record.agentId;
  $('download').href = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], { type: 'application/json' }));
});
if (reflection) {
  $('welcome').querySelector('h1').textContent = 'How did it feel?';
  $('start').textContent = 'Let’s talk';
  $('review-title').textContent = 'What you shared.';
  $('saved').querySelector('h1').textContent = 'A little better understood.';
}
try {
  const config = await api('guide');
  demoMode = config.mode === 'demo';
  avatarGenerationEnabled = config.avatarGeneration === true;
  $('avatar-disclosure').hidden = reflection;
  $('avatar-disclosure').textContent = demoMode ? 'Demo uses a representative character. Your photo is not uploaded.' : avatarGenerationEnabled ? 'Your photo is sent to OpenAI to create your character.' : 'You can continue with a representative character.';
  $('capture-photo').textContent = !demoMode && avatarGenerationEnabled ? 'Create my character with OpenAI' : 'Take photo';
  elevenLabs = config.elevenLabs === true;
  $('read').disabled = !elevenLabs && !window.speechSynthesis;
  $('voice-disclosure').hidden = !elevenLabs;
  $('guide').value = config.guide;
  $('status').textContent = config.provider === 'kyle' ? 'Adaptive AI · Kyle API' : config.useAI ? 'Adaptive AI mode' : 'Local demo mode · add an OpenAI API key for adaptive AI';
} catch (error) { report(error.message); }

