# Phase 2.10b handoff

Updated 2026-11-04 15:50 CET. **Status: running** (started 13:47, deadline 2026-11-05 09:47). New artifact page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC (slug 57a96460-19f0-436b-923b-5ba4ceaa8979; build `python scripts/v210b/page210b.py "<status>"`, publish artifacts/cross-effector-wm-2-10b/index.html + assets). Read `PLAN_210B.md` (plan and gates), `DECISIONS_210B.md`, `RUN_LOG_210B.md`.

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

## Other queues (all rebuilt from disk)

    python scripts/v210b/jobs_play210b.py --seed 1 --snap s3     # H1 play (A-F, banana + sponge, 5 objects x 5k; validation 3 objects x 4k)
    scripts/guard/launch.sh q210b_play1 1G -- python scripts/guard/queue.py jobs/p210b_play_s1.txt --parallel 13 --global-prefix p210b --min-free-gb 6
    python scripts/v210b/jobs210b.py eval --ctrl m3_val m2_geo m4_term m5_both --manifest dev --max-actions 600 --name h2a --snap s5 --chunk 2 --interleave
    scripts/guard/launch.sh q210b_h2a 1G -- python scripts/guard/queue.py jobs/p210b_h2a.txt --parallel 16 --global-prefix p210b --min-free-gb 6
    python scripts/v210b/jobs_wmtest210b.py --snap s6             # held-out WM prediction pool (12 groups x 3 datasets x 2k ticks)
    scripts/guard/launch.sh q210b_wmtest 1G -- python scripts/guard/queue.py jobs/p210b_wmtest.txt --parallel 16 --global-prefix p210b --min-free-gb 6
    # GPU chain (V, r0, H1 fine-tunes, H1 WM error): delete finished lines' outputs never; the queue skips jobs in jobs/g210b_gpu.txt.done
    scripts/guard/launch.sh q210b_gpu 1G -- python scripts/guard/queue.py jobs/g210b_gpu.txt --parallel 1 --global-prefix g210b --min-free-gb 5
    # H1 downstream MPC (after the fine-tunes): jobs/p210b_h1m.txt
    scripts/guard/launch.sh q210b_h1m 1G -- python scripts/guard/queue.py jobs/p210b_h1m.txt --parallel 16 --global-prefix p210b --min-free-gb 6
