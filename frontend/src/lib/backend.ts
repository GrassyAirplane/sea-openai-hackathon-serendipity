import {mockBackend} from './mockBackend';
import {NextRequest} from 'next/server';
export const backendOrigin=()=>process.env.BACKEND_URL||'http://127.0.0.1:8000';
// Behind a proxy nextUrl.origin is the bind address (0.0.0.0), so compare with the host the browser requested.
export function sameOrigin(request:NextRequest){
 const host=request.headers.get('x-forwarded-host')||request.headers.get('host');
 try{return new URL(request.headers.get('origin')||'').host===host}catch{return false}
}
export async function forwardBackend(request:NextRequest,path:string){
 if(['POST','PUT','DELETE','PATCH'].includes(request.method)&&!sameOrigin(request))return Response.json({error:'Open this action from the app.'},{status:403});
 if(process.env.DEMO_MODE!=='false')return mockBackend(request,path);
 const headers=new Headers();for(const key of ['content-type','cookie','origin','x-fieldwork-voice']){const value=request.headers.get(key);if(value)headers.set(key,value)}
 try{const response=await fetch(backendOrigin()+path+request.nextUrl.search,{method:request.method,headers,body:['GET','HEAD'].includes(request.method)?undefined:await request.text(),cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(60000)});const outgoing=new Headers({'cache-control':'no-store'});for(const key of ['content-type','set-cookie','location']){const value=response.headers.get(key);if(value)outgoing.set(key,value)}return new Response([302,303,204].includes(response.status)?null:response.body,{status:response.status,headers:outgoing})}catch{return Response.json({error:'Backend unavailable. Start the app with npm run dev from the repository root.'},{status:503})}
}
