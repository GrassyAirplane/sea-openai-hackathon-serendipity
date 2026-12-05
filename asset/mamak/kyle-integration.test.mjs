import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {CitySimulation} from './city-sim.mjs';
import {KylePlayback} from './kyle-playback.mjs';
import {RailFrame} from './rail-frame.mjs';
import {kyleDay} from './kyle-service.mjs';

const plan=JSON.parse(readFileSync(new URL('../outdoor/city-plan-built.json',import.meta.url)));
const roster=JSON.parse(readFileSync(new URL('./city-residents.json',import.meta.url)));
const data=await kyleDay(new URL('http://localhost/api/kyle/day?day=1&seed=42&people=10'));
assert.equal(data.engine,'kl_offline');assert.equal(data.ticks.length,5);
assert(data.ticks.some(t=>t.encounters.some(e=>e.turns.length)));
await assert.rejects(()=>kyleDay(new URL('http://localhost/api/kyle/day?day=99')));
await assert.rejects(()=>kyleDay(new URL('http://localhost/api/kyle/day?run=../private')));

function exercise(layout){
  const sim=new CitySimulation(layout,roster),replay=new KylePlayback(sim,data);
  let boarding=0,alighting=0,lines=0;const seen=new Set();
  for(let i=0;i<50000&&!replay.done;i++){
    const index=replay.index;const wasPending=replay.pending.length;
    sim.step(.1);replay.step();
    if(wasPending&&replay.pending.length)assert.equal(replay.index,index,'Decisions cannot advance while residents travel');
    if(replay.pending.length)assert.equal(replay.utterance(),null,'No conversation before co-location');
    const aboard=sim.people.filter(p=>['ride','boarding','alighting'].includes(p.mode));
    assert(aboard.length<=6);assert.equal(new Set(aboard.map(p=>p.seatIndex)).size,aboard.length,'Passengers need distinct seats');
    if(sim.train.phase==='travel')assert(!aboard.some(p=>p.mode!=='ride'),'Train cannot depart during transfers');
    for(const p of sim.people){assert(p.position.every(Number.isFinite));if(p.mode==='ride')assert(Math.abs(p.position[1]-sim.rail.y)<1e-6);}
    for(const e of sim.events){const key=JSON.stringify(e);if(seen.has(key))continue;seen.add(key);boarding+=e.type==='boarded';alighting+=e.type==='alighted';}
    const turn=replay.utterance();if(turn){assert(data.ticks[replay.index].encounters.some(e=>e.id===turn.encounterId&&e.turns.some(t=>t.text===turn.text&&t.speaker===turn.speaker)));lines++;}
  }
  assert(replay.done,'All five Kyle ticks must finish through actual travel');assert.equal(replay.pending.length,0);assert(boarding>0&&alighting>0&&lines>0);
  const restored=new CitySimulation(layout,roster,sim.snapshot());const restoredReplay=new KylePlayback(restored,data,replay.snapshot());
  assert.deepEqual(restored.people,sim.people);assert.equal(restoredReplay.index,replay.index);
  sim.paused=true;const before=sim.snapshot();sim.step(30);replay.step();assert.deepEqual(sim.snapshot().people,before.people);assert.equal(sim.time,before.time);
  console.log('PASS: Kyle day physically completed', {revision:layout.revision,seconds:Math.round(sim.time),boarding,alighting});
}
exercise(plan);
// A nonzero rail angle and elevated platform must work without hardcoded x/y.
const frame=new RailFrame({rail:{angle:27,y:6.15}});
for(const p of [[-28,2.5],[27,-1.1],[0,0]]){
  const world=frame.world(...p),local=frame.local(world);assert(Math.abs(local[0]-p[0])<1e-9);assert(Math.abs(local[2]-p[1])<1e-9);assert.equal(world[1],6.15);
}
if(process.env.KYLE_LAYOUT_TEST)exercise(JSON.parse(readFileSync(process.env.KYLE_LAYOUT_TEST)));
console.log('PASS: actual Python engine, validated service arguments, dialogue provenance, six seats, transfers, rail transforms, pause and navigation persistence.');
