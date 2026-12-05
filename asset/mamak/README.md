# Mamak scene and viewer

Original Blender mamak kit and six animated civilians for the Serendipity worldbox.

Run `npm install` then `npm start` in this directory. Open http://127.0.0.1:4317.
The viewer uses Three.js directly; no Next.js app is required. All scene and avatar files are served locally.

- `Mamak_Kit.blend`: editable original room and 23 static props with packed atlas.
- `Mamak_Scene.glb`: assembled room.
- `props/`: separate GLBs, metre units, base origins, embedded atlas.
- `people/`: six normalized animated civilians plus catalog.
- `../civilians/`: complete 23-character cast, 39 clips per character, editable Blender project and interactive animation studio. The six scene civilians use these revised clips. Choose **Animation studio** in the scene navigation to inspect walk/run, jump, wave, sleep/wake, crouch, clap, cheer and dance.
- `build_mamak.py`: Blender build source. Run `blender --background --factory-startup --python build_mamak.py` from this directory to rebuild the room and individual props.

Drag to orbit, right-drag to pan, scroll to zoom. Buttons change camera, toggle people, pause motion, and orbit automatically.

These are prototype models based on our generated reference art. Glass appearance depends on transmission support. People use existing procedural animations; this viewer is a staged scene, not an agent simulation.

The scene picker also opens the sibling Malaysian MRT station and train interior in `../mrt/`. Walkers follow clear authored paths, stop to talk, and resume walking. Head-anchored speech bubbles show scripted Malay dialogue. The simulation pause freezes walking, animation and dialogue time; visibility and speech can be toggled independently. These are demo behaviors, not live agent decisions. Run `node motion.test.mjs` to check movement and waiting along every route.

Validation: `node check-scene.mjs` loads all six GLBs, their skeletons and sitting clips, and the assembled room using Three.js. Headless checks decode image dimensions only; the browser supplies visual verification. Camera presets, visibility and animation pause were checked in the browser. `viewer_preview.jpg` shows the populated overview.
