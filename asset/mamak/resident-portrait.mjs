import * as THREE from 'three';
import {clone} from 'three/addons/utils/SkeletonUtils.js';

// Render only on selection: one small shared context, no extra animation loop.
export function residentPortrait(environment){
 const host=document.createElement('div');host.className='resident-portrait';
 let renderer;
 function show(avatar,profile){
  if(profile?.portrait){
   const p=profile.portrait,tile=document.createElement('div');tile.setAttribute('role','img');tile.setAttribute('aria-label',profile.name+' — AI-generated fictional portrait');tile.style.cssText='width:100%;height:100%;background-repeat:no-repeat;background-size:500% 200%;';tile.style.backgroundImage='url('+new URL(p.url,location.href).href+')';tile.style.backgroundPosition=((p.index%5)*25)+'% '+(Math.floor(p.index/5)*100)+'%';host.replaceChildren(tile);host.title=profile.portrait_note;return;
  }
  host.title='Low-poly character portrait';
  renderer??=new THREE.WebGLRenderer({alpha:false,antialias:true});
  renderer.setPixelRatio(1.5);renderer.setSize(128,148);renderer.toneMapping=THREE.ACESFilmicToneMapping;
  renderer.domElement.setAttribute('role','img');renderer.domElement.setAttribute('aria-label',avatar.person.name+' portrait / potret');
  host.replaceChildren(renderer.domElement);
  const scene=new THREE.Scene();scene.background=new THREE.Color('#dce9de');scene.environment=environment;
  scene.add(new THREE.HemisphereLight(0xffffff,0x637467,2));const light=new THREE.DirectionalLight(0xffeedc,2.5);light.position.set(-2,3,4);scene.add(light);
  const root=clone(avatar.root);root.visible=true;root.position.set(0,0,0);root.rotation.set(0,0,0);scene.add(root);
  const materials=new Map();let head;
  root.traverse(o=>{if(o.isBone&&o.name==='Head')head=o;if(!o.isMesh)return;o.visible=true;o.frustumCulled=false;o.castShadow=false;const copy=m=>{if(!materials.has(m)){const c=m.clone();c.onBeforeCompile=()=>{};c.customProgramCacheKey=()=>'';materials.set(m,c);}return materials.get(m);};o.material=Array.isArray(o.material)?o.material.map(copy):copy(o.material);});
  root.updateMatrixWorld(true);const target=new THREE.Vector3(0,1.5,0);head?.getWorldPosition(target);target.y-=.06;
  const half=.40,camera=new THREE.OrthographicCamera(-half*128/148,half*128/148,half,-half,.1,10);camera.position.copy(target).add(new THREE.Vector3(0,.025,3));camera.lookAt(target);renderer.render(scene,camera);
  root.traverse(o=>{if(o.isSkinnedMesh)o.skeleton.dispose();});for(const material of materials.values())material.dispose();
 }
 return {host,show};
}
