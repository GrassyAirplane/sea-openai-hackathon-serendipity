// Kyle owns decisions and dialogue; CitySimulation owns physical travel.
export class KylePlayback {
  // With a focus resident, playback waits for and voices only that resident's meetings.
  constructor(sim,data,saved={},focus=data.protagonist?.id||null){
    if(!Array.isArray(data.ticks)||!data.ticks.length)throw Error('Kyle returned no simulation ticks');
    this.sim=sim;this.data=data;this.focus=sim.people.some(p=>p.id===focus)?focus:null;this.index=Math.min(saved.index||0,data.ticks.length-1);this.arrivedAt=saved.arrivedAt??null;this.done=!!saved.done;this.report=null;
    this.sim.scheduleMode=true;this.apply();
  }
  get tick(){return this.data.ticks[this.index];}
  apply(){this.report=this.sim.applyKyleTick(this.tick);if(this.report.unknownVenues.length||this.report.unknownResidents.length)throw Error('Kyle replay does not match the city roster or venues');}
  get events(){return (this.tick.encounters||[]).filter(event=>!this.focus||event.participants.includes(this.focus));}
  seek(index){
    this.index=Math.max(0,Math.min(this.data.ticks.length-1,index));this.done=false;this.apply();
    for(const row of this.tick.agents||[]){
      const p=this.sim.people.find(p=>p.id===row.persona_id),v=this.sim.venue(row.location==='home'?['terraces','flats','pool'][p.index%3]:row.location);
      Object.assign(p,{destination:v.id,venueId:v.id,zone:v.zone,mode:'inside',position:[...v.entry],route:[],routeIndex:0,seatIndex:null,timer:20});
    }
    this.arrivedAt=this.sim.time;
  }
  get pending(){const cast=this.focus&&new Set([this.focus,...this.events.flatMap(event=>event.participants)]);return (this.tick.agents||[]).filter(row=>{if(cast&&!cast.has(row.persona_id))return false;const p=this.sim.people.find(p=>p.id===row.persona_id),v=this.sim.venue(row.location==='home'?['terraces','flats','pool'][p?.index%3]:row.location);return !p||p.venueId!==v?.id||!['inside','stroll'].includes(p.mode);});}
  get turns(){return this.events.flatMap(event=>(event.turns||[]).map(turn=>({...turn,venue_id:event.venue_id,participants:event.participants,encounterId:event.id})));}
  step(){
    if(this.sim.paused||this.done)return;
    if(this.pending.length){this.arrivedAt=null;return;}
    if(this.arrivedAt===null)this.arrivedAt=this.sim.time;
    if(this.sim.time-this.arrivedAt<Math.max(12,this.turns.length*4))return;
    if(this.index===this.data.ticks.length-1){this.done=true;return;}
    this.index++;this.arrivedAt=null;this.apply();
  }
  utterance(){
    if(this.arrivedAt===null||this.pending.length)return null;
    const turn=this.turns[Math.floor((this.sim.time-this.arrivedAt)/4)];if(!turn)return null;
    const venue=this.sim.venue(turn.venue_id);
    return (turn.participants||[]).every(id=>this.sim.people.some(p=>p.id===id&&p.venueId===venue?.id))?turn:null;
  }
  status(){return `${this.data.source||'Kyle simulation'} · day ${this.tick.day||this.data.day||1} ${this.tick.time} · ${this.done?'day complete':this.pending.length+' travelling'}`;}
  snapshot(){return {data:this.data,index:this.index,arrivedAt:this.arrivedAt,done:this.done};}
}
