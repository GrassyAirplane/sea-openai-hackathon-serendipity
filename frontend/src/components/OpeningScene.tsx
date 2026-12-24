'use client';

import {useEffect,useState} from 'react';

import TalkingCupid from './TalkingCupid';

import WorldScene from './WorldScene';

import type {WorldOpening} from './YourWorld';

import styles from './OpeningScene.module.css';

type Day={ticks:{time:string;encounters:{id:string;venue_id:string;participants:string[];turns:{speaker:string;text:string}[]}[]}[]};

type Venue={id:string;name:string;kyleId?:string};

export default function OpeningScene({opening,run,onOpeningResolved}:{opening?:WorldOpening|null;run?:string;onOpeningResolved?:(opening:WorldOpening)=>void}){

 const [discovered,setDiscovered]=useState<WorldOpening|null>(null);

 useEffect(()=>{if(opening)return;const controller=new AbortController();Promise.all([fetch('/world-data/day-1.json',{signal:controller.signal}).then(r=>r.json()) as Promise<Day>,fetch('/world-view/outdoor/city-plan-built.json',{signal:controller.signal}).then(r=>r.json()) as Promise<{venues:Venue[]}>]).then(([day,plan])=>{for(const tick of day.ticks){const encounter=tick.encounters.find(e=>e.participants.includes('aina'));if(!encounter)continue;const venue=plan.venues.find(v=>v.kyleId===encounter.venue_id||v.id===encounter.venue_id);if(venue){const found:WorldOpening={...encounter,time:tick.time,venue_id:venue.id,venue_name:venue.name,scene:'venue'};setDiscovered(found);onOpeningResolved?.(found);break;}}}).catch(()=>{});return()=>controller.abort();},[opening,onOpeningResolved]);

 const current=opening||discovered;

 return <div className={styles.shell}><div className={styles.sia}><TalkingCupid minimal portraitOnly text={current?`There’s a little spark at ${current.venue_name}. Shall we take a look?`:'Shall we take a look inside?'}/></div><WorldScene scene={current?.scene||'mamak'} venue={current?.venue_id} run={run} tick={run?current?.tick:undefined} title={current?`Inside ${current.venue_name}`:'Inside the mamak'}/>{current?<p className={styles.caption}>{current.venue_name} · {current.time}</p>:null}</div>;

}

