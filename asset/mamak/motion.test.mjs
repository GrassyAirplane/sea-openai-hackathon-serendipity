import assert from 'node:assert/strict';
import {makeWalker,stepWalker} from './agent-motion.mjs';
import {SCENES} from './scene-config.mjs';
let checked=0;
for(const [name,scene] of Object.entries(SCENES)){
 for(const spec of scene.actors.filter(a=>a.path)){
  const w=makeWalker(spec.path);const p={x:spec.pos[0],y:spec.pos[1],z:spec.pos[2]};const start={...p};let distance=0,waits=0,walks=0;
  for(let i=0;i<7200;i++){
   const previous={...p};const wasWaiting=w.wait>0;const yaw=stepWalker(w,p,1/60);
   assert(Number.isFinite(p.x)&&Number.isFinite(p.z));assert.equal(p.y,start.y);
   const delta=Math.hypot(p.x-previous.x,p.z-previous.z);assert(delta<=w.speed/60+.0151);distance+=delta;
   if(w.state==='talk'){waits++;if(wasWaiting)assert.equal(delta,0);}else walks++;
   if(yaw!==null)assert(Number.isFinite(yaw));
   if(name==='station'){assert(p.x>=-8&&p.x<=8);assert(p.z>-2.2&&p.z<3);}
   if(name==='interior')for(const poleX of [-3,0,3])assert(Math.hypot(p.x-poleX,p.z+.3)>.27,'clearance from grab poles');
  }
  assert(distance>10,'actually walks across the scene');assert(waits>0&&walks>0,'walks and pauses to talk');
  const stopped={...p};stepWalker(w,p,0);assert.deepEqual(p,stopped,'zero time does not move avatar');checked++;
 }
}
assert.throws(()=>makeWalker([[0,0,0]]));
console.log(`PASS: ${checked} authored routes, 120 seconds each: movement, waiting, bounds, pole clearance and zero-time pause.`);
