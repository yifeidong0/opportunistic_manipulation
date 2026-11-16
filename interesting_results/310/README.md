# Phase 3.10 artifact index (updated 2026-11-16 16:33 CET; in progress)

Phase 3.10 = corrected object geometry (every target collides as its convex decomposition, rendered from its textured scan; mass = density × decomposition volume), counterfactual route candidate sets (CF310) and macro-model fine-tuning with a ranking-consistency loss, evaluated against the frozen Phase 3.9 controller. Authoritative documents: docs/cross_effector_wm_3_10/ (PLAN_310, METHOD_310, RESULTS_310, RUN_LOG_310, HANDOFF_310). Page builder: scripts/v310/site310.py → results/phase_3_10/artifact/ (videos staged by scripts/v310/vidpage310.py).

`videos/` is a symbolic link to results/phase_3_10/videos (full-length, full-resolution sources; not duplicated). All videos play at 1.0× simulation speed (10 control ticks per second, three 30-fps frames per tick).

| file | page section | source script | duration, resolution | content rule |
|---|---|---|---|---|
| videos/play/T4-O2-block.mp4, T13-O11-rail.mp4, T16-O8-wall.mp4, T2-O10-step.mp4, T5-O7-none.mp4 (+ .json manifests) | "Counterfactual candidate sets" → "Play under corrected geometry" | scripts/v310/playvid310.py (replay of results/phase_3_10/play/P310 branch shards) | 406.6 / 384.4 / 398.7 / 399.7 / 425.2 s; 1260 × 720 | one context each (held object, target, fixture); first ≈ 3000 of 4741–6693 charged ticks; visited states as scan-outline ghosts, contact-graph inset, labelled reset pauses; nothing staged or re-simulated |
| videos/play/play310_documentary.mp4 | (not on the page; the five clips above in one file) | ffmpeg concat (stream copy) | 2014.6 s = 33.6 min | concatenation of the five clips in the order above |

Artifact URL and version: https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6 — version 5 (16:32), documentaries published as videos/play_<ctx>.mp4 (≤ 14.5 MB each, identical to the sources). Version ledger: docs/cross_effector_wm_3_10/ARTIFACT_URLS_310.json.

Pending: world model versus simulator (videos/wm310/), same-trial comparisons (anchor / flat / ours / simulator oracle), 2 × 3 overview and the 3 × 3 mosaic of the frozen configuration.
