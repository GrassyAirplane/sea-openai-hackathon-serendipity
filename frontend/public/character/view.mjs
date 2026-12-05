import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const status = document.querySelector('#status');
const scene = new THREE.Scene();
const renderer = new THREE.WebGLRenderer({alpha:true,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
renderer.setClearColor(0x000000,0);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.append(renderer.domElement);
const camera = new THREE.PerspectiveCamera(30,1,.01,100);
scene.add(new THREE.HemisphereLight(0xfff8ff,0x867697,3));
const key = new THREE.DirectionalLight(0xffffff,3); key.position.set(3,5,5);scene.add(key);
const fill = new THREE.DirectionalLight(0xe3d5ff,2);fill.position.set(-4,3,1);scene.add(fill);
let character, mixer, height=1.8;
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const params=new URLSearchParams(location.search);
const portrait=params.get('portrait')==='1';
const requestedModel=params.get('model');
const publicBody=/^\/world-view\/people\/models\/civilian_(?:0[1-9]|1[0-9]|20)\.glb$/;
const modelUrl=requestedModel&&(/^\/api\/avatars\/[0-9a-f-]{36}\/avatar\.glb$/.test(requestedModel)||publicBody.test(requestedModel)||/^\/characters\/matches\/neighbour-1[0-9]\.glb$/.test(requestedModel))?requestedModel:'/world-view/people/models/civilian_02.glb';
new GLTFLoader().load(modelUrl, gltf => {
 character = gltf.scene;
 const box = new THREE.Box3().setFromObject(character), center=box.getCenter(new THREE.Vector3());
 height = box.getSize(new THREE.Vector3()).y;
 character.position.set(-center.x,-box.min.y,-center.z);
 scene.add(character);
 if(gltf.animations.length){mixer=new THREE.AnimationMixer(character);const clip=gltf.animations.find(c=>/Idle_Breathe|idle/i.test(c.name))||gltf.animations[0];mixer.clipAction(clip).play();}
 status.hidden=true; resize();
}, undefined, () => {status.textContent='Your character will be here shortly.';});
function resize(){const w=innerWidth,h=innerHeight;renderer.setSize(w,h);camera.aspect=w/h;const distance=height*(portrait ? 0.85 : 2.05);camera.position.set(0,height*(portrait ? 0.87 : 0.65),distance);camera.lookAt(0,height*(portrait ? 0.86 : 0.48),0);camera.updateProjectionMatrix();}
addEventListener('resize',resize);resize();
const clock=new THREE.Clock();
renderer.setAnimationLoop(()=>{const delta=Math.min(clock.getDelta(),.05);if(mixer&&!reducedMotion.matches)mixer.update(delta);renderer.render(scene,camera);});
addEventListener('pagehide',()=>{renderer.setAnimationLoop(null);renderer.dispose();});



