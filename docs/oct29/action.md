**Conclusion: next week is seeds, placement sweeps and the approach fix, in that order.**

1. **Seeds.** Run seeds 3–4 for the 17 cells of the seed check, and seeds 1–4 for the 24 box-boundary cells (≈ 120 runs, ≈ 4 h on this machine). Report Wilson intervals in the boundary heat tables.
2. **Placement sweep** (experiment 2). Add a `--fixture-grid` mode to `scripts/crt/design_propose.py` that writes design files over offset × height, then screen and plan them with the existing queue: ≈ 60 designs per task.
3. **Collision-aware approach** in `bdex.gct.controller.Tracker` (the free-space approach waypoints). Re-run the ball family and the plate family, and log "object moved > 2 cm before first planned contact" per rollout.
4. **One new family:** a cylinder lying → standing, which needs a pivot on a curved edge. It is the first test of whether the boundary conclusions transfer beyond boxes.
5. **Docs.** Turn the boundary tables into a figure with intervals; keep docs/oct29 as the method reference.

**Do not build yet:**
- an iterative LLM designer (wait for the placement sweep, which says whether design search is even the bottleneck);
- RL / closed-loop policies (the open-loop result says the executor's noise handling comes first);
- new teacher variants or demonstrations;
- hardware experiments (the ball result shows the executor's approach is not trustworthy near large objects).
