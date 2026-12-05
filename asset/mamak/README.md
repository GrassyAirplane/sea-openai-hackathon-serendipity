# Malaysia 2

Kyle's simulation is connected to these assets. Open `?scene=world&people=10&kyle=1` to run fresh offline KLCity decisions and original dialogue through the physical walking and shuttle system. See [KYLE_INTEGRATION.md](KYLE_INTEGRATION.md) for setup, saved model-run playback, layout compatibility and tests.

Run `npm install` and `npm start` here, then open http://127.0.0.1:4317/?scene=world. This is the shared asset viewer; it is not embedded in the Next.js app yet.

The boxed world has two walkable banks separated by a river. There is no road or walking bridge. One bidirectional shuttle carries residents between West Quay / Jeti Barat and East Quay / Jeti Timur. The viewer uses `../outdoor/city-plan-built.json`, saved alongside the exported models, so an unbuilt `city-plan.json` draft cannot misalign the scenery and movement.

Click a building to enter its room, a stop to watch the platform, or the shuttle to see its interior. The city, platform and train views share one continuous simulation in the tab. The same passengers board, ride and alight. People walk to their destinations, visit venues, and stroll in the park. Staff and regular customers keep venue interiors occupied. English/Malay speech bubbles are scripted.

Controls include full map, west/east bank views, follow shuttle, pause, people, speech, orbit and 1x/2x/4x/8x/16x speed. The city defaults to a full-width map; open Controls / Kawalan for the panel. The review page at /venues/review.html shows all twenty planned exteriors and interiors.

The ten display identities and canonical venue IDs come from Kyle's synthetic fixtures and KLCity model. **Connect Kyle simulation** loads fresh decisions and original dialogue from Kyle's Python engine, or a completed saved synthetic run. Each tick waits for actual arrival and conversation playback before advancing. The default is offline and makes no GPT calls. See `KYLE_INTEGRATION.md` for the Python setup and saved model-run option.

Performance: one static world export with 103 material batches and 221,870 triangles; active interiors load on demand; shared civilian fabric texture, cloned rigs, WebP scene textures, capped city pixel ratio, no world shadows, and a 30 fps render target. The FPS/draw-call counter reports actual runtime values. Counts vary with camera and visible people.

`npm test` checks ten simulated minutes of transit, no pedestrian river crossing, boarding/alighting, persistence, pause, authored routes and original scene parsing. `../outdoor/asset_validation.json` validates the exported geometry and twelve sliding door leaves. `../venues/layout_review.json` checks reserved circulation areas against furniture bounds; it is a clearance check, not a full collision solver.

All locations are original, compressed game interpretations. The plan is not a geographically accurate KL map or a replica of real businesses. Editable packed Blender sources and original texture prompts are supplied in the sibling kits; reproducible scripts are in ../builders/.

The viewer defaults to 100 residents (use `?scene=world&people=10` for the original small cast). Ninety additional synthetic neighbours walk between venues on their own bank; the original ten retain the cross-river shuttle journeys. All use the existing textured civilian rigs, with shared source assets. Live performance remains visible under Controls. These are local scripted residents, not 100 model/API agents.

Camera: WASD or arrow keys pan along the ground relative to the camera view. Hold Shift for faster travel. Movement also works while the simulation is paused and cancels shuttle follow; text inputs retain normal typing.

Hover a venue or train for a mint outline and subtle screen-door transparency. Click a resident to frame and follow them, and open their live fact card. Controls also has a Residents directory. Original resident profiles are copied only from Kyle's synthetic NPC fixtures; ambient crowd has no invented profile. WASD, dragging, or Stop following returns manual camera control.

Selected resident cards include a portrait rendered from that exact avatar on the left. The portrait renders only when a person is selected. World grass is recessed 12 cm below the road and venue floors; crossing pavement surfaces are separated to avoid coplanar depth flicker.
