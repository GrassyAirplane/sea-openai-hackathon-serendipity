import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
export async function GET(request:NextRequest){return forwardBackend(request,'/api/simulation/day')}

