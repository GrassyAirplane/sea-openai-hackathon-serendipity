import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
async function handle(request:NextRequest,{params}:{params:Promise<{path?:string[]}>}){const {path=[]}=await params;if(path.some(piece=>piece==='..'||piece.includes('/')))return new Response('Not found',{status:404});return forwardBackend(request,'/connections'+(path.length?'/'+path.map(encodeURIComponent).join('/') : ''))}
export const GET=handle;export const POST=handle;export const DELETE=handle;
