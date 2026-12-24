'use client';
import {useEffect,useRef,useState} from 'react';
import WorldScene from './WorldScene';
import WorldActivity from './WorldActivity';
import type {ActivityContext} from '@/lib/activityStory';
import {planWorldDay,worldContextKey,type WorldDay} from '@/lib/worldDay';
import styles from './YourWorld.module.css';
export type WorldOpening={id:string;tick?:number;venue_id:string;venue_name:string;scene:string;time:string;participants:string[];turns:{speaker:string;text:string}[]};
type Venue={id:string;name:string};
type View={scene:string;venue?:string;tick?:number};
export default function YourWorld({context,day:saved,onDay}:{context:ActivityContext;day:WorldDay|null;onDay:(day:WorldDay)=>void}){
 const frame=useRef<HTMLIFrameElement>(null),callback=useRef(onDay);
 const [view,setView]=useState<View>({scene:'world'}),[spaces,setSpaces]=useState(false),[venues,setVenues]=useState<Venue[]>([]),[paused,setPaused]=useState(false),[playing,setPlaying]=useState<number>(),[error,setError]=useState(false),[attempt,setAttempt]=useState(0);
 const [initial]=useState(context);
 const day=saved?.contextKey===worldContextKey(initial)?saved:null,ready=!!day;
 useEffect(()=>{callback.current=onDay},[onDay]);
 useEffect(()=>{const abort=new AbortController();fetch('/world-view/outdoor/city-plan-built.json',{signal:abort.signal}).then(r=>r.json()).then(d=>setVenues(d.venues||[])).catch(()=>{});return()=>abort.abort();},[]);
 useEffect(()=>{if(ready)return;const abort=new AbortController();planWorldDay(initial,abort.signal).then(value=>{if(!abort.signal.aborted)callback.current(value)}).catch(()=>{if(!abort.signal.aborted)setError(true)});return()=>abort.abort();},[initial,ready,attempt]);
 useEffect(()=>{const receive=(event:MessageEvent)=>{if(event.origin===location.origin&&event.source===frame.current?.contentWindow&&event.data?.type==='serendipity-world-tick')setPlaying(event.data.tick?.tick)};window.addEventListener('message',receive);return()=>window.removeEventListener('message',receive);},[]);
 function command(command:string){frame.current?.contentWindow?.postMessage({type:'serendipity-world-command',command},location.origin);}
 function open(next:View){setView(next);setSpaces(false);setPaused(false);}
 const motion=()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto' as const:'smooth' as const;
 return <section className={styles.shell} aria-label="Your world">{ready||error?<WorldScene key={`${day?.run}-${view.scene}-${view.venue}-${view.tick}`} ref={frame} {...view} run={day?.run}/>:<div className={styles.planning} role="status">SIA is planning your agent’s day…</div>}<div className={styles.controls}><button onClick={()=>setSpaces(!spaces)} aria-expanded={spaces}>Spaces</button><button onClick={()=>{if(view.scene!=='world'){open({scene:'world'});setTimeout(()=>command('agent'),2000);}else command('agent');}}>Jump to your agent</button><button onClick={()=>document.getElementById('world-activity')?.scrollIntoView({behavior:motion(),block:'start'})}>Activity</button><button aria-label={paused?'Play simulation':'Pause simulation'} onClick={()=>{command('pause');setPaused(!paused);}}>{paused?'▶':'Ⅱ'}</button></div>{spaces?<div className={styles.spaces}><button onClick={()=>open({scene:'world'})}>Neighbourhood</button>{venues.map(v=><button key={v.id} onClick={()=>open({scene:'venue',venue:v.id})}>{v.name}</button>)}</div>:null}<div id="world-activity"><WorldActivity key={day?.contextKey} day={day} error={error&&!ready} onRetry={()=>{setError(false);setAttempt(v=>v+1)}} playing={playing} onSelect={entry=>{if(entry.venueId){open({scene:'venue',venue:entry.venueId,tick:day?.run?entry.tick:undefined});frame.current?.scrollIntoView({behavior:motion(),block:'start'});}}}/></div></section>;
}
