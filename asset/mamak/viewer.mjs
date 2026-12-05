import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {WorldboxAvatars} from './avatars.mjs';
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.setSize(innerWidth,innerHeight);renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;document.body.prepend(renderer.domElement);
const scene=new THREE.Scene();scene.background=new THREE.Color('#e8e6de');
const pmrem=new THREE.PMREMGenerator(renderer);const room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;room.dispose();pmrem.dispose();
const camera=new THREE.PerspectiveCamera(40,innerWidth/innerHeight,.05,100);
const controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=2;controls.maxDistance=19;controls.maxPolarAngle=Math.PI*.49;controls.autoRotateSpeed=.5;
function view(p,t){camera.position.fromArray(p);controls.target.fromArray(t);controls.update();}
view([7,5.3,7],[0,1,0]);
scene.add(new THREE.HemisphereLight(0xffffff,0x68786a,2));
const sun=new THREE.DirectionalLight(0xfff0d8,3);sun.position.set(-3,8,5);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-6,right:6,top:6,bottom:-6,near:.1,far:25});sun.shadow.bias=-.0003;scene.add(sun);
const ground=new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.MeshStandardMaterial({color:'#e8e6de',roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=-.095;ground.receiveShadow=true;scene.add(ground);
const loader=new GLTFLoader();const actors=[];const library=new WorldboxAvatars({catalogURL:new URL('./people/catalog.json',import.meta.url)});let moving=true,visible=true;
const status=document.querySelector('#status');
try{
 const gltf=await loader.loadAsync('./Mamak_Scene.glb');gltf.scene.traverse(o=>{if(o.isMesh){o.castShadow=true;o.receiveShadow=true;}if(o.type==='Object3D'&&o.name.startsWith('Chair'))o.rotateY(Math.PI);});scene.add(gltf.scene);
 status.textContent='Setting the tables · welcoming our cast…';
 const specs=[
  {id:'civilian_02',pos:[-1.6,0,2.1],yaw:Math.PI,clip:'Sit_Idle',height:1.65},
  {id:'civilian_05',pos:[-1.6,0,.7],yaw:0,clip:'Sit_Idle',height:1.78},
  {id:'civilian_14',pos:[0,0,2.1],yaw:Math.PI,clip:'Sit_Idle',height:1.68},
  {id:'civilian_08',pos:[0,0,.7],yaw:0,clip:'Sit_Idle',height:1.82},
  {id:'civilian_12',pos:[2,0,-.4],yaw:Math.PI*.25,clip:'Talk',height:1.75},
  {id:'civilian_18',pos:[-.25,0,-1.25],yaw:0,clip:'Idle_LookAround',height:1.8},
 ];
 for(const [i,s] of specs.entries()){
  const a=await library.spawn({personId:'mamak-'+i,avatarId:s.id,heightM:s.height,position:s.pos});
  a.root.rotation.y=s.yaw;a.play(s.clip,{fade:0});a.mixer.update(.2);scene.add(a.root);
  if(s.clip==='Sit_Idle'){
   a.model.traverse(o=>{if(o.isBone&&o.name==='Hips')a.seatHip=o;});
   a.seatTarget=new THREE.Vector3(s.pos[0],.53,s.pos[2]);
  }
  actors.push(a);
 }
 status.textContent='6 people · 23 original props · live 3D scene';document.body.dataset.ready='true';
}catch(e){document.querySelector('#error').textContent=' Could not load scene: '+e.message;console.error(e);}
document.querySelector('#overview').onclick=()=>view([7,5.3,7],[0,1,0]);
document.querySelector('#table').onclick=()=>view([-4,2.6,5],[-.8,.9,1.3]);
document.querySelector('#counter').onclick=()=>view([4,3,3],[.1,1,-.8]);
document.querySelector('#people').onclick=e=>{visible=!visible;actors.forEach(a=>a.root.visible=visible);e.currentTarget.setAttribute('aria-pressed',visible);e.currentTarget.textContent=visible?'People visible':'People hidden';};
document.querySelector('#motion').onclick=e=>{moving=!moving;e.currentTarget.setAttribute('aria-pressed',moving);e.currentTarget.textContent=moving?'Animation playing':'Animation paused';};
document.querySelector('#rotate').onclick=e=>{controls.autoRotate=!controls.autoRotate;e.currentTarget.setAttribute('aria-pressed',controls.autoRotate);};
addEventListener('resize',()=>{camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();renderer.setSize(innerWidth,innerHeight);});
// The source sitting clip shifts the pelvis backwards in bone-local space.
// Align the actual animated pelvis to each chair, including height variation.
const hipPosition=new THREE.Vector3();
function alignSeats(){for(const a of actors){if(!a.seatHip)continue;a.root.updateMatrixWorld(true);a.seatHip.getWorldPosition(hipPosition);a.root.position.addScaledVector(hipPosition.sub(a.seatTarget),-1);a.root.updateMatrixWorld(true);}}
const clock=new THREE.Clock();renderer.setAnimationLoop(()=>{const dt=Math.min(clock.getDelta(),.05);if(moving)library.update(dt);alignSeats();controls.update();renderer.render(scene,camera);});
