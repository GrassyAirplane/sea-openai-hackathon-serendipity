import test from 'node:test';
import assert from 'node:assert/strict';
import {assetURL,preloadScenes} from './scene-preload.mjs';
globalThis.location={href:'http://localhost:4317/?scene=world'};
test('version only local model and texture URLs',()=>{
 assert.equal(assetURL('/a.glb','build2'),'http://localhost:4317/a.glb?v=build2');
 assert.equal(assetURL('/a.json','build2'),'http://localhost:4317/a.json');
 assert.equal(assetURL('https://example.com/a.glb','build2'),'https://example.com/a.glb');
});
test('warms two files at a time, skips current and duplicate assets, and survives failures',async()=>{
 const calls=[],waiting=[];let active=0,peak=0;
 const preloader=preloadScenes({urls:['/current.glb','/a.glb','/a.glb','/bad.glb','/c.glb'],current:'/current.glb',revision:'x',idle:fn=>setTimeout(fn,0),fetcher:async url=>{
  calls.push(url);active++;peak=Math.max(peak,active);
  await new Promise(resolve=>waiting.push(()=>{active--;resolve();}));
  return {ok:!url.includes('bad'),status:404,arrayBuffer:async()=>new ArrayBuffer(0)};
 }});
 const turn=()=>new Promise(resolve=>setTimeout(resolve,15));
 await turn();assert.equal(calls.length,2);assert.equal(peak,2);
 waiting.splice(0).forEach(resolve=>resolve());await turn();assert.equal(calls.length,3);
 waiting.splice(0).forEach(resolve=>resolve());await turn();
 preloader.prioritize('/a.glb');await turn();assert.equal(calls.length,3);
 preloader.stop();assert.ok(calls.every(url=>!url.includes('current')));
});
