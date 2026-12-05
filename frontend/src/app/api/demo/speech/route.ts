import {loadEnvFile} from 'node:process';
import {resolve} from 'node:path';
import {demoScript,DemoLine} from '@/lib/demoScript';
const cache=new Map<string,Promise<string>>();
export async function POST(request:Request){
 if(request.headers.get('origin')!==new URL(request.url).origin)return Response.json({error:'Open the demo in this app.'},{status:403});
 const body=await request.json().catch(()=>null);if(!body||!Object.hasOwn(demoScript,body.line))return Response.json({error:'Unknown demo line.'},{status:400});
 if(!process.env.ELEVENLABS_API_KEY){try{loadEnvFile(resolve(process.cwd(),'../zoe/.env'))}catch{}}
 const key=process.env.ELEVENLABS_API_KEY?.trim();if(!key)return Response.json({error:'Use browser voice.'},{status:503});
 const line=body.line as DemoLine,voice=process.env.ELEVENLABS_VOICE_ID?.trim()||'hpp4J3VqNfWAUOO0d1Us';const id=voice+line;
 if(!cache.has(id))cache.set(id,(async()=>{const r=await fetch('https://api.elevenlabs.io/v1/text-to-speech/'+encodeURIComponent(voice),{method:'POST',headers:{'xi-api-key':key,'Content-Type':'application/json'},body:JSON.stringify({text:demoScript[line],model_id:'eleven_multilingual_v2'}),signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error('Voice unavailable');return Buffer.from(await r.arrayBuffer()).toString('base64')})().catch(e=>{cache.delete(id);throw e}));
 try{return Response.json({audio:await cache.get(id)},{headers:{'cache-control':'no-store'}})}catch{return Response.json({error:'Use browser voice.'},{status:503})}
}
