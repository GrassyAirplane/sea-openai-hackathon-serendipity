# Malaysian MRT kit

20 original low-poly modules inspired by the Klang Valley MRT Putrajaya Line.

- `MRT_Kit.blend`: editable station and carriage cutaway; interior is offset 22 m to the right of the station.
- `MRT_Station.glb`: compact platform, parked train, screen doors, bench, fare gate and ticket machine.
- `MRT_Train.glb`: separate exterior carriage.
- `MRT_Interior.glb`: cutaway carriage with blue seats, yellow priority seat, poles, overhead grips and a schematic route panel.
- `props/`: 20 independent modules in metres, base origins. Text and tactile dots are mesh geometry.
- `build_mrt.py`: rebuild with `blender --background --factory-startup --python build_mrt.py`.

Open the sibling viewer with `cd ../mamak`, `npm install`, `npm start`, then visit http://127.0.0.1:4317/?scene=station or `?scene=interior`.

The references informed the red livery, blue seating, accessible platform details and bilingual signs. This is an original compact prototype, not an exact replica of a particular station/train. The route diagram is schematic, not a passenger navigation map. Train doors and fare-gate flaps are static.

All main surfaces now use the generated image `mrt_material_atlas_v1.png`, packed in Blender and embedded in the textured GLB exports. The build subdivides large panels at material repeat boundaries and UV-maps faces inside their assigned atlas cell, preventing a single stretched texture over a whole carriage. Text and notice lettering remain sharp mesh geometry in English and Malay. `texture_generation_prompt.txt` records the built-in image_gen prompt. These are original generated material textures informed by Malaysian references, not documentary photographs downloaded from operators.

Atlas rows, left to right:

1. Station granite, wall cladding, brushed steel, gangway rubber.
2. Royal blue, navy blue, sky blue and yellow seat plastic.
3. Red exterior panels, white carriage panels, smoky window glass, non-slip vinyl.
4. Tactile paving, navy sign backing, yellow safety paint, ribbed door aluminium.

References consulted 5 December 2026:

- https://www.mymrt.com.my/projects/putrajaya-line/trains/
- https://www.mymrt.com.my/projects/putrajaya-line/stations/putrajaya-sentral/

The browser viewer uses authored walking paths, timed waits and scripted Malay dialogue. It does not yet call the application's agent backend or Next.js app. Speech uses textContent and remains separate from model geometry so real agent utterances can replace it later.

