import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {CitySimulation} from './city-sim.mjs';
import {KylePlayback} from './kyle-playback.mjs';
import {kyleDay} from './kyle-service.mjs';
const plan=JSON.parse(readFileSync(new URL('../outdoor/city-plan-built.json',import.meta.url)));
const roster=JSON.parse(readFileSync(new URL('./city-residents.json',import.meta.url)));
for(let i=roster.length;i<100;i++)roster.push({id:'neighbour-'+i,avatarId:roster[i%10].avatarId,crowd:true});
const data=await kyleDay(new URL('http://localhost/api/kyle/day?people=100&seed=42'));
assert.equal(data.population,100);assert.equal(Object.keys(data.profiles).length,90);
for(const tick of data.ticks){assert.equal(tick.agents.length,100);assert.equal(new Set(tick.agents.map(p=>p.persona_id)).size,100);}
assert(Object.values(data.profiles).some(p=>p.commute==='Across river by train'));
const sim=new CitySimulation(plan,roster),playback=new KylePlayback(sim,data);
assert.equal(sim.people.filter(p=>p.kyleControlled).length,100);
let crossed=0,lastTick=-1;
for(let i=0;i<60000&&!playback.done;i++){
 sim.step(.5);playback.step();
 if(playback.index!==lastTick){lastTick=playback.index;console.log('Kyle population tick',lastTick+1,'at',Math.round(sim.time),'seconds');}
 if(i%20===0)for(const p of sim.people){assert(p.position.every(Number.isFinite));if(Math.abs(p.position[0])<9.5){assert.equal(p.mode,'ride');crossed++;}}
 const aboard=sim.people.filter(p=>['ride','boarding','alighting'].includes(p.mode));
 assert(aboard.length<=6);assert.equal(new Set(aboard.map(p=>p.seatIndex)).size,aboard.length);
 if(sim.train.phase==='travel')assert(aboard.every(p=>p.mode==='ride'));
}
assert(playback.done,'All 100 residents must complete all five Kyle ticks');assert(crossed>0);
assert(sim.people.every(p=>p.kyleControlled));
console.log('PASS: 100 independent Kyle residents, cross-town commutes, finite travel, six-seat transfers and completed day',Math.round(sim.time));
