# Animated civilian cast

23 original prototype characters: 20 varied Worldbox civilians and three photo-mapped face examples. Each GLB includes a 20-bone skeleton, embedded textures and 39 named animations. The Mamak/MRT viewer's six civilians use these updated exports and runtime.

## Preview

From `asset/mamak`, run `npm ci` then `npm start`. Open `http://127.0.0.1:4317` and choose **Animation studio** to inspect any character and clip. Existing walking routes and seated characters use the reworked animations.

For a standalone animation studio, run `node server.mjs` here and open `http://127.0.0.1:8937`. Its minimal Three.js runtime is included under `vendor/three` with the MIT license, so viewing needs no package download. `Open_Viewer.cmd` starts it on Windows with Node installed.

The studio offers character/animation selectors, orbit, pause, restart, loop and speed. Jump and Wave return to idle. Sleep plays `Sleep_Start` then `Sleep_Loop`; Wake up plays `Sleep_End` and returns to idle. `animation_showcase.mp4` is a seven-second Blender animation reel.

## Assets and editing

- `Animated_Cast.blend`: editable Blender 4.5+ project with packed textures, the full cast and an eight-character animation showcase. Press Space in the showcase to play.
- `models/*.glb`: individual avatars, normalized to 1.75 m in neutral pose, with embedded textures and all clips.
- `catalog.json`: stable avatar IDs, body types, photo credits and GLB paths.
- `animations.json`: clip durations, loop flags and rework metadata; 24 fps.
- `avatars.mjs`: Three.js cache, independent skeleton instances, height randomization, head-size moderation, fades and one-shot playback.

Clips include walk/slow/fast/run, jump/takeoff/air/landing, wave, sleep/wake, crouch, cheer, clap, dance, point, idles, talking, phone, sitting and reactions. Sixteen clips were added and eight existing clips reworked. Clap has a fitted `avatar_id__Clap` action per character; photo characters have fitted root-height actions too. Their NLA tracks reference those actions and export standard shared clip names. Cast-scene NLA tracks are muted for independent Action Editor playback.

## Use in the worldbox

```js
import { WorldboxAvatars } from './avatars.mjs';
const library = new WorldboxAvatars({
  catalogURL: new URL('./catalog.json', import.meta.url),
});
const person = await library.spawn({
  personId: 'judge-01', avatarId: 'photo_03', heightM: 1.75,
});
scene.add(person.root);
person.play('Walk');
// Each animation frame:
library.update(deltaSeconds);
```

Move `person.root` along navigation paths separately: locomotion is in place. Jump contains about 0.38 m of authored vertical Root-bone motion, including the held `Jump_AirLoop` pose. Replace that translation when physics owns jump height. One-shots clamp at their last pose; callers can listen for mixer `finished` events to choose the next state, as the studio does. Sleep lies face up on the floor; bed placement belongs to the scene.

## Checks

Run `npm ci` then `npm test`. The test loads all 23 actual GLBs through Three.js and checks named clips, finite samples, jump clearance, wave motion, sleep orientation and transition endpoints, hand contact, walk loops, grounding and one-shot replay. Headless image decoding verifies PNG dimensions; the viewer and Blender renders verify appearance. `validation.json` also records the Blender skeletons, packed textures, weights, NLA tracks and GLB buffer bounds.

These are stylized procedural animations, with no motion capture, facial animation, individual fingers, collision system or runtime foot IK. Extreme poses can intersect clothing. Older reaction/death clips retain their earlier motion. Faces use the credited Unsplash photographs in `photo_sources.json`; bodies and unseen details are authored. The itch.io civilian pack was a visual reference for independent approximations, rather than the source of these assets.
