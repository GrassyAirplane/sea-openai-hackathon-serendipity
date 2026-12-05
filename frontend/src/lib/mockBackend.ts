import type {NextRequest} from 'next/server';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
type Turn={question:string;answer:string;answeredAt:string};
type Session={gender:string;name:string;id:string;personId:string;purpose:string;turns:Turn[];questions:string[];draft?:Record<string,unknown>};
const globalStore=globalThis as typeof globalThis & {siaMockSessions?:Map<string,Session>};
const sessions=globalStore.siaMockSessions??=new Map<string,Session>();
const providers=['spotify','youtube','linkedin','instagram','reddit','x','threads','facebook','tiktok','discord'];
const onboarding=['What is one small thing that always makes a day feel more like you?','What do you value most in the people you feel close to?','What kind of connection would you like more of in your life?'];
const reflection=['Did you get a chance to meet? What felt comfortable, or what got in the way?','Was there anything that felt different from what you expected?','What would you like SIA to keep in mind for next time?'];
const json=(data:unknown,status=200)=>Response.json(data,{status,headers:{'cache-control':'no-store'}});
export async function mockBackend(request:NextRequest,route:string):Promise<Response>{
 let body:Record<string,unknown>={};
 if(!['GET','HEAD'].includes(request.method)){try{body=await request.json()}catch{return json({error:'Enter a valid request.'},400)}}
 if(route==='/api/plans/question')return json({question:'What would make a first meeting feel most like you?',context:'',options:['A quiet conversation','Something playful to do','A little adventure'],mode:'demo'});
 if(route==='/api/plans'){
  const opening=body.opening&&typeof body.opening==='object'?body.opening as Record<string,unknown>:{};
  const daily=body.daily&&typeof body.daily==='object'?body.daily as Record<string,unknown>:{};
  const memories=Array.isArray(body.memories)?body.memories:[];
  const evidence=String(body.quickAnswer||memories.find(m=>m&&typeof m.label==='string')?.label||daily.activity||'').slice(0,250);
  return json({mode:'demo',plan:{title:'A little time to connect',description:daily.activity?'Start with a short, relaxed '+String(daily.activity).slice(0,100)+' together.':'Start with a short conversation and see what comes naturally.',venue:String(opening.venue_name||'Choose a place together').slice(0,350),when:String(opening.time||'Agree a time together').slice(0,350),reason:evidence?'You shared: “'+evidence+'”':'A simple starting point while SIA gets to know you.',conversationStarter:evidence?'What do you enjoy most about “'+evidence.slice(0,130)+'”?':'What has been a good part of your week?'}});
 }
 if(route==='/api/avatars'||route.startsWith('/api/avatars/'))return json({jobId:typeof body.id==='string'?body.id:route.split('/').pop(),status:'representative',source:'demo',error:'Demo mode uses a representative character. No photo is uploaded or likeness generated.'});
 if(route==='/api/sia/guide')return json({guide:'Ask one short question at a time. Preserve the person’s own words.',useAI:false,elevenLabs:false,provider:'demo',mode:'demo'});
 if(route==='/api/demo/speech'||route==='/api/sia/speech')return json({error:'Use browser speech in demo mode.'},503);
 if(route==='/api/sia/start'){
  if(sessions.size>100)sessions.delete(sessions.keys().next().value!);
  const id=crypto.randomUUID(),purpose=body.purpose==='reflection'?'reflection':'onboarding';
  const session:Session={gender:['man','woman','nonbinary','prefer_not_to_say'].includes(String(body.gender))?String(body.gender):'',name:typeof body.name==='string'?body.name.trim().slice(0,80):'',id,personId:crypto.randomUUID(),purpose,turns:[],questions:purpose==='reflection'?reflection:onboarding};sessions.set(id,session);
  return json({id,personId:session.personId,name:session.name,gender:session.gender,question:session.questions[0],mode:'demo'});
 }
 if(route.startsWith('/api/sia/')){
  const session=sessions.get(String(body.id||''));if(!session)return json({error:'Start a new conversation with SIA.'},404);
  if(route.endsWith('/turn')){if(session.turns.length>=3||session.draft)return json({error:'Ready to review.'},409);if(typeof body.answer!=='string'||body.answer.length>4000)return json({error:'Keep your answer under 4,000 characters.'},400);session.turns.push({question:session.questions[session.turns.length],answer:body.answer.trim(),answeredAt:new Date().toISOString()});return json({question:session.questions[session.turns.length]||''})}
  if(route.endsWith('/review')){session.draft??={agentId:session.personId,name:session.name,gender:session.gender,summary:'Your own words, ready to keep.',purpose:session.purpose,requirements:[],preferences:[],flexibility:[],unknowns:[],evidence:session.turns.filter(t=>t.answer).map(t=>({claim:t.question,excerpt:t.answer}))};return json({draft:session.draft,transcript:session.turns})}
  if(route.endsWith('/approve')){if(!session.draft)return json({error:'Review your answers first.'},400);const record={...session.draft,agentId:session.personId,approvedAt:new Date().toISOString(),transcript:session.turns};sessions.delete(session.id);return json({record})}
 }
 if(route==='/connections/status')return json({providers:providers.map(id=>({id,configured:false,linked:false})),mode:'demo'});
 if(route.startsWith('/connections/'))return json({ok:true,mode:'demo'});
 if(route==='/api/context/profiles')return json({error:'Live profile search needs the backend. Start the root app with npm run dev:full.'},503);
 if(route==='/api/context/web'){
  const query=String(body.query||body.url||'').trim().slice(0,300);if(!query)return json({error:'Enter your name or a public profile.'},400);
  let publicUrl='';try{const url=new URL(query);if(url.protocol==='https:'&&!['localhost','127.0.0.1'].includes(url.hostname))publicUrl=url.href}catch{}
  const results=publicUrl?[{title:'Your public profile',url:publicUrl,text:'This public link is ready to explore when live connections are enabled. No page has been fetched in this demo.'}]:[{title:'Search public pages for '+query,url:'https://www.google.com/search?q='+encodeURIComponent(query),text:'Open a public search for this name. Demo mode does not fetch results or infer which profiles belong to you.'}];
  return json(body.url?{...results[0],mode:'demo',fetched:false}:{results,mode:'demo',fetched:false});
 }
 if(route==='/api/simulation/day'){
  try{const data=JSON.parse(await readFile(path.join(process.cwd(),'public/world-data/day-1.json'),'utf8'));return json(data)}catch{return json({error:'Simulation data is being prepared.'},503)}
 }
 return json({error:'This action is not available in the local demo.'},404);
}
