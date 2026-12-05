const $ = id => document.getElementById(id);
const recording = location.pathname === '/recorder/';
const source = recording ? $('download') : $('selfie-preview');
const panel = $('avatar-panel');
const button = $('create-avatar');
let selected = '', key = '', generation = 0;

function refresh() {
  const url = recording ? source.getAttribute('href') : source.getAttribute('src');
  const available = Boolean(url) && (recording ? !source.hidden : !$('saved').hidden);
  panel.hidden = !available;
  if (url === selected) return;
  generation++;
  selected = url;
  key = crypto.randomUUID();
  button.disabled = false;
  $('avatar-preview').hidden = $('avatar-files').hidden = true;
  $('avatar-files').replaceChildren();
  $('avatar-status').textContent = '';
}
const observer = new MutationObserver(refresh);
observer.observe(source,{attributes:true,attributeFilter:['href','src','hidden']});
if (!recording) observer.observe($('saved'),{attributes:true,attributeFilter:['hidden']});
refresh();
async function result(response) {
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'The avatar service is unavailable.');
  return data;
}
button.onclick = async () => {
  const run = generation;
  button.disabled = true;
  try {
    $('avatar-status').textContent = recording ? 'Uploading your recording…' : 'Uploading your portrait…';
    const blob = await (await fetch(selected)).blob();
    let job = await result(await fetch('/v1/avatars', {method:'POST', body:blob,
      headers:{'Content-Type':blob.type.split(';')[0], 'X-Avatar-Consent':'openai-portrait','Idempotency-Key':key}}));
    while (run === generation && ['queued','processing'].includes(job.status)) {
      $('avatar-status').textContent = job.status==='queued'?'Your avatar is queued.':'Creating the reference and fitting your character…';
      await new Promise(resolve=>setTimeout(resolve,2000));
      if(run !== generation) return;
      job = await result(await fetch(job.status_url,{cache:'no-store'}));
    }
    if (run !== generation) return;
    if (job.status !== 'ready') {
      key = crypto.randomUUID();
      throw new Error(job.error || 'Could not create this avatar.');
    }
    $('avatar-preview').src = job.artifacts['preview.png'];
    $('avatar-preview').hidden = false;
    for (const [file,label] of [['avatar.glb','Download GLB'],['avatar.blend','Open in Blender'],['reference.png','Modeling reference']]) {
      const link = document.createElement('a');
      link.href = job.artifacts[file];
      link.download = file;
      link.textContent = label;
      $('avatar-files').append(link);
    }
    $('avatar-files').hidden = false;
    $('avatar-status').textContent = 'Your avatar is ready.';
  } catch (error) {
    if(run===generation) {
      $('avatar-status').textContent = error.message;
      button.disabled = false;
    }
  }
};
