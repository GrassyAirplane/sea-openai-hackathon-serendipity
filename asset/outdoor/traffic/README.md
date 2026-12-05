# Malaysia 2 street traffic

Original, generic Malaysian-inspired compact hatchback, silver sedan and red/cream teksi. No manufacturer marks. Each is a single mesh with one UV-mapped 128×128 pixel atlas. Texture uses nearest sampling in the viewer. Models point forward along Blender +Y / glTF -Z, wheels sit at ground level, units are metres.

Rebuild from the repository root with Blender `--background --python scripts/build_traffic.py`. Blender source and three individual GLBs are included. No external image rights or downloads required.

Viewer integration:

```js
import {createTraffic} from './traffic.mjs';
const traffic = await createTraffic({THREE,scene,plan,loader,count:10});
// Within the existing animation loop:
traffic.update(dt); // seconds, using unscaled elapsed time or simulation-scaled dt
// When leaving/discarding the scene:
traffic.dispose();
```

Roads come directly from `plan.roads` as Blender `[x,y]` centreline polylines. Two lanes use left-side driving, 1.35 m from the centre. Ten cars share three instanced mesh batches and one atlas material. Maximum is twelve. Cars shrink at the first/last 3 m of each route and reappear at that route’s start; they do not cross the river or leave their road. Traffic is visual ambient traffic, separate from resident simulation.
