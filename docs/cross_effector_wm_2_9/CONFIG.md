# Phase 2.9 scene configuration

Source of truth: `configs/phase29/scenes.json`, generator `src/opportunistic_play/envs/scenes29.py`. Units: metres, radians in code, degrees in config where named. World z up, table at z = 0, yaw about +z. Scenes are JSON, a function of the seed.

## Fixtures

Passive boxes, fixed in the episode, collision on, friction drawn from 0.45-0.75 (Phase 2.8 step 0.6). D = largest horizontal extent of the object in the start pose, H = its height.

| Type | Share | Length | Height | Thickness |
|---|---|---|---|---|
| Wall | 35 % | 1.5-5 D, 0.08-0.30 | 0.6-1.5 H, 0.03-0.10 | 0.012-0.03 |
| Step | 35 % | 1.5-5 D, 0.10-0.30 | 0.2-0.7 H, 0.008-0.035 | 0.04-0.10 |
| Block | 20 % | 0.6-1.6 D, 0.03-0.10 | 0.4-1.2 H, 0.015-0.07 | 0.6-1.6 D, 0.03-0.10 |
| Rail | 10 % | 1.5-5 D, 0.10-0.30 | 0.1-0.35 H, 0.005-0.015 | 0.006-0.02 |

Placement: a direction around the object, a gap from the hull (30 % 3-12 mm, 40 % 12-40 mm, 30 % 40-120 mm), a shift along the face, half the fixtures facing the object squarely and half turned up to 35 degrees. Arrangements for two boxes: aligned, opposing, perpendicular, oblique. For three: enclosing, corner plus block, oblique. Counts 0, 1, 2, 3 in equal shares.

Object start: stable pose from the frozen table by its probability, uniform yaw, x in -0.22..-0.02, y in -0.16..0.14. Phase 2.8 starts span about x -0.14..-0.06, y -0.10..0.03, so this widens them.

Why these numbers: the fixture region -0.42..0.20, -0.36..0.36 is the arm's tool workspace box. Largest object extent is 0.23 m; lengths up to 0.30 keep a wall longer than any object. Wall height stops at 0.10 so the held tools clear it. Step and rail heights span the three Phase 2.8 probes (8, 15, 30 mm). A first box region of 0.34 by 0.30 rejected 200 of 200 draws for large objects, so it was widened. Calibration run: 2340 scenes over all 39 objects in 7 s; rejected draws 1656 outside the region, 1573 box overlaps, all recorded. Physics: four scenes built, settled in 3-4 ticks; environment build 0.7-1.2 s, a free tick 4 ms.

## Reserved bins (Panel C)

Never produced for play or Panel B: wall height above 1.3 H, step height above 0.6 H, turn beyond 35 degrees, start x below -0.19 or y above 0.11. Declared before data collection.

## Panels

`PANELS.json`, 906 cells, frozen 2026-11-03 00:09 before any training. Panel B: test objects × 4 tools, training objects × 2 tools, 4 fixture counts, 2 starts, 3 goals; stable pose and relative goal from the frozen benchmark table. Panel C: test objects × 2 tools, 1-3 fixtures, 1 start, 3 goals. A layout must clear the object in every start pose of its cell. 1 start was redrawn for lack of room.
