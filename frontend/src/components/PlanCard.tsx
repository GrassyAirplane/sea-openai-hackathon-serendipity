'use client';
import {useEffect,useRef,useState,type ReactNode} from 'react';
import TalkingCupid from './TalkingCupid';
import MeetingPeople from './MeetingPeople';
import styles from './PlanCard.module.css';
export type Plan={title:string;description:string;venue:string;when:string;reason:string;conversationStarter:string};
export type Opening={venue_name?:string;time?:string;participants?:unknown;turns?:unknown};
export type PlanInput={name?:string;gender?:string;memories?:{label:string;category:string}[];daily?:{energy?:string|number;activity?:string};quickAnswer?:string;opening?:Opening};
export default function PlanCard({initialPlan,onGenerated,readOnly=false,children,showPeople=false,...input}:PlanInput&{initialPlan?:Plan|null;onGenerated?:(plan:Plan)=>void;readOnly?:boolean;children?:ReactNode;showPeople?:boolean}){
 const [payload]=useState(()=>JSON.stringify(input));
 const callback=useRef(onGenerated);
 useEffect(()=>{callback.current=onGenerated},[onGenerated]);
 const [fetchedPlan,setPlan]=useState<Plan|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0),[saved,setSaved]=useState(false);
 const plan=initialPlan||fetchedPlan;
 useEffect(()=>{if(initialPlan||readOnly)return;const controller=new AbortController();fetch('/api/plans',{method:'POST',headers:{'Content-Type':'application/json'},body:payload,signal:controller.signal}).then(async response=>{const data=await response.json();if(!response.ok)throw Error(data.error||'SIA could not finish this plan.');setPlan(data.plan);callback.current?.(data.plan)}).catch(error=>{if(!controller.signal.aborted)setError(error.message)});return()=>controller.abort()},[payload,attempt,initialPlan,readOnly]);
 return <section className={styles.shell}><TalkingCupid portraitOnly text="A plan for you"/>{!plan&&!error?<p className={styles.loading} role="status">SIA is finding a little possibility…</p>:null}{error?<div role="alert"><p>{error}</p><button className={styles.action} onClick={()=>{setError('');setAttempt(value=>value+1)}}>Try again ↗</button></div>:null}{plan?<><h1>{plan.title}</h1><p className={styles.description}>{plan.description}</p>{showPeople?<MeetingPeople participants={input.opening?.participants}/>:null}<div className={styles.details}><span>◎ {plan.venue}</span><span>◷ {plan.when}</span></div><p className={styles.reason}>{plan.reason}</p><blockquote>{plan.conversationStarter}</blockquote>{children||(!readOnly?<button className={styles.action} onClick={()=>setSaved(!saved)} aria-pressed={saved}>{saved?'Saved ✓':'Keep this idea ↗'}</button>:null)}</>:null}</section>
}
