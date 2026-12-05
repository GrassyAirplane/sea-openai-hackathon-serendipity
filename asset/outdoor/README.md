# Malaysia 2 world and transport

**Current world:** Malaysia2_World.blend and Malaysia2_World.glb. The earlier Neighborhood files are the initial single-neighborhood prototype.

The current city has two road/path grids divided by a river. Only the one-car shuttle crosses it. Bangsar and Brickfields occupy the west bank; Pasar Seni, Bukit Bintang and KLCC occupy the east. Twenty planned venues plus the original mamak have street entrances. A shared plan defines footprints, stop ramps, graph connections, and the no-walking-crossing rule.

Malaysia2_Shuttle.blend/.glb contains a hollow carriage, seats, two driving ends and twelve sliding door leaves; runtime code drives them from the station dwell state. Shuttle_Stop.glb is a reusable low platform with tactile edge, canopy, seats and an access ramp cut out of the platform floor.

The static world is grouped into 103 material batches / 221,870 triangles. The runtime adds the shuttle and ten animated residents. Source atlases are original generated Malaysian-inspired materials; they are not operator photographs. World shadows are disabled, scenes use compressed textures, and interior geometry is loaded only on entry.

city-plan.json is the canonical layout and disconnected walking graph. world_validation.json and asset_validation.json record export checks. See ../builders/README.md for rebuild instructions.
