'use client';
import { useEffect, useRef } from 'react';
type Note={label:string;category:string;shared:boolean;source:string};
export default function SiaInterview({onComplete,purpose='onboarding',context=''}:{onComplete:(notes?:Note[])=>void;purpose?:'onboarding'|'reflection';context?:string}){
 const frame=useRef<HTMLIFrameElement>(null);
 useEffect(()=>{const receive=(event:MessageEvent)=>{if(event.origin!==window.location.origin||event.source!==frame.current?.contentWindow||event.data?.type!=='sia-interview-approved'||!Array.isArray(event.data.transcript))return;const notes=event.data.transcript.slice(0,purpose==='reflection'?3:15).filter((turn:unknown):turn is {question:string;answer:string}=>!!turn&&typeof turn==='object'&&typeof (turn as {question?:unknown}).question==='string'&&typeof (turn as {answer?:unknown}).answer==='string'&&!!(turn as {answer:string}).answer.trim()).map((turn:{question:string;answer:string})=>({label:turn.answer.slice(0,4000),category:turn.question.slice(0,240),shared:false,source:purpose==='reflection'?'After the moment':'From your SIA interview'}));onComplete(notes)};window.addEventListener('message',receive);return()=>window.removeEventListener('message',receive)},[onComplete,purpose]);
 const params=new URLSearchParams({purpose,context:context.slice(0,2000)});
 return <section className="sia-interview-shell" aria-label={purpose==='reflection'?'Reflect with SIA':'Meet SIA interview'}><iframe ref={frame} src={'/sia/interview.html?'+params} className="sia-interview-frame" title={purpose==='reflection'?'How did it feel? — SIA':'Meet SIA — voice interview'} allow="microphone; camera; autoplay"/><button className="text-button sia-demo-continue" onClick={()=>onComplete()}>{purpose==='reflection'?'Not now':'Continue →'}</button></section>
}
