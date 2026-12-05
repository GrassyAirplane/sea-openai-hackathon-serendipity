'use client';
import {useEffect,useState} from 'react';
import type {ActivityContext,StoryEntry} from '@/lib/activityStory';
import styles from './WorldActivity.module.css';
export default function WorldActivity({context={},encounters=[]}:{context?:ActivityContext;encounters?:unknown[]}){
 const [entries,setEntries]=useState<StoryEntry[]>([]),[visible,setVisible]=useState(1),[loading,setLoading]=useState(true);const key=JSON.stringify({context,encounters});
 useEffect(()=>{const controller=new AbortController();fetch('/api/activity',{method:'POST',headers:{'content-type':'application/json'},body:key,signal:controller.signal}).then(r=>r.json()).then(data=>{if(controller.signal.aborted)return;setEntries(data.entries||[]);setVisible(window.matchMedia('(prefers-reduced-motion: reduce)').matches?6:1);setLoading(false);}).catch(()=>{if(!controller.signal.aborted)setLoading(false);});return()=>controller.abort();},[key]);
 useEffect(()=>{if(visible>=entries.length)return;const timer=setTimeout(()=>setVisible(v=>v+1),2500);return()=>clearTimeout(timer);},[visible,entries.length]);
 return <div className={styles.story}><div className={styles.bar}><small>Simulated story</small>{visible<entries.length?<button onClick={()=>setVisible(entries.length)}>Show all</button>:null}</div>{loading?<p className={styles.loading}>SIA is putting the day into words…</p>:null}{entries.slice(0,visible).map((entry,index)=><article key={`${entry.time}-${index}`}><time>{entry.time}</time><div><h3>{entry.title}</h3>{entry.body.split('\n\n').map((paragraph,i)=><p key={i}>{paragraph}</p>)}</div></article>)}</div>;
}
