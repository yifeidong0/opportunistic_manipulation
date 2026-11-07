# Phase 2.15 failures (append-only)

Written 2026-11-07 06:37 CET. Nothing yet.

## Trailing-comment edit error, third occurrence (06:47)
A substring replacement that appended a comment to a one-line statement commented out the rest of that line (the import of `flat_state` / `nest_state` in play214.py); the Uw smoke rerun crashed at its first scene. Fixed by putting the comment on its own line. Rule now written to memory: never append a comment at the end of a line produced by substring replacement; put it on the line above.

## World-model clip renderer killed by its memory cap (09:15)
`scripts/v2/clips29.py wm` (unit p215v_wm, 8 GB cap) was killed by systemd-oomd at clip 74 of 84 (one simulator per clip; resident memory grows across clips). The 74 finished clips and their manifest entries are complete and valid (ffprobe); the page video `wm_w215_vs_sim.mp4` is their concatenation in manifest order (74 rule-sampled clips, not 84; outcomes tip 20 / fell back 18 / slid 18 / tip with fixture 18). No clip was re-rendered or hand-picked. Next time: a 12 GB cap or a per-clip subprocess.
