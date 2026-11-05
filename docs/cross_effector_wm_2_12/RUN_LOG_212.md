# Phase 2.12 run log (timestamped CET)

| Queue / job list | Content | Snapshot | Started | Status |
|---|---|---|---|---|
| `jobs/p212_e1.txt` (q212_e1) | E1: 24 pools, then 48 (state, tool) branch jobs | s1 → s3 | 16:01 / 16:07 | **done 16:22** (48/48 complete) |
| `jobs/p212_e2.txt` (q212_e2) | E2: 32 instrumented play sessions (seeds 1-2) | s2 | 16:03 | **done 16:20** (32/32) |
| `jobs/p212_e2.txt` (q212_e2) | E2 extension: 64 sessions, seeds 3-6 (`DESIGN_212_ext1.json`) | s2 | 16:25 | **paused 16:36** (user) |
| `jobs/p212_vid.txt` (q212_vid) | 4 E2 four-ups (seed 1) + 24 E1 2x3 replays, max 3 renders | s3 | 16:24 | **paused 16:36** (user); re-render started 16:35 after the outcome-label fix |

- 15:56 Start. 15:58 design frozen. 16:00 pilot funnel. 16:01 E1 queued (10 parallel, 8 GB floor). 16:03 E2 queued (global cap 14).
- 16:07 E1 relaunched (s3) after the state-restore fix; E2 continuing.
- 16:10 Page v1 published (protocol, prior result): https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm
- 16:20 E2 seeds 1-2 done. 16:22 E1 done. 16:23 first E2 renders superseded (camera lost the drifting object). 16:24 render queue relaunched (28 videos). 16:25 E2 seeds 3-6 queued. 16:27 preliminary verdict written.
- 16:35 all renders restarted (outcome label hidden too briefly at the end of E1 clips; 1.5 s end hold added; E2 sidebar names each branch's outcome). Superseded renders in `results/phase_2_12/videos_superseded_v2/`.
- 16:36 **paused by the user**: every bdex unit stopped. Resume commands in `HANDOFF_212.md`.
