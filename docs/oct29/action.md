**Conclusion: next week is seeds, placement sweeps and the approach fix, in that order.**

1. **Seeds.** Run seeds 3–4 for the 17 cells of the seed check and for the box-boundary cells, which have 3 seeds each after this stage (≈ 100 runs, ≈ 3 h on this machine). Add seeds 1–2 to the ball and plate families. Report Wilson intervals in the heat tables.
2. **Placement sweep, second pass** (experiment 2). The first pass (grid design files `results/crt/design/<task>/grid_*.json`, `jobs/oct29_c.txt`) gave a 2 cm working band for stops on box tip and turn. Next:
   - seeds 1–2 for the band;
   - friction ×0.6;
   - the staged second stop of the box flip;
   - the plate with walls on both tipping sides.
3. **Collision-aware approach** in `bdex.gct.controller.Tracker` (the free-space approach waypoints). Re-run the ball family and the plate family, and log "object moved > 2 cm before first planned contact" per rollout.
4. **One new family:** a cylinder lying → standing, which needs a pivot on a curved edge. It is the first test of whether the boundary conclusions transfer beyond boxes.
5. **Docs.** Turn the boundary tables into a figure with intervals; keep docs/oct29 as the method reference.

**Do not build yet:**
- an iterative LLM designer (wait for the placement sweep, which says whether design search is even the bottleneck);
- RL / closed-loop policies (the open-loop result says the executor's noise handling comes first);
- new teacher variants or demonstrations;
- hardware experiments (the ball result shows the executor's approach is not trustworthy near large objects).
