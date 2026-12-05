import {
  AnimationClip, AnimationMixer, Box3, Group, LoopOnce, LoopRepeat, NearestFilter, PropertyBinding, Vector3,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

/** Stable visual assignment; reuse the same personId across sessions. */
export function seededRandom(seed) {
  let state = 2166136261;
  for (const char of String(seed)) {
    state ^= char.codePointAt(0);
    state = Math.imul(state, 16777619);
  }
  return () => {
    state += 0x6d2b79f5;
    let value = Math.imul(state ^ (state >>> 15), 1 | state);
    value ^= value + Math.imul(value ^ (value >>> 7), 61 | value);
    return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
  };
}

const ONE_SHOTS = new Set([
  'Phone_Start', 'Phone_End', 'Sit_Down', 'Stand_Up', 'Scared',
  'Turn_Left', 'Turn_Right', 'Die_Forward', 'Die_Backward',
  'Jump', 'Jump_Start', 'Jump_Land', 'Wave', 'Sleep_Start', 'Sleep_End',
  'Cheer', 'Crouch_Down', 'Crouch_Up', 'Point',
]);

/** Load each base GLB once, then clone an independent skeleton per participant. */
export class WorldboxAvatars {
  constructor({
    catalogURL = new URL('./catalog.json', import.meta.url),
    catalog,
    loader = new GLTFLoader(),
    minHeightM = 1.50,
    maxHeightM = 2.05,
    preserveAdultHeadSize = true,
  } = {}) {
    if (!Number.isFinite(minHeightM) || !Number.isFinite(maxHeightM)
        || minHeightM <= 0 || maxHeightM < minHeightM) {
      throw new RangeError('Provide a positive, ordered height range in meters.');
    }
    this.catalogURL = new URL(catalogURL, import.meta.url);
    this.catalog = catalog;
    this.loader = loader;
    this.minHeightM = minHeightM;
    this.maxHeightM = maxHeightM;
    this.preserveAdultHeadSize = preserveAdultHeadSize;
    this.cache = new Map();
    this.instances = new Set();
    this.disposed = false;
  }

  async ready() {
    if (this.disposed) throw new Error('Avatar library has been disposed.');
    if (!this.catalog) {
      if (!this.catalogPromise) {
        this.catalogPromise = fetch(this.catalogURL).then(async response => {
          if (!response.ok) throw new Error(`Avatar catalog HTTP ${response.status}`);
          return response.json();
        }).catch(error => { this.catalogPromise = undefined; throw error; });
      }
      this.catalog = await this.catalogPromise;
    }
    if (!Array.isArray(this.catalog.avatars) || !this.catalog.avatars.length) {
      throw new Error('Avatar catalog must contain at least one avatar.');
    }
    return this;
  }

  async loadTemplate(entry) {
    if (!this.cache.has(entry.id)) {
      const promise = this.loader.loadAsync(new URL(entry.url, this.catalogURL).href)
        .then(gltf => {
          gltf.scene.traverse(object => {
            if (!object.isMesh) return;
            object.castShadow = true;
            object.receiveShadow = true;
            for (const material of [object.material].flat()) {
              if (!material?.map) continue;
              material.map.magFilter = NearestFilter;
              material.map.minFilter = NearestFilter;
              material.map.generateMipmaps = false;
              material.map.needsUpdate = true;
            }
          });
          return gltf;
        }).catch(error => { this.cache.delete(entry.id); throw error; });
      this.cache.set(entry.id, promise);
    }
    return this.cache.get(entry.id);
  }

  async spawn({ personId, avatarId, heightM, position = [0, 0, 0] } = {}) {
    if (personId === undefined || personId === null || personId === '') {
      throw new TypeError('personId is required for a stable avatar assignment.');
    }
    if (!Array.isArray(position) || position.length !== 3 || !position.every(Number.isFinite)) {
      throw new TypeError('position must be [x, y, z] in meters.');
    }
    await this.ready();
    const random = seededRandom(personId);
    const pick = random();
    const entry = avatarId
      ? this.catalog.avatars.find(item => item.id === avatarId)
      : this.catalog.avatars[Math.floor(pick * this.catalog.avatars.length)];
    if (!entry) throw new Error(`Unknown avatar: ${avatarId}`);
    const resolvedHeight = heightM ?? (this.minHeightM + random() * (this.maxHeightM - this.minHeightM));
    if (!Number.isFinite(resolvedHeight) || resolvedHeight <= 0) {
      throw new RangeError('heightM must be a positive finite number.');
    }
    const template = await this.loadTemplate(entry);
    if (this.disposed) throw new Error('Avatar library was disposed while loading.');
    const model = clone(template.scene);
    const root = new Group();
    root.name = `person:${personId}`;
    root.add(model);
    model.updateMatrixWorld(true);
    const bounds = new Box3().setFromObject(model, true);
    const originalHeight = bounds.getSize(new Vector3()).y;
    if (!Number.isFinite(originalHeight) || originalHeight <= 0) {
      throw new Error(`Avatar ${entry.id} has invalid geometry bounds.`);
    }
    const headNames = new Set();
    if (this.preserveAdultHeadSize) {
      const correction = (resolvedHeight / originalHeight) ** -0.7;
      const heads = new Set();
      model.traverse(object => {
        if (object.isSkinnedMesh) {
          for (const bone of object.skeleton.bones) if (bone.name === 'Head') heads.add(bone);
        }
      });
      for (const head of heads) {
        headNames.add(head.name);
        headNames.add(head.uuid);
        head.scale.multiplyScalar(correction);
      }
      model.updateMatrixWorld(true);
      bounds.setFromObject(model, true);
    }
    model.position.y -= bounds.min.y;
    root.scale.setScalar(resolvedHeight / bounds.getSize(new Vector3()).y);
    root.position.fromArray(position);
    root.userData.personId = String(personId);
    root.userData.avatarId = entry.id;
    root.userData.heightM = resolvedHeight;
    const mixer = new AnimationMixer(model);
    const clips = new Map(template.animations.map(clip => {
      // Blender's force-sampled GLB export includes constant scale channels even
      // when the source action only keys rotations. Keep those channels from
      // overriding the runtime head-size correction.
      const tracks = clip.tracks.filter(track => {
        const binding = PropertyBinding.parseTrackName(track.name);
        return !(this.preserveAdultHeadSize && binding.propertyName === 'scale'
          && (headNames.has(binding.nodeName) || headNames.has(binding.objectIndex)));
      });
      const resolved = tracks.length === clip.tracks.length
        ? clip : new AnimationClip(clip.name, clip.duration, tracks, clip.blendMode);
      return [clip.name, resolved];
    }));
    let active;
    let removed = false;
    const library = this;
    const handle = {
      root, model, mixer, avatarId: entry.id, heightM: resolvedHeight,
      animationNames: [...clips.keys()],
      play(name, { fade = 0.2, loop = !ONE_SHOTS.has(name), speed = 1 } = {}) {
        if (removed) throw new Error('Avatar has been disposed.');
        if (!clips.has(name)) throw new Error(`Unknown animation: ${name}`);
        if (!Number.isFinite(speed) || speed <= 0 || !Number.isFinite(fade) || fade < 0) {
          throw new RangeError('Use positive animation speed and a nonnegative fade duration.');
        }
        const next = mixer.clipAction(clips.get(name));
        if (next === active && loop && next.isRunning() && next.loop === LoopRepeat) {
          next.setEffectiveTimeScale(speed); return next;
        }
        next.reset().setEffectiveWeight(1).setEffectiveTimeScale(speed);
        next.setLoop(loop ? LoopRepeat : LoopOnce, loop ? Infinity : 1);
        next.clampWhenFinished = !loop;
        next.play();
        if (active && active !== next && fade > 0) next.crossFadeFrom(active, fade, false);
        else if (active && active !== next) active.stop();
        active = next;
        return next;
      },
      dispose() {
        if (removed) return;
        removed = true;
        mixer.stopAllAction();
        mixer.uncacheRoot(model);
        root.removeFromParent();
        model.traverse(object => { if (object.isSkinnedMesh) object.skeleton.dispose(); });
        library.instances.delete(handle);
        // Geometry, materials, and texture atlases belong to the shared template cache.
      },
    };
    this.instances.add(handle);
    if (clips.has('Idle_Breathe')) {
      const action = handle.play('Idle_Breathe', { fade: 0 });
      action.time = random() * clips.get('Idle_Breathe').duration;
      mixer.update(0);
    }
    return handle;
  }

  update(deltaSeconds) {
    if (!Number.isFinite(deltaSeconds) || deltaSeconds < 0) {
      throw new RangeError('Pass a nonnegative delta time in seconds.');
    }
    for (const avatar of this.instances) avatar.mixer.update(deltaSeconds);
  }

  async dispose() {
    this.disposed = true;
    for (const avatar of [...this.instances]) avatar.dispose();
    const geometries = new Set(), materials = new Set(), textures = new Set();
    for (const result of await Promise.allSettled(this.cache.values())) {
      if (result.status !== 'fulfilled') continue;
      result.value.scene.traverse(object => {
        if (object.isSkinnedMesh) object.skeleton.dispose();
        if (object.geometry) geometries.add(object.geometry);
        for (const material of [object.material].flat()) {
          if (!material) continue;
          materials.add(material);
          for (const value of Object.values(material)) if (value?.isTexture) textures.add(value);
        }
      });
    }
    for (const geometry of geometries) geometry.dispose();
    for (const material of materials) material.dispose();
    for (const texture of textures) { texture.dispose(); texture.image?.close?.(); }
    this.cache.clear();
  }
}
