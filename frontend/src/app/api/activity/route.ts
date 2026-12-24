import {NextRequest} from 'next/server';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {forwardBackend} from '@/lib/backend';
import {demoStory} from '@/lib/activityStory';
export async function POST(request:NextRequest){
 if(request.headers.get('origin')!==request.nextUrl.origin)return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE==='false')return forwardBackend(request,'/api/activity');
 try{const body=await request.json();if(!body||typeof body!=='object'||Array.isArray(body))throw Error();const asset=async(file:string)=>JSON.parse(await readFile(path.resolve(process.cwd(),'../asset',file),'utf8'));const [cast,plan]=await Promise.all([asset('mamak/fake-agents.json'),asset('outdoor/city-plan-built.json')]);const {entries}=demoStory(body.context||{},plan.venues,cast);return Response.json({story:'demo',entries});}catch{return Response.json({error:'Provide your context.'},{status:400});}
}
