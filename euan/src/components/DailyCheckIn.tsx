'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import TalkingCupid from './TalkingCupid';
import styles from './DailyCheckIn.module.css';

type Placement = 'Essential' | 'Nice to have' | 'Less important';
type Answer = { value: string | number | string[] | Record<string,string>; detail?: string };
export type ContextMemory = { label: string; category: string; shared: boolean; source: string };
export type DailyBrief = { paused: boolean; energy?: string; activity?: string; memories?: ContextMemory[] };
const questions = [
  { id:'self-check', type:'Feeling slider', prompt:'How much did today feel like you?', category:'Today’s experience' },
  { id:'understood', type:'Resonance buttons', prompt:'I feel understood when someone…', category:'Feeling understood' },
  { id:'cancellation', type:'A small scenario', prompt:'A friend cancels at the last minute. Your first feeling?', category:'Social expectations' },
  { id:'priorities', type:'Priority sorting', prompt:'What matters most in a close connection?', category:'Connection priorities' },
  { id:'recharge', type:'Swipe a statement', prompt:'Does this sound like you?', category:'Social patterns' },
  { id:'reflection', type:'A moment from today', prompt:'What stayed with you today?', category:'A meaningful moment' },
  { id:'calibration', type:'Correct Cupid', prompt:'Have I got this right?', category:'How you describe yourself' },
  { id:'inkblot', type:'An imagination prompt', prompt:'What do you see in this?', category:'Personal reflection' },
];
const traits=['Trust','Humour','Independence','Curiosity'];
const buckets:Placement[]=['Essential','Nice to have','Less important'];
const statement='After time with people, I often need a little time to myself.';
const hypothesis='You prefer one deep conversation to lots of small talk.';
function Inkblot(){return <svg viewBox="0 0 400 240" className={styles.inkblot} role="img" aria-label="An original symmetrical abstract ink shape, open to your own interpretation"><defs><filter id="ink-grain"><feTurbulence type="fractalNoise" baseFrequency=".055" numOctaves="3" seed="9" result="noise"/><feDisplacementMap in="SourceGraphic" in2="noise" scale="10"/></filter><path id="ink-half" d="M200 49C184 28 159 16 149 42c-9 22-29-1-44 3-25 5-2 28-17 36-16 9-42-13-49 11-7 22 30 30 30 48 0 24 23 22 23 39 0 22 27 22 38 10 17-18 24 23 41 16 17-8 13-34 29-40Z"/></defs><g fill="#2e3733" opacity=".94" filter="url(#ink-grain)"><use href="#ink-half"/><use href="#ink-half" transform="translate(400 0) scale(-1 1)"/><ellipse cx="200" cy="119" rx="14" ry="77"/></g><g fill="#465049" opacity=".23"><circle cx="83" cy="184" r="5"/><circle cx="317" cy="184" r="5"/><circle cx="126" cy="26" r="3"/><circle cx="274" cy="26" r="3"/></g></svg>}
function describe(index:number,answer:Answer){
  const value=Array.isArray(answer.value)?answer.value.join(' · '):typeof answer.value==='object'?Object.entries(answer.value).map(([trait,bucket])=>`${trait}: ${bucket}`).join(' · '):String(answer.value);
  if(index===0)return `Today felt ${value}/100 like myself.`;
  if(index===4)return `“${statement}” — ${value}`;
  if(index===6)return `“${hypothesis}” — ${value}${answer.detail?`. ${answer.detail}`:''}`;
  return value+(answer.detail?` — ${answer.detail}`:'');
}
export default function DailyCheckIn({name='you',onComplete}:{name?:string;onComplete?:(brief:DailyBrief)=>void}){
  const [step,setStep]=useState(0);
  const [answers,setAnswers]=useState<Record<number,Answer>>({});
  const [slider,setSlider]=useState(50);
  const [resonance,setResonance]=useState<string[]>([]);
  const [scenario,setScenario]=useState('');
  const [scenarioDetail,setScenarioDetail]=useState('');
  const [placements,setPlacements]=useState<Record<string,Placement>>({});
  const [moment,setMoment]=useState('');
  const [momentDetail,setMomentDetail]=useState('');
  const [calibration,setCalibration]=useState('');
  const [correction,setCorrection]=useState('');
  const [ink,setInk]=useState('');
  const [confirmed,setConfirmed]=useState(false);
  const [drag,setDrag]=useState(0);
  const [moving,setMoving]=useState(false);
  const root=useRef<HTMLDivElement>(null);
  const pointer=useRef<number|null>(null);
  const timer=useRef<ReturnType<typeof setTimeout>|null>(null);
  const previousStep=useRef(0);
  useEffect(()=>()=>{if(timer.current)clearTimeout(timer.current)},[]);
  useEffect(()=>{if(previousStep.current!==step){previousStep.current=step;root.current?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'start'})}},[step]);
  function go(index:number){if(timer.current)clearTimeout(timer.current);setMoving(false);setDrag(0);pointer.current=null;setStep(index)}
  function submit(answer:Answer){setAnswers(current=>({...current,[step]:answer}));setConfirmed(false);go(step+1)}
  function skip(){setAnswers(current=>{const next={...current};delete next[step];return next});setConfirmed(false);go(step+1)}
  function swipe(value:string){if(moving)return;setMoving(true);setDrag(value==='Fits me'?150:value==='Not really'?-150:0);timer.current=setTimeout(()=>{setAnswers(current=>({...current,4:{value}}));setConfirmed(false);setMoving(false);setDrag(0);setStep(5)},160)}
  function reset(){setAnswers({});setSlider(50);setResonance([]);setScenario('');setScenarioDetail('');setPlacements({});setMoment('');setMomentDetail('');setCalibration('');setCorrection('');setInk('');setConfirmed(false);go(0)}
  const records=Object.entries(answers).sort(([a],[b])=>Number(a)-Number(b)).map(([key,answer])=>({index:Number(key),question:questions[Number(key)],answer}));
  const memories:ContextMemory[]=records.map(({index,question,answer})=>({label:describe(index,answer),category:question.category,shared:false,source:`Daily check-in · ${question.prompt}`}));
  function download(){const payload={version:'person-context-demo/1',owner:name,confirmed,created_at:new Date().toISOString(),records:records.map(({index,question,answer})=>({topic:question.id,prompt:question.prompt,interaction:question.type,answer,origin:'user_statement',visibility:'private',status:confirmed?'confirmed':'draft',usage:index===7?'reflection_only':index===0?'temporary_state':'contextual_preference',interpretation:null}))};const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));const anchor=document.createElement('a');anchor.href=url;anchor.download='my-agent-context-demo.json';anchor.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
  const picks=(items:string[],selected:string,choose:(s:string)=>void)=><div className={styles.answerChoices}>{items.map(item=><button key={item} aria-pressed={selected===item} className={selected===item?styles.answerSelected:''} onClick={()=>choose(item)}>{item}<span>{selected===item?'✓':'+'}</span></button>)}</div>;
  const continueButton=(disabled:boolean,answer:()=>Answer,label='Continue')=><button className={styles.continue} disabled={disabled} onClick={()=>submit(answer())}>{label}<span>→</span></button>;
  return <div className={styles.experience} ref={root}>
    <div className={styles.stageShell}><TalkingCupid minimal text={step<questions.length?questions[step].prompt:'What should your agent remember?'}/></div>
    <div className={styles.layout}><section className={styles.chat} aria-label="Personal context check-in">
      <div className={styles.current}>
      {step<questions.length?<><div className={styles.card} key={step}>
      {step===0?<><div className={styles.feelingWord}>{slider<30?'Not quite myself':slider>70?'Very much myself':'A bit of both'}</div><label className="sr-only" htmlFor="self-slider">How much today felt like you, from zero to one hundred</label><input id="self-slider" className={styles.slider} type="range" min="0" max="100" value={slider} onChange={event=>setSlider(Number(event.target.value))} style={{background:`linear-gradient(to right,#718d6a ${slider}%,#e8ecdf ${slider}%)`}}/><div className={styles.sliderEnds}><span>Going through the motions</span><span>Felt like myself</span></div>{continueButton(false,()=>({value:slider}))}</>:null}
      {step===1?<><div className={styles.answerChoices}>{['Really listens','Remembers the little things','Challenges me with care','Shows up when it matters'].map(item=><button key={item} aria-pressed={resonance.includes(item)} disabled={resonance.length>=2&&!resonance.includes(item)} className={resonance.includes(item)?styles.answerSelected:''} onClick={()=>setResonance(current=>current.includes(item)?current.filter(value=>value!==item):[...current,item])}>{item}<span>{resonance.includes(item)?'✓':'+'}</span></button>)}</div><p className={styles.functionalHint}>Choose up to two.</p>{continueButton(!resonance.length,()=>({value:resonance}))}</>:null}
      {step===2?<>{picks(['A little relieved','Disappointed','It depends why'],scenario,setScenario)}{scenario?<div className={styles.followUp}><label htmlFor="scenario-detail">What makes the difference? <span>Optional</span></label><input id="scenario-detail" value={scenarioDetail} maxLength={400} onChange={event=>setScenarioDetail(event.target.value)} placeholder="Who it is, how they tell me…"/></div>:null}{continueButton(!scenario,()=>({value:scenario,detail:scenarioDetail.trim()||undefined}))}</>:null}
      {step===3?<><div className={styles.sortTokens}>{traits.map(trait=><div key={trait} className={styles.traitRow}><span draggable onDragStart={event=>event.dataTransfer.setData('text/plain',trait)}>{trait}</span><label className="sr-only" htmlFor={'place-'+trait}>Place {trait}</label><select id={'place-'+trait} value={placements[trait]||''} onChange={event=>setPlacements(current=>{const next={...current};if(event.target.value)next[trait]=event.target.value as Placement;else delete next[trait];return next})}><option value="">Place it…</option>{buckets.map(bucket=><option key={bucket}>{bucket}</option>)}</select></div>)}</div><div className={styles.sortBins}>{buckets.map(bucket=><div key={bucket} role="group" aria-label={'Drop traits into '+bucket} onDragOver={event=>event.preventDefault()} onDrop={event=>{event.preventDefault();const trait=event.dataTransfer.getData('text/plain');if(traits.includes(trait))setPlacements(current=>({...current,[trait]:bucket}))}}><strong>{bucket}</strong>{traits.filter(trait=>placements[trait]===bucket).map(trait=><span key={trait}>{trait}</span>)}</div>)}</div><p className={styles.functionalHint}>Drag into a group, or use the choices above.</p>{continueButton(Object.keys(placements).length!==traits.length,()=>({value:placements}))}</>:null}
      {step===4?<><div className={styles.statementSwipe} role="group" aria-label="Swipe statement about recharging" tabIndex={0} style={{transform:`translateX(${drag}px) rotate(${drag/20}deg)`,opacity:moving?.4:1}} onKeyDown={event=>{if(event.key==='ArrowRight'){event.preventDefault();swipe('Fits me')}if(event.key==='ArrowLeft'){event.preventDefault();swipe('Not really')}}} onPointerDown={event=>{pointer.current=event.clientX;event.currentTarget.setPointerCapture(event.pointerId)}} onPointerMove={event=>{if(pointer.current!==null&&!moving)setDrag(Math.max(-160,Math.min(160,event.clientX-pointer.current)))}} onPointerUp={()=>{pointer.current=null;if(drag>65)swipe('Fits me');else if(drag< -65)swipe('Not really');else setDrag(0)}} onPointerCancel={()=>{pointer.current=null;setDrag(0)}}><span aria-hidden="true">☾</span><blockquote>{statement}</blockquote>{Math.abs(drag)>40?<strong>{drag>0?'Fits me':'Not really'}</strong>:null}</div><div className={styles.voteButtons}><button disabled={moving} onClick={()=>swipe('Not really')}><span>×</span>Not really</button><button disabled={moving} onClick={()=>swipe('Sometimes')}><span>~</span>Sometimes</button><button disabled={moving} onClick={()=>swipe('Fits me')}><span>✓</span>Fits me</button></div><p className={styles.functionalHint}>Swipe left or right, or tap an answer.</p></>:null}
      {step===5?<><div className={styles.momentGrid}>{[['A conversation','◌'],['Something I achieved','✧'],['A small kindness','♡'],['Something difficult','☁'],['A quiet moment','☾'],['Nothing in particular','—']].map(([item,icon])=><button key={item} aria-pressed={moment===item} className={moment===item?styles.answerSelected:''} onClick={()=>setMoment(item)}><span aria-hidden="true">{icon}</span>{item}</button>)}</div>{moment?<div className={styles.followUp}><label htmlFor="moment-detail">Want to keep a little of that moment? <span>Optional</span></label><textarea id="moment-detail" maxLength={1000} value={momentDetail} onChange={event=>setMomentDetail(event.target.value)} placeholder="A few words, if you feel like it." rows={2}/></div>:null}{continueButton(!moment,()=>({value:moment,detail:momentDetail.trim()||undefined}))}</>:null}
      {step===6?<><blockquote className={styles.calibrationQuote}>{hypothesis}</blockquote><p className={styles.functionalHint}>A sample impression to correct, not a conclusion about you.</p>{picks(['That sounds like me','It depends','Not really'],calibration,setCalibration)}{calibration?<div className={styles.followUp}><label htmlFor="correction">How would you put it? <span>Optional</span></label><input id="correction" maxLength={400} value={correction} onChange={event=>setCorrection(event.target.value)} placeholder="I like both, depending on who I’m with…"/></div>:null}{continueButton(!calibration,()=>({value:calibration,detail:correction.trim()||undefined}))}</>:null}
      {step===7?<><Inkblot/><label className="sr-only" htmlFor="ink-response">What do you see in the abstract ink shape?</label><textarea id="ink-response" maxLength={1200} value={ink} onChange={event=>setInk(event.target.value)} placeholder="It reminds me of…" rows={2}/><p className={styles.functionalHint}>An imagination prompt. We keep your words, not a personality score.</p>{continueButton(!ink.trim(),()=>({value:ink.trim()}),'Keep my reflection')}</>:null}
      </div><div className={styles.quietActions}><button disabled={step===0||moving} onClick={()=>go(step-1)}>← Back</button><button disabled={moving} onClick={skip}>Skip →</button></div></>:<div className={styles.finish}>
        {records.length?<div className={styles.contextReview}>{records.map(({index,question,answer})=><article key={question.id}><div><small>{question.category}</small><p>{describe(index,answer)}</p>{index===7?<span>Your reflection only. No psychological interpretation.</span>:null}</div><button aria-label={'Remove '+question.category} onClick={()=>{setAnswers(current=>{const next={...current};delete next[index];return next});setConfirmed(false)}}>×</button></article>)}</div>:<p>You left these open. Nothing has been added.</p>}
        {confirmed?<p className={styles.confirmedNote} role="status">Confirmed for this demo. Refresh starts fresh.</p>:<button className={styles.continue} onClick={()=>setConfirmed(true)}>That sounds like me <span>✓</span></button>}
        {confirmed&&records.length?<button className={styles.continue} onClick={download}>Download my agent context <span>↓</span></button>:null}
        {confirmed&&onComplete?<button className={styles.continue} onClick={()=>onComplete({paused:false,memories})}>Add to my demo profile <span>→</span></button>:null}
        <button className={styles.skip} onClick={reset}>Start again</button>
      </div>}
      </div>
    </section>
    <details className={styles.demoDrawer}><summary>Explore the demo</summary><div className={styles.demoTypes}>{questions.map((question,index)=><button key={question.id} aria-current={step===index?'step':undefined} onClick={()=>go(index)}>{question.type}{answers[index]?' ✓':''}</button>)}<button onClick={()=>go(questions.length)}>Review context</button></div><p>This demo shows all eight interactions. Everyday check-ins would use fewer. Answers stay in this visit until refresh; no live AI or server memory is connected.</p><details className={styles.historyPanel}><summary>Answers so far</summary>{records.map(({index,question,answer})=><div className={styles.history} key={question.id}><div className={styles.historyPrompt}>{question.prompt}</div><p className={styles.userReply}>{describe(index,answer)}</p></div>)}</details><Link href="/orchestrator">Activity & availability check-in →</Link></details>
    </div>
  </div>;
}
