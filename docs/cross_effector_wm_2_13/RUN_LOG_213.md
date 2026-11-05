# Phase 2.13 run log (append-only; times CET)

- 21:59:52 t0. Repo audit: branch nov_5_h1_diagnosis_2_12 → new branch nov_5_contact_graph_2_13. Machine: 20 CPUs, 31 GB RAM, bdex.slice MemoryMax 18 G / MemoryHigh 14 G, GPU RTX 3080 8 GB but torch is CPU-only in env opman (no CUDA), disk 67 GB free. ManiSkill 3.0.1, sapien 3.0.3.
- 22:00–22:03 audit of Phase 2.10b/2.12 code and results (RESULTS_212, play210b, lab212, video212); Phase 2.12 throughput 25 charged ticks/s per process under 14 parallel jobs.
- 22:03 DESIGN_213.json frozen (sha 4ee16605…): 3 tools × 3 objects × 3 fixtures, curriculum, budgets 12k/4k, arms U/S/G0/G1/G1s, seeds 1–2.
- 22:08 play213 smoke (G0, A-1-i, 1,500-tick budget): 2,159 ticks in 26.5 s single process (81 ticks/s), RSS 389 MB, 48 edges, 5 nodes, 6-edge continued path.
- 22:12 gate 0 first run FAILED (replayed branch settled 24 mm away): the logged theta lacked the chosen tool face. Fixed by storing the full instantiated theta (face, psi) in each edge.
- 22:18 gate 0 PASS: 4 branches re-executed from the restored decision state end within 0.1–2.7 mm / 0.0–0.6° of the logged settled poses; restored COM within 0.05 mm.
- 22:19–22:25 transfer smokes: object transfer (A-1-i → A-2-i) failed to instantiate all 12 mapped edges (the second object rested on the opposite canonical face, approaches pointed upward) → canonical 180° flip alignment; tool transfer (→ B-1-i) found no same-face source → face-to-face axis-swap alignment. After fixes: A-2-i 12 retrieved → 9 instantiated → 8 IK → 7 executed → 3 same mode; B-1-i 12 → 9 → 4 → 3 → 1.
- 22:26 snapshot results/phase_2_13/snap/s1; 10 play units launched (U, S, G0, G1, G1s × seeds 1, 2), 3 G caps (S 4 G), queue parallel 10.
- 22:34 anchors of all ten units complete (12k ticks in about 6 min each under 10 parallel jobs, ~40 charged ticks/s per process); render tests (microscope, 2×2 pair, hero) and the first 9 oracle-probe units (anchor + B-1-i, seed 1) launched.
- 22:37 hero test video (3 complete contexts) rendered: slates, replay with simulated forces, canonical graph pane, counters correct; cosmetic layout fixes applied afterwards (node spread, legend wrap).
- 22:42 **kill test**: `systemctl --user stop bdex-p213_G1s_s2` while A-2-i was RUNNING (1 scene, 2,385 ticks written); jobs213.py rebuilt the job list from disk (1 job), relaunched; the unit skipped the 3 COMPLETE contexts and resumed A-2-i (verified below).
- 22:43 microscope test (G1 seed 1, A-1-i, 235 edges, 224 with tool contact, 20 shown; 191 s) and pair test (A-1-i scene 0 seed 1: U 47 branches / 1,825 ticks, S 48 / 3,027, G0 48 / 2,207, G1 48 / 2,207 — G0 = G1 on the anchor as designed) rendered and inspected.
- 22:45 WM fine-tune feasibility test launched (train28 warm start from c5w on 8 finished U sessions, 3 steps) to time a CPU fine-tune for gate g2.
