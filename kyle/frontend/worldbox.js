const data=JSON.parse(document.querySelector('#run-data').textContent);
let {ticks,matches}=data;
const {venues}=data;
const klLayout=data.layout;
const parcels=klLayout?klParcels(klLayout):classicParcels;
const mapWidth=klLayout?KL_WIDTH:480, mapHeight=klLayout?KL_HEIGHT:300;
let inspectedTraveller=data.resident||null;
const $=s=>document.querySelector(s);
function el(tag,text,cls){const n=document.createElement(tag);if(text!=null)n.textContent=text;if(cls)n.className=cls;return n}
function control(text,fn,cls){const b=el('button',text,cls);b.onclick=fn;return b}
const name=id=>id.charAt(0).toUpperCase()+id.slice(1);
const pairName=ids=>ids.map(name).join(' + ');
const viewer=data.resident;
const locationOf=tick=>tick.agents.find(a=>a.persona_id===viewer)?.location;
function switchView(key,value){
  const url=new URL(location.href);
  if(value)url.searchParams.set(key,value);else url.searchParams.delete(key);
  if(key==='resident')url.searchParams.set('tick',step+1);else url.searchParams.delete('tick');
  location.assign(url)
}
const history=new Map();
ticks.forEach((tick,i)=>tick.encounters.forEach(e=>history.set(e.id,{step:i,event:e})));
let step=ticks.findIndex(t=>venues.every(v=>t.agents.some(a=>a.location===v.id)));
if(step<0)step=0;
const requested=Number(new URLSearchParams(location.search).get('tick'));
if(Number.isInteger(requested)&&requested>=1&&requested<=ticks.length)step=requested-1;
let selectedVenue=locationOf(ticks[step])||ticks[step].encounters[0]?.venue_id||venues[0].id;
let encounterId=null,matchIndex=0,evidenceIndex=0,timer=null;
const venueButtons=new Map(),residents=new Map(),reviews=new Map();
let playing=false, loadVersion=0;
const percent=(n,d)=>(100*n/d)+'%';
function stop(){playing=false;loadVersion++;clearTimeout(timer);timer=null;$('#play').textContent='▶ PLAY'}
function savePosition(){
  const url=new URL(location.href);url.searchParams.set('tick',step+1);
  if(data.days>1)url.searchParams.set('day',data.day);
  url.searchParams.delete('scene');url.searchParams.delete('autoplay');
  window.history.replaceState(null,'',url)
}
function go(next){
  step=next;encounterId=null;
  if(viewer)selectedVenue=locationOf(ticks[next]);
  render();savePosition()
}
function select(event){stop();selectedVenue=event.venue_id;encounterId=event.id;render()}
let lastMapTick=null;
function drawMap(tick,active){
  const occupants=new Map();
  for(const a of tick.agents){
    if(!occupants.has(a.location))occupants.set(a.location,[]);
    occupants.get(a.location).push(a.persona_id)
  }
  for(const venue of venues){
    const b=venueButtons.get(venue.id);if(!b)continue;
    const closed=!venue.hours.includes(tick.time);
    b.setAttribute('aria-pressed',String(venue.id===selectedVenue));b.classList.toggle('closed',closed);
    b.title=viewer?venue.name:venue.name+' · '+(closed?'Closed':(occupants.get(venue.id)||[]).length+' residents');
    b.querySelector('small').textContent=closed?' · CLOSED':'';
    const event=venue.id===selectedVenue?active:tick.encounters.find(e=>e.venue_id===venue.id);
    const speech=b.querySelector('.speech');
    speech.hidden=!!klLayout||!event?.turns.length;
    if(!speech.hidden)speech.textContent=event.turns[0].text;
  }
  // Spread each venue's occupants across two rows so names remain legible at capacity.
  for(const sprite of residents.values())sprite.hidden=true;
  for(const [place,ids] of occupants){
    const box=parcels[place];
    ids.forEach((id,i)=>{
      const sprite=residents.get(id);
      sprite.hidden=!box;if(!box)return;
      const row=Math.floor(i/3),col=i%3,n=Math.min(ids.length-row*3,3);
      const x=box.x+box.w*(col+1)/(n+1);
      const y=box.y+box.h*(klLayout?(row===0?.85:.99):(row===0?.68:.94));
      sprite.style.left=percent(x,mapWidth);sprite.style.top=percent(y,mapHeight);
      if(klLayout && tick.tick===lastMapTick+1 && lastMapTick!==null && !matchMedia('(prefers-reduced-motion: reduce)').matches){
        const journey=tick.agents.find(a=>a.persona_id===id)?.journey;
        if(journey && journey.origin!==journey.destination){
          const path=routePoints(journey,parcels);
          path[path.length-1]=[x,y];
          sprite.getAnimations().forEach(animation=>animation.cancel());
          sprite.animate(path.map(([px,py])=>({left:percent(px,mapWidth),top:percent(py,mapHeight)})),
                         {duration:1400,easing:'linear'})
        }
      }
    })
  }
  lastMapTick=tick.tick;
  const home=occupants.get('home')||[];
  if(viewer){$('#run').textContent=name(viewer)+' · '+name(data.run_type||'test')+' run';return}
  $('#run').textContent=(home.length?'HOME: '+home.map(name).join(', ')+'  ·  ':'')+(data.run_type||'test').toUpperCase()+' RUN · SEED '+tick.seed+'  /  '+data.run;
}
function meter(value,color){const bar=el('span',null,'meter');bar.style.setProperty('--value',100*Math.max(0,Math.min(value,1))+'%');if(color)bar.style.setProperty('--tone',color);return bar}
function showConversation(tick,event){
  $('#encTime').textContent=tick.time;
  $('#encTitle').textContent=(parcels[selectedVenue]?.label||selectedVenue).toUpperCase()+(event?'  /  '+pairName(event.participants):'');
  if(klLayout){
    const parcel=parcels[selectedVenue];
    if(parcel)$('#encTitle').textContent=parcel.label+' · '+parcel.category+' · '+parcel.district+(event?' / '+pairName(event.participants):'');
  }
  const list=$('#turns');list.replaceChildren();
  if(!event){list.append(el('p','No conversation recorded here at this tick.','muted'));return}
  const social=event.social_context;
  if(social){
    const text=social.kind==='advice'
      ? name(social.owner)+' asks '+name(social.advisor)+' for advice about '+name(social.subject)
      : name(social.owner)+' remembers '+name(social.advisor)+'’s advice: “'+social.quote+'”';
    list.append(el('p',text,'meta'));
  }
  for(const [index,t] of event.turns.entries()){
    if(index===event.gpt_from_turn)list.append(el('small',index===0?'GPT-generated conversation':'GPT conversation continuation','meta'));
    const line=el('div',null,'line');line.append(el('strong',name(t.speaker)),el('span',t.text));list.append(line)}
}
function showFeed(tick,active){
  const feed=$('#feed');feed.replaceChildren();
  if(!tick.encounters.length)feed.append(el('p','No encounters this tick.','muted'));
  for(const e of tick.encounters){
    const b=control(null,()=>select(e),'feedrow');
    b.setAttribute('aria-pressed',String(e===active));
    b.append(el('span',tick.time+' '+(parcels[e.venue_id]?.label||e.venue_id).toUpperCase(),'meta'),el('span',pairName(e.participants),'pair'));
    if(e.turns.length)b.append(el('span','“'+e.turns[0].text+'”','brief'));
    if(viewer){feed.append(b);continue}
    const bars=el('div',null,'bars');
    const [a,c]=e.participants;
    for(const [src,dst] of [[a,c],[c,a]]){
      const score=e.affinity.find(s=>s.source===src&&s.target===dst);if(!score)continue;
      const label=el('span',name(src).slice(0,1)+'→'+name(dst).slice(0,1));label.title=name(src)+' to '+name(dst);
      bars.append(label,meter(score.score),el('span',score.score.toFixed(2)))
    }
    b.append(bars);feed.append(b)
  }
}
function stat(parent,label,display,value,color){const row=el('div',null,'statline');row.append(el('span',label),el('b',display));const bar=meter(value,color);bar.classList.add('wide');parent.append(row,bar)}
function showMatch(){
  const panel=$('#match');panel.replaceChildren();
  if(!matches.length){panel.append(el('p',viewer?'No suggested introduction for you yet.':'No shortlisted pairs saved for this run.','sub'));return}
  const m=matches[matchIndex], [a,b]=m.participants, edges=data.summary?.graph||ticks[ticks.length-1].graph||[];
  if(viewer){
    const other=name(m.participants.find(id=>id!==viewer));
    panel.append(el('h3',other,'matchname'),el('p','Your agents met '+m.encounters+' time'+(m.encounters===1?'':'s')+'.','sub'))
  }else panel.append(el('h3',pairName(m.participants),'matchname'),el('p','Rank '+(matchIndex+1)+' / '+matches.length+' · '+m.encounters+' meetings · mutual '+m.mutual.toFixed(3),'sub'));
  for(const [src,dst] of [[a,b],[b,a]]){
    const edge=edges.find(e=>e.source===src&&e.target===dst);
    if(edge)stat(panel,name(src)+' → '+name(dst),edge.mean_affinity.toFixed(2),edge.mean_affinity,'#f68cae')
  }
  if(m.summary){
    panel.append(el('h4','Why this introduction'),el('p',m.summary,'why-summary'));
    for(const scene of m.scenes||[]){
      const details=el('details',null,'match-scene');
      const place=parcels[scene.venue]?.label||scene.venue;
      details.append(el('summary','Day '+scene.day+' · '+scene.time+' · '+place+'  +'+scene.delta.toFixed(3)));
      details.append(el('p',scene.reason+' Updating the graph changed the simulated score from '+
        scene.before.toFixed(3)+' to '+scene.after.toFixed(3)+'.'));
      for(const q of scene.quotes)details.append(el('blockquote',name(q.speaker)+': “'+q.text+'”'));
      details.append(control('Replay this scene',()=>{
        if(history.has(scene.id)){
          const entry=history.get(scene.id);step=entry.step;select(entry.event);
          $('#encTitle').scrollIntoView({block:'nearest'});
        }else{
          const url=new URL(location.href);url.searchParams.set('day',scene.day);
          url.searchParams.set('scene',scene.id);location.assign(url)
        }
      }));
      panel.append(details)
    }
  }
  const buttons=el('div',null,'actions');
  const ids=m.encounter_ids.filter(id=>history.has(id));
  if(ids.length)buttons.append(control((data.summary?'▸ Day evidence ':'▸ Evidence ')+(evidenceIndex%ids.length+1)+'/'+ids.length,()=>{
    const entry=history.get(ids[evidenceIndex%ids.length]);evidenceIndex++;step=entry.step;select(entry.event);
  }));
  if(matches.length>1)buttons.append(control('Next match ›',()=>{matchIndex=(matchIndex+1)%matches.length;evidenceIndex=0;showMatch()},'secondary'));
  panel.append(buttons);
  const review=el('div',null,'actions review');
  const key=JSON.stringify(m.participants);
  for(const choice of (viewer?['Interested','Pass']:['Approve','Not now'])){
    const b=control(choice,()=>{reviews.set(key,choice);showMatch()},'secondary');
    b.setAttribute('aria-pressed',String(reviews.get(key)===choice));review.append(b)
  }
  review.append(el('span',reviews.has(key)?'Saved for this session':'Demo decision','meta'));
  panel.append(review);
}
function showTrips(tick){
  const list=$('#trips');list.replaceChildren();
  const travellers=tick.agents.filter(a=>a.journey);
  const selected=travellers.find(a=>a.persona_id===inspectedTraveller);
  highlightTrip(selected?.journey,parcels);
  const profileId=viewer||selected?.persona_id||travellers[0]?.persona_id;
  const profile=klLayout.residents?.[profileId],card=$('#profile-card');
  card.hidden=!profile;
  if(profile){
    card.querySelector('summary').textContent=name(profileId)+' · Resident profile';
    const box=$('#profile-content');box.replaceChildren();
    const week=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
    const bookings=(profile.commitments||[]).map(c=>week[c.day]+' '+c.time+' · '+c.activity);
    for(const text of [profile.occupation+' · '+profile.workdays.map(i=>week[i]).join(', '),
      profile.bio,profile.habits,'Current project: '+profile.project,
      'Off-duty favourites: '+profile.days_off.map(v=>parcels[v].label).join(', '),
      'Conversation: '+profile.temperament+'. Values: '+profile.values.join(', ')+'.',...bookings])box.append(el('p',text));
  }
  for(const agent of travellers){
    const j=agent.journey, modes=j.legs.map(leg=>leg[0]).join(' + ')||'Stay';
    const b=control(null,()=>{inspectedTraveller=agent.persona_id;selectedVenue=j.destination;encounterId=null;render()},'trip');
    b.setAttribute('aria-pressed',String(agent===selected));
    b.append(el('strong',name(agent.persona_id)),el('span',modes),el('small',parcels[j.origin].label+' → '+parcels[j.destination].label));
    if(agent.activity)b.append(el('small',agent.activity,'leg'));
    if(agent===selected)for(const [mode,from,to] of j.legs){
      b.append(el('small',mode+' · '+from+' → '+to,'leg'))
    }
    list.append(b)
  }
}
function render(){
  const tick=ticks[step], active=tick.encounters.find(e=>e.id===encounterId)||tick.encounters.find(e=>e.venue_id===selectedVenue);
  $('#clock').textContent=tick.time;$('#tick').textContent='TICK '+(step+1)+'/'+ticks.length;
  $('#count').textContent=viewer?name(viewer)+' · My day':'♥ MATCHES: '+matches.length;
  [...$('#timeline').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(i===step)));
  if(klLayout){
    showTrips(tick);
    if(data.days>1)refreshAgenda()
  }
  if(data.relationship_history)refreshRelationships(tick);
  drawMap(tick,active);showConversation(tick,active);showFeed(tick,active);showMatch();
  const metrics=$('#metrics');metrics.replaceChildren();
  if(data.relationship_history){
    const link=el('a','Explore relationship history ↓','metrics-link');link.href='#relationships';
    metrics.append(link)
  }
  if(viewer){
    const seen=new Set(),places=new Set();
    let conversations=0;
    for(const t of ticks.slice(0,step+1)){
      places.add(locationOf(t));
      for(const event of t.encounters){conversations++;for(const id of event.participants)if(id!==viewer)seen.add(id)}
    }
    places.delete('home');
    metrics.append(el('p',conversations+' conversations · '+seen.size+' people met','matchname'),
      el('p',places.size+' venues visited through '+tick.time,'sub'));
    return
  }
  const events=ticks.slice(0,step+1).reduce((sum,t)=>sum+t.encounters.length,0);
  const total=ticks.reduce((sum,t)=>sum+t.encounters.length,0),occupied=tick.agents.filter(a=>a.location!=='home'&&!['housing','flats','condo'].includes(parcels[a.location]?.kind)).length;
  stat(metrics,'Encounters logged',events+' / '+total,events/Math.max(total,1),'#efa173');
  stat(metrics,'Residents at venues',occupied+' / '+tick.agents.length,occupied/Math.max(1,tick.agents.length),'#89c6e9');
  stat(metrics,'Day progress',(step+1)+' / '+ticks.length,(step+1)/ticks.length,'#b99cde');
  if(data.summary){
    const s=data.summary;
    stat(metrics,'Eligible pairs met by day '+data.day,s.met+' / '+s.eligible,s.met/Math.max(1,s.eligible),'#ffc78c');
    stat(metrics,'Met on 3+ distinct days',s.repeated+' / '+s.eligible,s.repeated/Math.max(1,s.eligible),'#93e0ba');
  }
  metrics.append(el('div','Model calls: '+tick.llm_calls+'   ·   '+(tick.agent_mode==='hybrid'?'Hybrid season':tick.agent_mode==='gpt'?'GPT dialogue':'Offline dialogue'),'statline'))
}
const startDate=Date.parse((klLayout?.start_date||'2027-01-01')+'T00:00:00Z');
const dateFor=day=>new Date(startDate+(day-1)*86400000);
const iso=day=>dateFor(day).toISOString().slice(0,10);
function updateCalendar(){
  if(data.days===1)return;
  $('#day').textContent=dateFor(data.day).toLocaleDateString('en-GB',{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'}).toUpperCase();
  $('#position').textContent='Day '+data.day+' / '+data.days;
  $('#date').value=iso(data.day);$('#year').value=data.day;
  $('#yesterday').disabled=data.day===1;$('#tomorrow').disabled=data.day===data.days;
  $('#scope').textContent='THROUGH DAY '+data.day
}
async function loadDay(day){
  if(!Number.isInteger(day)||day<1||day>data.days){updateCalendar();return false}
  const version=++loadVersion;
  const url=new URL('/day.json',location.href);url.searchParams.set('day',day);
  if(viewer)url.searchParams.set('resident',viewer);
  try{
    const response=await fetch(url);
    if(!response.ok)throw new Error('Replay unavailable');
    const incoming=await response.json();
    if(version!==loadVersion)return false;
    Object.assign(data,incoming);ticks=incoming.ticks;matches=incoming.matches;
    history.clear();ticks.forEach((t,i)=>t.encounters.forEach(event=>history.set(event.id,{step:i,event})));
    matchIndex=0;evidenceIndex=0;selectedVenue=locationOf(ticks[0])||ticks[0].encounters[0]?.venue_id||selectedVenue;
    $('#play-status').textContent='';updateTimeline();updateCalendar();go(0);return true
  }catch(error){
    if(version===loadVersion){stop();updateCalendar();$('#play-status').textContent='Could not load day. Press Play to retry.'}
    return false
  }
}
function jump(day){stop();loadDay(day)}
if(data.days>1){
  $('#calendar').hidden=false;$('#year').max=data.days;
  $('#date').min=iso(1);$('#date').max=iso(data.days);
  $('#date').onchange=e=>jump(1+(e.target.valueAsNumber-startDate)/86400000);
  $('#year').oninput=e=>{$('#position').textContent='Day '+e.target.value+' / '+data.days};
  $('#year').onchange=e=>jump(Number(e.target.value));
  $('#yesterday').onclick=()=>jump(data.day-1);$('#tomorrow').onclick=()=>jump(data.day+1);
  updateCalendar()
}
for(const id of data.roster){
  const option=el('option',name(id)+' · My day');option.value=id;$('#perspective').append(option)
}
$('#perspective').value=viewer||'';
$('#perspective').onchange=e=>switchView('resident',e.target.value);
if(viewer){
  $('#feedTitle').textContent='▸ MY ENCOUNTERS';$('#matchTitle').textContent='♥ MY INTRODUCTION';
  $('#metricsTitle').textContent='▪ MY DAY SO FAR'
}
if(klLayout)setupKLMap();else paintCity();
for(const v of venues){
  const box=parcels[v.id];if(!box)continue;
  const b=control(null,()=>{stop();selectedVenue=v.id;encounterId=null;render()},'plot');
  Object.assign(b.style,{left:percent(box.x,mapWidth),top:percent(box.y,mapHeight),width:percent(box.w,mapWidth),height:percent(box.h,mapHeight)});
  const sign=el('span',box.label.toUpperCase(),'sign');sign.append(el('small'));
  const bubble=el('span',null,'speech');bubble.setAttribute('aria-hidden','true');
  b.append(sign,bubble);$('#venues').append(b);venueButtons.set(v.id,b)
}
for(const [i,id] of data.roster.entries()){
  const sprite=el('div',null,'person');sprite.hidden=true;sprite.classList.toggle('mine',id===viewer);
  sprite.append(avatar(id,i),el('span',name(id),'tag'));
  $('#people').append(sprite);residents.set(id,sprite)
}
function updateTimeline(){
  $('#timeline').replaceChildren(...ticks.map((t,i)=>control(t.time,()=>{stop();go(i)})))
}
updateTimeline();
function scheduleNext(){
  clearTimeout(timer);
  if(!playing)return;
  timer=setTimeout(async()=>{
    if(step+1<ticks.length)go(step+1);
    else if(data.day<data.days){if(!await loadDay(data.day+1))return}
    else {stop();return}
    if(data.day===data.days&&step===ticks.length-1){stop();$('#play-status').textContent='Replay complete';return}
    scheduleNext()
  },Number($('#speed').value))
}
async function play(){
  if(playing){stop();return}
  playing=true;$('#play').textContent='Ⅱ PAUSE';$('#play-status').textContent='';
  if(data.day===data.days&&step===ticks.length-1){
    if(data.days===1)go(0);else if(!await loadDay(1))return
  }
  scheduleNext()
}
$('#play').onclick=play;$('#speed').onchange=()=>{if(playing)scheduleNext()};
const deepScene=history.get(new URLSearchParams(location.search).get('scene'));
if(deepScene){step=deepScene.step;select(deepScene.event)}else render();
if(new URLSearchParams(location.search).get('autoplay')==='1')play();
