import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
async function handle(request:NextRequest,{params}:{params:Promise<{path:string[]}>}){const {path}=await params;if(path.length!==1||!['guide','start','speech','turn','review','approve'].includes(path[0]))return new Response('Not found',{status:404});return forwardBackend(request,'/api/sia/'+path[0])}
export const GET=handle;export const POST=handle;
