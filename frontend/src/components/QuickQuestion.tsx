'use client';
import {useEffect,useState} from 'react';
import type {PlanInput} from './PlanCard';
import TalkingCupid from './TalkingCupid';
import styles from './PlanCard.module.css';
export type QuickResponse={question:string;answer:string};
type Question={question:string;context:string;options:string[]};
export default function QuickQuestion({onComplete,onSkip,...input}:PlanInput&{onComplete:(response:QuickResponse)=>void;onSkip:()=>void}){
 const [payload]=useState(()=>JSON.stringify(input));
 const [question,setQuestion]=useState<Question|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0);
 useEffect(()=>{const controller=new AbortController();fetch('/api/plans/question',{method:'POST',headers:{'Content-Type':'application/json'},body:payload,signal:controller.signal}).then(async response=>{const data=await response.json();if(!response.ok)throw Error(data.error||'SIA could not finish this question.');setQuestion(data)}).catch(error=>{if(!controller.signal.aborted)setError(error.message)});return()=>controller.abort()},[payload,attempt]);
 return <section className={styles.shell}><TalkingCupid portraitOnly text="A quick question"/>{question?<><h1>{question.question}</h1><div className={styles.options}>{question.options.map(option=><button key={option} className={styles.action} onClick={()=>onComplete({question:question.question,answer:option})}>{option}<span aria-hidden="true">↗</span></button>)}</div></>:error?<div role="alert"><p>{error}</p><button className={styles.action} onClick={()=>{setError('');setAttempt(value=>value+1)}}>Try again ↗</button></div>:<p className={styles.loading} role="status">SIA has a question for you…</p>}<button className={styles.skip} onClick={onSkip}>Skip for now</button></section>
}
