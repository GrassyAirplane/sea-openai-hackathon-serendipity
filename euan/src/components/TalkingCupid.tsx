'use client';
import { useEffect, useRef, useState } from 'react';
import styles from './DailyCheckIn.module.css';

export default function TalkingCupid({text,minimal=false,portraitOnly=false}:{text:string;minimal?:boolean;portraitOnly?:boolean}) {
  const frame=useRef<HTMLIFrameElement>(null);
  const [voice,setVoice]=useState(false);
  const [speaking,setSpeaking]=useState(false);
  const [unavailable,setUnavailable]=useState(false);
  const [replay,setReplay]=useState(0);
  function pose(state:'speaking'|'idle'){frame.current?.contentWindow?.postMessage({type:'cupid-state',state},window.location.origin)}
  useEffect(()=>{
    if(!voice)return;
    if(!('speechSynthesis' in window))return;
    const speech=new SpeechSynthesisUtterance(text);
    speech.lang='en-GB';speech.rate=.94;
    const voices=window.speechSynthesis.getVoices();
    const selected=voices.find(v=>v.lang.startsWith('en-GB'))||voices.find(v=>v.lang.startsWith('en'));
    if(selected)speech.voice=selected;
    speech.onstart=()=>{setUnavailable(false);setSpeaking(true);pose('speaking')};
    speech.onend=()=>{setSpeaking(false);pose('idle')};
    speech.onerror=()=>{setSpeaking(false);setUnavailable(true);pose('idle')};
    window.speechSynthesis.cancel();window.speechSynthesis.speak(speech);
    return()=>{speech.onstart=null;speech.onend=null;speech.onerror=null;window.speechSynthesis.cancel();pose('idle')};
  },[text,voice,replay]);
  return <><div className={styles.cupidAvatar}><iframe ref={frame} src="/cupid/avatar.html" title="Animated SIA companion" tabIndex={-1} onLoad={()=>pose(speaking?'speaking':'idle')}/></div>{!portraitOnly&&<>{(!minimal||speaking)&&<div className={styles.cupidCaption} aria-live="polite">{speaking?'SIA is speaking':'Take your time'}</div>}<h1 className={styles.questionTitle} aria-live={voice?'off':'polite'}>{text}</h1><div className={styles.voiceControls}><button onClick={()=>{if(!('speechSynthesis' in window)){setUnavailable(true);return}setUnavailable(false);setSpeaking(false);setVoice(!voice)}} aria-pressed={voice}>{voice?'◌ Voice on · mute':'◌ Hear SIA'}</button>{voice?<button onClick={()=>{setUnavailable(false);setReplay(r=>r+1)}}>Replay</button>:null}</div>{unavailable?<p className={styles.voiceNotice} role="status">Voice is unavailable in this browser. Every question is shown on screen.</p>:null}</>}</>;
}
