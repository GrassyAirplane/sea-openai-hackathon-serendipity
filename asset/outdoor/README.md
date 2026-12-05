# Malaysia 2 world and transport

**Current world:** Malaysia2_World.blend and Malaysia2_World.glb. The earlier Neighborhood files are the initial single-neighborhood prototype.

Layout v3 groups 21 venues into two neighbourhoods divided by a river. Connected two-storey shoplot rows, kaki lima arcades, market courts, perimeter roads, hillside terraces and riverside promenades replace the repeated street grid. Each bank has a covered overhead walkway with stairs. Only the shuttle crosses the river. Ten shoplots have new upper floors, louvred shutters, awnings and air-conditioning units; hawker counters, tables, stools, benches and rain trees dress the public spaces. Existing Malaysian material atlases are reused with new UV-mapped geometry and plaster colours.

Malaysia2_Shuttle.blend/.glb contains a hollow carriage, seats, two driving ends and twelve sliding door leaves; runtime code drives them from the station dwell state. Shuttle_Stop.glb is a reusable low platform with tactile edge, canopy, seats and an access ramp cut out of the platform floor.

The static world is grouped into 106 material batches / 238,458 triangles, about 7.5% more geometry than v2. The runtime adds the shuttle and 100 animated residents by default. Source atlases are original generated Malaysian-inspired materials; they are not operator photographs. World shadows are disabled, scenes use compressed textures, and interior geometry is loaded only on entry. The current pedestrian graph covers ground routes and slopes; the overhead walkways are architectural scenery and are not yet agent routes.

city-plan.json is the canonical layout and disconnected walking graph. world_validation.json and asset_validation.json record export checks. See ../builders/README.md for rebuild instructions.

Roads use continuous mitred ribbons with a dedicated generated pixel asphalt texture and repeating UVs. Road/path corridors are separated by at least 0.592 m in the plan audit. The scene has 34 slatted benches with metal frames, plus litter bins, station seating and street stools. See `road-path-audit.json`; rerun `../builders/audit_city_paths.py` after road edits.
