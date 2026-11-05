# Phase 2.10b handoff

Updated 2026-11-05 10:20 CET. **Complete: all page videos rendered, QA-checked and published (page version 1793870241-4326); copies in `interesting_results/210b/`. No job running.** **Status: final for the frozen controller and the post-hoc iterative run; page videos published (2x3 with forces, overall mosaic, same-trial pairs, fixture and H1 pairs; page version 1793864321-0f2b); still rendering: force-annotated overall mosaic (20 slots) and one slot of the baseline mosaic (queue q210b_vid5, at most 3 renders).** Copies of all page videos: `interesting_results/210b/` (README there). Read `PHASE_2_10B_RESULTS.md` (verdict, all tables), `DECISIONS_210B.md` (1-29), `PHASE_2_10B_FAILURES.md`, `EARLY_ABLATIONS_210B.md`, `PHASE_2_10B_METHOD.md`. Page: https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC (slug 57a96460-19f0-436b-923b-5ba4ceaa8979; never publish to the 2.10 page).

## Outcome in one paragraph

Frozen 2.10b controller (`c10b_m0`: 15-tool world model + Phase 2.10 planner) on the official matrix (1,075 valid): in-domain 62.6 % (macro 62.7), OOD 58.5 % (macro 58.4); level with the Phase 2.10 controller (-0.9 points [-2.6, +0.7]). Both 80 % targets missed. H1 (transfer-guided play) not supported; H2 (play-learned reachability) calibrated and helpful as a proposal ranker on development (+3.7 [-0.7, +8.5]) but below the declared bar. Post hoc, on the seen matrix (declared subset of 540): V ranking + hold (`r1_m3h`) 66.5 % (ID 69.7, OOD 65.8), +9.7 [+5.8, +13.6] vs the frozen controller on the same trials. Bottleneck: support-face changes (objects never tip; pushes press the top face).

## The only unfinished work: videos (kill-safe, resumable)

Every slot is rendered to its own file and skipped when present; a killed render repeats only its slot. Resume:

    cd ~/Documents/KTH/git/opportunistic_manipulation; source ~/miniconda3/etc/profile.d/conda.sh; conda activate opman
    rm -f results/oplay210b/videos/*.parts/*.tmp.mp4* results/oplay210b/videos/*.parts/*.p[0-9]*.mp4    # partial slot files of a killed render
    rm -f jobs/p210b_vid.txt.done; scripts/guard/launch.sh q210b_vid4 1G -- python scripts/guard/queue.py jobs/p210b_vid.txt --parallel 3 --global-prefix p210b --min-free-gb 10
    # when all slots exist: concat + compress + QA + copy to interesting_results/210b, then rebuild the page and publish it
    bash scripts/v210b/assets210b.sh
    bash scripts/v210b/update210b.sh "Final" "final"      # then publish artifacts/cross-effector-wm-2-10b/index.html + assets/*.mp4|jpg to the slug above

Keep at most 3 renders: four oomd kills overnight came from renders + simulations together.

## Not done (owner: next phase)

Official fixture-removed twin (`MANIFEST_210B_officialnofix.json`, validity done; run `python scripts/v210b/jobs210b.py eval --ctrl c10b_m0 --manifest officialnofix --max-actions 600 --name offnf --snap frozen --chunk 3`); H1 collection seed 2 (`jobs_play210b.py --seed 2 --arms AED --budget 4000`, then `jobs/g210b_gpu4.txt`); H1 B-panel MPC for B/C/F/G/H 40k (`jobs/p210b_h1n2.txt`, partial); the rest of the iterative matrix (trial index >= 15).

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

## Official evaluation (after the freeze, 20:00)

    # frozen controller and baseline, rebuilt from trial files on disk (lists only missing trials)
    python scripts/v210b/jobs210b.py eval --ctrl c10b_m0 --manifest official --max-actions 600 --name offo --snap frozen --chunk 3
    python scripts/v210b/jobs210b.py eval --ctrl ours210 --manifest official --max-actions 600 --name offb --snap s10 --chunk 3
    scripts/guard/launch.sh q210b_offo 1G -- python scripts/guard/queue.py jobs/p210b_offo.txt --parallel 17 --global-prefix p210b --min-free-gb 6
    scripts/guard/launch.sh q210b_offb 1G -- python scripts/guard/queue.py jobs/p210b_offb.txt --parallel 16 --global-prefix p210b --min-free-gb 6
    # records: results/oplay210b/eval/{c10b_m0,ours210}/official_t600/<trial>.json ; validity: VALIDITY_210B_official.json
    # then: bash scripts/v210b/update210b.sh "<status>" "<status>"; videos: python scripts/v210b/make_videos210b.py --ours c10b_m0 --snap s10, queue jobs/p210b_vid.txt, then bash jobs/p210b_vid_concat.sh
