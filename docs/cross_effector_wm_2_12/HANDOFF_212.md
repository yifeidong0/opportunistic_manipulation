# Phase 2.12 handoff

Updated 2026-11-05 16:10 CET. **Status: running** (started 15:56, budget until about 03:56; pausable at any time). Page: https://claude.ai/artifact/Tofb6DNBdeG2ci42Sfj3Xm (slug d9119960-8f99-4916-8ea2-2b44fb978190; build `python scripts/v212/page212.py "<status>"`). Read `DECISIONS_212.md`, `RUN_LOG_212.md`, `DESIGN_212.json`.

## Pause / resume (everything is rebuilt from files on disk)

    # pause: stop every guarded unit
    for u in $(systemctl --user list-units 'bdex-*' --no-legend --plain | awk '{print $1}'); do systemctl --user stop "$u"; done
    # resume
    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    python scripts/v212/jobs212.py e1 --snap s1 && scripts/guard/launch.sh q212_e1 1G -- python scripts/guard/queue.py jobs/p212_e1.txt --parallel 10 --global-prefix p212 --min-free-gb 8
    python scripts/v212/jobs212.py e2 --snap s2 && scripts/guard/launch.sh q212_e2 1G -- python scripts/guard/queue.py jobs/p212_e2.txt --parallel 14 --global-prefix p212 --min-free-gb 8

A killed E1 job resumes from its last 20-branch checkpoint (`results/phase_2_12/e1/<state>/branches_<B|S>.json` + `traj_*.npz`); a killed E2 session resumes from its last finished scene (`results/phase_2_12/e2/<arm>/<tool>/<scene>/s<seed>/ds/index.json`).

## Where things are

Design `results/phase_2_12/DESIGN_212.json` (copy in this folder); code `src/opportunistic_play/diag212/lab.py`, `scripts/v212/` (freeze212, e1_run212, e2_play212, jobs212, snap.sh); results `results/phase_2_12/` (gitignored, on disk).
