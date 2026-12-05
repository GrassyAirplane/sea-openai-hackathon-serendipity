import { NextRequest } from 'next/server';

// Public synthetic city output only. Intake credentials and participant records never cross this route.
export async function GET(request: NextRequest) {
  const day = Number(request.nextUrl.searchParams.get('day') || 1);
  if (!Number.isInteger(day) || day < 1 || day > 7) return Response.json({error:'Choose a simulation day from 1 to 7.'},{status:400});
  const origin = process.env.MALAYSIA_CITY_ORIGIN || 'http://127.0.0.1:4317';
  try {
    const response = await fetch(`${origin}/api/kyle/day?people=100&seed=42&day=${day}`, {cache:'no-store',signal:AbortSignal.timeout(35000)});
    if (!response.ok) throw new Error('City unavailable');
    const data = await response.json();
    if (data.engine !== 'kl_offline' || !Array.isArray(data.ticks)) throw new Error('Expected synthetic offline city');
    return Response.json({source:data.source,engine:data.engine,population:data.population,day:data.day,seed:data.seed,ticks:data.ticks},{headers:{'cache-control':'no-store'}});
  } catch {
    return Response.json({error:'The Malaysia 2 simulation is offline. Start the city preview server and retry.'},{status:503});
  }
}
