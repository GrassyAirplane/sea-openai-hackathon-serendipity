import {NextRequest} from 'next/server';
import {forwardBackend} from '@/lib/backend';
export async function POST(request:NextRequest){return forwardBackend(request,'/api/context/profiles')}
