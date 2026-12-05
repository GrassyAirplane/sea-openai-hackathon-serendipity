import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
export const runtime='nodejs';
export async function POST(request:NextRequest,{params}:{params:Promise<{path?:string[]}>}){
 const {path=[]}=await params;
 if(path.length)return new Response('Not found',{status:404});
 if(request.headers.get('origin')!==request.nextUrl.origin)return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE!=='false')return Response.json({status:'representative',source:'existing-character'},{headers:{'cache-control':'no-store'}});
 return forwardBackend(request,'/api/avatars');
}
export async function GET(request:NextRequest,{params}:{params:Promise<{path?:string[]}>}){
 const {path=[]}=await params;
 if(path.length<1||path.length>2||!/^[0-9a-f-]{36}$/.test(path[0])||(path.length===2&&!['avatar.glb','preview.png'].includes(path[1])))return new Response('Not found',{status:404});
 if(process.env.DEMO_MODE!=='false')return Response.json({status:'representative',source:'existing-character'},{headers:{'cache-control':'no-store'}});
 return forwardBackend(request,'/api/avatars/'+path.join('/'));
}
