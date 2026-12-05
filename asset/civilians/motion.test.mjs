import assert from 'node:assert/strict';
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { Box3, Vector3, LoopOnce, LoopRepeat } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { WorldboxAvatars } from './avatars.mjs';
globalThis.self ??= globalThis;
globalThis.ProgressEvent ??= class extends Event { constructor(t,v={}){super(t);Object.assign(this,v);} };
globalThis.createImageBitmap ??= async blob => {
  const d=new DataView(await blob.arrayBuffer());assert.equal(d.getUint32(0),0x89504e47);
  return {width:d.getUint32(16),height:d.getUint32(20),close(){}};
};
const catalogURL=new URL('./catalog.json',import.meta.url);
const catalog=JSON.parse(await readFile(catalogURL,'utf8'));
const metadata=JSON.parse(await readFile(new URL('./animations.json',import.meta.url),'utf8'));
const parser=new GLTFLoader();const checks=[];
const library=new WorldboxAvatars({catalogURL,catalog,loader:{async loadAsync(url){
  const b=await readFile(fileURLToPath(url));
  const gltf=await parser.parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');
  for(const clip of gltf.animations)for(const track of clip.tracks)
    assert([...track.values].every(Number.isFinite),`${url}: nonfinite ${clip.name}`);
  return gltf;
}}});
const distance=(a,b)=>a.distanceTo(b);
for(const item of catalog.avatars){
  const actor=await library.spawn({personId:item.id,avatarId:item.id,heightM:1.75});
  assert.deepEqual([...actor.animationNames].sort(),metadata.map(c=>c.name).sort());
  function sample(name,time){
    const action=actor.play(name,{fade:0,loop:false});actor.mixer.setTime(time);
    actor.root.updateMatrixWorld(true);
    actor.model.traverse(o=>{if(o.isSkinnedMesh)o.skeleton.update();});
    const box=new Box3().setFromObject(actor.root,true);
    const bones={};actor.model.traverse(o=>{if(o.isBone)bones[o.name]=o;});
    return {action,box,bones,hand:(bones.HandL??bones['Hand.L']).getWorldPosition(new Vector3()),
      otherHand:(bones.HandR??bones['Hand.R']).getWorldPosition(new Vector3()),
      quaternions:Object.fromEntries(Object.entries(bones).map(([n,b])=>[n,b.quaternion.clone()]))};
  }
  const start=sample('Jump',0),apex=sample('Jump',1),end=sample('Jump',2);
  assert(apex.box.min.y>.25,`${item.id}: jump apex ${apex.box.min.y}`);
  assert(distance(start.box.min,end.box.min)<.002,`${item.id}: jump doesn't settle`);
  assert.equal(end.action.loop,LoopOnce);
  const sleeping=sample('Sleep_Loop',0);
  const sleepingSize=sleeping.box.getSize(new Vector3());
  assert(sleepingSize.y<.50,`${item.id}: sleep height ${sleepingSize.y}`);
  assert(sleepingSize.z>1.3,`${item.id}: sleep isn't horizontal`);
  assert(Math.abs(sleeping.box.min.y)<.08,`${item.id}: sleep ground ${sleeping.box.min.y}`);
  const down=sample('Sleep_Start',3);
  assert(distance(down.box.min,sleeping.box.min)<.005 && distance(down.box.max,sleeping.box.max)<.005);
  const awake=sample('Sleep_End',3);
  assert(awake.box.getSize(new Vector3()).y>1.70);
  const waveRest=sample('Wave',0),waveUp=sample('Wave',1);
  assert(waveUp.hand.y-waveRest.hand.y>.35,`${item.id}: wave arm doesn't rise`);
  const waveA=sample('Wave_Loop',.25),waveB=sample('Wave_Loop',.75);
  assert(distance(waveA.hand,waveB.hand)>.04,`${item.id}: no waving movement`);
  const walk0=sample('Walk',0),walk1=sample('Walk',32/24);
  for(const [name,q] of Object.entries(walk0.quaternions))
    assert(q.normalize().angleTo(walk1.quaternions[name].normalize())<.0001,`${item.id}: ${name} walk loop mismatch`);
  let groundError=0;
  for(let i=0;i<=8;i++)groundError=Math.max(groundError,Math.abs(sample('Walk',i/8*32/24).box.min.y));
  assert(groundError<.08,`${item.id}: walking ground error ${groundError}`);
  const clap=sample('Clap',0);
  assert(distance(clap.hand,clap.otherHand)<.14,`${item.id}: hands don't meet (${distance(clap.hand,clap.otherHand)})`);
  const loop=actor.play('Sleep_Loop',{fade:0});assert.equal(loop.loop,LoopRepeat);
  const jumpAgain=actor.play('Jump',{fade:0});actor.mixer.update(3);
  assert(!jumpAgain.isRunning());
  actor.play('Jump',{fade:0});actor.mixer.update(.3);
  assert(jumpAgain.isRunning()&&jumpAgain.time<.5,`${item.id}: one-shot cannot replay`);
  checks.push({id:item.id,clips:actor.animationNames.length,jumpApexM:apex.box.min.y,sleepHeightM:sleepingSize.y,maxWalkGroundErrorM:groundError,passed:true});
  actor.dispose();
}
await library.dispose();
await writeFile(new URL('./runtime-validation.json',import.meta.url),JSON.stringify({passed:true,checks,note:'Actual Three.js GLB loading, skinning, jump/wave/sleep/clap motion, seamless sleep transition, walk loop endpoints and ground contact. PNG dimensions are decoded headlessly; Blender renders verify appearance.'},null,2));
console.log(`PASS: ${checks.length} avatars; ${metadata.length} clips each; exported motion and transitions verified.`);
