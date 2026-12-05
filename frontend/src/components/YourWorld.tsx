'use client';
import {useEffect,useRef,useState} from 'react';
import WorldScene from './WorldScene';
import styles from './YourWorld.module.css';
export type WorldOpening={id:string;venue_id:string;venue_name:string;scene:string;time:string;participants:string[];turns:{speaker:string;text:string}[]};
type Agent={persona_id:string;location:string;activity:string};
type Tick={tick:number;time:string;agents:Agent[];encounters:Omit<WorldOpening,'scene'|'time'|'venue_name'>[]};
type Day={source:string;ticks:Tick[]};
type Venue={id:string;name:string;kyleId?:string};
export default function YourWorld({onOpening}:{onOpening?:(opening:WorldOpening)=>void}){
 const frame=useRef<HTMLIFrameElement>(null);const[data,setData]=useState<Day|null>(null),[tick,setTick]=useState<Tick|null>(null),[panel,setPanel]=useState<'spaces'|'log'|null>(null),[venues,setVenues]=useState<Venue[]>([]),[scene,setScene]=useState('world'),[venue,setVenue]=useState<string>(),[paused,setPaused]=useState(false);
 useEffect(()=>{const abort=new AbortController();fetch('/world-data/day-1.json',{signal:abort.signal}).then(r=>r.json()).then(setData).catch(()=>{});fetch('/world-view/outdoor/city-plan-built.json',{signal:abort.signal}).then(r=>r.json()).then(d=>setVenues(d.venues||[])).catch(()=>{});return()=>abort.abort();},[]);
 useEffect(()=>{function receive(event:MessageEvent){if(event.origin===location.origin&&event.source===frame.current?.contentWindow&&event.data?.type==='serendipity-world-tick')setTick(event.data.tick);}window.addEventListener('message',receive);return()=>window.removeEventListener('message',receive);},[]);
 const place=(id:string)=>venues.find(v=>v.id===id||v.kyleId===id)?.name||id;
 const reached=data?.ticks.filter(t=>t.tick<=(tick?.tick||data.ticks[0]?.tick))||[];
 const entries=reached.flatMap(t=>{const agent=t.agents.find(a=>a.persona_id==='aina');return [...(agent?[{key:`${t.tick}-a`,time:t.time,text:`${agent.activity} · ${place(agent.location)}`}]:[]),...t.encounters.filter(e=>e.participants.includes('aina')).map(e=>({key:e.id,time:t.time,text:e.turns.map(turn=>`${turn.speaker}: ${turn.text}`).join(' '),opening:e}))];});
 function command(command:string){frame.current?.contentWindow?.postMessage({type:'serendipity-world-command',command},location.origin);}
 function openSpace(id?:string){setVenue(id);setScene(id?'venue':'world');setPanel(null);}
 return <section className={styles.shell} aria-label="Your world"><WorldScene key={`${scene}-${venue}`} ref={frame} scene={scene} venue={venue}/><div className={styles.controls}><button onClick={()=>setPanel(panel==='spaces'?null:'spaces')} aria-expanded={panel==='spaces'}>Spaces</button><button onClick={()=>{if(scene!=='world'){setScene('world');setVenue(undefined);setTimeout(()=>command('agent'),2000);}else command('agent');}}>Jump to your agent</button><button onClick={()=>setPanel(panel==='log'?null:'log')} aria-expanded={panel==='log'}>Activity {entries.length?`· ${entries.length}`:''}</button><button aria-label={paused?'Play simulation':'Pause simulation'} onClick={()=>{command('pause');setPaused(!paused);}}>{paused?'▶':'Ⅱ'}</button></div>{panel==='spaces'?<div className={styles.spaces}><button onClick={()=>openSpace()}>Neighbourhood</button>{venues.map(v=><button key={v.id} onClick={()=>openSpace(v.id)}>{v.name}</button>)}</div>:null}{panel==='log'?<div className={styles.log}><p className={styles.source}>Following Aina · Kyle’s simulated resident</p>{entries.map(entry=><article key={entry.key}><time>{entry.time}</time><p>{entry.text}</p>{'opening' in entry&&entry.opening&&onOpening?<button onClick={()=>{const e=entry.opening!;const v=venues.find(v=>v.id===e.venue_id||v.kyleId===e.venue_id);onOpening({...e,time:entry.time,venue_id:v?.id||e.venue_id,venue_name:v?.name||e.venue_id,scene:'venue'});}}>See this opening ↗</button>:null}</article>)}</div>:null}</section>;
}
