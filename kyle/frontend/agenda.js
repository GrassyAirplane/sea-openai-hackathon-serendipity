// The calendar can browse another week without advancing the simulation clock.
const agenda = {week:null, resident:null, key:'', result:null, selected:null, initialized:false};
function mondayOf(day){return day-(dateFor(day).getUTCDay()+6)%7}
function dayLabel(day,options){
  return dateFor(day).toLocaleDateString('en-GB',{...options,timeZone:'UTC'})
}
function venueLabel(id){return parcels[id]?.label||id}
function browseAgenda(week,selected=null){
  stop();agenda.week=week;agenda.selected=selected;refreshAgenda()
}
function initAgenda(){
  $('#agenda').hidden=false;
  const picker=$('#agenda-person');
  for(const id of viewer?[viewer]:data.roster){
    const option=el('option',name(id));option.value=id;picker.append(option)
  }
  picker.disabled=Boolean(viewer);
  picker.onchange=()=>{stop();inspectedTraveller=picker.value;render()};
  $('#prev-week').onclick=()=>browseAgenda(agenda.result.monday-7);
  $('#next-week').onclick=()=>browseAgenda(agenda.result.monday+7);
  $('#agenda-now').onclick=()=>browseAgenda(null);
  agenda.initialized=true
}
async function refreshAgenda(){
  if(!agenda.initialized)initAgenda();
  const id=viewer||inspectedTraveller||data.roster[0];
  if(agenda.resident!==id){agenda.resident=id;agenda.selected=null}
  $('#agenda-person').value=id;
  const week=agenda.week??mondayOf(data.day), key=id+'/'+week;
  if(agenda.key===key){if(agenda.result)drawWeek();return}
  agenda.key=key;agenda.result=null;
  $('#week-grid').replaceChildren();$('#slot-detail').textContent='Loading week…';
  $('#prev-week').disabled=true;$('#next-week').disabled=true;
  $('#week-label').textContent=dayLabel(Math.max(1,week),{day:'numeric',month:'short'})+' – '+
    dayLabel(Math.min(data.days,week+6),{day:'numeric',month:'short',year:'numeric'});
  try{
    const query=new URLSearchParams({resident:id,day:Math.max(1,week)});
    const response=await fetch('/calendar.json?'+query);
    if(!response.ok)throw Error();
    const result=await response.json();
    if(agenda.key!==key)return;
    agenda.result=result;drawWeek()
  }catch(error){
    if(agenda.key===key){agenda.key='';$('#slot-detail').textContent='Calendar unavailable. Select Replay week to retry.'}
  }
}
function slotView(slot){
  const clock=ticks[step].tick, elapsed=slot.tick<=clock;
  const plan=slot.booking?.source_tick<=clock?slot.booking:null;
  const venue=plan?.venue||(elapsed?slot.actual:slot.planned);
  const activity=plan?.kind||(elapsed?slot.activity:slot.routine);
  return {elapsed,plan,venue,activity,people:plan?plan.participants.filter(p=>p!==agenda.resident):
    elapsed?slot.meetings.flatMap(m=>m.people):[]}
}
function drawWeek(){
  const {monday,hours,slots}=agenda.result, table=$('#week-grid');
  $('#prev-week').disabled=monday<=1;$('#next-week').disabled=monday+7>data.days;
  const selected=slots.find(s=>s.tick===agenda.selected)||slots.find(s=>s.tick===ticks[step].tick)||slots[0];
  const head=el('tr');head.append(el('th','KL'));
  for(let day=monday;day<monday+7;day++){
    const th=el('th',dayLabel(day,{weekday:'short'}));
    th.append(el('small',dayLabel(day,{day:'numeric',month:'short'})));
    if(day===data.day)th.className='replay-day';head.append(th)
  }
  const thead=el('thead');thead.append(head);const tbody=el('tbody');
  for(const hour of hours){
    const row=el('tr'),time=el('th',hour);time.scope='row';row.append(time);
    for(let day=monday;day<monday+7;day++){
      const cell=el('td'),slot=slots.find(s=>s.time===hour&&s.day===day);row.append(cell);
      if(!slot)continue;
      const v=slotView(slot);
      const b=control(null,()=>{stop();agenda.selected=slot.tick;drawWeek()},'agenda-slot');
      b.dataset.kind=v.plan?'booked':v.elapsed?'recorded':'routine';
      b.setAttribute('aria-pressed',String(slot===selected));
      b.setAttribute('aria-label',[dayLabel(day,{weekday:'long',month:'short',day:'numeric'}),hour,v.activity,venueLabel(v.venue),...v.people.map(name)].filter(Boolean).join(', '));
      b.append(el('strong',v.plan?v.plan.kind:venueLabel(v.venue)||'Unrecorded'));
      if(v.plan)b.append(el('small','With '+v.people.map(name).join(', ')));
      else if(v.people.length)b.append(el('small','Met '+v.people.map(name).join(', ')));
      else if(v.activity)b.append(el('small',v.activity.split(' · ')[0]));
      cell.append(b)
    }
    tbody.append(row)
  }
  table.replaceChildren(thead,tbody);
  showSlot(selected)
}
function showSlot(slot){
  const box=$('#slot-detail'),v=slotView(slot);
  box.replaceChildren(el('h3',dayLabel(slot.day,{weekday:'long',day:'numeric',month:'short'})+' · '+slot.time));
  box.append(el('p',[v.activity,venueLabel(v.venue)].filter(Boolean).join(' · ')||'No routine recorded for this slot.'));
  if(v.plan){
    box.append(el('p','With '+v.people.map(name).join(', ')+' · '+(v.elapsed?'Attended':'Scheduled'),'agenda-with'));
    box.append(el('p','Original routine: '+slot.routine+' at '+venueLabel(slot.planned)));
    for(const line of v.plan.quotes)box.append(el('blockquote',name(line.speaker)+' · “'+line.text+'”'));
    box.append(control('View invitation · '+dayLabel(v.plan.source_day,{month:'short',day:'numeric'}),
      ()=>revisitRelationScene({id:v.plan.source_id,day:v.plan.source_day}),'secondary'))
  }else if(v.elapsed&&slot.planned&&slot.actual!==slot.planned){
    box.append(el('p','Original destination: '+venueLabel(slot.planned)+'. Moved to an available alternative.'))
  }
  if(v.elapsed){
    for(const encounter of slot.meetings)box.append(control('Conversation with '+encounter.people.map(name).join(', '),
      ()=>revisitRelationScene({day:slot.day,id:encounter.id}),'secondary'));
    for(const invite of slot.invitations)box.append(control('Booked '+invite.kind.toLowerCase()+' with '+
      invite.participants.filter(id=>id!==agenda.resident).map(name).join(', ')+' · '+dayLabel(invite.day,{day:'numeric',month:'short'}),
      ()=>browseAgenda(mondayOf(invite.day),invite.tick),'secondary'))
  }
}
