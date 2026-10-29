# Experiment matrix (what is run, with which data, and what each cell can and cannot show)

All conditions: one prescribed effector per run, table always present, 10 Hz control, goal-free play, held-out evaluation set of
10 declared starts × 3 goal classes (yaw-90, yaw-180, flip-90) = 30 closed-loop trials, success = SO(3) error ≤ 30° held 0.3 s.
Budgets are control ticks of play (0.1 s each). Exploratory rates (n = 30) carry Wilson 95 % intervals; no significance claims.

## Substage 1 — minimal feasibility (jaw, no step)
| Cell | Data | Model | Evaluation | Question |
|---|---|---|---|---|
| A1 jaw play, no teacher | 10 000 ticks | WM-separate(jaw) | CEM-MPC, 30 trials | can jaw/table interaction reorient the cube at all? |
| A2 jaw play, teacher contact prior | 10 000 ticks | WM-separate(jaw, teacher data) | CEM-MPC, 30 trials | does the optional teacher change coverage / downstream success? |
| A0 TCP random walk | 10 000 ticks | — | coverage only | is contact-targeted play better than flailing? |
| baselines | — | persistence model / none | random-candidate, static, persistence-MPC | does the learned model matter? |
| horizon ablation | — | WM-separate(jaw) | CEM horizon 30 × 64 candidates (same compute) | is the 1.5 s horizon myopic? |

## Substage 2 — cross-effector, no step
| Cell | Data | Model | Evaluation |
|---|---|---|---|
| box play | 10 000 ticks | WM-separate(box) | CEM, 30 trials |
| apple play | 10 000 ticks | WM-separate(apple) | CEM, 30 trials |
| shared | jaw + box + apple (30 000 ticks, per-condition balanced) | WM-shared (geometry only) | CEM on each effector, 30 trials each |
| shared-ID | same | WM-shared + one-hot ID | held-out prediction error only |
| shared-no-contact | same | WM-shared without contact tokens | prediction error + CEM on jaw and apple |
| random-candidate | — | — | box, apple |
Caveat stated on the page: WM-shared sees 3× the total data of WM-separate; the matched quantity is per-effector data (10 000 each).

## Substage 3 — 3 effectors × {no step, step}
| Cell | Data | Model | Evaluation |
|---|---|---|---|
| six conditions | 6 000 ticks each (both fixture conditions have real data) | WM-shared6 | CEM on all six, 30 trials each |
| separate step models | jaw/step, apple/step, box/step | WM-separate | CEM on jaw/step, apple/step |
| random-candidate | — | — | jaw/step |
A8 = same effector, step vs no step, with the same shared model.

## Phase 4 — transfer jaw → apple (no step) and teacher decision
| Arm | Archive init | WM init | Apple ticks n |
|---|---|---|---|
| both | jaw semantic bins | jaw WM + balanced jaw replay | 1000, 2500, 5000 |
| wm_only | empty | jaw WM + replay | 1000, 2500, 5000; n = 0 zero-shot (OOD diagnostic) |
| archive_only | jaw bins | scratch | 1000, 2500, 5000 |
| scratch | empty | scratch | 1000, 2500, 5000 |
Primary metric: apple SR@30° vs n (new-effector ticks), with the 10 000 jaw ticks reported as source cost. Censored if no arm
reaches the prespecified threshold q = 40 % SR@30°.
