'use client';

import { useEffect, useRef, useState } from 'react';
import styles from './CharacterReview.module.css';

export default function CharacterReview({ name }: { name?: string }) {
  const sia = useRef<HTMLIFrameElement>(null);
  const [speaking, setSpeaking] = useState(false);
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
      <iframe className={styles.person} src="/character/view.html" title="Your representative 3D character" />
      <div className={styles.companion}><iframe ref={sia} src="/cupid/avatar.html" title="SIA flying beside your character" tabIndex={-1} /></div>
      <span className={styles.shadow} />
    </div>
    <p className={styles.compliment}>{compliment} <button onClick={hear} aria-label="Hear SIA's compliment" disabled={speaking}>♫</button></p>
    <h1 className={styles.heading}>Does this sound like you?</h1>
  </section>;
}
