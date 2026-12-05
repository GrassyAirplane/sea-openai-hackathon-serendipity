'use client';
import { useEffect, useState } from 'react';
import FloatingIsland from '@/components/FloatingIsland';
import ConnectContext, {type ConnectedSource} from '@/components/ConnectContext';
import SiaInterview from '@/components/SiaInterview';
import TalkingCupid from '@/components/TalkingCupid';
import DailyCheckIn from '@/components/DailyCheckIn';
import CharacterReview from '@/components/CharacterReview';
import type {AvatarResult} from '@/lib/avatar';
import YourWorld, {type WorldOpening} from '@/components/YourWorld';
import OpeningScene from '@/components/OpeningScene';
import QuickQuestion, {type QuickResponse} from '@/components/QuickQuestion';
import PlanCard, {type Plan} from '@/components/PlanCard';
const phases = ['Meet SIA','What I heard','Connect context','Today’s check-in','Your World Box','A quick question','An opening','Your plans','After the moment'];
type Memory = {label:string;category:string;shared:boolean;source?:string};
const defaults: Memory[] = [{label:'Small groups feel more like me',category:'Social style',shared:true},{label:'Food, long walks, and a good conversation',category:'Interests',shared:true},{label:'I value curiosity and kindness',category:'Values',shared:false},{label:'I want to meet people without the pressure',category:'Connection goals',shared:false}];
export default function Home(){
 const [connected,setConnected]=useState<ConnectedSource[]>([]);
 const [quickResponse,setQuickResponse]=useState<QuickResponse|null>(null);
 const [generatedPlan,setGeneratedPlan]=useState<Plan|null>(null);
 const [avatar,setAvatar]=useState<AvatarResult|null>(null);
 const [opening,setOpening]=useState<WorldOpening|null>(null);
 const [phase,setPhase]=useState(0),[name,setName]=useState(''),[memories,setMemories]=useState(defaults),[energy,setEnergy]=useState('Somewhere in between'),[activity,setActivity]=useState('Mamak & a chat'),[hiking,setHiking]=useState(''),[accepted,setAccepted]=useState(false),[feedback,setFeedback]=useState(''),[saved,setSaved]=useState(false),[hydrated,setHydrated]=useState(false),[reflection,setReflection]=useState('');
 useEffect(()=>{const frame=requestAnimationFrame(()=>{try{const raw=localStorage.getItem('serendipity-demo-v1');if(raw){const s=JSON.parse(raw);setConnected(Array.isArray(s.connected)?s.connected:[]);setName(s.name||'');if(s.quickResponse)setQuickResponse(s.quickResponse);if(s.generatedPlan)setGeneratedPlan(s.generatedPlan);if(s.avatar&&['ready','queued','processing','failed','representative'].includes(s.avatar.status))setAvatar(s.avatar);setMemories(s.memories||defaults);setEnergy(s.energy||'Somewhere in between');setAccepted(!!s.accepted);setActivity(s.activity||'Mamak & a chat');setHiking(s.hiking||'');setFeedback(s.feedback||'');setReflection(s.reflection||'');setSaved(!!s.saved);}}catch{}setHydrated(true)});return()=>cancelAnimationFrame(frame)},[]);
 useEffect(()=>{try{if(hydrated)localStorage.setItem('serendipity-demo-v1',JSON.stringify({connected,name,avatar,quickResponse,generatedPlan,memories,energy,accepted,activity,hiking,feedback,reflection,saved}))}catch{/* Storage may be unavailable in private browser sessions. */}},[connected,name,avatar,quickResponse,generatedPlan,memories,energy,accepted,activity,hiking,feedback,reflection,saved,hydrated]);
 function go(n:number){setPhase(n);window.scrollTo({top:0,behavior:'smooth'})}
 function reset(){localStorage.removeItem('serendipity-demo-v1');setConnected([]);setName('');setQuickResponse(null);setGeneratedPlan(null);setAvatar(null);setMemories(defaults);setAccepted(false);setSaved(false);setFeedback('');setReflection('');setHiking('');setActivity('Mamak & a chat');setEnergy('Somewhere in between');setOpening(null);go(0)}
 const context={name,memories,daily:{energy,activity},quickAnswer:quickResponse?`${quickResponse.question} — ${quickResponse.answer}`:hiking,opening:opening||undefined};
 useEffect(()=>{const controller=new AbortController();Promise.all([fetch('/world-data/day-1.json',{signal:controller.signal}).then(r=>r.json()),fetch('/world-view/outdoor/city-plan-built.json',{signal:controller.signal}).then(r=>r.json())]).then(([day,plan])=>{for(const tick of day.ticks){const encounter=tick.encounters.find((e:{participants:string[]})=>e.participants.includes('aina'));if(!encounter)continue;const venue=plan.venues.find((v:{id:string;kyleId?:string})=>v.id===encounter.venue_id||v.kyleId===encounter.venue_id);if(venue){setOpening(current=>current||{...encounter,time:tick.time,venue_id:venue.id,venue_name:venue.name,scene:'venue'});break;}}}).catch(()=>{});return()=>controller.abort()},[]);
 return <div className="app"><FloatingIsland phases={phases} active={phase} onNavigate={go} onReset={reset}/><div className="main"><header className="platform-header"><button className="brand" onClick={()=>go(0)}>Sia.</button><span>{phases[phase]}</span></header><main className={'content phase-'+phase}>
 {phase===2?<ConnectContext connected={connected} onChange={setConnected} onContinue={()=>go(3)}/>:null}
 {phase===0?<SiaInterview name={name} onNameChange={setName} onComplete={(notes,result)=>{if(notes?.length)setMemories(notes);setAvatar(result||null);go(1)}}/>:null}
 {phase===1?<div className="narrow"><CharacterReview name={name} avatar={avatar||undefined}/><div className="memory-list">{memories.map((m,i)=><div className="memory" key={i}><div className="memory-top"><span>{m.category}</span><span className="evidence">{m.source||'Sample for review'}</span></div><label className="sr-only" htmlFor={'memory-'+i}>{m.category}</label><input id={'memory-'+i} value={m.label} onChange={e=>setMemories(memories.map((v,j)=>j===i?{...v,label:e.target.value}:v))}/><button className={'sharing '+(m.shared?'on':'')} onClick={()=>setMemories(memories.map((v,j)=>j===i?{...v,shared:!v.shared}:v))}>{m.shared?'◉ Share with other agents':'⌑ Only my agent'} <span>Change</span></button></div>)}</div><button className="review-continue" onClick={()=>go(2)}>Looks like me <span aria-hidden="true">→</span></button></div>:null}
 {phase===3?<DailyCheckIn name={name} onComplete={brief=>{if(brief.memories)setMemories(current=>[...current,...brief.memories!]);if(brief.energy)setEnergy(brief.energy);if(brief.activity)setActivity(brief.activity);go(4)}}/>:null}
 {phase===4?<YourWorld context={context} onOpening={value=>{setOpening(value);go(6)}}/>:null}
 {phase===5?<QuickQuestion {...context} onComplete={response=>{setQuickResponse(response);setHiking(response.answer);setGeneratedPlan(null);setAccepted(false);go(6)}} onSkip={()=>{setQuickResponse(null);setHiking('');setGeneratedPlan(null);go(6)}}/>:null}
 {phase===6?<div className="opportunity-grid"><OpeningScene opening={opening} onOpeningResolved={setOpening}/><PlanCard {...context} initialPlan={generatedPlan} onGenerated={setGeneratedPlan}><button className="primary" onClick={()=>{setAccepted(true);go(7)}}>I’d like to go <span>↗</span></button><button className="review-continue" onClick={()=>{setAccepted(false);go(5)}}>Another idea →</button></PlanCard></div>:null}
 {phase===7?<div className="narrow"><PlanCard {...context} initialPlan={generatedPlan} onGenerated={setGeneratedPlan} readOnly={!!generatedPlan}/>{accepted?<p className="plan-saved" role="status">Saved ✓</p>:null}<button className="review-continue" onClick={()=>{setSaved(false);go(8)}}>How did it feel? <span>→</span></button><button className="review-continue" onClick={()=>go(4)}>Back to my world</button></div>:null}
 {phase===8?<div className="narrow">{saved?<div className="reflection-complete" role="status"><TalkingCupid minimal text="Glad to know! I’ve added your notes to help me understand you better."/><button className="review-continue" onClick={()=>{setSaved(false);go(3)}}>Back to daily questions <span aria-hidden="true">→</span></button></div>:<SiaInterview name={name} onNameChange={setName} purpose="reflection" context={opening?`${opening.venue_name}, ${opening.time}. Participants: ${opening.participants.join(', ')}.`:'A relaxed small-group evening at the mamak.'} onComplete={notes=>{if(notes?.length){setMemories(current=>[...current,...notes]);setSaved(true)}else go(3)}}/>}</div>:null}
 </main></div></div>
}

