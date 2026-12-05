# Mamak scene and viewer

Original Blender mamak kit and six animated civilians for the Serendipity worldbox.

Run `npm install` then `npm start` in this directory. Open http://127.0.0.1:4317.
The viewer uses Three.js directly; no Next.js app is required. All scene and avatar files are served locally.

- `Mamak_Kit.blend`: editable original room and 23 static props with packed atlas.
- `Mamak_Scene.glb`: assembled room.
- `props/`: separate GLBs, metre units, base origins, embedded atlas.
- `people/`: six normalized animated civilians plus catalog.
- `build_mamak.py`: Blender build source (original workspace layout is documented in BLENDER_KIT.txt).

Drag to orbit, right-drag to pan, scroll to zoom. Buttons change camera, toggle people, pause motion, and orbit automatically.

These are prototype models based on our generated reference art. Glass appearance depends on transmission support. People use existing procedural animations; this viewer is a staged scene, not an agent simulation.
