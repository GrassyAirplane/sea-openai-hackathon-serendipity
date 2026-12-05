'use client';

import { useEffect, useRef, useState } from 'react';
import type { AvatarResult } from '@/lib/avatar';
import { safeAvatarModel } from '@/lib/avatar';
import styles from './CharacterReview.module.css';

export default function CharacterReview({ name, avatar, gender }: { name?: string; avatar?: AvatarResult; gender?: string }) {
  const sia = useRef<HTMLIFrameElement>(null);
  const [speaking, setSpeaking] = useState(false);
  const [job, setJob] = useState<AvatarResult | undefined>(avatar);
  useEffect(() => {
    let alive=true;
    let timer:ReturnType<typeof setTimeout> | undefined;
    let attempts=0;
    async function poll() {
      if(!avatar?.jobId||!['queued','processing'].includes(avatar.status))return;
      try {
        const response=await fetch('/api/avatars/'+encodeURIComponent(avatar.jobId),{cache:'no-store'});
        if(!response.ok)throw new Error();
        const result=await response.json() as AvatarResult;
        if(!alive)return;
        setJob(result);
        if(['queued','processing'].includes(result.status)){if(++attempts<80)timer=setTimeout(poll,3000);else setJob({jobId:avatar.jobId,status:'failed'});}
      } catch { if(alive)setJob({jobId:avatar.jobId,status:'failed'}); }
    }
    void poll();
    return()=>{alive=false;if(timer)clearTimeout(timer);};
  },[avatar]);
  const current=job?.jobId===avatar?.jobId ? job||avatar : avatar;
  const model=current?.status==='ready' ? safeAvatarModel(current.modelUrl) : undefined;
  const representative='/world-view/people/models/'+(gender==='man'?'civilian_03':'civilian_02')+'.glb';
  const displayModel=model||representative;
  const pending=!!current&&['queued','processing'].includes(current.status);
  const compliment = `${name ? `${name}, l` : 'L'}ooking dashing. Ready to make a little room for possibility?`;
  useEffect(() => () => { if (typeof speechSynthesis !== 'undefined') speechSynthesis.cancel(); }, []);
  function hear() {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const voice = new SpeechSynthesisUtterance(compliment);
    const state = (active: boolean) => { setSpeaking(active); sia.current?.contentWindow?.postMessage({ type: 'cupid-state', state: active ? 'speaking' : 'idle' }, location.origin); };
    voice.rate = 0.96;
    voice.onstart = () => state(true);
    voice.onend = voice.onerror = () => state(false);
    window.speechSynthesis.speak(voice);
  }
  return <section className={styles.review} aria-label="Your character and SIA">
    <div className={styles.stage}>
      <iframe className={styles.person} src={'/character/view.html?model='+encodeURIComponent(displayModel)} title={model?'Your photo-created 3D character':'Your representative 3D character'} />
      <div className={styles.companion}><iframe ref={sia} src="/cupid/avatar.html" title="SIA flying beside your character" tabIndex={-1} /></div>
      <span className={styles.shadow} />
    </div>
    <p className={styles.compliment}>{compliment} <button onClick={hear} aria-label="Hear SIA's compliment" disabled={speaking}>♫</button></p>
    {current&&!model&&<p className={styles.avatarStatus} role="status">{pending?'Creating your character…':'Your representative character'}</p>}
    <h1 className={styles.heading}>Does this sound like you?</h1>
  </section>;
}


