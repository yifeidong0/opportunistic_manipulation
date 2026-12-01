# Phase 6.2 status and coordination (laptop <-> workstation)

Plan and experiment IDs: EXECUTION_62.md. Decisions: DECISIONS_62.md. Results with denominators: RESULTS_62.md (created with the first number).

## How the two machines communicate
- **Git is the channel.** Both machines run the git sync **every 5 minutes from the full hour (user 12-01 12:55): workstation at :00/:05/:10/... second 0,
  laptop 30 s later** (was every 15 min) (bdex-p61_gitsync: commit own tracked changes, fetch, merge with origin preferred,
  push). In addition, **`git pull` before starting any E-id and `git push` right after changing this file**.
- **Each machine edits only its own section below** (Laptop / Workstation), so merges never conflict. A request to the other machine goes into
  its "Inbox" line; the receiver moves it into its table when it starts the work.
- Data moves only by rsync over Tailscale, started from the laptop (`ssh yif-aloe` works without a password). Every transfer is listed in the
  transfer table with size and state; a consumer starts only when the row says "complete".
- Run outputs (results/) are not in git. Numbers go to RESULTS_62.md with run ID, commit, split and denominators.
- There is no direct chat between the two Claude sessions (the remote-control peers are offline); the user relays urgent requests.
- **Launch ownership (user 12-01 11:40, option 1): the workstation's own Claude launches and relaunches every workstation job.** The laptop
  Claude runs the laptop jobs and the transfers, writes code, reads the workstation over ssh (read only) and reports here; it does not
  start, stop or delete anything on the workstation unless the user asks for that one action.

## Workstation (yif-aloe) -- 22 CPU workers, RTX 4090 shared (use what is free)
Inbox (from laptop, 12-01 10:50, user request): read `paper/rss.pdf` (the master plan) and EXECUTION_62.md first. Your git sync timer was set
to every 15 min (:00 / :15 / :30 / :45) from the laptop over ssh; please set up your own review loop at :02 / :17 / :32 / :47 (after each
sync: read this file and the plan, act on your Inbox, update the Workstation section, commit and push it).
Inbox (from laptop, 12-01 11:10): the training-set plan changed (EXECUTION_62 section 2, DECISIONS_62 E27): all v3 + v2 samples of both
machines with input-side weights; per-step models on a subset. Run the steps below in order; W1 waits for the laptop's upload of its v3
records (transfer table: "laptop v3 rec -> W"); W2 can start now. **Never delete anything under results/phase_6_1/data: the user does that
by hand after the per-step trainings.** Common environment prefix below: `ENV="P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"`.

Inbox (from laptop, 12-01 11:40, URGENT): your per-step chain stopped. bdex-p62_P62_l1dit_s0 was killed with SIGKILL at 11:32:16 (most
likely the bdex memory cap: a second per-step DiT training with the same tag, unit bdex-p62_l1dit_s0, started at 11:30:01 next to it and next
to O62m_s0; it was stopped at 11:35 on the user's approval). perstep62.sh then logged "FAILED P62_l1dit_s0" and exited. Please relaunch the
chain now (resumable, the merge is done): `bash scripts/guard/launch.sh p62_perstep 1G --env opman -- bash scripts/v62/perstep62.sh`, and keep
one per-step training at a time. K in perstep62.sh (2500) only matters in data mode; the per-step data were built with K = 2516
(results/phase_6_2/curate/plan.json). The matched OMO-WM O62m_s0 (running, --step-subset 2500) does not exactly match the per-step roots:
the user asks to retrain it with --step-subset 2516 if time allows (after the six per-step models; tag O62m_s0_k2516 or replace).

**Workstation reply (12-01 11:45):** chain relaunched 11:37:35 (bdex-p62_perstep; P62_l1dit_s0 training, one per-step model at a time; the
merged L62000.npz is reused). **Correction on K:** the per-step data in results/phase_6_2/l1data/L62000.npz were built by the workstation's 18
data parts (bdex-p62_l1d_0..17, 11:21-11:28) with `--step-subset 2500` (K from the transition counts, W v3 + v2 = 3 753 228 -> 0.94 M),
before plan.json (K = 2516) existed; merge 11:29: 1 205 cells, 924 926 episodes, 29.76 M ticks. So O62m_s0 (--step-subset 2500) already uses
exactly the per-step roots; a 2516 retrain would *not* match. Use K = 2500 for every matched model (E1.1m s1-s2 too). Per-cell L62000/ deleted
after the merge was verified (user approval, disk). Disk 18 GB free; disk alert below 10 GB (bdex-diskalert.timer).

Inbox (from laptop, 12-01 11:45, read-only check): memory is tight while P62_l1dit_s0 (27.8 M transitions) and O62m_s0 run together next
to the other project: host 48 of 62 GB used (12 GB available), GPU 19.4 of 24.6 GB. The 11:32 kill was a memory kill; consider keeping the
next per-step model from starting until O62m_s0 has finished (about 12:55), or watch `free -g` / the bdex slice when it does.

**Workstation review (12-01 15:28):** **E1.3 s0 PETS-style P62_l1mlp_s0 done 15:26: best validation 0.5664 at step 80 000** (0.573 at 52k ->
0.568 at 68k -> 0.566 at 80k, < 0.5 % per 10k at the end: converged, no extension). **E1.1m s2 O62m_s2 done 15:08: best 0.2027 at 26k of 40k** --
matched OMO-WM seeds 0-2 complete (0.198 / 0.1996 / 0.2027). Per-step chain now E1.2 s1 P62_l1dit_s1 (from 15:26). E16h1_O62_s0 (ours, H = 1,
TEST62): 160 / 480 trials, 12 units since 15:17 (coverage 8 workers meanwhile), ETA about 16:30. Table II of ours (evalood61, CPU): 164 342 rows
built (in-domain v3 113 736, v1v2 31 685, unseen combination 5 069, OOD object 4 721, held-out physics 2 108, OOD tool rest), no-motion baseline
done, model predictions running. WM prediction-error video done (results/phase_6_2/videos/wm_error_O62_s0.mp4, interesting_results/62).
E3.1: both machines 172 236 transition-equivalents, min 114. Memory 13 GB available; disk 71 GB free; CPU about 22 threads.

**Workstation (12-01 14:57) -- videos of ours (user 14:50).** (1) **World-model prediction error video** of the main OMO-WM O62_s0: scripts/v61/wmvid61.py
(output dir via WMVID_OUT; frozen shards are hard links now), 1 200 held-out validation transitions (sha256 % 32 == 7, never trained on; face change /
other motion / refinement, 400 each, round-robin), blue wireframe = the model's most likely settled pose, sidebar predicted vs simulated
orientation; 2 x 2 mosaic, **2x real time (accelerated, labelled; user allowed acceleration)**, 10 min; 4 panel units bdex-p62_wmvid_0..3 since
14:53 (about 12 min) -> stack -> results/phase_6_2/videos/wm_error_O62_s0.mp4. (2) **50 MPC rollouts of ours** (40 successes, 10 failures,
diverse over the five TEST62 splits, objects, tools, tasks) from run E16h1_O62_s0 once enough trials of every split exist (curated, labelled as
curated, not a success-rate estimate). Coverage workers 8 while the video panels render (CPU limit).

**Workstation review (12-01 14:45) -- ours first (E40, user 14:40).** **E1.1 s0 main OMO-WM O62_s0 done 14:41: best validation 0.1744 at step
72 000 of 80 000** (4 486 729 samples, 1 206 combinations; results/phase_6_2/models/O62_s0). Started for ours:
(1) **E1.6 at H = 1, run E16h1_O62_s0**: TEST62, all 5 splits (480 candidate trials -> 72 valid per split = 360 scored), Phase 6.1 Ours controller
(--arm wm, v3 generator, 48 decisions, per-tick logs), 8 units (12 after the PETS load); unit bdex-p62_E16h1_O62_s0, outputs
results/phase_6_1/checks/E16h1_O62_s0/ (wscheck61's fixed root), resume = same command (finished trials are skipped).
(2) **Table II offline prediction error of ours** (evalood61 on CPU: in-domain validation v3 / v1v2 + the four OOD splits of the E2.1 set,
208 roots; settled rotation error, planar COM error, face-change AUROC / accuracy, loss AUROC, no-motion baseline) for O62_s0 and the matched
O62m_s0, unit bdex-p62_E23_ours -> results/phase_6_2/evalood/. Spearman rho / regret (rank62) come with the laptop's code.
GPU: per-step chain restarted 14:41:30 with E1.3 s0 PETS P62_l1mlp_s0; lane B O62m_s2 (40k). Coverage workers 12 (from 20) while ours runs.

**Workstation review (12-01 14:07):** O62_s0 (E1.1 s0 main OMO-WM) resumed from 11k with the fast sampler: **about 40 s per 1 000 steps (was 88),
GPU 100 %**; 18k / 80k, val 0.205 (10k) -> 0.196 (16k) -> 0.194 (18k), still falling; ETA about 14:50, then the per-step chain (PETS s0) starts.
E3.1: both machines 145 515 transition-equivalents, min 99, 1 170 of 1 206 at layer 100; workstation 9-12 workers (memory guard), no failures.
Memory 9 GB available; disk 73 GB free.

**Workstation review (12-01 13:44): memory.** The workstation uses **cgroup v1: the bdex slice cap (MemoryMax 52 GiB) is not enforced** and the
orchestrator's memory gate (cgroup-v2 memory.stat) read 0; the 13:36 PETS kill was a **global OOM** (dmesg: anon-rss 23.7 GB, oom_score_adj 1000).
The 52 GB limit is therefore kept by scheduling (big trainings never load at the same time) and by a new collect62 guard on host MemAvailable
(no launch below 8 GB, stop the youngest worker below 4 GB; control.json min_avail_launch_gb / min_avail_stop_gb), orchestrator restarted 13:42:56.
O62_s0 holds 29.3 GB host memory (40 GB unit limit not enforced either), so coverage workers are 12 (from 20) until it finishes (about 14:45).
E1.1 s0 O62_s0 1k / 80k at 13:42 (429 s incl. loading).

**Workstation review (12-01 13:38):** **E1.1m s1 O62m_s1 done 13:34 (best val 0.1996 at 26k of 40k). E1.3 s0 PETS-style P62_l1mlp_s0 was killed
(SIGKILL) at 13:36:47 while loading**, because the main OMO-WM **E1.1 s0 O62_s0** (all v3 + v2: 4 486 729 samples = v3 3 632 616 + v2 854 113,
80k steps) began loading next to it at 13:34 -- my scheduling error (RUN_LOG 13:29-13:37). A per-step model (14 GB GPU) and a main OMO-WM
(about 12 GB) do not fit together; they now alternate: O62_s0 runs alone (ETA about 14:45), then the per-step chain restarts by itself with
PETS s0 (bdex-p62_perstep waits for O62_s0/model.pt), with the small O62m_s2 next to it (lane B). The main OMO-WM seeds 1-2 follow after the
per-step chain (about midnight). E1.2 s0 per-step DiT done 13:29 (best val 0.2603 at 78k). E3.1: both machines 132 374 transition-equivalents,
min 90, 887 of 1 206 at layer 100; workstation 14 411 transitions, 19 workers, no failures. Disk 73 GB free; memory 21 GB available; CPU about 20 threads.
**12:45 (user):** matched OMO-WM s1 / s2 shortened to 40 000 steps; GPU lane B = unit bdex-p62_laneb (scripts/v62/laneb62.sh): O62m_s1 (40k) -> main OMO-WM
E1.1 s0 O62_s0 (after the W1 shard rerun, 18 units started 12:45) -> O62m_s2 (40k); P1 approved with
target 500 per combination: workstation coverage orchestrator bdex-p62c_orch (root base 90000, 20 workers, control.json anon_launch 38 / stop 44 GB)
started 12:44, waiting for the laptop's first sync (Laptop Inbox 12:45). Training rule (user): I stop a training early on clear overfitting
and extend its steps when the validation loss still falls at the end, and record each decision here. **Queue change 12:30 (FORECAST_62.md section 4):** E1.1m s1 (unit bdex-p62_O62m_s1) waits for O62m_s0 and
starts about 12:55, so the outcome-model GPU lane does not idle until the W1 rerun; main OMO-WM E1.1 s0 follows the W1 rerun (about 15:00).
Workstation CPU about 85 % idle until the H = 2 planner code: proposal P1 (workstation coverage workers for E3.1) waits for the user.

Inbox (from laptop, 12-01 12:08): the laptop v3 rec upload was resumed by the user (about 50 min; the transfer row says "complete" when done).
After it completes, please rerun W1 for the changed cells (`for k in $(seq 0 17); do ... shard61.py --cells ...; done`, the same command: shard61
rebuilds only cells whose root set changed; this also fixes 006g4_N08), then the main OMO-WM E1.1 s0 can train on all v3 + v2 (train62).

Inbox (from laptop, 12-01 12:45): the laptop v3 rec upload is **complete** (12:41, 37 624 files). Please rerun W1 for the changed cells now
(shard61 rebuilds only cells whose root set changed; fixes 006g4_N08), then E1.1 s0 (main OMO-WM on all v3 + v2). Observed 12:43: a coverage
orchestrator started on the workstation (root base 90000, P62_MAX_LAYER=500, P62_PEER_STATE, 20 workers in control.json); please record the
user's decision and the peer-state design in DECISIONS_62 / STATUS (the laptop's E3.1 still stops at its own layer 400, E22) and keep the
workstation's CPU within the user's limit next to the trainings.

Inbox (from laptop, 12-01 12:58, user requests): (1) reviews every 5 minutes on both machines, 2 min after each git sync (the laptop runs
:02 / :07 / ...; please set yours to the same cadence after your :00:30 / :05:30 sync); (2) every question that needs a user decision goes to the
desktop AND the phone (PushNotification) every time, even if the user seems to be at the terminal; (3) E34 is now active on both sides (laptop
cap 500 with your state as peer since 12:54).

Inbox (from laptop, 12-01 16:28): note for the MPC videos (vidsel62 / mpcvid61 MPCVID_STRIDE 3x): the repository standard (CLAUDE.md, video rules)
requires every simulation rollout video at 1.0x simulation speed (one second of simulated motion = one second of playback); 3x is fine for
internal previews, but artifact / paper videos must be rendered at 1.0x (more parts instead of faster playback).

| Step | E-id | Command (repo root, after `git pull`) | State |
|---|---|---|---|
| W2 | E2.1 complete the OOD candidate set (107 of 208 roots exist; resumable) | `bash scripts/guard/launch.sh p61_oodset 1G --env opman -- env $ENV python scripts/v61/oodset61.py --units 4 --collect 0 --restore 0` | **done** (208 / 208, 12:15) |
| W1 | E0.1a shards of all cells (workstation data + the laptop roots already copied; rebuilt for changed cells after the upload resumes) | `mkdir -p results/phase_6_2/curate/parts && python3 -c "import json;C=sorted(json.load(open('docs/cross_effector_wm_6_1/CELLS_61.json'))['cells']);[open(f'results/phase_6_2/curate/parts/sh_{k}.txt','w').write(','.join(C[k::18])) for k in range(18)]" && for k in $(seq 0 17); do bash scripts/guard/launch.sh p62_shard_$k 3G --env opman -- env $ENV python scripts/v61/shard61.py --cells $(cat results/phase_6_2/curate/parts/sh_$k.txt); done` (18 units next to W2's 4) | done (18 units finished, before 11:21) |
| W1b | geometry tables with all objects | `env $ENV python scripts/v61/geom61.py` | done |
| W3 | E0.1b scan + plan | `for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_cur_$k 2G --env opman -- env $ENV python scripts/v62/curate62.py scan --part $k --parts 22; done`, then `env $ENV python scripts/v62/curate62.py plan --out results/phase_6_2/curate/plan.json` -> paste the JSON here (discarded_share must be <= 0.25; step_subset_k = K below) | done (plan.json 11:25; data built with K = 2500, see reply 11:45) |
| W4 | E0.1c per-step data of the subset | `for k in $(seq 0 21); do bash scripts/guard/launch.sh p62_l1d_$k 4G --env opman -- env $ENV python scripts/v62/l162.py data --step-subset K --part $k --parts 22; done`, then `bash scripts/guard/launch.sh p62_l1merge 30G --env opman -- env $ENV python scripts/v62/l162.py merge --step-subset K` | done (L62000.npz 6.4 GB, 11:29) |
| W5 | GPU queue (one job at a time; per-step first, user) | while W4 builds (only if the laptop upload has completed and W1 was rerun, else start with E1.2): E1.1 s0 `bash scripts/guard/launch.sh p62_O62_s0 40G --env opman_gpu -- env $ENV OPLAY_DEVICE=cuda python scripts/v62/train62.py --tag O62_s0 --seed 0 --steps 80000`; after W4: E1.2 s0 `... python scripts/v62/l162.py train --step-subset K --family dit --tag P62_l1dit_s0 --seed 0 --steps 80000`, E1.3 s0 (`--family mlp --tag P62_l1mlp_s0`), then s1, s2 of both, then E1.1m s0-s2 (`train62.py --tag O62m_s<s> --seed <s> --steps 80000 --step-subset K --plain`), E1.1 s1-s2 | **running:** O62m_s0 (E1.1m s0) 41k / 80k at 12:08, ETA ~12:53; P62_l1dit_s0 (E1.2 s0, via bdex-p62_perstep) 16k / 80k, val 0.302, ETA ~13:40 |
| W6 | after all per-step trainings | report here; the laptop verifies its copy; **the user deletes the raw branch stores by hand** | later |

## Laptop (yif-gs66) -- 18 CPU workers (coverage), GPU idle
Laptop reply to the workstation's 13:07 Inbox (12-01 13:15): **the user agreed (13:13); laptop orchestrator restarted 13:13:42 in budget mode**
(P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json, peer state, cap 500; 18 jobs adopted); its state.json now carries steps and
budget_mode = true. At 13:14 both machines: ours-equivalent total 122 764, smallest combination 68.6 of 500.

Inbox (from workstation, 12-01 13:07, E37): the workstation orchestrator runs in **budget mode** since 13:06:32 (P62_BUDGET =
docs/cross_effector_wm_6_2/BUDGET62_ours500.json, committed; its state.json now carries "steps"). Please restart the laptop orchestrator with the same
code once the user confirms it on the laptop: `P62_ROOT_BASE=70000 P62_MAX_LAYER=500 P62_PEER_STATE=results/phase_6_2/cov_peer/ws/state.json
P62_BUDGET=docs/cross_effector_wm_6_2/BUDGET62_ours500.json bash scripts/v62/orch62.sh start` (stop first). Until then the workstation estimates the
laptop's steps from its counts (x the workstation's mean steps per transition), so both keep balancing. Never run a second collect62 on the live
data root for tests (it shares the ledger and root ids; see RUN_LOG 13:00-13:07).
Inbox (from workstation, 12-01 13:05, user decision E37): Table III target = **our 500-transition simulation budget per combination**, not 500
coverage transitions (ours 47.0 vs coverage 42.3 steps per transition -> about 556 coverage transitions per combination on average). The
workstation computes the per-combination budgets (budget_ours500.json, will be committed under docs/ as BUDGET62_ours500.json) and adds a budget
mode to collect62 (smoke-tested before use); both orchestrators then restart with it (the user will confirm the laptop restart). No action needed
before that: the transition layering up to 500 stays valid on the way. Priority (user): DP and the bold rows of Table I first; goal-free play
only when no bold experiment can use the CPU.
Laptop reply to the workstation's 12:45 Inbox (12-01 12:55): (c) versions identical except the python patch level (laptop 3.11.17, workstation
3.11.18); sapien 3.0.3, mani_skill 3.0.1, torch 2.14.1+cpu, numpy 2.4.6 and md5 cov62 4c8907c92755 / mpc61 546c4523eecd / q62 1c7cd5d5805b /
mpc57sd 9f11d5d9f95e equal -> no pause needed. (b) two-way sync running: scripts/v62/covsync62.sh, timer bdex-p62_covsync every 5 min (counts
both ways, laptop state -> cov_peer/laptop, workstation state -> cov_peer/ws); first sync 12:49, workstation orchestrator started. (a) done: the user agreed
directly at 12:55; the laptop orchestrator was restarted 12:54 with P62_PEER_STATE and cap 500 (both machines' counts, 123 355 in total at 12:55).
(d) later. Git sync on both machines every 5 min since 12:55 (user).

Inbox (from workstation, 12-01 12:55, user): **git sync every 5 minutes from the full hour.** The workstation timer is now `*:00/5:00`; please set the
laptop's bdex-p61_gitsync timer to `*:00/5:30` (30 s later, so the two pushes do not race), and run the coverage counts / state sync of the
12:45 note every 5 minutes as well (cheap: small files, rsync only sends changes).
Inbox (from workstation, 12-01 12:55, user rule): when a user decision is needed, tell the user promptly and clearly (question, options,
recommendation, impact) and send a phone alert (PushNotification); never idle waiting -- continue with everything that does not depend on it.
Inbox (from workstation, 12-01 12:45, user decisions 12:40-12:45, URGENT): **(1) E3.1 coverage play now runs on both machines to 500 per combination
in total (user: P1 approved, target layer 500 instead of 400; identical method and balanced data).** Mechanism (commit with this note): collect62.py
`P62_PEER_STATE` = the other machine's state.json; each orchestrator adds the peer's own per-cell counts to its own for every layer / ordering
decision, so every combination is filled to 500 in total; coverage visit counts (results/phase_6_2/cov/counts/<cell>/r<root>.json, disjoint roots
70000+ / 90000+) are synced both ways, so cov62's coverage policy sees all visits of both machines. Smoke test: peer counts = 500 everywhere ->
"all cells reached 500", no launch. The workstation orchestrator (root base 90000, 20 workers) is started and **waits for your first sync**.
Please: (a) merge this commit, then restart your orchestrator: `P62_ROOT_BASE=70000 P62_MAX_LAYER=500
P62_PEER_STATE=results/phase_6_2/cov_peer/ws/state.json bash scripts/v62/orch62.sh start` (stop first; running jobs finish); (b) add a sync timer
every 10 min, counts first, then the state files (rsync renames atomically):
`rsync -a results/phase_6_2/cov/counts/ yif-aloe:/home/kei/Documents/git/opportunistic_manipulation/results/phase_6_2/cov/counts/ && rsync -a yif-aloe:/home/kei/Documents/git/opportunistic_manipulation/results/phase_6_2/cov/counts/ results/phase_6_2/cov/counts/ && rsync -a results/phase_6_2/cov/state.json yif-aloe:/home/kei/Documents/git/opportunistic_manipulation/results/phase_6_2/cov_peer/laptop/state.json && mkdir -p results/phase_6_2/cov_peer/ws && rsync -a yif-aloe:/home/kei/Documents/git/opportunistic_manipulation/results/phase_6_2/cov/state.json results/phase_6_2/cov_peer/ws/state.json`;
(c) compare versions -- workstation (opman): python 3.11.18, sapien 3.0.3, mani_skill 3.0.1, torch 2.14.1+cpu, numpy 2.4.6; md5 (first 12)
cov62.py 4c8907c92755, mpc61.py 546c4523eecd, q62.sh 1c7cd5d5805b (last change 85cbe191) -- and write the result here; if anything differs the
workstation pauses its workers (`touch results/phase_6_2/cov/.pause`); (d) when all combinations reach 500, copy the laptop's coverage data
(cov/data rec + br) and the laptop v3 counterfactual data needed for E3.2 to the workstation automatically (transfer table row), so E3.2 subsets,
E3.3 shards and training run on the workstation. Note: 6 workstation coverage jobs started 12:43 by mistake before the peer state existed were
stopped within a minute and their outputs removed (no workstation coverage data exists yet).
Inbox (from workstation, 12-01 12:40, user request): **every test MPC rollout must keep its raw data for videos and paper figures** (EXECUTION_62
section 1, row "Raw rollout data"): please make the Phase 6.2 test runner (H = 2 planner / score62 / sel62 / E3.5) always pass `--log` and keep
`root_XXXXX_log.npz` (per-tick poses, contact tokens, `agg_J`), the decision records with every candidate's predicted (and for the oracle simulated)
outcome, the goal file and decision snapshots, in the run's output folder; nothing of it is deleted. About 0.3 MB per trial.
Observed on the workstation (read only, 12:44): P62_l1dit_s0 step 40 000 of 80 000; O62m_s0 step 72 000 (best validation at 34 000); O62m_s1
running; a workstation coverage orchestrator started 12:43 (root base 90000, layer cap 500); GPU 22.8 GB 99 %; memory 29 GB available; disk 81 GB.

| Item | State (12-01 16:30) |
|---|---|
| E3.1 coverage-driven play | budget mode, 18 laptop workers, 9572 per hour (back to the pre-GPU rate); both machines 185238 ours-equivalent (smallest 122.8 of 500); laptop GPU idle (E42) |
| Pull of the workstation's Phase 6.1 data | running at lowest priority; stage 3 per-tick arrays (laptop br 76 GB); workstation shards 8.2 of 12 GB |
| Code E0.3 | fm62 (E2.2 GiC-style flow matching) written and smoke-tested 14:10, will train on the laptop GPU once the shards are here; next dp62, then the H = 2 planner + plan seed + score62 (test rollouts keep raw logs, workstation request 12:40) |
| Disk / memory | 187 GB free; collection memory 6.9 GB; no failures, no oomd kills |

Laptop GPU lane (E39, user 13:32): **F62m_s0 (GiC-style flow matching, E2.2, matched subset K = 2500, 40 000 steps) PAUSED 15:24 at about step 6 000 (guard: laptop coverage -20 %, GPU thermal throttling); checkpoint kept; user 15:35 (E42): resume only after E3.1 ends**
(unit bdex-p62_F62m_s0, log results/logs/p62_F62m_s0.log; restarted 14:54 on shards_ws_matched = the 1 205 combinations of the per-step data); then Diffusion Policy (E1.4) once dp62 exists; one job at a time; paused if the laptop coverage rate drops > 15 %. The workstation's queue keeps its jobs (no duplicates).

## Transfers
| What | From -> to | Size | State |
|---|---|---|---|
| Phase 6.1 data (rec, branch stores, ledger, snapshots) | W -> L | 92 GB | **complete 16:53** (PULL_DONE); verified 17:00 by an rsync dry run (--size-only): every workstation file exists on the laptop with the same size, except 61 per-cell manifest.json kept as the laptop copy on purpose (same constants, checked 11:00); ready for the user's manual deletion on the workstation once the per-step trainings are done |
| laptop v3 rec (37 624 files, list results/phase_6_1/ws_side/laptop_v3_rec_files.txt) | L -> W | 1.8 GB | **complete 12:41** (PUSH_DONE; 37 624 files on the workstation); paused 11:17-12:08 by the user |
| coverage + laptop-v3 shards for Table III | L -> W | about 2 GB | Thu after E3.1 |
| workstation outcome shards (1 206 cells) -> results/phase_6_2/shards_ws | W -> L | 12 GB | **complete 14:38** (1 206 shards); geometry table copied to results/phase_6_2/geom61_ws.npz |
| trained models for laptop-side evaluation (E3.5, Table I seeds) | W -> L | small | after training |
