import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {Vector3} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {WorldboxAvatars} from './avatars.mjs';
globalThis.self=globalThis;
globalThis.ProgressEvent??=class extends Event{constructor(t,v){super(t);Object.assign(this,v);}};
globalThis.createImageBitmap=async blob=>{const b=new DataView(await blob.arrayBuffer());return {width:b.getUint32(16),height:b.getUint32(20),close(){}};};
const parser=new GLTFLoader();const loader={async loadAsync(url){const b=await readFile(fileURLToPath(url));return parser.parseAsync(b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),'');}};
const catalogURL=new URL('./people/catalog.json',import.meta.url);const catalog=JSON.parse((await readFile(catalogURL,'utf8')).replace(/^\uFEFF/,''));
const library=new WorldboxAvatars({loader,catalogURL,catalog});
for(const e of catalog.avatars){const a=await library.spawn({personId:e.id,avatarId:e.id,heightM:1.75});assert.equal(a.animationNames.length,39);for(const clip of ['Walk','Jump','Wave','Sleep_Start','Sleep_Loop','Sleep_End'])assert(a.animationNames.includes(clip));a.play('Sit_Idle',{fade:0});a.mixer.update(.2);a.root.updateMatrixWorld(true);let hip;a.model.traverse(o=>{if(o.isBone&&o.name==='Hips')hip=o;});assert(hip);console.log(e.id,hip.getWorldPosition(new Vector3()).toArray());a.dispose();}
const scene=await loader.loadAsync(new URL('./Mamak_Scene.glb',import.meta.url).href);scene.scene.traverse(o=>{if(/Chair|Booth/.test(o.name)&&o.type==='Object3D')console.log(o.name,o.position.toArray(),o.quaternion.toArray());});
console.log('PASS: six animated avatars and assembled room parsed with Three.js');
const mrtManifest=JSON.parse(await readFile(new URL('../mrt/manifest.json',import.meta.url),'utf8'));
for(const file of ['MRT_Station.glb','MRT_Interior.glb','MRT_Train.glb',...mrtManifest.assets.map(a=>a.file)]){
 const gltf=await loader.loadAsync(new URL('../mrt/'+file,import.meta.url).href);let meshes=0;
 gltf.scene.traverse(o=>{if(!o.isMesh)return;meshes++;const p=o.geometry.getAttribute('position');for(const value of p.array)assert(Number.isFinite(value),file);});
 assert(meshes>0,`${file}: meshes exported`);
}
assert.equal(mrtManifest.assets.length,20);
console.log('PASS: all 20 MRT prop GLBs and 3 complete scenes have finite mesh geometry.');
