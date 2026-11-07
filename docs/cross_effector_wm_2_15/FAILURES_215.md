# Phase 2.15 failures (append-only)

Written 2026-11-07 06:37 CET. Nothing yet.

## Trailing-comment edit error, third occurrence (06:47)
A substring replacement that appended a comment to a one-line statement commented out the rest of that line (the import of `flat_state` / `nest_state` in play214.py); the Uw smoke rerun crashed at its first scene. Fixed by putting the comment on its own line. Rule now written to memory: never append a comment at the end of a line produced by substring replacement; put it on the line above.

## World-model clip renderer killed by its memory cap (09:15)
`scripts/v2/clips29.py wm` (unit p215v_wm, 8 GB cap) was killed by systemd-oomd at clip 74 of 84 (one simulator per clip; resident memory grows across clips). The 74 finished clips and their manifest entries are complete and valid (ffprobe); the page video `wm_w215_vs_sim.mp4` is their concatenation in manifest order (74 rule-sampled clips, not 84; outcomes tip 20 / fell back 18 / slid 18 / tip with fixture 18). No clip was re-rendered or hand-picked. Next time: a 12 GB cap or a per-clip subprocess.

## Hourly report loop killed by systemd-oomd (13:46)
`results/phase_2_15/logs/hourly.sh` (summary → report → commit every hour) was killed by systemd-oomd twice (10:09 under a 2 GB cap; 13:12 under 6 GB with the machine at ≈ 1 GB free memory and 20 evaluation units). The loop is replaced by manual report builds at every progress check (≤ 1 h apart; RUN_LOG); evaluation units were not affected (they write each trial atomically and the queues resume from disk).

## systemd-oomd kills under full load (16:41)
With 16–19 evaluation units plus video renders the system memory killer (systemd-oomd, acting on memory pressure, not on the per-unit caps) killed: one wedgeforce chunk (13:45), one wedgeforce chunk (16:36), mosaic slot renders (16:3x, twice) and the hourly report loop (twice). Every killed evaluation chunk is re-queued by regenerating the job list from the records on disk (`jobs215.py`), so no recorded trial is lost; killed renders are re-run per slot. Mitigation applied at 16:45: queue limits lowered (wedgeforce 3, r1_wedge 3, pom215 7, renders ≤ 1–3) and the launch gate raised to 10 GB free.
