import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
// Keep the standalone recap on the same root API and local demo mode as the platform.
export async function GET(request:NextRequest){
 const day=Number(request.nextUrl.searchParams.get('day')||1);
 if(!Number.isInteger(day)||day<1||day>7)return Response.json({error:'Choose a simulation day from 1 to 7.'},{status:400});
 return forwardBackend(request,'/api/simulation/day');
}