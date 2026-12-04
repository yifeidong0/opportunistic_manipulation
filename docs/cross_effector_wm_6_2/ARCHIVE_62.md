# Phase 6.2 archive index (end of Stage One experiments)

**Written 2026-12-04 12:50 CET on the workstation (yif-aloe), branch `phase6_1_collect`.** Phase 6.2 evaluated hypotheses H1-H3 of the paper
(`paper/main.tex`, plan `paper/rss.pdf`) through Tables I-IV. All planned experiments are final. This file is the entry point for anyone who
returns to these results later (Stage Two): where every number comes from, where the raw data are, what is backed up, and what to distrust.

Read in this order: this file -> `RESULTS_62.md` (every number with denominators) -> `DECISIONS_62.md` (E1-E71, why each design choice was
made) -> `EXECUTION_62.md` (the numbered experiment plan) -> `PAPER_CHANGES_62.md` (how results changed the paper text) ->
`TABLE4_INSIGHTS.md` (Table IV analysis). `STATUS_62.md` and `RUN_LOG_62.md` are chronological logs of the two machines; they are long and only
needed to reconstruct a specific event.

## 1. What was tested and what came out

All closed-loop numbers: frozen test set `TEST62.json`, five splits x 72 valid trials = 360 (in-domain, unseen combination, held-out physics,
unseen tool, unseen object), planning horizon H = 1, 48 decisions, scorer `scripts/v62/score_test62.py`. "Seeds" are training seeds of the
model; mean ± sample SD. TEST62 was used once to choose the variant of our method (decision D1), so it is *previously evaluated*, not untouched.

| Hypothesis / table | Result | Verdict | RESULTS section |
|---|---|---|---|
| **H1 / Table I** closed-loop success of the learned skill-level model | ours (skill-level flow matching, `F62m`) 220 / 223 / 211 = 218.0 ± 6.2 of 360; oracle with privileged simulator dynamics 307 (one seed); Diffusion Policy (model-free) 70 / 77 / 69 | far above the model-free policy, 25 points below the privileged oracle | 3b, 3b-DP, 6 |
| **H2a / Tables I-II** skill-level vs per-step world models, identical data | per-step flow matching 205 / 209 / 197 (203.7 ± 6.1), per-step diffusion 200 / 204 / 189 (197.7 ± 7.8), PETS-style 199 / 211 / 210 (206.7 ± 6.7); pooled paired vs ours: per-step FM 86 / 128 (p = 0.005), per-step diffusion 81 / 142 (p = 5e-5); offline errors lower for skill-level models on every split | supported (offline clearly, closed loop by 11-20 successes of 360) | 2e, 2g, 2h, 6, 6b |
| Ablation: DDIM objective instead of flow matching (`O62m`) | 219 / 216 / 226 (220.3 ± 5.1); pooled vs ours 78 / 85, p = 0.64 | no closed-loop difference; flow matching is better offline only | 2e, 6 |
| **H2b / Table III** data scheme at equal simulation budget (L100, 5.5 M simulated steps) | counterfactual play (ours) 209.7 ± 2.1, coverage-driven play 208.3 ± 6.9, goal-free play 209.7 ± 6.8 | **not supported**: no difference in closed loop; offline, ours has lower overall rotation error, coverage / goal-free lower error on face changes | 4c-4g |
| **H3 / Table IV** tool + grasp selection with the model (E64 design, 67 tool-grasps, 10 050 selection + 900 evaluation executions per seed) | joint cross-category vs random configuration: 114 vs 103 of 158 (p = 0.027), 102 vs 102 of 158, 105 vs 102 of 154 | **not supported** over three seeds (seed-0 gain not replicated); selection scores of the top configurations are within sampling noise | 5b-5f, `TABLE4_INSIGHTS.md` |

Variants of our method tried before D1 and not adopted (seed 0, of 360): all-data model `O62_s0` 220, DAgger model `O62d_s0` 220,
spread 202, horizon H = 2 209 (RESULTS 3c). The first Table IV design (`SEL62_*`, RESULTS 5) was superseded by E64 and kept as measured.

## 2. Model tags (results/phase_6_2/models/<tag>/model.pt)

| Tag | What it is | Used for |
|---|---|---|
| `F62m_s0-2` | **ours after D1**: skill-level outcome model, flow-matching objective, matched per-step subset of the common training set | Table I ours, Table II, Table IV |
| `O62m_s0-2` | same model and data, DDIM objective ("matched OMO-WM") | ablation row |
| `O62_s0-2` | DDIM model on all v3 + v2 data | reference only |
| `P62_l1dit_s0-2`, `P62_l1fm_s0-2`, `P62_l1mlp_s0-2` | per-step diffusion / per-step flow matching / PETS-style MLP ensemble | per-step baselines |
| `DP62m_s0-2` | Diffusion Policy at skill level, matched decisions | model-free baseline |
| `O62d_s0` | matched data with DAgger rows swapped in at equal total | variant, not adopted |
| `F62t3_{ours,cov}_L{100,200,300}_s0`, `F62t3_{ours,cov,gf}_L100_s0-2` | Table III models (40k steps, best-validation checkpoint) | Table III |
| `F62m_s3`, `F62m_s4`, `O62m_s3` | extra seeds trained before the "at most 3 seeds" decision (E69) | unused |
| `P62_l1dit_s3` (empty), `P62_l1fm_s0_oom_1456`, `O62d_s0_mix1_aborted_0620` | aborted runs, kept for the record | do not use |

Checksums of every model and summary file: `ARCHIVE_SHA256_WS.txt`.

## 3. Closed-loop run tags (results/phase_6_1/checks/<tag>/)

Each trial directory holds `root_<id>.json` (outcome, validity, decisions), the per-tick log `.npz` and decision records (kept for videos and
figures; never delete). `summary.json` exists when a run ended normally.

| Tag pattern | Experiment |
|---|---|
| `E15h1_SIM` | oracle MPC with privileged simulator dynamics (Table I upper bound) |
| `E16h1_<model>` | skill-level models on TEST62: `F62m_s0-2` (ours), `O62m_s0-2`, `O62_s0`, `O62d_s0`; `E16h1spread_O62m_s0`, `E16h2_O62m_s0` = variants |
| `E17h1_P62_l1dit_s*`, `E18h1_P62_l1mlp_s*`, `E21h1_P62_l1fm_s*`, `E19h1_DP62m_s*` | per-step diffusion, PETS-style, per-step flow matching, Diffusion Policy |
| `E31h1_F62t3_<scheme>_L<level>_s<k>` | Table III closed loops (ours / cov / gf) |
| `SEL64_SEL_F62m_s<k>`, `SEL64_EVAL_F62m_s<k>` | Table IV final design: selection (10 050 trials) and evaluation (900 trials); choices and table in `results/phase_6_2/sel64/F62m_s<k>/{select.json,table.txt}` |
| `SEL62_*` | first Table IV design (superseded, E58 / E60) |
| `DAG62_R1` | DAgger round-1 on-policy collection |
| `W4*`, `W61*`, `CMP_*`, `VID30_*`, `*_SMOKE*` | Phase 6.1 checks and smoke tests (see `docs/cross_effector_wm_6_1/`) |

Re-score any run: `PYTHONPATH=src python scripts/v62/score_test62.py <tag A> <tag B> ...` (per-split counts and paired exact McNemar of A vs
each other tag). Table IV: `python scripts/v62/sel64.py table --select results/phase_6_2/sel64/F62m_s<k>/select.json --eval-tag SEL64_EVAL_F62m_s<k>`.
Common environment prefix of every job: `P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1` (conda env `opman`, GPU jobs `opman_gpu`).

## 4. Data on the workstation disk (results/, not in git)

Manifest of 2026-12-04 12:42: 986 996 files, 91.7 GB. Per-directory counts, bytes and list digests: `ARCHIVE_MANIFEST_WS.json`; full file
list: `results/ARCHIVE_62/manifest_ws_files.tsv.gz` (size <tab> path).

| Path | Size | Content | Needed to reproduce |
|---|---|---|---|
| `results/phase_6_1/checks` | 25.9 GB | every closed-loop trial of section 3 with per-tick logs | all closed-loop numbers, videos, figures |
| `results/phase_6_1/data` | 12.8 GB | counterfactual-play records (`rec`) of both machines; the raw branch stores `br` were deleted here 12-02 after the laptop copy was verified (`BR_MANIFEST_WS.json`) | training data source |
| `results/phase_6_1/shards` | 12.7 GB | outcome-model shards of the common training set (1 206 combinations) | training of `O62*`, `F62m*` |
| `results/phase_6_2/l1data` | 6.8 GB | per-step training tables | per-step baselines |
| `results/phase_6_2/tab3` | 5.0 GB | Table III subsets, shards (`shards/{ours,cov}_L{100,200,300}`, `gf_L100`), `summary.json`, `summary_gf.json`; `src/` holds symlinks into the data directories | Table III models |
| `results/phase_6_2/cov` | 4.4 GB | coverage-driven play, workstation share (the laptop holds its own share and a copy of this one) | Table III |
| `results/phase_6_2/gf`, `gf_lap` | 3.8 + 1.8 GB | goal-free play: workstation share incl. the 204-combination top-up (root base 150000) / copy of the laptop share | Table III goal-free row |
| `results/phase_6_2/videos` | 13.5 GB | world-model prediction-error videos and frames (`wm/`), MPC rollout reels (`mpc/`); published copies in `interesting_results/62` (0.6 GB, 18 files; the mp4 files are git-ignored, only its README is tracked, so it needs the same backup; list `results/ARCHIVE_62/manifest_ws_interesting62.tsv`) | artifact only |
| `results/phase_6_2/{evalood,evalood_tab3,rank*,sel,sel64,dagger,curate,dp,models}` | 3.7 GB | offline metrics, ranking columns, selection outputs, DAgger shards, curation plan, DP data, models | Tables II-IV |
| `results/phase_6_1/{models,oodeval,evalood,videos,snapshots,ledger.jsonl,...}` | 1.5 GB | Phase 6.1 outputs still referenced | background |
| `results/logs` | 0.24 GB, 88 664 files | one log per unit; queue logs `p62_*.log` | forensics |
| `results/phase_6_2/{gf_smoke,tab3_gfsmoke,smoke_*}`, `SEL64_n30_smoke_only.json` | < 10 MB | smoke tests | no |

## 5. Code and documents

Scripts are in `scripts/v62/` (68 files); each starts with a docstring or header comment stating its purpose and its launch command. Entry
points by table: Table I `mpcq62.sh`, `seedq62.sh`, `wscheck_fm62.py`, `score_test62.py`; Table II `train62.py`, `fm62.py`, `l162.py`,
`l1fm62.py`, `rank62.py` (+ `scripts/v61/evalood61.py`); Table III `collect62.py` / `orch62.sh` (coverage and goal-free play), `cov62.py`,
`gf62.py`, `budget62.py`, `tab3_62.py`, `gfq62.sh`; Table IV `sel64.py`, `sel64q.sh`, `wscheck_sel64.py`, `tab4_insight62.py`; baselines
`dp62.py`; figures `figs62*.py`, `stills62.py`, `vidsel62.py`. Jobs run as memory-capped systemd user units through `scripts/guard/launch.sh`.

Frozen definitions in this folder: `TEST62.json` (test set), `TEST62_T3.json`, `SEL64.json` and `SEL64_SEL_TRIALS_*.json` (Table IV tasks and
trial lists), `SEL62*.json` (superseded design), `BUDGET62_ours500.json` (per-combination simulation budget), `GF62_CELLS_*.json` (goal-free
split between machines), `DAGGER62_R1*.json`, `BR_MANIFEST_WS.json` (deleted branch stores).

## 6. Backup state (checked 2026-12-04 12:45)

- **Git**: all code and documents are committed on `phase6_1_collect` and pushed by the 5-minute sync (origin on GitHub). `results/` is not in git.
- **Laptop (yif-gs66)**: the workstation cannot open a connection to the laptop (no route from this side; all transfers were started on the
  laptop), so **the workstation could not verify what the laptop holds.** Known from the transfer table in `STATUS_62.md`: the laptop has the
  Phase 6.1 data including the raw branch stores (92 GB, verified 12-01), a copy of the workstation shards (`results/phase_6_2/shards_ws`,
  12 GB), the trained models it evaluated (`results/phase_6_2/models_ws`), its own shares of every closed loop, and both shares of the
  Table IV selection records. **Not known to be on the laptop**: most of `results/phase_6_1/checks` (workstation-run closed loops with their
  per-tick logs), `results/phase_6_2/{tab3,gf,cov (workstation share), l1data, evalood*, rank*, sel64, dagger, videos, models (Table III and
  per-step FM)}`, and `results/logs`.
- **Request to the laptop** (in its Inbox, `STATUS_62.md`): pull everything of section 4 with rsync (no deletion), then verify per directory
  against the manifest with `scripts/v62/archive_verify62.py` (tested on the workstation: 986 996 files, 0 missing) and write the outcome here. Until that row says "verified", the workstation disk is the only copy of the
  items above; **do not delete anything under `results/` on the workstation.**

| Directory group | Laptop copy | Verified against the manifest (2026-12-04 15:44, laptop) |
|---|---|---|
| all workstation `results/` except the five rows below (646 439 files, 52 GB incl. videos 13.5 GB, checks 25.9 GB, models, evalood, rank, sel64, dagger, cov, gf, logs) | `ws_mirror/results/` (rsync -a, hard-linked to identical laptop files with --link-dest; unit p62_wsmirror, done 2026-12-04 15:43) | **verified**: `archive_verify62.py` missing 0; size mismatch 2 = `results/logs/p61_gitsync.log`, `p61_stats.log` (live logs that kept growing on the workstation) |
| `results/phase_6_1/data` (277 442 files, 12.8 GB) | the laptop's own `results/phase_6_1/data` (holds the workstation roots); 3 679 files whose workstation version differs (variants.jsonl appended on both machines, run manifest.json) pulled into `ws_mirror/results/phase_6_1/data/` | **verified**: every manifest file matches either the laptop copy or the ws_mirror copy (0 unmatched) |
| `results/phase_6_1/shards` (2 412 files, 12.65 GB) | `results/phase_6_2/shards_ws/` | **verified**: 0 missing, 0 mismatch |
| `results/phase_6_2/gf_lap` (47 421 files, 1.8 GB) | identical to the laptop's own `results/phase_6_2/gf/data/` (the laptop's goal-free share; only the COMPLETE marker is not copied) | **verified** (all data files match by size) |
| `results/phase_6_2/l1data` (2 files, 6.8 GB; per-step training data, regenerable from phase_6_1 data with scripts/v61/l161.py) | **not on the laptop** (laptop disk: 15 GB free after the mirror) | -- (user decision pending: free space or external disk) |
| `results/phase_6_2/tab3` (13 269 files, 5.0 GB; Table III shards / subsets, regenerable with scripts/v62/tab3_62.py) | partial: 8 443 of 13 269 files in the laptop's own `results/phase_6_2/tab3` | -- (4 826 files missing; same pending decision) |

Laptop-only data (not on the workstation unless listed above): the laptop's coverage and goal-free shares (`results/phase_6_2/cov`, `results/phase_6_2/gf`), the Phase 6.1 branch stores under `results/phase_6_1/data/br` (raw counterfactual branches), its own closed-loop and selection records under `results/phase_6_1/checks`, and the figure libraries under `~/Documents/KTH/method_figs_62*/` (render-only replays of logged rollouts; code scripts/v62/figs62*.py, provenance.jsonl in each). Paper figures (draw.io sources and PDFs) are in `~/Downloads` on the laptop, not in git.

## 7. Known caveats for a later reader

1. TEST62 informed decision D1 (flow matching chosen over DDIM, spread, H = 2, DAgger); the reported ours row is the chosen variant on the same test set.
2. The same 360 test tasks recur in every seed; pooled p-values over seeds treat them as independent and are indicative only.
3. Oracle MPC has one seed (no learned model). Diffusion Policy is skill-level and model-free, trained on matched decisions.
4. Table III compares schemes at an equal *simulation* budget (simulated control steps), not equal transition counts: L100 = 123 941 (ours) /
   130 490 (coverage) / 126 900 (goal-free) samples. Only L100 has three seeds; L200 / L300 have seed 0 (coverage and ours only).
5. Table III models overfit after 10-12k of 40k steps; the best-validation checkpoint is used for every scheme (same recipe).
6. Goal-free data: 204 laptop combinations were collected twice in part (laptop completion and a workstation top-up started on a stale
   partial copy); the subset rule (time-ordered prefix within the budget) keeps the budget equal. Data of both are on disk.
7. Table IV: selection uses a shorter controller (16 decisions, K 4) than evaluation (48 decisions, K 8); 154-158 of 180 evaluation tasks are
   valid in every row; two earlier designs (`SEL62_*`) exist and must not be mixed with `SEL64_*`.
8. Per-step models were trained to 80k steps with the best validation loss at the last step (not fully converged; same budget for both).
9. The i9-13900K ran at its 100 C limit under full load during the runs; timings in the logs are not a clean throughput benchmark.
10. Evaluation scenes contain 0 or 1 fixture and exclude "stand a thin lying box upright" goals (repository standing rules).

## 8. Left as is (candidates for a later cleanup, nothing was deleted)

Smoke-test directories (section 4, last row); aborted model directories (section 2, last row); superseded Table IV design (`SEL62_*` runs,
1.1 GB of checks); `results/phase_6_2/tab3/src` symlink tree (rebuildable with `tab3_62.py links` / `gf-links`); the idle units
`bdex-p62c_orch` (coverage orchestrator with 0 workers), `bdex-p62_loadguard`, `bdex-p61_stats` on the workstation.
