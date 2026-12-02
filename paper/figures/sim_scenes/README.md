# Simulation scene stills for the method figure

Five renders of real, logged Phase 6.1/6.2 MPC evaluation rollouts (render-only replay of the per-tick log `root_XXXXX_log.npz`: robot joint
positions, object pose and tool pose are set from the log at one tick, exactly as `scripts/v61/mpcvid61.py` replays videos; nothing is staged
or re-simulated). Each image shows only the xArm7 with gripper, the held tool, the target object, the fixture and a cropped table top
(x in [-0.70, max(object x, fixture x) + 0.24] m, y from the real table edge at y = -0.22 m to +0.22 m, table side face down to 2.5 cm below
the top). Everything else (backdrop walls, the empty tool nest, the rest of the 2 m table) is removed with the renderer's per-actor
segmentation mask, so `scene_k.png` has a transparent background (RGBA) and `scene_k_white.png` is the same image composited on white.
Fixtures are at their true logged size and pose (8 mm step, 10 / 15 mm rails, 15 mm ledge).

Rendering: SAPIEN default (rasterised) shader on the CPU render device, figure-only lighting (ambient 0.38, one shadow-casting key light from
the upper left-front, one weak fill light; replaces ManiSkill's default lights for these stills only), 5200 x 3900 render, cropped to the
content bounding box + 60 px margin, Lanczos-downsampled by 1.5 (supersampling, anti-aliased alpha).

Tick selection rule (fixed before rendering, successful trials only): fixture pivots (scenes 1-4) = tick within the `hpivot` (fixture pivot)
skill with tool-object AND fixture-object contact impulse > 0 whose object rotation since the start of that skill is closest to 45 deg;
table edge (scene 5) = `LIFT` phase of the edge-flip skill `eflip5`, object tilted about 40 deg over the table edge. Trials were chosen so that
objects and tools all differ and the four pivot scenes cover the four fixture types.

Regenerate (about 15 s per image, about 4 GB RAM):

    P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 \
      ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py            # --only 1,3 for a subset

Per-image metadata (machine-readable): `scenes.json`.

## scene_1.png / scene_1_white.png (1551 x 2100 px)

- What: object pivoting on the edge of the 8 mm step (step8). Skill `hpivot` (decision 2), phase `PIVOT`, sim time 15.6 s (tick 156).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [33.54, 1.14, 34.68]
- Source tag / suite / task: `E16h1_F62m_s0` / ood_object / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s0/ood_object/025g0_X02/repose/W61/root_943047.json`
- Object: SCHOOL_BUS (system X02); tool + grasp: ycb:025_mug / `025_mug:g61_0`; fixture: step8 (rendered centre [-0.0702, -0.0352, 0.004] = logged centre)
- Camera: eye [0.853, -0.504, 0.992], target [-0.298, 0.033, 0.103] (m, world frame), vertical fov 0.85 rad, azimuth 65 deg from -y toward +x, elevation 35 deg, distance 1.55 m; rendered 5200 x 3900, crop box [1595, 441, 3922, 3591], downsampled 1.5x.

## scene_2.png / scene_2_white.png (1521 x 2216 px)

- What: object pivoting against the 15 mm rail (rail15). Skill `hpivot` (decision 3), phase `PIVOT`, sim time 15.5 s (tick 155).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [58.5, 0.0, 56.7]
- Source tag / suite / task: `E31h1_F62t3_ours_L300_s0` / unseen_combination / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L300_s0/unseen_combination/003g0_T02/repose/W61/root_941083.json`
- Object: 061_foam_brick (system T02); tool + grasp: ycb:003_cracker_box / `003_cracker_box:g61_0`; fixture: rail15 (rendered centre [-0.1285, 0.0875, 0.0075] = logged centre)
- Camera: eye [0.85, -0.435, 1.009], target [-0.301, 0.102, 0.12] (m, world frame), vertical fov 0.85 rad, azimuth 65 deg from -y toward +x, elevation 35 deg, distance 1.55 m; rendered 5200 x 3900, crop box [1440, 391, 3722, 3715], downsampled 1.5x.

## scene_3.png / scene_3_white.png (1529 x 1813 px)

- What: object pivoting against the 15 mm ledge (ledge15). Skill `hpivot` (decision 13), phase `PIVOT`, sim time 39.6 s (tick 396).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [51.47, 0.0, 61.36]
- Source tag / suite / task: `E16h1_F62m_s1` / in_domain / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s1/in_domain/030g0_N09/repose/W61/root_940065.json`
- Object: Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count (system N09); tool + grasp: ycb:030_fork / `030_fork:g61_0`; fixture: ledge15 (rendered centre [-0.0384, 0.1543, 0.0075] = logged centre)
- Camera: eye [0.849, -0.473, 1.02], target [-0.302, 0.064, 0.131] (m, world frame), vertical fov 0.85 rad, azimuth 65 deg from -y toward +x, elevation 35 deg, distance 1.55 m; rendered 5200 x 3900, crop box [1535, 979, 3828, 3699], downsampled 1.5x.

## scene_4.png / scene_4_white.png (1705 x 2098 px)

- What: object pivoting against the 10 mm rail (rail10). Skill `hpivot` (decision 7), phase `PIVOT`, sim time 26.8 s (tick 268).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [45.61, 27.45, 38.59]
- Source tag / suite / task: `E16h1_F62m_s1` / ood_object / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s1/ood_object/005g0_X01/repose/W61/root_943086.json`
- Object: Crayola_Crayons_Washable_24_crayons (system X01); tool + grasp: ycb:005_tomato_soup_can / `005_tomato_soup_can:g61_0`; fixture: rail10 (rendered centre [0.0663, 0.0017, 0.005] = logged centre)
- Camera: eye [0.863, -0.559, 0.997], target [-0.288, -0.022, 0.108] (m, world frame), vertical fov 0.85 rad, azimuth 65 deg from -y toward +x, elevation 35 deg, distance 1.55 m; rendered 5200 x 3900, crop box [1717, 660, 4275, 3807], downsampled 1.5x.

## scene_5.png / scene_5_white.png (1946 x 2017 px)

- What: object tipped over the table edge (edge flip, lift phase). Skill `eflip5` (decision 5), phase `LIFT`, sim time 143.8 s (tick 1438).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [0.94, 2.35, 0.0]
- Source tag / suite / task: `E16h1_F62m_s1` / ood_tool / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s1/ood_tool/007g0_T10/reorient/W61/root_942069.json`
- Object: BlackBlack_Nintendo_3DSXL (system T10); tool + grasp: ycb:007_tuna_fish_can / `007_tuna_fish_can:g61_0`; fixture: step8 (rendered centre [0.0323, -0.1416, 0.004] = logged centre)
- Camera: eye [0.794, -0.601, 1.012], target [-0.357, -0.064, 0.123] (m, world frame), vertical fov 0.85 rad, azimuth 65 deg from -y toward +x, elevation 35 deg, distance 1.55 m; rendered 5200 x 3900, crop box [1541, 862, 4460, 3888], downsampled 1.5x.

## Limitations

- Scene 5 (table edge) also contains the trial's 8 mm step (it is part of that logged scene), so the step appears twice (scenes 1 and 5); the
  other fixture types are not repeated.
- The five trials come from different evaluation runs of our method (E16h1_F62m_s0, E16h1_F62m_s1, E31h1_F62t3_ours_L300_s0; tag per image).
  They are curated illustrative frames, not evidence of a success rate.
- The object in scene 5 (Nintendo 3DS XL scan) is an open clamshell mesh; that is the asset's real geometry.
- Lighting is figure lighting, not the lighting of the published videos; geometry, poses and colours are unchanged.
