# Phase 2.10b handoff

Updated 2026-11-04 14:20 CET. **Status: running** (started 13:47, deadline 2026-11-05 09:47). Read `PLAN_210B.md` (plan and gates), `DECISIONS_210B.md`, `RUN_LOG_210B.md`.

## Resume after a crash (everything is rebuilt from files on disk)

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    # validity (skips finished trials), then collect
    python scripts/v210b/jobs210b.py validity --manifest dev official bpanel --name val --snap s0
    scripts/guard/launch.sh q210b_val 1G -- python scripts/guard/queue.py jobs/p210b_val.txt --parallel 10 --global-prefix p210b --min-free-gb 6
    for m in dev official bpanel; do PYTHONPATH=src python scripts/v210b/validity210b.py --manifest $m --collect; done
    # early ablations (lists only trials without a record)
    python scripts/v210b/jobs210b.py eval --ctrl ours210 --manifest dev --max-actions 800 --name e1 --snap s1 --chunk 2
    python scripts/v210b/jobs210b.py eval --ctrl ours210_k48 ours210_k96 ours210_k192 --manifest dev --max-actions 600 --name e2 --snap s1 --chunk 2 --interleave
    cat jobs/p210b_e1.txt jobs/p210b_e2.txt > jobs/p210b_early.txt; rm -f jobs/p210b_early.txt.done
    scripts/guard/launch.sh q210b_early 1G -- python scripts/guard/queue.py jobs/p210b_early.txt --parallel 12 --global-prefix p210b --min-free-gb 6

Records: `results/oplay210b/eval/<controller>/<manifest>_t<cap>/<trial>.json` (atomic, one per trial). Controllers: `docs/cross_effector_wm_2_11/CONTROLLERS_210B.json` (append-only). Snapshots: `results/oplay210b/snap/<tag>/src` (`scripts/v210b/snap.sh <tag>`).
