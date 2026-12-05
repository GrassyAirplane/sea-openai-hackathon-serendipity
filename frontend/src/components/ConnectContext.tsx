'use client';

import {useState} from 'react';
import TalkingCupid from './TalkingCupid';
import brands from './connectorBrands';
import styles from './ConnectContext.module.css';

type Page = {title: string; url: string; text: string};
export type ConnectedSource = Page & {
  provider: string;
  source: 'profile' | 'index' | 'link' | 'web';
  items: {label: string; url: string}[];
};

const labels = {
  profile: 'Public profile', index: 'Search index preview',
  link: 'Link only · public details unavailable', web: 'Public webpage',
};
const platform = (id: string) => brands[id]?.name || 'Web search';

async function post<T>(route: string, body: Record<string, string>): Promise<T> {
  const response = await fetch('/api/context/' + route, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body), signal: AbortSignal.timeout(60000),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Search is unavailable. Try again.');
  return data;
}

function ProfileDetails({profile, showItems = false}: {profile: ConnectedSource; showItems?: boolean}) {
  return <>
    <small>{platform(profile.provider)} · {labels[profile.source]}</small>
    <h3>{profile.title}</h3>
    <a className={styles.profileLink} href={profile.url} target="_blank" rel="noopener noreferrer">{profile.url} ↗</a>
    {profile.text && <p>{profile.text}</p>}
    {showItems && profile.items.length > 0 && <>
      <h4>{profile.provider === 'spotify' ? 'Public playlists' : 'Recent public uploads'}</h4>
      <ul>{profile.items.map(item => <li key={item.url}>
        <a href={item.url} target="_blank" rel="noopener noreferrer">{item.label} ↗</a>
      </li>)}</ul>
    </>}
  </>;
}

type Props = {
  connected: ConnectedSource[];
  onChange: (sources: ConnectedSource[]) => void;
  onContinue: () => void;
};

export default function ConnectContext({connected, onChange, onContinue}: Props) {
  const [active, setActive] = useState('');
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<ConnectedSource[]>([]);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');

  function clearSearch() {
    setResults([]);
    setError('');
    setStatus('');
  }

  function choose(id: string) {
    setActive(active === id ? '' : id);
    setQuery('');
    clearSearch();
  }

  async function search() {
    clearSearch();
    setBusy(true);
    try {
      let matches: ConnectedSource[];
      if (active === 'web') {
        const data = await post<{results: Page[]; mode?: string}>('web', {query: query.trim()});
        if (data.mode === 'demo') {
          setStatus('Open a result to explore it. Connecting a webpage requires live mode.');
          matches = data.results.map(page => ({...page, provider: 'web', source: 'link', items: []}));
        } else {
          matches = data.results.map(page => ({...page, provider: 'web', source: 'index', items: []}));
        }
      } else {
        const data = await post<{results: ConnectedSource[]}>('profiles', {provider: active, query: query.trim()});
        matches = data.results;
      }
      setResults(matches);
      if (!matches.length) setStatus('No public profile found. Try pasting the full profile link.');
      else if (active === 'spotify') setStatus('Names can be shared. Open the profile to confirm it is yours before connecting.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search is unavailable. Try again.');
    } finally {
      setBusy(false);
    }
  }

  async function connect(result: ConnectedSource) {
    let profile = result;
    if (result.provider === 'web') {
      setBusy(true);
      setError('');
      try {
        const page = await post<Page>('web', {url: result.url});
        profile = {...result, ...page, text: page.text.slice(0, 650), source: 'web'};
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to read this page.');
        return;
      } finally {
        setBusy(false);
      }
    }
    onChange([...connected.filter(item => item.url !== profile.url), profile]);
    setStatus(profile.source === 'link' ? 'Link saved below.' : 'Profile added to your connected sources below.');
  }

  return <section className={styles.shell}>
    <TalkingCupid portraitOnly text="What should I get to know?"/>
    <h1>What makes you, <em>you?</em></h1>
    <p className={styles.intro}>Find your public profiles and choose what to share.</p>
    <div className={styles.sources} aria-label="Choose sources">
      {[...Object.keys(brands), 'web'].map(id => <button key={id} className={styles.source}
        disabled={busy} aria-pressed={active === id} onClick={() => choose(id)}>
        {brands[id] ? <svg viewBox={brands[id].viewBox} aria-hidden="true"><path d={brands[id].path}/></svg> : <span aria-hidden="true">◎</span>}
        {platform(id)}<span className={styles.check} aria-hidden="true">{connected.some(row => row.provider === id) ? '✓' : '+'}</span>
      </button>)}
    </div>
    {active && <form className={styles.web} onSubmit={event => {event.preventDefault(); void search();}}>
      <label htmlFor="profile-query">{active === 'web' ? 'Your name or a public profile' : 'Find your ' + platform(active) + ' profile'}</label>
      <div>
        <input id="profile-query" value={query} disabled={busy} required maxLength={250}
          autoComplete="off" spellCheck={false}
          placeholder={active === 'discord' ? 'Numeric user ID or profile link' : 'Name, handle, or profile link'}
          onChange={event => {setQuery(event.target.value); clearSearch();}}/>
        <button disabled={busy || !query.trim()}>{busy ? 'Looking up…' : 'Search'}</button>
      </div>
    </form>}
    {error && <p role="alert" className={styles.error}>{error}</p>}
    <p role="status" className={styles.status}>{busy ? 'Reading public sources…' : status}</p>
    {!!results.length && <section className={styles.results} aria-label="Search results">
      {results.map(row => {
        const saved = connected.some(item => item.url === row.url);
        return <article key={row.url}>
          <ProfileDetails profile={row}/>
          {!(row.provider === 'web' && row.source === 'link') && <button disabled={busy || saved} onClick={() => void connect(row)}>
            {saved ? 'Added ✓' : row.source === 'link' ? 'Save link only' : 'Connect'}
          </button>}
        </article>;
      })}
    </section>}
    <section className={styles.connected} aria-labelledby="connected-heading">
      <h2 id="connected-heading">Connected sources{connected.length > 0 && ' (' + connected.length + ')'}</h2>
      {!connected.length ? <p>Your selected profiles will appear here.</p> : <div className={styles.results}>
        {connected.map(row => <article key={row.url}>
          <ProfileDetails profile={row} showItems/>
          <button disabled={busy} onClick={() => {
            onChange(connected.filter(item => item.url !== row.url));
            setStatus('Source removed.');
          }}>Remove</button>
        </article>)}
      </div>}
    </section>
    <button className={styles.continue} disabled={busy} onClick={onContinue}>
      {connected.length ? 'Continue' : 'I’ll tell SIA myself'} <span>→</span>
    </button>
  </section>;
}
