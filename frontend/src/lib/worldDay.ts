import type {ActivityContext,StoryEntry} from './activityStory';
import type {WorldOpening} from '@/components/YourWorld';
// Only live days have a run; demo mode returns a story over the committed simulation.
export type WorldDay={story:'ai'|'demo';entries:StoryEntry[];run?:string;openings?:WorldOpening[];contextKey:string};
// The 3D viewer, a same-origin iframe, reads the full simulation from this key.
const STORAGE='serendipity-world-day';
export const worldContextKey=({name,gender,memories,daily}:ActivityContext)=>JSON.stringify({name,gender,memories,daily});
export function savedWorldDay():WorldDay|null{try{const day=JSON.parse(sessionStorage.getItem(STORAGE)||'null');return day?.run&&Array.isArray(day.entries)?day:null}catch{return null}}
export function clearWorldDay(){try{sessionStorage.removeItem(STORAGE)}catch{}}
export async function planWorldDay(context:ActivityContext,signal:AbortSignal):Promise<WorldDay>{
 const response=await fetch('/api/activity',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({context}),signal});
 const data=await response.json();
 if(!response.ok||!Array.isArray(data.entries)||!data.entries.length)throw Error(data.error||'SIA could not plan this day.');
 const day={...data,contextKey:worldContextKey(context)};
 if(day.run)try{sessionStorage.setItem(STORAGE,JSON.stringify(day))}catch{delete day.run}
 return day;
}
