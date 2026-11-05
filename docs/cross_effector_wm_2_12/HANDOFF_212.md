# Phase 2.12 handoff

Updated 2026-11-05 16:37 CET. **Status: PAUSED by the user at 16:36** — E1 done (24/24 states, both tools); E2 seeds 1-2 done (32/32), seeds 3-6 partly done (rest resumes from disk); the 28 videos must be re-rendered (render fix at 16:35); preliminary verdict in `RESULTS_212.md` (page not yet republished with it) (started 15:56, budget until about 03:56; pausable at any time). Page: https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (slug d9119960-8f99-4916-8ea2-2b44fb978190; build `python scripts/v212/page212.py "<status>"`). Read `DECISIONS_212.md`, `RUN_LOG_212.md`, `DESIGN_212.json`.

## Pause / resume (everything is rebuilt from files on disk)

    # pause: stop every guarded unit
    for u in $(systemctl --user list-units 'bdex-*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done
    # resume
    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
        python scripts/v212/jobs212.py e2 --snap s2 && scripts/guard/launch.sh q212_e2 1G -- python scripts/guard/queue.py jobs/p212_e2.txt --parallel 14 --global-prefix p212 --min-free-gb 8   # includes seeds 3-6 (DESIGN_212_ext1.json)
    python scripts/v212/jobs212.py vid --snap s3 && scripts/guard/launch.sh q212_vid 1G -- python scripts/guard/queue.py jobs/p212_vid.txt --parallel 3 --global-prefix p212v --min-free-gb 8
    # then: python scripts/v212/e1_analyze212.py; python scripts/v212/e2_analyze212.py; python scripts/v212/page212.py "<status>"; copy videos (scripts/v212/assets212.sh) and publish

A killed E1 job resumes from its last 20-branch checkpoint (`results/phase_2_12/e1/<state>/branches_<B|S>.json` + `traj_*.npz`); a killed E2 session resumes from its last finished scene (`results/phase_2_12/e2/<arm>/<tool>/<scene>/s<seed>/ds/index.json`).

## Where things are

Design `results/phase_2_12/DESIGN_212.json` (copy in this folder); code `src/opportunistic_play/diag212/lab.py`, `scripts/v212/` (freeze212, e1_run212, e2_play212, jobs212, snap.sh); results `results/phase_2_12/` (gitignored, on disk).
