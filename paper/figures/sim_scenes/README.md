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

# Face-flip stills (scenes 06-25)

Twenty further renders with the same pipeline (render-only replay of logged evaluation rollouts of our method, transparent + white copies,
only robot / tool / object / fixture / table top, fixtures at true logged size), all showing a face-change transition mid-flip:
10 fixture-assisted (06-15) and 10 over the table edge (16-25).

Selection rule (fixed, applied to every logged trial of the run tags E16h*, E31h1_*, SEL62_{EXEC,JOINT,SCORE}_F*, SEL64_SEL_*): within one MPC
decision the object's body z axis turns by >= 60 deg by the end of the decision (a face change); the chosen tick has a tilt of 30-70 deg since
the decision started (closest to 50 deg) and tool-object contact impulse > 0, plus
- fixture flips: fixture-object contact impulse > 0;
- table-edge flips: the object's convex hull (mesh hull at the logged pose) overhangs the table edge (y = -0.22 m) by > 1 cm, it touches the
  table within 1.5 cm of the edge line (support vertices z < 6 mm), and there is no fixture contact.
Successful trials whose task is reorient / repose were preferred; no object + tool pair repeats; objects, tools, grasps and fixture types were
spread greedily; candidates were then replaced after visual inspection when the object was hidden by the gripper, object and tool had the same
colour, or the contact was not visible (replaced: three fixture frames and two edge frames; see limitations).

Framing (`--set flips`, style "close"): camera 0.75 m from a target at 0.65 object + 0.35 tool position, elevation 38 deg; azimuth chosen
automatically as the candidate (fixture flips 0/25/50/75/100 deg, edge flips 0/20/40/60 deg from -y toward +x, so the edge faces the camera)
that shows the most object pixels, unless fixed in `FLIPS`; crop = gripper + tool + object bounding box widened 25 % per side, 4:3; table top
cropped to the contact region +-16 cm plus the whole fixture footprint + 3 cm (the real edge y = -0.22 m kept), extended under the robot
base whenever the base is in the crop so the arm never floats.

Regenerate all 20 (about 25 s each, about 4 GB RAM):

    P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2 \
      ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py --set flips          # --only 6,17 for a subset

| # | object | tool (grasp) | fixture in scene | flip | run tag | tick | task | trial outcome |
|---|---|---|---|---|---|---|---|---|
| 06 | Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count | ycb:003_cracker_box (`003_cracker_box:g61_2`) | step8 | fixture | `SEL64_SEL_F62m_s0` | 74 | reorient | success |
| 07 | Ecoforms_Plant_Container_QP_Turquoise | ycb:016_pear (`016_pear:g61_0`) | ledge15 | fixture | `E31h1_F62t3_ours_L100_s1` | 284 | reorient | success |
| 08 | BUNNY_RATTLE | ycb:030_fork (`030_fork:g61_0`) | rail15 | fixture | `E16h1_F62m_s1` | 629 | reorient | success |
| 09 | BlackBlack_Nintendo_3DSXL | ycb:072-c_toy_airplane (`072-c_toy_airplane:g61_0`) | rail10 | fixture | `E16h1_O62_s0` | 135 | reorient | success |
| 10 | 073-e_lego_duplo | ycb:043_phillips_screwdriver (`043_phillips_screwdriver:g61_3`) | rail15 | fixture | `E31h1_F62t3_ours_L100_s2` | 259 | repose | success |
| 11 | 061_foam_brick | ycb:006_mustard_bottle (`006_mustard_bottle:g61_0`) | step8 | fixture | `SEL64_SEL_F62m_s0` | 178 | reorient | success |
| 12 | 3D_Dollhouse_Sink | ycb:013_apple (`013_apple:g61_0`) | ledge15 | fixture | `E16h1_F62m_s0` | 33 | repose | success |
| 13 | Schleich_African_Black_Rhino | ycb:021_bleach_cleanser (`021_bleach_cleanser:g61_0`) | step8 | fixture | `E31h1_F62t3_ours_L100_s0` | 443 | repose | success |
| 14 | Office_Depot_Dell_Series_11_Remanufactured_Ink_Cartridge_TriColor | ycb:016_pear (`016_pear:g61_4`) | rail10 | fixture | `E16h1_O62_s0` | 443 | reorient | success |
| 15 | 009_gelatin_box | ycb:005_tomato_soup_can (`005_tomato_soup_can:g61_1`) | rail15 | fixture | `SEL62_EXEC_F62m_s0` | 31 | reorient | success |
| 16 | 036_wood_block | ycb:055_baseball (`055_baseball:g61_0`) | step8 | edge | `E31h1_F62t3_ours_L100_s0` | 843 | repose | success |
| 17 | BlackBlack_Nintendo_3DSXL | ycb:026_sponge (`026_sponge:g61_4`) | ledge15 | edge | `E31h1_F62t3_ours_L100_s1` | 269 | reorient | success |
| 18 | Circo_Fish_Toothbrush_Holder_14995988 | ycb:073-b_lego_duplo (`073-b_lego_duplo:g61_1`) | rail15 | edge | `E31h1_F62t3_ours_L100_s1` | 1102 | repose | success |
| 19 | Ecoforms_Plant_Container_QP_Turquoise | ycb:044_flat_screwdriver (`044_flat_screwdriver:g61_0`) | rail10 | edge | `E16h1_F62m_s2` | 867 | repose | success |
| 20 | Markings_Letter_Holder | ycb:006_mustard_bottle (`006_mustard_bottle:g61_0`) | step8 | edge | `E31h1_F62t3_ours_L300_s0` | 276 | reposition | success |
| 21 | Epson_DURABrite_Ultra_786_Black_Ink_Cartridge_T786120S | ycb:043_phillips_screwdriver (`043_phillips_screwdriver:g61_0`) | step8 | edge | `E31h1_F62t3_cov_L100_s0` | 1154 | repose | not successful |
| 22 | Vtech_Roll_Learn_Turtle | ycb:011_banana (`011_banana:g61_0`) | rail10 | edge | `E31h1_F62t3_ours_L300_s0` | 526 | reorient | success |
| 23 | Thomas_Friends_Woodan_Railway_Henry | ycb:072-c_toy_airplane (`072-c_toy_airplane:g61_0`) | rail15 | edge | `E31h1_F62t3_ours_L100_s1` | 59 | reorient | not successful |
| 24 | COAST_GUARD_BOAT | ycb:037_scissors (`037_scissors:g61_0`) | none | edge | `SEL62_EXEC_F62m_s0` | 637 | repose | not successful |
| 25 | Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count | ycb:005_tomato_soup_can (`005_tomato_soup_can:g61_2`) | step8 | edge | `SEL64_SEL_F62m_s0` | 882 | reorient | not successful |

## scene_06.png / scene_06_white.png (3077 x 2308 px)

- What: face flip over the 8 mm step (step8). Skill `tpivot` (decision 2), phase `PIVOT`, sim time 7.4 s (tick 74).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [27.49, 2.79, 27.38]
- Source tag / suite / task: `SEL64_SEL_F62m_s0` / s64box@step8 / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64box@step8/003g2_N09/reorient/W61/root_980039.json`
- Object: Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count (system N09); tool + grasp: ycb:003_cracker_box / `003_cracker_box:g61_2`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.576, 0.12, 0.546], target [-0.006, 0.017, 0.084] (m), fov 0.85 rad, azimuth 100 deg (automatic; object pixels per candidate {'0': 381264, '25': 449280, '50': 462317, '75': 444394, '100': 466498}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [584, 0, 5200, 3462], downsampled 1.5x.

## scene_07.png / scene_07_white.png (2095 x 1571 px)

- What: face flip against the 15 mm ledge (ledge15). Skill `tpivot` (decision 7), phase `PIVOT`, sim time 28.4 s (tick 284).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [26.95, 0.0, 12.08]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s1` / unseen_combination / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s1/unseen_combination/016g0_T06/reorient/W61/root_941012.json`
- Object: Ecoforms_Plant_Container_QP_Turquoise (system T06); tool + grasp: ycb:016_pear / `016_pear:g61_0`; fixture in the scene: ledge15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.496, 0.191, 0.512], target [-0.087, 0.088, 0.05] (m), fov 0.85 rad, azimuth 100 deg (automatic; object pixels per candidate {'0': 80763, '25': 134513, '50': 170694, '75': 204138, '100': 265469}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [818, 244, 3960, 2600], downsampled 1.5x.

## scene_08.png / scene_08_white.png (1948 x 1461 px)

- What: face flip against the 15 mm rail (rail15). Skill `yawarc` (decision 34), phase `PIVOT`, sim time 62.9 s (tick 629).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [42.04, 0.0, 39.75]
- Source tag / suite / task: `E16h1_F62m_s1` / ood_object / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s1/ood_object/030g0_X06/reorient/W61/root_943057.json`
- Object: BUNNY_RATTLE (system X06); tool + grasp: ycb:030_fork / `030_fork:g61_0`; fixture in the scene: rail15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.635, 0.126, 0.489], target [0.064, 0.279, 0.027] (m), fov 0.85 rad, azimuth 75 deg (automatic; object pixels per candidate {'0': 91232, '25': 116435, '50': 127161, '75': 139949, '100': 136456}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1206, 390, 4128, 2581], downsampled 1.5x.

## scene_09.png / scene_09_white.png (1593 x 1195 px)

- What: face flip against the 10 mm rail (rail10). Skill `tpivot` (decision 3), phase `PIVOT`, sim time 13.5 s (tick 135).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [218.75, 58.65, 158.01]
- Source tag / suite / task: `E16h1_O62_s0` / ood_tool / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_O62_s0/ood_tool/072-cg0_T10/reorient/W61/root_942024.json`
- Object: BlackBlack_Nintendo_3DSXL (system T10); tool + grasp: ycb:072-c_toy_airplane / `072-c_toy_airplane:g61_0`; fixture in the scene: rail10 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.038, -0.426, 0.482], target [-0.212, 0.11, 0.02] (m), fov 0.85 rad, azimuth 25 deg (automatic; object pixels per candidate {'0': 503869, '25': 617523, '50': 542613, '75': 446588, '100': 343017}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1590, 887, 3980, 2679], downsampled 1.5x.

## scene_10.png / scene_10_white.png (1337 x 1003 px)

- What: face flip against the 15 mm rail (rail15). Skill `yawarc` (decision 6), phase `PIVOT`, sim time 25.9 s (tick 259).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [30.08, 0.0, 30.48]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s2` / in_domain / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s2/in_domain/043g3_N07/repose/W61/root_940044.json`
- Object: 073-e_lego_duplo (system N07); tool + grasp: ycb:043_phillips_screwdriver / `043_phillips_screwdriver:g61_3`; fixture in the scene: rail15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.39, 0.007, 0.483], target [-0.192, -0.096, 0.021] (m), fov 0.85 rad, azimuth 100 deg (automatic; object pixels per candidate {'0': 28415, '25': 18374, '50': 14534, '75': 82942, '100': 118978}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1354, 903, 3359, 2407], downsampled 1.5x.

## scene_11.png / scene_11_white.png (1838 x 1378 px)

- What: face flip over the 8 mm step (step8). Skill `hpivot` (decision 5), phase `PIVOT`, sim time 17.8 s (tick 178).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [141.14, 0.0, 142.97]
- Source tag / suite / task: `SEL64_SEL_F62m_s0` / s64box@step8 / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64box@step8/006g0_T02/reorient/W61/root_980027.json`
- Object: 061_foam_brick (system T02); tool + grasp: ycb:006_mustard_bottle / `006_mustard_bottle:g61_0`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.274, -0.444, 0.51], target [0.024, 0.092, 0.049] (m), fov 0.85 rad, azimuth 25 deg (automatic; object pixels per candidate {'0': 140414, '25': 164866, '50': 158922, '75': 153831, '100': 150353}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [796, 791, 3553, 2858], downsampled 1.5x.

## scene_12.png / scene_12_white.png (1665 x 1249 px)

- What: face flip against the 15 mm ledge (ledge15). Skill `tpivot` (decision 1), phase `PIVOT`, sim time 3.3 s (tick 33).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [25.94, 16.58, 17.68]
- Source tag / suite / task: `E16h1_F62m_s0` / ood_object / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s0/ood_object/013g0_X08/repose/W61/root_943008.json`
- Object: 3D_Dollhouse_Sink (system X08); tool + grasp: ycb:013_apple / `013_apple:g61_0`; fixture in the scene: ledge15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.114, -0.538, 0.507], target [-0.135, -0.002, 0.046] (m), fov 0.85 rad, azimuth 25 deg (automatic; object pixels per candidate {'0': 312188, '25': 325861, '50': 324707, '75': 279675, '100': 89709}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1683, 666, 4181, 2539], downsampled 1.5x.

## scene_13.png / scene_13_white.png (2105 x 1579 px)

- What: face flip over the 8 mm step (step8). Skill `yawarc` (decision 9), phase `PIVOT`, sim time 44.3 s (tick 443).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [53.72, 10.59, 33.54]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s0` / ood_tool / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s0/ood_tool/021g0_T07/repose/W61/root_942080.json`
- Object: Schleich_African_Black_Rhino (system T07); tool + grasp: ycb:021_bleach_cleanser / `021_bleach_cleanser:g61_0`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.478, -0.385, 0.513], target [0.025, -0.005, 0.051] (m), fov 0.85 rad, azimuth 50 deg (automatic; object pixels per candidate {'0': 141662, '25': 164549, '50': 177436, '75': 174243, '100': 159040}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [630, 456, 3788, 2824], downsampled 1.5x.

## scene_14.png / scene_14_white.png (2012 x 1509 px)

- What: face flip against the 10 mm rail (rail10). Skill `tpivot` (decision 9), phase `PIVOT`, sim time 44.3 s (tick 443).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [8.95, 0.13, 10.51]
- Source tag / suite / task: `E16h1_O62_s0` / in_domain / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_O62_s0/in_domain/016g4_N05/reorient/W61/root_940042.json`
- Object: Office_Depot_Dell_Series_11_Remanufactured_Ink_Cartridge_TriColor (system N05); tool + grasp: ycb:016_pear / `016_pear:g61_4`; fixture in the scene: rail10 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.484, 0.145, 0.496], target [-0.098, 0.043, 0.034] (m), fov 0.85 rad, azimuth 100 deg (automatic; object pixels per candidate {'0': 40244, '25': 151615, '50': 236626, '75': 341037, '100': 362664}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1198, 572, 4216, 2835], downsampled 1.5x.

## scene_15.png / scene_15_white.png (1979 x 1484 px)

- What: face flip against the 15 mm rail (rail15). Skill `yawarc` (decision 1), phase `PIVOT`, sim time 3.1 s (tick 31).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [0.91, 0.59, 1.2]
- Source tag / suite / task: `SEL62_EXEC_F62m_s0` / tool_cross@rail15 / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/SEL62_EXEC_F62m_s0/tool_cross@rail15/005g1_N08/reorient/W61/root_975024.json`
- Object: 009_gelatin_box (system N08); tool + grasp: ycb:005_tomato_soup_can / `005_tomato_soup_can:g61_1`; fixture in the scene: rail15 (rendered centre = logged centre: True)
- Camera (close-up): eye [-0.152, -0.691, 0.512], target [-0.152, -0.1, 0.05] (m), fov 0.85 rad, azimuth 0 deg (automatic; object pixels per candidate {'0': 161989, '25': 113937, '50': 131699, '75': 133541, '100': 76454}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1302, 440, 4270, 2666], downsampled 1.5x.

## scene_16.png / scene_16_white.png (1613 x 1210 px)

- What: face flip over the table edge. Skill `eflip5` (decision 26), phase `ALIGN`, sim time 84.3 s (tick 843).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [1.37, 4.71, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s0` / ood_tool / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s0/ood_tool/055g0_T01/repose/W61/root_942083.json`
- Object: 036_wood_block (system T01); tool + grasp: ycb:055_baseball / `055_baseball:g61_0`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.467, -0.473, 0.51], target [-0.045, -0.178, 0.048] (m), fov 0.85 rad, azimuth 60 deg (automatic; object pixels per candidate {'0': 326495, '20': 353052, '40': 429037, '60': 578133}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1496, 887, 3916, 2702], downsampled 1.5x.

## scene_17.png / scene_17_white.png (2137 x 1603 px)

- What: face flip over the table edge. Skill `tpivot` (decision 6), phase `PIVOT`, sim time 26.9 s (tick 269).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [12.12, 12.38, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s1` / in_domain / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s1/in_domain/026g4_T10/reorient/W61/root_940018.json`
- Object: BlackBlack_Nintendo_3DSXL (system T10); tool + grasp: ycb:026_sponge / `026_sponge:g61_4`; fixture in the scene: ledge15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.541, -0.501, 0.498], target [0.029, -0.205, 0.036] (m), fov 0.85 rad, azimuth 60 deg (automatic; object pixels per candidate {'0': 345020, '20': 379079, '40': 429594, '60': 480451}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [871, 403, 4077, 2807], downsampled 1.5x.

## scene_18.png / scene_18_white.png (1759 x 1319 px)

- What: face flip over the table edge. Skill `eflip5` (decision 5), phase `PUSH`, sim time 110.2 s (tick 1102).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [1.81, 3.8, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s1` / in_domain / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s1/in_domain/073-bg1_T09/repose/W61/root_940017.json`
- Object: Circo_Fish_Toothbrush_Holder_14995988 (system T09); tool + grasp: ycb:073-b_lego_duplo / `073-b_lego_duplo:g61_1`; fixture in the scene: rail15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.492, -0.592, 0.511], target [0.112, -0.139, 0.049] (m), fov 0.85 rad, azimuth 40 deg (fixed), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1186, 769, 3824, 2747], downsampled 1.5x.

## scene_19.png / scene_19_white.png (2537 x 1903 px)

- What: face flip over the table edge. Skill `tpivot` (decision 20), phase `NAV`, sim time 86.7 s (tick 867).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [0.27, 0.45, 0.0]
- Source tag / suite / task: `E16h1_F62m_s2` / ood_tool / repose; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E16h1_F62m_s2/ood_tool/044g0_T06/repose/W61/root_942002.json`
- Object: Ecoforms_Plant_Container_QP_Turquoise (system T06); tool + grasp: ycb:044_flat_screwdriver / `044_flat_screwdriver:g61_0`; fixture in the scene: rail10 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.366, -0.668, 0.533], target [-0.014, -0.215, 0.071] (m), fov 0.85 rad, azimuth 40 deg (automatic; object pixels per candidate {'0': 292406, '20': 327731, '40': 345920, '60': 342700}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [606, 224, 4412, 3078], downsampled 1.5x.

## scene_20.png / scene_20_white.png (2507 x 1880 px)

- What: face flip over the table edge. Skill `slide` (decision 7), phase `PUSH`, sim time 27.6 s (tick 276).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [39.97, 50.39, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L300_s0` / ood_object / reposition; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L300_s0/ood_object/006g0_X04/reposition/W61/root_943013.json`
- Object: Markings_Letter_Holder (system X04); tool + grasp: ycb:006_mustard_bottle / `006_mustard_bottle:g61_0`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.34, -0.475, 0.558], target [-0.172, -0.18, 0.097] (m), fov 0.85 rad, azimuth 60 deg (automatic; object pixels per candidate {'0': 321440, '20': 309181, '40': 510859, '60': 707852}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [898, 319, 4658, 3139], downsampled 1.5x.

## scene_21.png / scene_21_white.png (1887 x 1415 px)

- What: face flip over the table edge. Skill `slide` (decision 40), phase `NAV`, sim time 115.4 s (tick 1154).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [5.16, 8.95, 0.0]
- Source tag / suite / task: `E31h1_F62t3_cov_L100_s0` / ood_object / repose; trial outcome: not successful (the flip itself is real; the trial missed its final goal)
- Root json: `results/phase_6_1/checks/E31h1_F62t3_cov_L100_s0/ood_object/043g0_X03/repose/W61/root_943020.json`
- Object: Epson_DURABrite_Ultra_786_Black_Ink_Cartridge_T786120S (system X03); tool + grasp: ycb:043_phillips_screwdriver / `043_phillips_screwdriver:g61_0`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.573, -0.578, 0.502], target [0.061, -0.282, 0.041] (m), fov 0.85 rad, azimuth 60 deg (automatic; object pixels per candidate {'0': 192484, '20': 270600, '40': 351336, '60': 404941}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1449, 473, 4279, 2595], downsampled 1.5x.

## scene_22.png / scene_22_white.png (3455 x 2591 px)

- What: face flip over the table edge. Skill `eflip5` (decision 7), phase `LIFT_NAV`, sim time 52.6 s (tick 526).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [169.1, 152.04, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L300_s0` / ood_object / reorient; trial outcome: SUCCESS
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L300_s0/ood_object/011g0_X05/reorient/W61/root_943021.json`
- Object: Vtech_Roll_Learn_Turtle (system X05); tool + grasp: ycb:011_banana / `011_banana:g61_0`; fixture in the scene: rail10 (rendered centre = logged centre: True)
- Camera (close-up): eye [-0.205, -0.715, 0.592], target [-0.205, -0.124, 0.13] (m), fov 0.85 rad, azimuth 0 deg (automatic; object pixels per candidate {'0': 730371, '20': 687056, '40': 673814, '60': 715635}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [18, 0, 5200, 3886], downsampled 1.5x.

## scene_23.png / scene_23_white.png (2145 x 1609 px)

- What: face flip over the table edge. Skill `tpivot` (decision 2), phase `PIVOT`, sim time 5.9 s (tick 59).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [0.59, 1.12, 0.0]
- Source tag / suite / task: `E31h1_F62t3_ours_L100_s1` / ood_tool / reorient; trial outcome: not successful (the flip itself is real; the trial missed its final goal)
- Root json: `results/phase_6_1/checks/E31h1_F62t3_ours_L100_s1/ood_tool/072-cg0_T05/reorient/W61/root_942087.json`
- Object: Thomas_Friends_Woodan_Railway_Henry (system T05); tool + grasp: ycb:072-c_toy_airplane / `072-c_toy_airplane:g61_0`; fixture in the scene: rail15 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.379, -0.678, 0.483], target [-0.001, -0.226, 0.021] (m), fov 0.85 rad, azimuth 40 deg (automatic; object pixels per candidate {'0': 234368, '20': 235144, '40': 245239, '60': 233065}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1015, 449, 4233, 2862], downsampled 1.5x.

## scene_24.png / scene_24_white.png (2000 x 1500 px)

- What: face flip over the table edge (no fixture in the scene). Skill `tpivot` (decision 19), phase `PIVOT`, sim time 63.7 s (tick 637).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [61.42, 59.81, 0.0]
- Source tag / suite / task: `SEL62_EXEC_F62m_s0` / joint_percat@none / repose; trial outcome: not successful (the flip itself is real; the trial missed its final goal)
- Root json: `results/phase_6_1/checks/SEL62_EXEC_F62m_s0/joint_percat@none/037g0_T04/repose/W61/root_978041.json`
- Object: COAST_GUARD_BOAT (system T04); tool + grasp: ycb:037_scissors / `037_scissors:g61_0`; fixture in the scene: none (rendered centre = logged centre: True)
- Camera (close-up): eye [0.168, -0.775, 0.49], target [-0.034, -0.22, 0.028] (m), fov 0.85 rad, azimuth 20 deg (automatic; object pixels per candidate {'0': 225211, '20': 232028, '40': 218001, '60': 195608}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [989, 375, 3989, 2625], downsampled 1.5x.

## scene_25.png / scene_25_white.png (2035 x 1526 px)

- What: face flip over the table edge. Skill `eflip5` (decision 10), phase `PUSH`, sim time 88.2 s (tick 882).
- Simulated contact impulse at this tick as logged (`agg_J`; tool-object / table-object / fixture-object): [0.96, 1.63, 0.0]
- Source tag / suite / task: `SEL64_SEL_F62m_s0` / s64box@step8 / reorient; trial outcome: not successful (the flip itself is real; the trial missed its final goal)
- Root json: `results/phase_6_1/checks/SEL64_SEL_F62m_s0/s64box@step8/005g2_N09/reorient/W61/root_980039.json`
- Object: Office_Depot_HP_74XL75_Remanufactured_Ink_Cartridges_BlackTriColor_2_count (system N09); tool + grasp: ycb:005_tomato_soup_can / `005_tomato_soup_can:g61_2`; fixture in the scene: step8 (rendered centre = logged centre: True)
- Camera (close-up): eye [0.421, -0.48, 0.511], target [-0.09, -0.184, 0.049] (m), fov 0.85 rad, azimuth 60 deg (automatic; object pixels per candidate {'0': 379366, '20': 428145, '40': 467530, '60': 475591}), elevation 38 deg, distance 0.75 m; rendered 5200 x 3900, crop [1366, 482, 4418, 2771], downsampled 1.5x.

## Limitations (scenes 06-25)

- Only 10 logged trials with a verified table-edge flip are successful, with 8 distinct object + tool pairs (some of them visually weak or
  duplicating other pairs). Four edge stills (21, 23, 24, 25) therefore come from trials that did not reach their final goal; the flip shown
  is a real logged transition either way. Scene 20 is from a reposition task (the face change was an intermediate step chosen by the planner).
- Some objects and tools repeat across images with a different partner (e.g. Office Depot HP box in 06 and 25, pear in 07 and 14, sponge,
  banana, mustard bottle, Phillips screwdriver); no object + tool pair repeats, also not with scenes 1-5.
- Fixture types: step8 x3 (06, 11, 13), ledge15 x2 (07, 12), rail15 x3 (08, 10, 15), rail10 x2 (09, 14). Edge scenes also contain the
  trial's fixture where one exists (24 has none).
- In 07 the held pear is partly behind the gripper fingers; in 12 the tilt of the box against the ledge is moderate (about 50 deg about an
  axis nearly along the view direction, so it looks smaller); in 22 the camera had to keep the whole banana, so the frame is wider.
- The tilt angle is the rotation of the object's body z axis since the start of the MPC decision, not since the last resting pose.
- Curated illustrative frames, not evidence of a success rate.
