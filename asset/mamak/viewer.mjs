import * as THREE from 'three';

import {OrbitControls} from 'three/addons/controls/OrbitControls.js';

import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';

import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';

import {WorldboxAvatars} from './avatars.mjs';

import {SCENES} from './scene-config.mjs';

import {CitySimulation} from './city-sim.mjs';

import {cityInteractions} from './city-interactions.mjs';

import {KylePlayback} from './kyle-playback.mjs';
import {createTraffic} from './traffic.mjs';
import {assetURL,preloadScenes} from './scene-preload.mjs';

const params=new URLSearchParams(location.search),key=params.get('scene')||'world',isWorld=key==='world',isTrain=key==='interior',isStop=key==='station';

const [plan,roster,catalog,profiles,fakeAgents]=await Promise.all(['/outdoor/city-plan-built.json','./city-residents.json','/venues/catalog.json','./resident-profiles.json','./fake-agents.json'].map(u=>fetch(u).then(r=>{if(!r.ok)throw Error(u);return r.json();})));

const crowdCount=Math.min(150,Math.max(10,Math.floor(Number(params.get('people'))||100)));

for(let i=roster.length;i<crowdCount;i++)roster.push({id:'neighbour-'+i,name:'Neighbour '+(i+1)+' / Jiran',avatarId:roster[i%10].avatarId,crowd:true});

for(const identity of fakeAgents){const person=roster.find(p=>p.id===identity.id);if(person)Object.assign(person,{name:identity.name,avatarId:identity.avatarId,fakeAgent:true});profiles[identity.id]=identity;}
// The platform stores the visitor's own planned day; ?run= selects it.
const personalDay=(()=>{try{const day=JSON.parse(sessionStorage.getItem('serendipity-world-day'));return day?.run&&day.run===params.get('run')&&Array.isArray(day.ticks)?day:null;}catch{return null;}})();
function personalise(people){const p=people.find(p=>p.id===personalDay?.protagonist?.id);if(p)Object.assign(p,{name:personalDay.protagonist.name,avatarId:personalDay.protagonist.avatarId});}
personalise(roster);
const focusResident=personalDay?.protagonist?.id||(params.has('embedded')?'aina':null);
// Open a linked moment directly; a new personal day begins at its first meeting.
const seekTick=fresh=>{if(kyle&&(params.has('tick')||(fresh&&personalDay)))kyle.seek(Number(params.get('tick'))-1||0);};
const applyFakeProfiles=()=>{for(const identity of fakeAgents)profiles[identity.id]={...profiles[identity.id],...identity};};
const storageKey='malaysia2-fake-agents-introductions-v2-physical-'+(plan.revision||2)+'-'+(plan.buildId||'legacy');

let saved;try{saved=JSON.parse(sessionStorage.getItem(storageKey));}catch{}

if(saved?.people?.length!==roster.length||saved?.revision!==plan.revision)saved=null;

const sim=new CitySimulation(plan,roster,saved);
// A saved city may name a photo character that this visit cannot load.
for(const person of sim.people)person.avatarId=roster.find(p=>p.id===person.id)?.avatarId||person.avatarId;
personalise(sim.people);

let kyle=null,kyleLoading=false;try{const data=JSON.parse(sessionStorage.getItem(storageKey+'-kyle'));if(saved&&data&&(data.data.engine!=='kl_offline'||data.data.population===crowdCount)&&(!params.has('run')||data.data.run===params.get('run'))&&(!params.has('day')||data.data.day===Number(params.get('day')))&&(!params.has('seed')||data.data.seed===Number(params.get('seed'))))kyle=new KylePlayback(sim,data.data,data,focusResident);}catch{sim.scheduleMode=false;}
seekTick();

sim.scheduleMode=!!kyle;if(kyle?.data.profiles)Object.assign(profiles,kyle.data.profiles);applyFakeProfiles();

const selected=key==='mamak'?plan.venues.find(v=>v.id==='mamak-original'):plan.venues.find(v=>v.id===params.get('id'));

const outside=key==='venue'&&params.get('view')==='outside',stop=plan.stops.find(s=>s.id===params.get('stop'))||plan.stops[0];

let config=SCENES[key]||SCENES.mamak;

if(isWorld)config={title:'Malaysia 2',subtitle:'Kaki lima, market lanes and hillside neighbourhoods. / Dua tebing, satu tren.',url:'/outdoor/Malaysia2_World.glb',source:'/outdoor/Malaysia2_World.blend',overview:[[120,100,150],[12,1,0]],detail:[[-80,65,65],[-40,1,0]],counter:[[100,65,65],[53,1,0]]};

else if(key==='venue'&&selected)config={title:selected.name,subtitle:selected.district+' / '+selected.malay,url:'/venues/'+(outside?selected.exterior:selected.interior),source:'/venues/Malaysia2_Venues.blend',overview:[[13,11,15],[0,1,0]],detail:[[6,4,7],[0,1,0]],counter:[[-6,4,7],[0,1,0]]};

else if(isStop)config={title:stop.name,subtitle:'Wait, board and cross the river. / Tunggu, naik dan seberangi sungai.',url:'/outdoor/Shuttle_Stop.glb',source:'/outdoor/Malaysia2_World.blend',overview:[[15,10,16],[0,1,0]],detail:[[5,4,9],[0,1,2]],counter:[[-6,4,8],[0,1,1]]};

else if(isTrain)config={...SCENES.interior,title:'Across the river / Seberang sungai',subtitle:'The same passengers and shuttle as the city view.'};

document.body.dataset.world=isWorld;document.title='Malaysia 2 / '+config.title;document.querySelector('#source').href=config.source;

for(const a of document.querySelectorAll('[data-scene]'))if(a.dataset.scene===key)a.setAttribute('aria-current','page');

const list=document.querySelector('#locations');for(const v of plan.venues){const a=document.createElement('a');a.textContent=v.district+' / '+v.name;a.href=v.id==='mamak-original'?'?scene=mamak':'?scene=venue&id='+encodeURIComponent(v.id);a.className='location';list.append(a);}

if(selected&&key==='venue'){const nav=document.querySelector('#venueViews');nav.hidden=false;for(const [label,view]of [['Interior / Dalam','inside'],['Exterior / Luar','outside']]){const a=document.createElement('a');a.textContent=label;a.href='?scene=venue&id='+encodeURIComponent(selected.id)+'&view='+view;if((view==='outside')===outside)a.setAttribute('aria-current','page');nav.append(a);}}

let panelOpen=false,follow=false,visible=true,speech=true,speed=1;const panel=document.querySelector('.panel'),toggle=document.querySelector('#controls');

function width(){return innerWidth;}

const renderer=new THREE.WebGLRenderer({antialias:!isWorld,preserveDrawingBuffer:false});renderer.setPixelRatio(Math.min(devicePixelRatio,isWorld?1.25:1.5));renderer.setSize(width(),innerHeight);renderer.shadowMap.enabled=!isWorld;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=isTrain?.9:isWorld?.85:1;document.body.prepend(renderer.domElement);

const scene=new THREE.Scene();scene.background=new THREE.Color('#e8e6de');scene.add(new THREE.HemisphereLight(0xffffff,0x6b796d,isTrain?.8:isWorld?.85:1.1));const sun=new THREE.DirectionalLight(0xfff2dc,isTrain?1.6:isWorld?1.8:2.2);sun.position.set(-8,20,12);sun.castShadow=!isWorld;sun.shadow.mapSize.set(1024,1024);Object.assign(sun.shadow.camera,{left:-12,right:12,top:12,bottom:-12,near:.1,far:45});scene.add(sun);

const pmrem=new THREE.PMREMGenerator(renderer),room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;scene.environmentIntensity=isWorld?.5:.7;room.dispose();pmrem.dispose();

if(!isWorld){const ground=new THREE.Mesh(new THREE.PlaneGeometry(120,120),new THREE.MeshStandardMaterial({color:'#e8e6de',roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.y=-.16;ground.receiveShadow=true;scene.add(ground);}

const camera=new THREE.PerspectiveCamera(45,width()/innerHeight,isWorld?1:.05,isWorld?900:200),controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=true;controls.minDistance=isWorld?8:2;controls.maxDistance=isWorld?600:100;controls.maxPolarAngle=Math.PI*.49;let radius=5;

function view(p,t,fit=false){interactions?.stopFollow();follow=false;controls.target.fromArray(t);camera.position.fromArray(p).sub(controls.target);if(fit){const v=THREE.MathUtils.degToRad(camera.fov/2),h=Math.atan(Math.tan(v)*camera.aspect);camera.position.setLength(radius/Math.sin(Math.min(v,h))*(isWorld?.8:1.02));}camera.position.add(controls.target);controls.update();}

function resize(){panel.hidden=!panelOpen;toggle.textContent=panelOpen?'Close / Tutup':'Controls / Kawalan';toggle.setAttribute('aria-expanded',panelOpen);camera.aspect=width()/innerHeight;camera.updateProjectionMatrix();renderer.setSize(width(),innerHeight);}toggle.onclick=()=>{panelOpen=!panelOpen;resize();};resize();addEventListener('resize',()=>{resize();if(!follow)view(...config.overview,true);});

// Camera movement follows the view direction and stays level with the ground.

const cameraKeys=new Set(),panForward=new THREE.Vector3(),panRight=new THREE.Vector3(),panDelta=new THREE.Vector3();

const moveKeys=new Set(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight']);

function typingTarget(target){return target?.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(target?.tagName);}

addEventListener('keydown',e=>{if(!moveKeys.has(e.code)||typingTarget(e.target)||e.ctrlKey||e.metaKey||e.altKey)return;e.preventDefault();cameraKeys.add(e.code);});

addEventListener('keyup',e=>cameraKeys.delete(e.code));addEventListener('blur',()=>cameraKeys.clear());

document.addEventListener('visibilitychange',()=>{if(document.hidden)cameraKeys.clear();});

function moveCamera(dt){const x=Number(cameraKeys.has('KeyD')||cameraKeys.has('ArrowRight'))-Number(cameraKeys.has('KeyA')||cameraKeys.has('ArrowLeft')),z=Number(cameraKeys.has('KeyW')||cameraKeys.has('ArrowUp'))-Number(cameraKeys.has('KeyS')||cameraKeys.has('ArrowDown'));if(!x&&!z)return;interactions?.stopFollow();follow=false;pressed('follow',false);controls.autoRotate=false;pressed('rotate',false);camera.getWorldDirection(panForward);panForward.y=0;if(panForward.lengthSq()<.001)panForward.set(0,0,-1);panForward.normalize();panRight.crossVectors(panForward,camera.up).normalize();const pace=THREE.MathUtils.clamp(camera.position.distanceTo(controls.target)*.35,isWorld?6:2,isWorld?60:12)*(cameraKeys.has('ShiftLeft')||cameraKeys.has('ShiftRight')?2.5:1);panDelta.copy(panForward).multiplyScalar(z).addScaledVector(panRight,x).normalize().multiplyScalar(pace*dt);camera.position.add(panDelta);controls.target.add(panDelta);}

const assetRevision=(plan.buildId||plan.revision||'legacy')+'-preload1';
THREE.DefaultLoadingManager.setURLModifier(url=>assetURL(url,assetRevision));
const loader=new GLTFLoader(),library=new WorldboxAvatars({catalogURL:new URL('./people/catalog.json',import.meta.url)}),cast=new Map(),staff=[];let traffic,train,worldRoot,interactions,doors=[],targets=[],loaded=false;

// Begin the scene and shared avatar downloads together rather than in sequence.
const scenePromise=loader.loadAsync(config.url);
const trainPromise=(isWorld||isStop)?loader.loadAsync('/outdoor/Malaysia2_Shuttle.glb'):null;
// The visitor walks the city as their photo character; any failure keeps the stock model.
async function usePhotoCharacter(){const id=personalDay?.protagonist?.id;if(!id)return;try{const jobId=JSON.parse(localStorage.getItem('serendipity-demo-v1'))?.avatar?.jobId;if(!/^[0-9a-f-]{36}$/.test(jobId||''))return;const response=await fetch('/api/avatars/'+jobId,{cache:'no-store'}),job=response.ok?await response.json():null;if(job?.status!=='ready'||job.modelUrl!=='/api/avatars/'+jobId+'/avatar.glb')return;const entry={id:'photo-character',url:new URL(job.modelUrl,location.origin).href,photo:true};await library.loadTemplate(entry);library.catalog.avatars.push(entry);for(const people of [roster,sim.people]){const person=people.find(p=>p.id===id);if(person)person.avatarId=entry.id;}}catch(error){console.warn('Photo character unavailable',error);}}
const avatarsReady=library.ready().then(usePhotoCharacter).then(()=>Promise.all(library.catalog.avatars.filter(a=>roster.some(p=>p.avatarId===a.id)).map(a=>library.loadTemplate(a))));
// Attach handlers immediately; the main loading block reports any failure.
scenePromise.catch(()=>{});trainPromise?.catch(()=>{});avatarsReady.catch(()=>{});
const cloth=await new THREE.TextureLoader().loadAsync('/people/malaysian_clothing_atlas_v1.png');cloth.colorSpace=THREE.SRGBColorSpace;cloth.flipY=false;cloth.magFilter=THREE.NearestFilter;cloth.generateMipmaps=true;

function cheapMaterials(root){root.traverse(o=>{if(!o.isMesh)return;o.castShadow=!isWorld;o.receiveShadow=!isWorld;for(const m of [o.material].flat()){if(m.transmission){m.transmission=0;m.transparent=true;m.opacity=.3;m.depthWrite=false;}if(m.name.startsWith('Malaysian_textile'))m.map=cloth;}});}

function batchStatic(root){root.updateMatrixWorld(true);const groups=new Map(),originals=[];root.traverse(o=>{if(!o.isMesh||Array.isArray(o.material))return;for(let a=o.parent;a;a=a.parent)if(a.userData.slide!==undefined)return;const m=o.material;if(!groups.has(m.uuid))groups.set(m.uuid,{m,geometries:[]});const g=o.geometry.clone();g.applyMatrix4(o.matrixWorld);groups.get(m.uuid).geometries.push(g);originals.push(o);});for(const{m,geometries}of groups.values()){const geometry=mergeGeometries(geometries,false);if(geometry)root.add(new THREE.Mesh(geometry,m));}for(const o of originals)o.removeFromParent();}

async function spawn(person){const a=await library.spawn({personId:person.id,avatarId:person.avatarId,heightM:1.72,position:[0,0,0]});a.person=person;a.clip='';a.model.traverse(o=>{if(o.isBone&&o.name==='Hips')a.hip=o;if(o.isBone&&o.name==='Head')a.head=o;});cheapMaterials(a.root);scene.add(a.root);const bubble=document.createElement('div');bubble.className='bubble';bubble.hidden=true;const name=document.createElement('b'),words=document.createElement('span');name.textContent=person.name;bubble.append(name,words);document.querySelector('#bubbles').append(bubble);a.bubble=bubble;a.words=words;return a;}

function play(a,clip){if(a.clip!==clip){a.play(clip,{fade:.15});a.clip=clip;}}

function target(p,size,url,label,meta={}){const box=new THREE.Mesh(new THREE.BoxGeometry(...size));box.position.fromArray(p);box.userData={url,label,...meta};targets.push(box);return box;}

try{

 const g=await scenePromise;worldRoot=g.scene;cheapMaterials(g.scene);if(key==='mamak')g.scene.traverse(o=>{if(o.type==='Object3D'&&o.name.startsWith('Chair'))o.rotateY(Math.PI);});scene.add(g.scene);radius=new THREE.Box3().setFromObject(g.scene).getBoundingSphere(new THREE.Sphere()).radius;view(...config.overview,true);

 if(isWorld||isStop){train=(await trainPromise).scene;train.traverse(o=>{if(o.userData.slide!==undefined)doors.push({o,base:o.position.x,slide:o.userData.slide});});cheapMaterials(train);batchStatic(train);scene.add(train);if(isWorld){train.userData.target=target([0,2,0],[15,3.4,3.2],'?scene=interior','River shuttle / Tren ulang alik',{kind:'train'});for(const v of plan.venues)target([v.position[0],v.position[1]+(v.kind==='tower'?7:v.upperStorey?3.4:1.8),v.position[2]],[v.footprint[0],v.kind==='tower'?16:v.upperStorey?7:4.5,v.footprint[1]],v.id==='mamak-original'?'?scene=mamak':'?scene=venue&id='+encodeURIComponent(v.id),v.name,{kind:v.kind,district:v.district});for(const s of plan.stops)target([s.position[0],s.position[1]+1.2,s.position[2]],[15,4,2.5],'?scene=station&stop='+s.id,s.name,{kind:'station'});}}

 document.querySelector("#status").textContent="Loading residents / Memuatkan penduduk…";

 await avatarsReady;
 const residents=await Promise.all(sim.people.map(p=>spawn(p)));

 for(const a of residents)cast.set(a.person.id,a);

 if(!isWorld&&!isTrain&&!isStop){for(let i=0;i<(key==='mamak'?5:2);i++)staff.push(await spawn({id:'local-'+(selected?.id||key)+'-'+i,name:key==='mamak'?(i===4?'Staff / Pekerja':'Diner '+(i+1)+' / Pelanggan'):(i?'Regular / Pelanggan':'Host / Tuan rumah'),avatarId:i?'civilian_14':'civilian_18',index:i}));}

 if(isWorld)traffic=await createTraffic({THREE,scene,plan,loader,count:10});
 loaded=true;document.body.dataset.ready='true';
 const sceneURLs=['./Mamak_Scene.glb','/mrt/MRT_Interior.glb','/outdoor/Shuttle_Stop.glb','/outdoor/Malaysia2_World.glb',...catalog.flatMap(v=>['/venues/'+v.interior,'/venues/'+v.exterior])];
 const preloader=preloadScenes({urls:sceneURLs,revision:assetRevision,current:config.url,onProgress:p=>{document.body.dataset.preloadedScenes=p.ready;},idle:callback=>'requestIdleCallback'in window?requestIdleCallback(callback,{timeout:1500}):setTimeout(callback,300)});
 function warmLink(e){const link=e.target.closest?.('a[href]');if(!link)return;const url=new URL(link.href,location.href);if(url.origin!==location.origin)return;const sceneKey=url.searchParams.get('scene'),venue=catalog.find(v=>v.id===url.searchParams.get('id'));const file=sceneKey==='venue'&&venue?'/venues/'+(url.searchParams.get('view')==='outside'?venue.exterior:venue.interior):sceneKey==='world'?'/outdoor/Malaysia2_World.glb':sceneKey==='station'?'/outdoor/Shuttle_Stop.glb':SCENES[sceneKey]?.url;if(file)preloader.prioritize(file);}
 document.addEventListener('pointerover',warmLink);document.addEventListener('focusin',warmLink);
 addEventListener('pagehide',()=>preloader.stop(),{once:true});

}catch(e){document.querySelector('#error').textContent='Could not load: '+e.message;console.error(e);}

interactions=cityInteractions({scene,camera,controls,canvas:renderer.domElement,cast:new Map([...cast,...staff.map(a=>[a.person.id,a])]),sim,targets,profiles,viewVenue:selected,onSelect:()=>{follow=false;controls.autoRotate=false;pressed('follow',false);pressed('rotate',false);if(panelOpen){panelOpen=false;resize();}}});if(isWorld&&worldRoot)interactions.enableFade(worldRoot);if(train)interactions.enableFade(train);if(isWorld&&params.get("resident"))interactions.selectResident(params.get("resident"));

let down;renderer.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);function hit(e){const rect=renderer.domElement.getBoundingClientRect(),ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,1-(e.clientY-rect.top)/rect.height*2),camera);for(const t of targets)t.updateMatrixWorld();return ray.intersectObjects(targets)[0]?.object;}

renderer.domElement.addEventListener('pointerup',e=>{if(e.button!==0||!isWorld||!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>6)return;const h=hit(e);if(h){save();const url=new URL(h.userData.url,location.href);if(params.has('people'))url.searchParams.set('people',params.get('people'));if(params.has('run'))url.searchParams.set('run',params.get('run'));location.href=url.href;}});

document.querySelector('#overview').onclick=()=>view(...config.overview,true);document.querySelector('#table').textContent=isWorld?'West bank / Barat':'Close up';document.querySelector('#counter').textContent=isWorld?'East bank / Timur':'Other angle';document.querySelector('#table').onclick=()=>view(...config.detail);document.querySelector('#counter').onclick=()=>view(...config.counter);

function pressed(id,value,text){const b=document.querySelector('#'+id);b.setAttribute('aria-pressed',value);if(text)b.textContent=text;}

document.querySelector('#people').onclick=()=>{visible=!visible;pressed('people',visible,visible?'People visible':'People hidden');};document.querySelector('#motion').onclick=()=>{sim.paused=!sim.paused;document.querySelector('#dock-motion').textContent=sim.paused?'Play / Main':'Pause / Jeda';document.querySelector('#dock-motion').setAttribute('aria-pressed',!sim.paused);pressed('motion',!sim.paused,sim.paused?'Simulation paused':'Simulation playing');save();};pressed('motion',!sim.paused,sim.paused?'Simulation paused':'Simulation playing');document.querySelector('#speech').onclick=()=>{speech=!speech;pressed('speech',speech,speech?'Speech bubbles on':'Speech bubbles off');};pressed('speech',speech,speech?'Speech bubbles on':'Speech bubbles off');document.querySelector('#rotate').onclick=()=>{controls.autoRotate=!controls.autoRotate;pressed('rotate',controls.autoRotate);};

const speedButton=document.querySelector('#speed');speedButton.onclick=()=>{speed=speed===1?2:speed===2?4:speed===4?8:speed===8?16:1;speedButton.textContent='Speed / Kelajuan: '+speed+'x';};

const scheduleButton=document.querySelector('#schedule'),kyleInfo=document.createElement('p'),kyleLine=document.createElement('p');

kyleInfo.id='kyle-info';kyleInfo.setAttribute('aria-live','polite');kyleInfo.style.fontSize='12px';kyleLine.id='kyle-line';kyleLine.style.cssText='font-size:12px;line-height:1.5';scheduleButton.after(kyleInfo,kyleLine);

function scheduleLabel(){document.querySelector('#dock-kyle').textContent=kyle?'Kyle · '+kyle.tick.agents.length+' residents':'Kyle disconnected';document.querySelector('#simulation-source').textContent=kyle?'Kyle decisions · physical walking and train journeys':'Local walking & conversations';document.querySelector('#bubbles').setAttribute('aria-label',kyle?'Kyle simulated conversations':'Scripted demo conversations');pressed('schedule',!!kyle,kyle?'Kyle simulation: connected':'Connect Kyle simulation');kyleInfo.textContent=kyle?kyle.status():'Kyle decisions + physical train journeys';}

async function connectKyle(){

 if(kyleLoading)return;

 if(kyle){kyle=null;sim.scheduleMode=false;kyleLine.textContent='';try{sessionStorage.setItem(storageKey+'-enabled','0');}catch{}scheduleLabel();save();return;}

 kyleLoading=true;scheduleButton.disabled=true;kyleInfo.textContent='Loading Kyle simulation…';

 try{const query=new URLSearchParams({day:params.get('day')||'1',seed:params.get('seed')||'42',people:String(crowdCount)});if(params.get('run'))query.set('run',params.get('run'));if(params.get('run_type'))query.set('run_type',params.get('run_type'));

 let data=personalDay;if(!data){const response=await fetch('/api/kyle/day?'+query);data=await response.json();if(!response.ok)throw Error(data.error||'Kyle backend unavailable');}

 Object.assign(profiles,data.profiles||{});applyFakeProfiles();kyle=new KylePlayback(sim,data,{},focusResident);seekTick(true);if(isWorld&&params.get('resident'))interactions.selectResident(params.get('resident'));try{sessionStorage.setItem(storageKey+'-enabled','1');}catch{}scheduleLabel();save();

 }catch(error){kyle=null;sim.scheduleMode=false;scheduleLabel();kyleInfo.textContent=error.message;}

 finally{kyleLoading=false;scheduleButton.disabled=false;}

}

scheduleButton.onclick=connectKyle;scheduleLabel();let kyleEnabled=true;try{kyleEnabled=sessionStorage.getItem(storageKey+'-enabled')!=='0';}catch{}if(params.has('kyle'))kyleEnabled=params.get('kyle')!=='0';if(kyleEnabled&&!kyle)connectKyle();

const followButton=document.querySelector('#follow');followButton.hidden=!isWorld;followButton.onclick=()=>{interactions?.stopFollow();follow=!follow;controls.autoRotate=false;if(follow){const t=new THREE.Vector3(...sim.trainPosition()).add(new THREE.Vector3(0,1,0));controls.target.copy(t);camera.position.copy(t).add(new THREE.Vector3(15,12,20));}pressed('follow',follow);};

const dialogue={books:['Which book caught your eye? / Buku mana yang menarik?','Let us read here. / Jom membaca di sini.'],gym:['Ready to train? / Sedia untuk bersenam?','Shall we share this bench? / Kita kongsi bangku ini?'],clinic:['Please wait here. / Sila tunggu di sini.','Thank you. / Terima kasih.'],office:['Let us review the design. / Jom semak reka bentuk.','I have an idea. / Saya ada idea.'],print:['Which colours shall we use? / Nak guna warna apa?','Try this batik pattern. / Cuba corak batik ini.'],art:['Show me your sketch. / Tunjukkan lakaran awak.','Let us paint together. / Jom melukis bersama.'],park:['One more lap? / Satu pusingan lagi?','The park is lovely. / Cantiknya taman ini.'],trail:['Shall we follow this trail? / Kita ikut denai ini?','Take a short break. / Rehat sekejap.'],food:selected?.name.includes('Kopitiam')?['Kopi O, less sugar. / Kopi O, kurang manis.','Kaya toast too? / Roti kaya sekali?']:['One teh tarik please. / Teh tarik satu.','Let us eat together. / Jom makan bersama.']};

function slots(){const kind=selected?.kind;const slot=(x,z,yaw=0,height=.53)=>({pos:[x,0,z],clip:'Sit_Idle',yaw,seatHeight:height});if(outside)return [{pos:[-1,0,5],clip:'Talk'},{pos:[1,0,5],clip:'Idle_Breathe'}];if(key==='mamak')return [slot(-1.6,2.1,Math.PI),slot(-1.6,.7),slot(0,2.1,Math.PI),slot(0,.7),{pos:[-.25,0,-1.25],clip:'Idle_Breathe'}];if(kind==='books')return [slot(-2,-.25),slot(2,-.25)];if(['food','grill'].includes(kind))return [slot(-2,-.4),slot(2,-.4)];if(['office','print','art'].includes(kind))return [slot(-2.5,-.8),slot(2.5,-.8)];if(kind==='clinic')return [{pos:[-2.5,0,2.2],clip:'Talk'},slot(-4,1.5)];if(['home','tower'].includes(kind))return [slot(-.7,-1,0,.82),slot(.7,-1,0,.82)];if(kind==='gym')return [{pos:[1.2,0,2],clip:'Talk'},{pos:[-1.2,0,2],clip:'Idle_Breathe'}];if(kind==='jazz')return [slot(-2,2.8,Math.PI),slot(2,2.8,Math.PI)];if(kind==='grocery')return [{pos:[3,0,1.8],clip:'Talk'},{pos:[-.9,0,3],clip:'Idle_LookAround'}];return [{pos:[-1.2,0,3],clip:'Talk'},{pos:[1.2,0,3],clip:'Idle_Breathe'}];}

const hp=new THREE.Vector3(),screen=new THREE.Vector3();

function place(a,pos,clip,yaw=0,seatHeight=null){a.root.visible=visible;a.root.position.fromArray(pos);a.root.rotation.y=yaw;play(a,clip);a.seatTarget=seatHeight===null?null:new THREE.Vector3(pos[0],pos[1]+seatHeight,pos[2]);}

function updateCast(){for(const p of sim.people){const a=cast.get(p.id);if(!a)continue;a.root.visible=false;a.seatTarget=null;let pos,clip='Idle_Breathe',yaw=p.heading,seat=null;const local=sim.localToTrain(p.position),atStop=sim.rail.local(p.position,sim.rail.stopU(stop));

 if(isWorld&&(p.mode!=='inside'||['park','trail'].includes(sim.venue(p.venueId)?.kind))){pos=p.position;clip=['walk','stroll','boarding','alighting'].includes(p.mode)?'Walk':p.mode==='ride'?'Sit_Idle':'Idle_LookAround';if(p.mode==='ride')seat=.53;}

 else if(isTrain&&['ride','boarding','alighting'].includes(p.mode)&&Math.abs(local[0])<6){pos=p.mode==='ride'?p.carSeat:local;yaw-=sim.rail.yaw;clip=p.mode==='ride'?'Sit_Idle':'Walk';if(p.mode==='ride')seat=.53;}

 else if(isStop&&p.zone===stop.zone&&['queue','boarding','alighting','walk'].includes(p.mode)&&Math.abs(atStop[0])<9&&Math.abs(atStop[2])<5){pos=[atStop[0],atStop[1]+sim.rail.y,atStop[2]];yaw-=sim.rail.yaw;clip=p.mode==='queue'?'Idle_LookAround':'Walk';}

 else if(selected&&!outside&&p.venueId===selected.id&&['inside','stroll'].includes(p.mode)){if(['park','trail'].includes(selected.kind))pos=[p.position[0]-selected.position[0],p.position[1]-(selected.position[1]||0),p.position[2]-selected.position[2]];else pos=[(p.index%3-1)*.8,0,2.8];clip=p.mode==='stroll'?'Walk':'Talk';}

 if(pos){const spoken=kyle?.utterance();if(spoken?.speaker===p.id&&clip!=='Walk'&&clip!=='Sit_Idle')clip='Talk';else if(clip==='Talk'&&kyle)clip=/work|design|office/i.test(p.activity||'')?'Typing':'Idle_Breathe';if(!a.animationNames.includes(clip))clip='Idle_Breathe';place(a,pos,clip,yaw,seat);}

 }

 const authored=slots();for(const[i,a]of staff.entries()){const s=authored[i];place(a,s.pos,s.clip,s.yaw||0,s.seatHeight??null);}

}

function alignSeats(){for(const a of [...cast.values(),...staff])if(a.root.visible&&a.seatTarget&&a.hip){a.root.updateMatrixWorld(true);a.hip.getWorldPosition(hp);a.root.position.addScaledVector(hp.sub(a.seatTarget),-1);}}

function bubbles(){const all=[...cast.values(),...staff],eligible=all.filter(a=>a.root.visible&&a.head&&a.clip!=='Walk'&&(!isWorld||camera.position.distanceTo(a.root.position)<55));const utterance=kyle?.utterance();const speaker=kyle?eligible.find(a=>a.person.id===utterance?.speaker):eligible[Math.floor(sim.time/4)%eligible.length];for(const a of all){a.bubble.hidden=true;if(!speech||a!==speaker)continue;const lines=isWorld||isTrain||isStop?['The shuttle crosses the river. / Tren ini menyeberangi sungai.','See you at the next stop. / Jumpa di hentian seterusnya.']:dialogue[selected?.kind]||['Good to see you. / Seronok jumpa awak.','Shall we meet again? / Kita jumpa lagi?'];a.words.textContent=kyle?utterance.text:lines[Math.floor(sim.time/4)%lines.length];a.root.updateMatrixWorld(true);a.head.getWorldPosition(screen);screen.y+=.3;screen.project(camera);const x=(screen.x*.5+.5)*width(),y=(-screen.y*.5+.5)*innerHeight;if(screen.z< -1||screen.z>1||x<0||x>width()||y<0||y>innerHeight)continue;a.bubble.hidden=false;const half=(a.bubble.offsetWidth||180)/2,safe=Math.max(half+6,Math.min(width()-half-6,x));a.bubble.style.transform=`translate(${safe}px,${y}px) translate(-50%,-100%)`;}}

for(const link of document.querySelectorAll('a[href^="?"]')){const url=new URL(link.href);if(params.has('people'))url.searchParams.set('people',params.get('people'));if(params.has('run'))url.searchParams.set('run',params.get('run'));link.href=url.href;}

function save(){try{sessionStorage.setItem(storageKey,JSON.stringify({...sim.snapshot(),planRevision:plan.revision}));if(kyle)sessionStorage.setItem(storageKey+'-kyle',JSON.stringify(kyle.snapshot()));else sessionStorage.removeItem(storageKey+'-kyle');}catch{}}

addEventListener('pagehide',save);let savedAt=sim.time,lastHUD=-1,previous=0,frames=0,lastFPS=performance.now(),fps=0;const clock=new THREE.Clock();

renderer.setAnimationLoop(time=>{if(isWorld&&time-previous<1000/30)return;previous=isWorld?time-(time-previous)%(1000/30):time;const dt=Math.min(clock.getDelta(),.1);if(!loaded){controls.update();renderer.render(scene,camera);return;}sim.step(dt*speed);traffic?.update(sim.paused?0:dt*speed);if(kyle){kyle.step();kyleInfo.textContent=kyle.status();const spoken=kyle.utterance();kyleLine.textContent=spoken?(roster.find(p=>p.id===spoken.speaker)?.name||spoken.speaker)+': '+spoken.text:'';document.querySelector('#status').dataset.kyleTick=kyle.tick.tick;document.querySelector('#status').dataset.kylePending=kyle.pending.length;}if(train){if(isStop){train.position.set(sim.train.x-sim.rail.stopU(stop),sim.rail.y,0);train.rotation.y=0;}else{train.position.fromArray(sim.trainPosition());train.rotation.y=sim.rail.yaw;}for(const d of doors)d.o.position.x=d.base+d.slide*sim.train.doors;if(train.userData.target)train.userData.target.position.copy(train.position).add(new THREE.Vector3(0,1.2,0));}if(follow&&train){const target=new THREE.Vector3(...sim.trainPosition()).add(new THREE.Vector3(0,1,0)),delta=target.clone().sub(controls.target);controls.target.copy(target);camera.position.add(delta);}moveCamera(dt);updateCast();library.update(sim.paused?0:dt*speed);alignSeats();interactions.update(sim.time);controls.update();bubbles();renderer.render(scene,camera);frames++;if(time-lastFPS>1000){fps=Math.round(frames*1000/(time-lastFPS));frames=0;lastFPS=time;}if(sim.time-savedAt>1){save();savedAt=sim.time;}if(time-lastHUD>300){lastHUD=time;const aboard=sim.people.filter(p=>p.mode==='ride').length,walking=sim.people.filter(p=>['walk','stroll','boarding','alighting'].includes(p.mode)).length,waiting=sim.people.filter(p=>p.mode==='queue').length;document.querySelector('#occupants').textContent=isWorld?'':('Here / Di sini: '+[...cast.values(),...staff].filter(a=>a.root.visible).map(a=>a.person.name).join(', '));document.querySelector('#status').dataset.time=sim.time.toFixed(1);document.querySelector('#status').dataset.trainPhase=sim.train.phase;document.querySelector('#status').textContent=`${sim.people.length} residents / ${walking} walking / ${waiting} waiting / ${aboard} aboard`;document.querySelector('#perf').textContent=`${fps} fps / ${renderer.info.render.calls} draw calls / ${Math.round(renderer.info.render.triangles/1000)}k triangles`;document.querySelector('#transit').textContent=(sim.train.phase==='travel'?'Crossing to / Menuju ':sim.train.doors>.1?'Doors open / Pintu dibuka · ':'At stop / Di hentian · ')+(sim.train.phase==='travel'?sim.stop(sim.train.next).name:sim.stop(sim.train.stop).name)+' · '+aboard+' aboard';}});




document.querySelector('#dock-overview').onclick=()=>view(...config.overview,true);
document.querySelector('#dock-motion').onclick=()=>document.querySelector('#motion').click();
document.querySelector('#dock-motion').textContent=sim.paused?'Play / Main':'Pause / Jeda';
document.querySelector('#dock-motion').setAttribute('aria-pressed',!sim.paused);
document.querySelector('#dock-kyle').onclick=()=>{panelOpen=true;resize();scheduleButton.focus();};
function dockZoom(scale){interactions?.stopFollow();follow=false;camera.position.sub(controls.target).multiplyScalar(scale).add(controls.target);controls.update();}
document.querySelector('#zoom-in').onclick=()=>dockZoom(.8);
document.querySelector('#zoom-out').onclick=()=>dockZoom(1.25);
