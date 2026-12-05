const ryanPortrait = ['tennis-photo.png', 'Ryan on the tennis court'];

const slides = [
  {
    id: 'welcome', titleCard: true, phase: '', title: 'Sia', summary: '',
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
    id: 'dating-headlines', phase: '', title: 'Modern dating in the headlines',
    summary: '', label: '', example: ''
  },
  {
    id: 'pain-points', phase: '', title: 'Dating pain points',
    summary: '', label: '', example: ''
  },
  {
    id: 'serendipity-in-action', titleCard: true, phase: '', title: 'Serendipity in action',
    summary: '', label: '', example: ''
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
  stageSlide.classList.toggle('title-card', Boolean(slide.titleCard));
  get('signature-label').textContent = slide.titleCard ? slide.title : 'Sia';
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
