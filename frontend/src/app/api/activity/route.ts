import {NextRequest} from 'next/server';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {forwardBackend} from '@/lib/backend';
import {demoStory} from '@/lib/activityStory';
export async function POST(request:NextRequest){
 if(request.headers.get('origin')!==request.nextUrl.origin)return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE==='false')return forwardBackend(request,'/api/activity');
 try{const body=await request.json();if(!body||typeof body!=='object'||Array.isArray(body))throw Error();const cast=JSON.parse(await readFile(path.resolve(process.cwd(),'../asset/mamak/fake-agents.json'),'utf8'));return Response.json(demoStory(body.context||{},body.encounters||[],body.sceneEvidence?.venues||[],cast));}catch{return Response.json({error:'Provide context and simulation encounters.'},{status:400});}
}
