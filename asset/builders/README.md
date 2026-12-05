# Malaysia 2 builders

These scripts target the repository's `asset/` tree. Run Blender scripts using Blender 4.5+, with generated atlases already present beside their asset kits.

1. `build_venues.py`: twenty individually dressed exteriors/interiors, editable source, material-batched WebP GLBs and furniture aisle report. Uses `venue_details.py` and the shared `mrt/build_mrt.py` UV helpers.
2. Run `plan_city.py` with Python: writes the two-bank layout, walking graph and synthetic display roster. Reads `kyle/backend/data/fixtures/npcs.json` from the repository.
3. Run `plan_city_v3.py` after the initial plan, then `build_planned_world.py` in Blender: builds the v3 neighbourhoods, public realm and batched world export. Uses `build_city_public_realm.py` and the final `tint_city_glb.py` colour pass. No walking or road bridge crosses the river.
4. `build_shuttle.py`: bidirectional one-car shuttle with twelve independently sliding door leaves and real door openings.
5. Run `export_kyle_demo.py` with Python for the five offline KLCity decision ticks. This makes no model calls.
6. `render_venue_review.py`: forty textured exterior/interior review renders using Workbench. `compress_venue_exports.py` can recompress older exports to WebP.

The packed Blender files remain editable without regenerating images. The original clothing retexture script in `people/` additionally needs the original Worldbox_Cast source; the saved Malaysian_Civilians.blend already contains the finished cast.
