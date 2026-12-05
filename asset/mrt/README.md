# Malaysian MRT kit

20 original low-poly modules inspired by the Klang Valley MRT Putrajaya Line.

- `MRT_Kit.blend`: editable station and carriage cutaway; interior is offset 22 m to the right of the station.
- `MRT_Station.glb`: compact platform, parked train, screen doors, bench, fare gate and ticket machine.
- `MRT_Train.glb`: separate exterior carriage.
- `MRT_Interior.glb`: cutaway carriage with blue seats, yellow priority seat, poles, overhead grips and a schematic route panel.
- `props/`: 20 independent modules in metres, base origins. Text and tactile dots are mesh geometry.
- `build_mrt.py`: rebuild with `blender --background --factory-startup --python build_mrt.py`.

Open the sibling viewer with `cd ../mamak`, `npm install`, `npm start`, then visit http://127.0.0.1:4317/?scene=station or `?scene=interior`.

The references informed the red livery, blue seating, accessible platform details and bilingual signs. This is an original compact prototype, not an exact replica of a particular station/train. The route diagram is schematic, not a passenger navigation map. Train doors and fare-gate flaps are static. Blender retains procedural granite speckle; GLB uses a constant base-colour fallback.

References consulted 5 December 2026:

- https://www.mymrt.com.my/projects/putrajaya-line/trains/
- https://www.mymrt.com.my/projects/putrajaya-line/stations/putrajaya-sentral/

The browser viewer uses authored walking paths, timed waits and scripted Malay dialogue. It does not yet call the application's agent backend or Next.js app. Speech uses textContent and remains separate from model geometry so real agent utterances can replace it later.
