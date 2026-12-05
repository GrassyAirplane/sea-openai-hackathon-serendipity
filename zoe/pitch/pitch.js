const ryanPortrait = ['tennis-photo.png', 'Ryan on the tennis court'];

const slides = [
  {
    id: 'welcome', phase: '', title: 'Sia', summary: '',
    label: '', example: ''
  },
  {
    id: 'photo', phase: '', title: 'Ryan', summary: '',
    label: '', example: '',
    art: ryanPortrait
  },
  {
    id: 'dating-apps', phase: '', title: 'Dating apps', summary: '',
    label: '', example: '',
    art: ryanPortrait,
    revealArt: ['tennis-photo-frown.png', 'Ryan frowning on the tennis court']
  },
  {
    id: 'swipes', phase: 'Tinder CMO · April 2026', title: '3 billion',
    summary: 'swipes per day on Tinder',
    label: '', example: '',
    art: ['earth-orbit-lavender.png', 'Earth with four lavender loops around it']
  },
  {
    id: 'problem', phase: 'The problem',
    title: 'What does “I love live music” tell you?',
    summary: 'One person wants front-row tickets. The other wants a long conversation after the show. Both put the same interest on their profile.',
    label: 'What Sia asks', example: '“What would a good night out actually look like for you?”'
  },
  {
    id: 'context', phase: 'Connect context',
    title: 'Start with what you choose to share.',
    summary: 'Start by talking with Sia. With your permission, routines and availability can add context about what you’d make time for.',
    label: 'Demo context', example: 'Conversation included · Sample availability · Kuala Lumpur'
  },
  {
    id: 'sia', phase: 'Meet Sia',
    title: 'It starts with a conversation.',
    summary: 'Sia asks both people what they enjoy and what they’re looking for, then follows up on what each person says.',
    label: 'Sia asks', example: '“What’s a moment from your life you’d tell me about to help me understand who you are?”',
    art: ['sia.png', 'Silver winged character used for the agent in the prototype']
  },
  {
    id: 'review', phase: 'What I heard',
    title: 'See what Sia heard.',
    summary: 'Review the profile Sia builds from your conversation. Correct what it captured and choose which details your agent can share.',
    label: 'Example note', example: '“I prefer small groups where conversation comes easily.”'
  },
  {
    id: 'boundaries', phase: 'Sharing & boundaries',
    title: 'You decide what goes further.',
    summary: 'Each person opts in and sets their own boundaries. Sia explores with the details they chose to share. You can pause at any time.',
    label: 'Sharing controls', example: 'Share with other agents · Keep between you and Sia'
  },
  {
    id: 'check-in', phase: 'Today’s check-in',
    title: 'What feels right today?',
    summary: 'A quick check-in lets Sia account for today’s energy and mood alongside your longer-term preferences.',
    label: 'Today’s answer', example: '“I’m up for tea and a chat after the gig.”'
  },
  {
    id: 'world', phase: 'Your World Box',
    title: 'Sia explores a small world.',
    summary: 'Sia explores a simulated Kuala Lumpur neighbourhood with other agents. Shared preferences can surface a potential introduction around a place or activity.',
    label: 'Simulated activity', example: 'Two agents stop for tea at a mamak after a gig. One mentions the encore. The other offers a song for the ride home.',
    art: ['world.jpg', 'Illustrated neighbourhood from Euan’s simulated Kuala Lumpur walkthrough']
  },
  {
    id: 'question', phase: 'A quick question',
    title: 'When Sia is unsure, it asks.',
    summary: 'A potential idea surfaces a preference Sia hasn’t learned yet. You can answer or leave it open.',
    label: 'Sia asks', example: '“Would you be up for a gig together, or would you prefer to start with tea?”'
  },
  {
    id: 'opening', phase: 'An opening',
    title: 'An evening worth showing up for.',
    summary: 'Sia explains what the two people have in common and why the plan fits their preferences and boundaries.',
    label: 'Example opening', example: 'Tea at Mamak Rasa. You both enjoyed the gig and wanted somewhere quiet to talk afterward.'
  },
  {
    id: 'plan', phase: 'Your plans',
    title: 'The next move is yours.',
    summary: 'Each person sees Sia’s reason for the introduction and can privately accept or pass. The current demo uses a sample plan.',
    label: 'Sample plan', example: 'Mamak, a chat, and a little space in your evening.'
  },
  {
    id: 'reflection', phase: 'After the moment',
    title: 'Tell Sia how it felt.',
    summary: 'Tell Sia what happened and how it felt. Your feedback can shape the next suggestion, including when you decided to stay home.',
    label: 'Example reflection', example: '“I liked the small group. Next time I’d go a little earlier.”'
  },
  {
    id: 'pilot', phase: 'What we’ll test',
    title: 'Would you take the introduction?',
    summary: 'In an opt-in pilot, ask each person privately whether they would meet and how unexpected the suggestion felt.',
    label: 'What we want to learn', example: 'What made you curious? What did Sia miss?'
  },
  {
    id: 'close', phase: 'Closing',
    title: 'Good things happen when you show up.',
    summary: 'Serendipity helps people turn what feels right today into a chance to connect in real life.',
    label: 'Team Ignite', example: 'Serendipity, with Sia.'
  }
];

const get = id => document.getElementById(id);
const previous = get('previous');
const next = get('next');
const stageSlide = get('slide');
const art = get('art');
const frownPreview = new Image();
frownPreview.src = slides.find(slide => slide.revealArt).revealArt[0];
const photoNotes = [...document.querySelectorAll('.photo-notes li')];
let index = 0;
let revealedNotes = 0;

function render(focus = false) {
  index = Math.max(0, slides.findIndex(slide => '#' + slide.id === location.hash));
  const slide = slides[index];
  get('phase').textContent = slide.phase;
  get('headline').textContent = slide.title;
  get('summary').textContent = slide.summary;
  get('example-label').textContent = slide.label;
  get('example').textContent = slide.example;
  art.hidden = !slide.art;
  if (slide.art) {
    [art.src, art.alt] = slide.art;
  }
  stageSlide.dataset.slide = slide.id;
  delete stageSlide.dataset.artRevealed;
  revealedNotes = 0;
  photoNotes.forEach(note => note.removeAttribute('data-revealed'));
  previous.disabled = index === 0;
  next.disabled = index === slides.length - 1;
  if (focus) get('headline').focus({ preventScroll: true });
}

function go(position) {
  if (slides[position]) location.hash = slides[position].id;
}

function advance() {
  const slide = slides[index];
  if (slide.id === 'photo' && revealedNotes < photoNotes.length) {
    photoNotes[revealedNotes].setAttribute('data-revealed', '');
    revealedNotes += 1;
    return;
  }
  if (slide.revealArt && !stageSlide.dataset.artRevealed) {
    [art.src, art.alt] = slide.revealArt;
    stageSlide.dataset.artRevealed = 'true';
    return;
  }
  go(index + 1);
}

previous.addEventListener('click', () => go(index - 1));
next.addEventListener('click', advance);
stageSlide.addEventListener('click', event => {
  const slide = slides[index];
  if ((slide.id === 'photo' || slide.revealArt) && !event.target.closest('button')) advance();
});
window.addEventListener('hashchange', () => render(true));

document.addEventListener('keydown', event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === ' ' && event.target.closest('button')) return;
  switch (event.key) {
    case 'ArrowRight': case 'PageDown': case ' ':
      if (!event.repeat) advance();
      break;
    case 'ArrowLeft': case 'PageUp': go(index - 1); break;
    case 'Home': go(0); break;
    case 'End': go(slides.length - 1); break;
    case 'f': case 'F':
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else document.documentElement.requestFullscreen?.().catch(() => {});
      break;
    default: return;
  }
  event.preventDefault();
});

render();
