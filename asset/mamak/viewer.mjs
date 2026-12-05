import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {WorldboxAvatars} from './avatars.mjs';
import {SCENES} from './scene-config.mjs';
import {makeWalker,stepWalker} from './agent-motion.mjs';
const sceneKey=new URLSearchParams(location.search).get('scene')||'mamak';
const config=SCENES[sceneKey]||SCENES.mamak;
document.querySelector('h1').textContent=config.title;document.querySelector('header p').textContent=config.subtitle;document.title='Serendipity · '+config.title;
document.querySelector('#source').href=config.source;
for(const a of document.querySelectorAll('[data-scene]'))if(SCENES[a.dataset.scene]===config)a.setAttribute('aria-current','page');
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
function viewportWidth(){return innerWidth>650?innerWidth-260:innerWidth;}
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.setSize(viewportWidth(),innerHeight);renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;document.body.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#e8e6de');
const isMRT=config!==SCENES.mamak;
if(isMRT){scene.environmentIntensity=.65;renderer.toneMappingExposure=.95;}
const pmrem=new THREE.PMREMGenerator(renderer);const room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;room.dispose();pmrem.dispose();
const camera=new THREE.PerspectiveCamera(40,viewportWidth()/innerHeight,.05,200);
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=2;controls.maxDistance=100;controls.maxPolarAngle=Math.PI*.49;controls.autoRotateSpeed=.5;
let sceneRadius=4;
function view(p,t,fit=false){
 controls.target.fromArray(t);camera.position.fromArray(p).sub(controls.target);
 if(fit){const vertical=THREE.MathUtils.degToRad(camera.fov/2),horizontal=Math.atan(Math.tan(vertical)*camera.aspect);camera.position.setLength(sceneRadius/Math.sin(Math.min(vertical,horizontal))*1.06);}
 else camera.position.multiplyScalar(Math.max(1,.95/camera.aspect));
 camera.position.add(controls.target);controls.update();
}view(...config.overview,true);
scene.add(new THREE.HemisphereLight(0xffffff,0x68786a,isMRT?.8:2));
const sun=new THREE.DirectionalLight(0xfff0d8,isMRT?1.8:3);sun.position.set(-3,12,6);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-12,right:12,top:12,bottom:-12,near:.1,far:35});sun.shadow.bias=-.0003;scene.add(sun);
const ground=new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.MeshStandardMaterial({color:'#e8e6de',roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=config===SCENES.station?-.8:-.15;ground.receiveShadow=true;scene.add(ground);
const loader=new GLTFLoader(),actors=[];
const library=new WorldboxAvatars({catalogURL:new URL('./people/catalog.json',import.meta.url)});
let moving=true,visible=true,speech=true,simTime=0;const status=document.querySelector('#status');
const names=['Aina','Ravi','Mei','Danial','Sara','Amir'];
try{
 const gltf=await loader.loadAsync(config.url);gltf.scene.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;}if(config===SCENES.mamak&&o.type==='Object3D'&&o.name.startsWith('Chair'))o.rotateY(Math.PI);});scene.add(gltf.scene);
 sceneRadius=new THREE.Box3().setFromObject(gltf.scene).getBoundingSphere(new THREE.Sphere()).radius;view(...config.overview,true);
 status.textContent='Welcoming our cast…';
 for(const [i,s] of config.actors.entries()){
  const a=await library.spawn({personId:'worldbox-'+i,avatarId:s.id,heightM:s.height,position:s.pos});
  a.root.rotation.y=s.yaw||0;a.play(s.clip,{fade:0});a.activeClip=s.clip;a.mixer.update(.2);scene.add(a.root);
  a.model.traverse(o=>{if(o.isBone&&o.name==='Hips')a.hip=o;if(o.isBone&&o.name==='Head')a.head=o;});
  if(s.clip==='Sit_Idle')a.seatTarget=new THREE.Vector3(s.pos[0],.53,s.pos[2]);
  if(s.path)a.walker=makeWalker(s.path);
  const el=document.createElement('div');el.className='bubble';el.hidden=true;const name=document.createElement('b');name.textContent=names[i];const words=document.createElement('span');el.append(name,words);document.querySelector('#bubbles').append(el);a.bubble=el;a.words=words;a.index=i;actors.push(a);
 }
 status.textContent='6 people · walking, waiting & talking · scripted demo';document.body.dataset.ready='true';
}catch(e){document.querySelector('#error').textContent=' Could not load scene: '+e.message;console.error(e);}
document.querySelector('#overview').onclick=()=>view(...config.overview,true);document.querySelector('#table').onclick=()=>view(...config.detail);document.querySelector('#counter').onclick=()=>view(...config.counter);
document.querySelector('#people').onclick=e=>{visible=!visible;actors.forEach(a=>a.root.visible=visible);e.currentTarget.setAttribute('aria-pressed',visible);e.currentTarget.textContent=visible?'People visible':'People hidden';};
document.querySelector('#motion').onclick=e=>{moving=!moving;e.currentTarget.setAttribute('aria-pressed',moving);e.currentTarget.textContent=moving?'Simulation playing':'Simulation paused';};
document.querySelector('#speech').onclick=e=>{speech=!speech;e.currentTarget.setAttribute('aria-pressed',speech);e.currentTarget.textContent=speech?'Speech bubbles on':'Speech bubbles off';};
document.querySelector('#rotate').onclick=e=>{controls.autoRotate=!controls.autoRotate;e.currentTarget.setAttribute('aria-pressed',controls.autoRotate);};
addEventListener('resize',()=>{camera.aspect=viewportWidth()/innerHeight;camera.updateProjectionMatrix();renderer.setSize(viewportWidth(),innerHeight);view(...config.overview,true);});
const hipPosition=new THREE.Vector3(),screenPoint=new THREE.Vector3();
function alignSeats(){for(const a of actors){if(!a.seatTarget)continue;a.root.updateMatrixWorld(true);a.hip.getWorldPosition(hipPosition);a.root.position.addScaledVector(hipPosition.sub(a.seatTarget),-1);a.root.updateMatrixWorld(true);}}
function play(a,name){if(a.activeClip!==name){a.play(name,{fade:.2});a.activeClip=name;}}
function locomotion(dt){for(const a of actors){if(!a.walker)continue;const yaw=stepWalker(a.walker,a.root.position,dt);if(yaw!==null)a.root.rotation.y=yaw;play(a,a.walker.state==='walk'?'Walk':'Talk');}}
function bubbles(){
 const eligible=actors.filter(a=>!a.walker||a.walker.state==='talk');
 const speaker=eligible.length?eligible[Math.floor(simTime/4)%eligible.length].index:-1;
 for(const a of actors){
  const isSpeaking=a.index===speaker;
  if(!a.seatTarget&&!a.walker)play(a,isSpeaking?'Talk':'Idle_Breathe');
  if(!visible||!speech||!isSpeaking||!a.head){a.bubble.hidden=true;continue;}
  a.words.textContent=config.dialogue[(a.index+Math.floor(simTime/24))%config.dialogue.length];
  a.root.updateMatrixWorld(true);a.head.getWorldPosition(screenPoint);screenPoint.y+=.32;screenPoint.project(camera);
  const x=(screenPoint.x*.5+.5)*viewportWidth(),y=(-screenPoint.y*.5+.5)*innerHeight;
  a.bubble.hidden=screenPoint.z< -1||screenPoint.z>1||x<0||x>viewportWidth()||y<0||y>innerHeight;
  const half=(a.bubble.offsetWidth||180)/2,safeX=Math.max(half+8,Math.min(viewportWidth()-half-8,x));
  a.bubble.style.setProperty('--tail',`${Math.max(10,Math.min(90,50+(x-safeX)/(half*2)*100))}%`);
  a.bubble.style.transform=`translate(${safeX}px,${y}px) translate(-50%,-100%)`;
 }
}
const clock=new THREE.Clock();renderer.setAnimationLoop(()=>{const dt=Math.min(clock.getDelta(),.05);if(moving){simTime+=dt;locomotion(dt);library.update(dt);}alignSeats();controls.update();bubbles();renderer.render(scene,camera);});
