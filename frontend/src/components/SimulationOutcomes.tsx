'use client';
import { useEffect, useMemo, useState } from 'react';
import styles from './SimulationOutcomes.module.css';
type Agent = {
    persona_id: string;
    location: string;
    activity: string;
    journey?: {
        legs: string[][];
    };
};
type Encounter = {
    id: string;
    venue_id: string;
    participants: string[];
    turns: {
        speaker: string;
        text: string;
    }[];
};
type Tick = {
    tick: number;
    time: string;
    agents: Agent[];
    encounters: Encounter[];
};
type City = {
    day: number;
    seed: number;
    population: number;
    ticks: Tick[];
};
const names: Record<string, string> = { aina: 'Aina', mei: 'Mei', dev: 'Dev', hafiz: 'Hafiz', priya: 'Priya', jin: 'Jin', farah: 'Farah', arun: 'Arun', sam: 'Sam', ren: 'Ren' };
const venues: Record<string, string> = { terraces: 'Telawi Terraces', flats: 'Brickfields Flats', pool: 'KLCC Residences', market: 'Central Market Print Studio', office: 'Sentral Design Office', kopi: 'Chinatown Kopitiam', mamak: 'Banana-leaf Canteen', books: 'Petaling Book Exchange', park: 'KLCC Park', gym: 'Anytime Fitness', court: 'Bangsar Badminton Hall', trail: 'Forest Loop Trail', studio: 'Community Arts Studio', noodles: 'Wok & Broth', alor: 'Alor Grill Stall', suria: 'Suria Food Hall', pavilion: 'Pavilion Food Court', music: 'Changkat Jazz Room', grocer: 'Village Grocery Aisle', clinic: 'Telawi Clinic' };
const label = (id: string) => names[id] || (/^neighbour-\d+$/.test(id) ? `Neighbour ${Number(id.slice(10)) + 1}` : id);
const place = (id: string) => venues[id] || id;
export default function SimulationOutcomes({ onCheckIn }: {
    onCheckIn?: () => void;
}) {
    const [day, setDay] = useState(1), [resident, setResident] = useState('aina'), [data, setData] = useState<City | null>(null), [error, setError] = useState(''), [retry, setRetry] = useState(0), [decision, setDecision] = useState<'saved' | 'passed' | null>(null), [ready, setReady] = useState(false);
    useEffect(() => {
        const controller = new AbortController();
        Promise.resolve().then(() => {
            if (controller.signal.aborted) return;
            setData(null); setError(''); setDecision(null); setReady(false);
            return fetch(`/api/malaysia/day?day=${day}`, { signal: controller.signal }).then(async (r) => {
                const body = await r.json();
                if (!r.ok) throw Error(body.error);
                if (!controller.signal.aborted) setData(body);
            });
        }).catch(e => { if (!controller.signal.aborted) setError(e.message || 'Could not load the city.'); });
        return () => controller.abort();
    }, [day, retry]);
    const encounters = useMemo(() => data?.ticks.flatMap(t => t.encounters.filter(e => e.participants.includes(resident)).map(e => ({ ...e, time: t.time }))) || [], [data, resident]);
    const activity = data?.ticks.map(t => ({ time: t.time, agent: t.agents.find(a => a.persona_id === resident) })).filter(t => t.agent) || [];
    const met = [...new Set(encounters.flatMap(e => e.participants.filter(p => p !== resident)))];
    const opening = encounters.find(e => e.turns.some(t => /\?|want to|would you|let's/i.test(t.text))) || encounters[0];
    const key = opening ? `serendipity-opening:42:${day}:${resident}:${opening.id}` : '';
    useEffect(() => {
        let cancelled = false;
        Promise.resolve().then(() => {
            if (cancelled) return;
            setDecision(null); setReady(false);
            if (key) {
                try {
                    const saved = localStorage.getItem(key);
                    if (saved === 'saved' || saved === 'passed') setDecision(saved);
                } catch { }
            }
            setReady(true);
        });
        return () => { cancelled = true; };
    }, [key]);
    function decide(value: 'saved' | 'passed') { setDecision(value); try {
        localStorage.setItem(key, value);
    }
    catch { } }
    const cityOrigin = process.env.NEXT_PUBLIC_MALAYSIA_CITY_ORIGIN || 'http://127.0.0.1:4317';
    const mapUrl = `${cityOrigin}/?scene=world&people=100&day=${day}&seed=42`;
    const followUrl = `${mapUrl}&resident=${encodeURIComponent(resident)}`;
    return <section className={styles.shell} aria-label="Your simulation recap">
    <header className={styles.header}>
    <div>
    <span className={styles.eyebrow}>YOUR WORLD · DUNIA ANDA</span>
    <h1>Your world box.</h1>
    <p>A living neighbourhood to explore, with the moments from your agent’s day below.</p>
    </div>{onCheckIn ? <button className="secondary" onClick={onCheckIn}>Change today’s check-in ↗</button> : null}</header>

    <section className={styles.map} aria-label="Live city preview">
        <div className={styles.mapHeading}><span><i/> MALAYSIA 2 · LIVE CITY</span><a href={mapUrl} target="_blank" rel="noreferrer" aria-label="Expand city map">Expand ↗</a></div>
        <iframe key={day} title="Your World Box — live Malaysia 2 city" src={mapUrl} loading="eager"/>
        <div className={styles.mapCaption}><span>Drag to look around · scroll to zoom · click a place to explore</span><a href={followUrl} target="_blank" rel="noreferrer">Follow {label(resident)} ↗</a></div>
    </section>
    <div className={styles.demo}>
    <strong>Synthetic preview</strong>
    <span>You’re following {label(resident)}, a fictional resident in Kyle’s offline simulation. Your interview and check-in have not been connected to this resident.</span>
    <details>
    <summary>Preview another resident</summary>
    <label>Resident <select value={resident} onChange={e => setResident(e.target.value)}>{Object.entries(names).map(([id, name]) => <option value={id} key={id}>{name}</option>)}</select>
    </label>
    </details>
    </div>
    <div className={styles.toolbar}>
    <label>Simulated day <select value={day} onChange={e => setDay(Number(e.target.value))}>{Array.from({ length: 7 }, (_, i) => <option key={i} value={i + 1}>Day {i + 1}</option>)}</select>
    </label>
    <span>{data ? `${data.population} residents · Kyle offline engine · seed ${data.seed}` : 'Connecting to Malaysia 2…'}</span>
    </div>
    {error ? <div role="alert" className={styles.empty}>
        <h2>We couldn’t reach the city.</h2>
        <p>{error}</p>
        <button className="secondary" onClick={() => setRetry(v => v + 1)}>Try again</button>
        </div> : !data ? <p role="status" className={styles.empty}>Loading {label(resident)}’s day…</p> : <>
      <div className={styles.stats}>
        <div>
        <strong>{label(resident)}</strong>
        <span>Resident you’re following</span>
        </div>
        <div>
        <strong>{new Set(activity.map(t => t.agent?.location)).size}</strong>
        <span>Places visited</span>
        </div>
        <div>
        <strong>{met.length}</strong>
        <span>People met</span>
        </div>
        <div>
        <strong>{encounters.length}</strong>
        <span>Recorded conversations</span>
        </div>
        </div>
      <div className={styles.columns}>
        <section className={styles.card}>
        <span className={styles.eyebrow}>THE DAY / SEPANJANG HARI</span>
        <h2>Small moments, real context.</h2>
        <ol className={styles.timeline}>{activity.map(({ time, agent }) => <li key={time}>
            <time>{time}</time>
            <div>
            <h3>{place(agent!.location)}</h3>
            <p>{agent!.activity}</p>{agent!.journey?.legs.some(l => l[0] === 'LRT') ? <small>↳ Rail journey planned by Kyle’s engine</small> : null}</div>
            </li>)}</ol>
        </section>
      <section className={styles.card}>
        <span className={styles.eyebrow}>AN OPENING / SATU PELUANG</span>
        <h2>{opening ? 'A conversation to come back to.' : 'Some days are quieter.'}</h2>{opening ? <>
            <p>{label(resident)} met {opening.participants.filter(p => p !== resident).map(label).join(', ')} at {place(opening.venue_id)}.</p>
            <p className={styles.evidence}>Day {day} · {opening.time} · Scene {opening.id}</p>
            <blockquote>{opening.turns.slice(0, 4).map((turn, i) => <p key={i}>
                <strong>{label(turn.speaker)}</strong>{turn.text}</p>)}</blockquote>
            <p className={styles.note}>An observed conversation, not a compatibility prediction. Save it to revisit; choosing a real plan comes later.</p>
            <div className={styles.actions}>
            <button className="primary" disabled={!ready} onClick={() => decide('saved')}>{decision === 'saved' ? '✓ Saved for later' : 'Save this opening'} <span>♡</span>
            </button>
            <button className="secondary" disabled={!ready} onClick={() => decide('passed')}>{decision === 'passed' ? 'Passed for now' : 'Pass for now'}</button>
            </div>{decision ? <p role="status">{decision === 'saved' ? 'Saved on this device. No invitation or booking has been sent.' : 'Passed on this device. The simulation record is unchanged.'}</p> : null}</> : <p>No recorded encounter for this resident today. You can explore another day without inventing an opening.</p>}</section>
        </div>
      <section className={styles.card}>
        <span className={styles.eyebrow}>PEOPLE MET / ORANG DITEMUI</span>
        <h2>The conversations behind the recap.</h2>{encounters.length ? encounters.map(e => <details key={e.id} className={styles.conversation}>
            <summary>{e.time} · {e.participants.filter(p => p !== resident).map(label).join(', ')} <span>{place(e.venue_id)} ↓</span>
            </summary>
            <p className={styles.evidence}>Scene {e.id} · original simulated dialogue</p>{e.turns.map((t, i) => <p key={i}>
                <strong>{label(t.speaker)}: </strong>{t.text}</p>)}</details>) : <p>No conversations recorded today.</p>}</section>
    </>}
  </section>;
}
