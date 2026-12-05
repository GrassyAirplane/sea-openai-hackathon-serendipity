// Share the city clock and the resident perspective, including when autoplay crosses midnight.
const relationState={resident:null,peer:null,direction:'all',offset:0,key:'',version:0};
function relationFilter(label,items,value,change){
  const wrapper=el('label',label+' ');
  const selector=el('select');selector.setAttribute('aria-label',label);
  for(const [id,title] of items){const option=el('option',title);option.value=id;selector.append(option)}
  selector.value=value;selector.onchange=()=>{stop();change(selector.value);refreshRelationships(ticks[step])};
  wrapper.append(selector);return wrapper
}
function relationControls(result){
  const bar=$('#rel-controls');bar.replaceChildren();
  if(!viewer){
    bar.append(relationFilter('Resident',data.roster.map(id=>[id,name(id)]),result.resident,id=>{
      inspectedTraveller=id;relationState.peer=null;relationState.offset=0;showTrips(ticks[step])
    }))
  }
  if(!result.peers.length)return;
  bar.append(relationFilter('Connection',result.peers.map(p=>[p.id,name(p.id)]),result.peer,id=>{
    relationState.peer=id;relationState.offset=0
  }));
  bar.append(relationFilter('Scenes',[['all','All meetings'],['gains','Score rose'],['drops','Score fell'],['shared','Unscored']],
    relationState.direction,d=>{relationState.direction=d;relationState.offset=0}))
}
function relationshipChart(points){
  const canvas=$('#rel-chart');canvas.hidden=points.length===0;if(canvas.hidden)return;
  const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
  ctx.clearRect(0,0,w,h);ctx.strokeStyle='#3d465b';
  for(const value of [0,.5,1]){const y=5+(1-value)*(h-10);ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke()}
  ctx.strokeStyle='#92e8bb';ctx.lineWidth=2;ctx.beginPath();
  for(const [i,[day,score]] of points.entries()){
    const x=3+(day-points[0][0])*(w-6)/Math.max(1,points[points.length-1][0]-points[0][0]);
    const y=5+(1-score)*(h-10);
    if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
    if(points.length===1){ctx.fillStyle='#92e8bb';ctx.fillRect(x-2,y-2,4,4)}
  }ctx.stroke();
  canvas.setAttribute('aria-label','Simulated connection score from day '+points[0][0]+' to day '+points[points.length-1][0])
}
function revisitRelationScene(e){
  stop();
  if(history.has(e.id)){const entry=history.get(e.id);step=entry.step;select(entry.event);$('#encTitle').scrollIntoView({block:'nearest'});return}
  const url=new URL(location.href);url.searchParams.set('day',e.day);url.searchParams.set('scene',e.id);
  url.searchParams.delete('autoplay');url.hash='encTitle';location.assign(url)
}
function scorePoints(n){return Number((n*100).toPrecision(3)).toString()}
function relationTimeline(result){
  const summary=$('#rel-summary'),list=$('#rel-events');summary.replaceChildren();list.replaceChildren();
  const p=result.peers.find(p=>p.id===result.peer);
  relationshipChart(result.daily_scores);
  if(!p){summary.append(el('p','No shared encounters recorded for '+name(result.resident)+' yet.'));return}
  const overview=el('div',null,'connections');
  for(const item of result.peers){
    const label=item.score===null?'Unscored':scorePoints(item.score)+' / 100';
    const b=control(name(item.id)+' · '+label,()=>{stop();relationState.peer=item.id;relationState.offset=0;
      relationState.direction='all';refreshRelationships(ticks[step])});
    b.setAttribute('aria-pressed',String(item.id===result.peer));overview.append(b)
  }
  summary.append(overview);
  summary.append(el('h3',name(result.resident)+' & '+name(p.id),'matchname'));
  summary.append(el('p',p.meetings+' meetings · '+p.days+' distinct days · '+p.places+' venues','sub'));
  summary.append(el('p',p.score===null?'Shared city encounters · No life-partner score':
    'Simulated connection: '+scorePoints(p.score)+' / 100 · '+p.scored+' scored exchanges'));
  if(!result.events.length)list.append(el('p','No scenes for this filter yet.','sub'));
  for(const [i,e] of result.events.entries()){
    const scored=e.after!=null, delta=scored?e.after-e.before:0;
    const change=scored?(Math.abs(delta)<1e-9?'Unchanged':(delta>0?'+':'−')+scorePoints(Math.abs(delta))+' pts'):'Shared encounter';
    const detail=el('details',null,'match-scene');
    detail.open=i===0;
    detail.append(el('summary','Day '+e.day+' · '+e.time+' · '+(parcels[e.venue]?.label||e.venue)+' · '+change));
    if(scored){
      detail.append(el('p',e.reason),el('p','This exchange: '+scorePoints(e.sample)+' / 100. Updated mutual score: '+
          scorePoints(e.before)+' → '+scorePoints(e.after)+'.'));
      if(e.directional_means){
        const weakest=Math.min(...e.directional_means),weight=1-Math.pow(.5,e.encounter_count);
        detail.append(el('p','Weaker directional average '+scorePoints(weakest)+' × repeat-meeting weight '+
          weight.toFixed(3)+' = '+scorePoints(e.after)+' points.','sub'))
      }
      for(const q of e.quotes)detail.append(el('blockquote',name(q.speaker)+': “'+q.text+'”'))
    }else detail.append(el('p','These agents were in the same conversation. No partner-score update was recorded for this pair.'));
    detail.append(control('Replay conversation',()=>revisitRelationScene(e)));list.append(detail)
  }
  if(result.total>6){
    const nav=el('div',null,'actions');
    for(const [label,move] of [['Newer',-6],['Older',6]]){
      const b=control(label,()=>{stop();relationState.offset+=move;refreshRelationships(ticks[step])},'secondary');
      b.disabled=relationState.offset+move<0||relationState.offset+move>=result.total;nav.append(b)
    }
    nav.append(el('span',(relationState.offset+1)+'–'+Math.min(relationState.offset+6,result.total)+' of '+result.total,'meta'));list.append(nav)
  }
}
async function refreshRelationships(tick){
  const s=relationState, resident=viewer||inspectedTraveller||data.roster[0];
  $('#relationships').hidden=false;
  if(s.resident!==resident){
    const query=new URLSearchParams(location.search);
    s.peer=s.resident===null?query.get('connection'):null;
    const requested=query.get('movement');
    s.direction=s.resident===null&&['gains','drops','shared'].includes(requested)?requested:'all';
    s.offset=0;s.resident=resident
  }
  if(s.tick!==tick.tick){s.offset=0;s.tick=tick.tick}
  const query=new URLSearchParams({resident,tick:tick.tick,direction:s.direction,offset:s.offset});
  if(s.peer)query.set('peer',s.peer);
  const key=query.toString();if(s.key===key)return;
  s.key=key;const version=++s.version;
  try{
    const response=await fetch('/relationships.json?'+query);if(!response.ok)throw Error();
    const r=await response.json();if(s.version!==version)return;
    if(s.peer&&!r.peers.some(p=>p.id===s.peer)){s.peer=null;s.offset=0;return refreshRelationships(tick)}
    s.peer=r.peer;
    relationControls(r);relationTimeline(r);
  }catch{
    if(s.version!==version)return;s.key='';$('#rel-summary').textContent='Relationship history could not load.';
    $('#rel-events').replaceChildren();$('#rel-chart').hidden=true
  }
}
