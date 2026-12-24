'use client';
import {useEffect,useState} from 'react';
import type {StoryEntry} from '@/lib/activityStory';
import type {WorldDay} from '@/lib/worldDay';
import styles from './WorldActivity.module.css';
export default function WorldActivity({day,error,onRetry,playing,onSelect}:{day:WorldDay|null;error:boolean;onRetry:()=>void;playing?:number;onSelect:(entry:StoryEntry)=>void}){
 const entries=day?.entries||[];
 const [visible,setVisible]=useState(1);
 useEffect(()=>{if(visible>=entries.length)return;const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;const timer=setTimeout(()=>setVisible(v=>reduced?entries.length:v+1),reduced?0:2500);return()=>clearTimeout(timer);},[visible,entries.length]);
 return <div className={styles.story}><div className={styles.bar}><small>{day?.story==='demo'?'Sample story · live AI is unavailable':'Simulated story'}</small>{visible<entries.length?<button onClick={()=>setVisible(entries.length)}>Show all</button>:null}</div>{!day&&!error?<p className={styles.loading} role="status">SIA is planning your agent’s day…</p>:null}{error?<button onClick={onRetry}>Let SIA try again ↗</button>:null}{entries.slice(0,visible).map((entry,index)=><article key={`${entry.time}-${index}`} className={entry.tick&&entry.tick===playing?styles.active:undefined}><time>{entry.time}</time><div><h3><button className={styles.event} onClick={()=>onSelect(entry)} disabled={!entry.venueId}>{entry.title}<span aria-hidden="true"> ↗</span></button></h3>{entry.body.split('\n\n').map((paragraph,i)=><p key={i}>{paragraph}</p>)}</div></article>)}</div>;
}
