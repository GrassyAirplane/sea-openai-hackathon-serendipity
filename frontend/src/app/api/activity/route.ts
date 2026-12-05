import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
import {demoStory} from '@/lib/activityStory';
export async function POST(request:NextRequest){
 if(request.headers.get('origin')!==request.nextUrl.origin)return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE==='false')return forwardBackend(request,'/api/activity');
 try{const body=await request.json();if(!body||typeof body!=='object'||Array.isArray(body))throw Error();return Response.json(demoStory(body.context||{},body.encounters||[]));}catch{return Response.json({error:'Provide context and simulation encounters.'},{status:400});}
}
