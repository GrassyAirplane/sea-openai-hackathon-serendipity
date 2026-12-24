'use client';
import {forwardRef} from 'react';
import styles from './WorldScene.module.css';
const WorldScene=forwardRef<HTMLIFrameElement,{scene?:string;venue?:string;title?:string;run?:string;tick?:number}>(({scene='world',venue,run,tick,title='Live neighbourhood simulation'},ref)=>{
 const query=new URLSearchParams({scene,embedded:'1',people:'100',day:'1',seed:'42',kyle:'1'});if(scene==='world')query.set('framing','quay');if(run)query.set('run',run);if(tick)query.set('tick',String(tick));if(venue){query.set('id',venue);query.set('view','inside');}
 return <div className={styles.square}><iframe ref={ref} title={title} src={`/world-view/?${query}`} allow="autoplay"/></div>;
});
WorldScene.displayName='WorldScene';export default WorldScene;
