import {RailFrame} from './rail-frame.mjs';
const distance=(a,b)=>Math.hypot(...a.map((v,i)=>v-b[i]));
const copy=v=>JSON.parse(JSON.stringify(v));
const SEATS=[[-3.3,-1.1],[-2.8,-1.1],[-2.3,-1.1],[2.3,1.1],[2.8,1.1],[3.3,1.1]];

export class CitySimulation {
  constructor(plan,roster,snapshot){
    this.plan=plan;this.rail=new RailFrame(plan);this.time=0;this.events=[];this.paused=false;this.scheduleMode=false;
    this.train={phase:'dwell',clock:0,stop:'west',next:'east',x:this.rail.stopU(this.stop('west')),direction:1,doors:0};
    this.people=roster.map((p,i)=>({...p,index:i,position:[0,0,0],mode:'inside',zone:i%2?'east':'west',venueId:null,destination:null,timer:20+i*2,route:[],routeIndex:0,heading:0,visits:0}));
    this.nodes=new Map(plan.walkGraph.nodes.map(n=>[n.id,n]));this.adj=new Map([...this.nodes.keys()].map(id=>[id,[]]));
    for(const[a,b]of plan.walkGraph.edges){if(this.nodes.get(a).zone!==this.nodes.get(b).zone)throw Error('A walking edge crosses the river');this.adj.get(a).push(b);this.adj.get(b).push(a);}
    if(snapshot?.version===3&&snapshot.revision===plan.revision&&snapshot.people.length===roster.length){
      for(const key of ['time','train','people','paused','events','scheduleMode'])this[key]=snapshot[key];
    }else this.seed();
  }
  venue(id){return this.plan.venues.find(v=>v.id===id||v.kyleId===id);}
  stop(zone){return this.plan.stops.find(s=>s.zone===zone);}
  trainPosition(){return this.rail.world(this.train.x);}
  localToTrain(p){return this.rail.local(p,this.train.x);}
  log(type,p,extra={}){this.events.push({time:Math.round(this.time*10)/10,type,person:p?.id,...extra});if(this.events.length>120)this.events.shift();}
  seed(){
    const venues=this.plan.venues;
    for(const p of this.people){
      const v=this.venue(['terraces','flats','pool'][p.index%3])||venues[p.index%venues.length];
      p.venueId=v.id;p.zone=v.zone;p.position=[...v.entry];p.destination=v.id;p.mode='inside';p.timer=8+p.index*2;
      if(p.crowd)this.nextIntent(p);
    }
    // Small staged starter journeys; Kyle's controller replaces their destinations.
    for(const p of this.people.slice(0,5)){const v=venues.find(v=>v.zone!==p.zone);if(v)this.intent(p.id,v.id);}
  }
  nearest(position,zone){let best=null,d=Infinity;for(const n of this.nodes.values())if(n.zone===zone){const k=distance(position,n.p);if(k<d){d=k;best=n;}}return best;}
  route(start,end,zone){
    const a=this.nearest(start,zone),b=this.nearest(end,zone);if(!a||!b)throw Error('Missing walking zone');
    const scores=new Map([[a.id,0]]),previous=new Map(),open=new Set([a.id]);
    while(open.size){const u=[...open].reduce((x,y)=>scores.get(x)<scores.get(y)?x:y);open.delete(u);if(u===b.id)break;
      for(const v of this.adj.get(u)){const n=scores.get(u)+distance(this.nodes.get(u).p,this.nodes.get(v).p);if(n<(scores.get(v)??Infinity)){scores.set(v,n);previous.set(v,u);open.add(v);}}}
    if(!scores.has(b.id))throw Error('Destination is not walkable within this bank');
    const ids=[b.id];while(ids[0]!==a.id)ids.unshift(previous.get(ids[0]));
    return [[...start],...ids.map(id=>[...this.nodes.get(id).p]),[...end]].filter((p,i,all)=>!i||distance(p,all[i-1])>.03);
  }
  walk(p,route,goal,mode='walk'){p.route=route;p.routeIndex=distance(p.position,route[0])<.04?1:0;p.walkGoal=goal;p.mode=mode;}
  intent(personId,venueId){
    const p=this.people.find(p=>p.id===personId),v=this.venue(venueId==='home'?['terraces','flats','pool'][p?.index%3]:venueId);
    if(!p||!v)throw Error('Unknown resident or venue');
    if(p.destination===v.id&&(['walk','queue','boarding','ride','alighting','stroll'].includes(p.mode)||p.venueId===v.id))return;
    if(['ride','boarding','alighting'].includes(p.mode)){p.destination=v.id;return;}
    if(p.mode==='inside'&&p.venueId)p.position=[...this.venue(p.venueId).entry];
    p.destination=v.id;p.venueId=null;this.log('intent',p,{destination:v.id});
    if(p.zone===v.zone)this.walk(p,this.route(p.position,v.entry,p.zone),'venue');
    else{
      const s=this.stop(p.zone),u=this.rail.stopU(s),queue=this.rail.world(u+[-3.4,0,3.4][p.index%3],2.5);
      this.walk(p,[...this.route(p.position,s.entry,p.zone),s.rampFoot,s.rampTop,this.rail.world(u-2.5,2.5),queue],'queue');
    }
  }
  applyKyleTick(tick){
    const report={applied:[],unknownResidents:[],unknownVenues:[]};const rows=tick.agents||tick.residents||tick.people||[];
    for(const row of Array.isArray(rows)?rows:Object.values(rows)){
      const id=row.persona_id||row.id||row.person_id,destination=row.location||row.destination||row.go_to,p=this.people.find(p=>p.id===id);
      if(!p){report.unknownResidents.push(id);continue;}
      if(!this.venue(destination==='home'?['terraces','flats','pool'][p.index%3]:destination)){report.unknownVenues.push(destination);continue;}
      p.kyleControlled=true;this.intent(id,destination);p.activity=row.activity||'';p.journey=row.journey||null;report.applied.push(id);
    }
    return report;
  }
  stroll(p,v){p.venueId=v.id;p.zone=v.zone;const[x,y,z]=v.position;const pts=[[-.5,3],[.2,0],[-.4,-2],[.2,0]].map(a=>[a[0]+x,(y||0)+.16,a[1]+z]);this.walk(p,[[...p.position],...pts],'stroll','stroll');}
  nextIntent(p){
    if(this.scheduleMode&&(p.kyleControlled||!p.crowd)){p.timer=20;return;}
    const candidates=this.plan.venues.filter(v=>v.id!==p.venueId&&(p.crowd?v.zone===p.zone:(p.visits%3===0?v.zone!==p.zone:v.zone===p.zone)));
    if(candidates.length)this.intent(p.id,candidates[(p.index*7+p.visits)%candidates.length].id);
  }
  ridePosition(p){const seat=SEATS[p.seatIndex??p.index%SEATS.length];p.carSeat=[seat[0],0,seat[1]];p.position=this.rail.world(this.train.x+seat[0],seat[1]);p.heading=(seat[1]<0?0:Math.PI)+this.rail.yaw;}
  arrive(p){
    const goal=p.walkGoal;p.route=[];
    if(goal==='queue'){p.mode='queue';this.log('queue',p,{stop:p.zone});}
    else if(goal==='ride'){p.mode='ride';p.zone='transit';this.ridePosition(p);this.log('boarded',p,{stop:this.train.stop});}
    else if(goal==='alighted'){p.zone=this.train.stop;p.mode='walk';p.seatIndex=null;this.log('alighted',p,{stop:p.zone});const destination=p.destination;p.destination=null;this.intent(p.id,destination);}
    else if(goal==='stroll'){p.mode='inside';p.timer=8;}
    else{const v=this.venue(p.destination);p.venueId=v.id;p.zone=v.zone;p.mode='inside';p.timer=p.crowd?2+p.index%4:18;p.visits++;this.log('entered',p,{venue:v.id});if(!this.scheduleMode&&['park','trail'].includes(v.kind))this.stroll(p,v);}
  }
  move(p,dt){let budget=dt*(p.mode==='boarding'?1.2:1.65);while(budget>0&&p.routeIndex<p.route.length){const target=p.route[p.routeIndex],d=distance(p.position,target);if(d<.01){p.position=[...target];p.routeIndex++;continue;}const step=Math.min(d,budget);p.heading=Math.atan2(target[0]-p.position[0],target[2]-p.position[2]);p.position=p.position.map((v,i)=>v+(target[i]-v)*step/d);budget-=step;if(step===d)p.routeIndex++;}if(p.routeIndex>=p.route.length)this.arrive(p);}
  step(dt){
    if(!Number.isFinite(dt)||dt<0)throw Error('Invalid timestep');if(this.paused||!dt)return;
    if(dt>.15){for(let left=dt;left>1e-9;left-=.1)this.step(Math.min(.1,left));return;}
    this.time+=dt;const t=this.train;t.clock+=dt;const dwell=Math.max(14,this.plan.rail.dwellSeconds||14);
    if(t.phase==='dwell'){
      const transfer=this.people.some(p=>['boarding','alighting'].includes(p.mode));
      t.doors=Math.min(1,t.clock,Math.max(0,dwell-t.clock));if(transfer)t.doors=1;
      for(const p of this.people){
        if(p.mode==='ride'&&this.venue(p.destination)?.zone===t.stop&&t.clock>=1){
          const s=this.stop(t.stop),u=this.rail.stopU(s),dx=[-3.4,0,3.4][p.index%3];p.zone=t.stop;
          this.walk(p,[[...p.position],this.rail.world(t.x+p.carSeat[0],0),this.rail.world(t.x+dx,0),this.rail.world(t.x+dx,2.5),this.rail.world(u-2.5,2.5),s.rampTop,s.rampFoot,s.entry],'alighted','alighting');
        }
        const occupied=new Set(this.people.filter(q=>['ride','boarding','alighting'].includes(q.mode)).map(q=>q.seatIndex));
        const seatIndex=SEATS.findIndex((_,i)=>!occupied.has(i));
        if(p.mode==='queue'&&p.zone===t.stop&&t.clock>=4&&t.clock<dwell-3&&seatIndex>=0&&!this.people.some(q=>q.mode==='alighting')){
          p.seatIndex=seatIndex;const seat=SEATS[seatIndex],dx=[-3.4,0,3.4][p.index%3];
          this.walk(p,[[...p.position],this.rail.world(t.x+dx,2.5),this.rail.world(t.x+dx,0),this.rail.world(t.x+seat[0],0),this.rail.world(t.x+seat[0],seat[1])],'ride','boarding');
        }
      }
      if(t.clock>=dwell&&!this.people.some(p=>['boarding','alighting'].includes(p.mode))){t.phase='travel';t.clock=0;t.doors=0;this.log('departed',null,{stop:t.stop,next:t.next});}
    }else{
      const from=this.rail.stopU(this.stop(t.stop)),to=this.rail.stopU(this.stop(t.next)),u=Math.min(1,t.clock/this.plan.rail.travelSeconds);t.x=from+(to-from)*u*u*(3-2*u);
      if(u===1){t.stop=t.next;t.next=t.stop==='west'?'east':'west';t.direction=t.stop==='west'?1:-1;t.phase='dwell';t.clock=0;this.log('train_arrived',null,{stop:t.stop});}
    }
    for(const p of this.people){if(['walk','boarding','alighting','stroll'].includes(p.mode))this.move(p,dt);else if(p.mode==='ride')this.ridePosition(p);else if(p.mode==='inside'){p.timer-=dt;if(p.timer<=0)this.nextIntent(p);}}
  }
  snapshot(){return copy({version:3,revision:this.plan.revision,time:this.time,train:this.train,people:this.people,paused:this.paused,scheduleMode:this.scheduleMode,events:this.events,savedAt:Date.now()});}
}
