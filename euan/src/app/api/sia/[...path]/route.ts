import { NextRequest } from 'next/server';
export const runtime='nodejs';
async function forward(request:NextRequest,{params}:{params:Promise<{path:string[]}>}){
  const {path}=await params;
  const allowed=new Set(['guide','start','speech','turn','review','approve']);
  if(path.length!==1||!allowed.has(path[0]))return Response.json({error:'Unknown interview route.'},{status:404});
  const headers=new Headers({'content-type':'application/json'});const voice=request.headers.get('x-fieldwork-voice');if(voice)headers.set('x-fieldwork-voice',voice);
  const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),45000);
  try{const response=await fetch(`http://127.0.0.1:8787/api/${path[0]}`,{method:request.method,headers,body:request.method==='GET'?undefined:await request.text(),signal:controller.signal,cache:'no-store'});return new Response(await response.text(),{status:response.status,headers:{'content-type':'application/json','cache-control':'no-store'}})}catch{return Response.json({error:'SIA interview service is offline. Run npm run sia in euan.'},{status:503})}finally{clearTimeout(timeout)}
}
export const GET=forward;
export const POST=forward;
