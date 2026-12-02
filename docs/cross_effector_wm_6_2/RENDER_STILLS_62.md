# Paper stills from real simulation rollouts (how they are made)

Updated 12-02 22:50 (workstation). Code: `scripts/v62/stills62.py`. Outputs: `paper/figures/sim_scenes/` (README.md and scenes.json there
list every image with its source). Every image is a **render-only replay of a real logged rollout**: nothing is posed, re-simulated or
edited by hand.

## 1. Where the pictures come from

- Every closed-loop evaluation trial runs with `--log` and writes, next to `root_<N>.json`, a per-tick log `root_<N>_log.npz`
  (one entry per 0.1 s): robot joint positions `qpos`, object pose `cube_p` / `cube_q`, held-tool pose `tool_p` / `tool_q`, skill family
  `family`, phase `phase`, decision index `decision`. The json holds the scene (object, tool + grasp, fixtures with kind / centre /
  half-extents / yaw, physics) and the outcome.
- Logs live under `results/phase_6_1/checks/<TAG>/<suite>/<cell>/<task>/W61/`. Good sources (our method): E16h1_F62m_s*, E31h1_F62t3_*,
  SEL62_EXEC_F62m_s0, SEL64_SEL_F62m_s0. Counterfactual-play data (results/phase_6_1/data/br, laptop only since 12-02 17:40) holds the
  per-tick branch store of the play data and can be rendered the same way (restored state + executed branch + candidate branches).

## 2. Rendering pipeline (stills62.py)

1. **Rebuild the scene** exactly as `scripts/v61/mpcvid61.py render_trial` does: `mpc61` collector with the trial's variant, then
   `P38.make_rigid_env(tool, T_GT, grasp_width, tool_collision="coacd", object_spec, fixtures=<logged fixtures>, render=True, ...)`.
   Fixtures come from the logged scene at their true size (8 mm step, 10 / 15 mm rails, 15 mm ledge).
2. **Set the state of one tick** from the log: `robot.set_qpos(qpos[i])`, `cube.set_pose(cube_p[i], cube_q[i])`,
   `tool.set_pose(tool_p[i], tool_q[i])`; then render (no physics step).
3. **Pick the tick by a fixed rule** (successful trials only):
   - fixture pivot / flip: the tick inside the pivot or flip skill where BOTH the tool and the fixture touch the object (contact impulse > 0)
     and the object has turned closest to 45 deg since the skill started;
   - table-edge flip: the lift phase of the edge-flip skill (object tilted 30-70 deg over the edge, tool in contact).
4. **Clean image**: figure lighting (soft ambient + one shadow-casting key light + weak fill, replaces the default lights); a segmentation
   mask keeps ONLY robot, gripper, tool, object, fixture and a cropped table slab (the real table edge stays visible); everything else is
   transparent (RGBA PNG). A white-background copy is written as well.
5. **Supersample** (render at 1.5-2x), crop to the content bounding box + margin, downsample.

## 3. Choosing the view (make the point of the image clearest)

The camera is set per image by azimuth (deg, from -y toward +x), elevation (deg) and distance (m) around the contact point
(`--view az,el,dist` overrides; `--set flips` tries a list of azimuths automatically and keeps the clearest).
- **Close-up**: centre on the tool-object-fixture contact; the arm may be cut at the top / left, but the gripper and the tool must be complete.
  Typical: distance 0.45-0.8 m, elevation 20-35 deg.
- **Fixture flips**: look along the fixture edge (roughly perpendicular to the pivot axis) so the tilt and the edge contact are visible;
  the fixture must look as low as it is.
- **Table-edge flips**: view from the -y side (azimuth 0-60 deg) so the edge faces the camera and the arm is seen above the table, not floating.
- **Reject** a view if the gripper hides the object, the object and tool overlap in colour, or the contact point is not visible.
- Check every image with an image viewer at 100 % before keeping it; keep the chosen az / el / dist in the image's README entry.

## 4. Commands

```
cd ~/Documents/git/opportunistic_manipulation && git pull
ENV="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=2"
env $ENV ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py --set method            # scene_1..5 (method figure)
env $ENV ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py --set flips              # scene_06..25 (face flips)
env $ENV ~/miniconda3/envs/opman/bin/python scripts/v62/stills62.py --set flips --only 7 --view 30,25,0.6   # one image, manual view
```
Run one process at a time (about 4-5 GB RAM; cap with `systemd-run --user --scope -p MemoryMax=6G ...` while experiments run).
The source logs must exist locally: on the laptop, `rsync -a --ignore-existing yif-aloe:~/Documents/git/opportunistic_manipulation/results/phase_6_1/checks/<TAG>/ results/phase_6_1/checks/<TAG>/` for each TAG used in SCENES / FLIPS.

## 5. Rules

- Only real logged rollouts; say in the caption that the frames are selected illustrations, not evidence of a success rate.
- Never edit object / tool / robot poses or colours; lighting and camera only.
- Keep the README / scenes.json entry (tag, root, tick, object, tool + grasp, fixture, view, outcome) for every image.
