import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const stage = document.getElementById('cupid-stage');
const avatar = document.getElementById('cupid-avatar');
const motion = matchMedia('(prefers-reduced-motion: reduce)');
const scene = new THREE.Scene();
const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 30);

async function mountCupid() {
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.29;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  scene.environment = pmrem.fromScene(room, 0.045).texture;
  room.dispose();
  pmrem.dispose();
  const key = new THREE.DirectionalLight(0xfff7eb, 2.1);
  key.position.set(-3, 4, 5);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xd8e9ff, 1.4);
  rim.position.set(4, 2, -3);
  scene.add(rim);
  const { scene: cupid } = await new GLTFLoader().loadAsync('/cupid.glb');
  scene.add(cupid);
  const eyes = ['EyeL', 'EyeR'].map(name => {
    const mesh = cupid.getObjectByName(name);
    return { mesh, x: mesh.position.x, y: mesh.position.y };
  });
  const mouth = cupid.getObjectByName('HeartMouth');
  const left = cupid.getObjectByName('WingL');
  const right = cupid.getObjectByName('WingR');
  const wrists = ['WristL', 'WristR'].map(name => cupid.getObjectByName(name));
  avatar.replaceChildren(renderer.domElement);
  function resize() {
    const width = avatar.clientWidth;
    const height = avatar.clientHeight;
    if (!width || !height) return;
    // The animated mesh spans x ±4.07 and y −1.07 to 3.01 at maximum flap.
    const aspect = width / height;
    const halfHeight = Math.max(2.29, 4.32 / aspect);
    camera.left = -halfHeight * aspect;
    camera.right = halfHeight * aspect;
    camera.top = halfHeight;
    camera.bottom = -halfHeight;
    camera.position.set(0, 0.97, 8);
    camera.lookAt(0, 0.97, 0);
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }
  function draw(time) {
    if (!avatar.clientWidth || document.hidden) return;
    const speaking = stage.dataset.state === 'speaking';
    const t = time * 0.001;
    cupid.position.y = motion.matches ? 0 : Math.sin(t * 2.1) * 0.065;
    cupid.rotation.y = motion.matches ? 0 : Math.sin(t * 1.15) * 0.12;
    const amplitude = motion.matches ? 0 : speaking ? 0.36 : 0.28;
    const flap = Math.sin(t * 4.1);
    const featherLag = Math.sin(t * 4.1 - 0.7);
    for (const [index, wing] of [left, right].entries()) {
      const side = index === 0 ? -1 : 1;
      wing.rotation.z = side * flap * amplitude;
      wing.rotation.y = side * flap * amplitude * 0.48;
      if (wrists[index]) {
        wrists[index].rotation.z = side * featherLag * amplitude * 0.7;
        wrists[index].rotation.y = side * featherLag * amplitude * 0.45;
      }
    }
    const blinkCycle = (t + 1.2) % 4.8;
    const blink = blinkCycle < 0.18 ? Math.sin(Math.PI * blinkCycle / 0.18) : 0;
    for (const eye of eyes) {
      eye.mesh.scale.y = motion.matches ? 1 : 1 - blink * 0.9;
      eye.mesh.position.x = eye.x + (motion.matches ? 0 : Math.sin(t * 0.86) * 0.022);
      eye.mesh.position.y = eye.y + (motion.matches ? 0 : Math.sin(t * 0.6) * 0.012);
    }
    mouth.scale.y = speaking && !motion.matches ? 1 + Math.abs(Math.sin(t * 11)) * 0.68 : 1;
    renderer.render(scene, camera);
  }
  new ResizeObserver(resize).observe(avatar);
  resize();
  renderer.setAnimationLoop(draw);
  stage.dataset.ready = 'true';
}
mountCupid().catch(() => { stage.dataset.ready = 'fallback'; });
