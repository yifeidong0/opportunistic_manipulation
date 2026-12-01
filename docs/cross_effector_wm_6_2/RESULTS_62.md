# Phase 6.2 results (verified numbers only)

**Updated 2026-12-01 15:55 CET (workstation).** Every number names its run, model, split and denominator. Partial runs are marked partial.
Models: results/phase_6_2/models/<tag> (train62 / l162; best-validation checkpoint). Code commit at the time of the runs: see each row.

## 1. Trained models (workstation, RTX 4090)

| Tag | Experiment | Data | Steps | Best validation loss (step) |
|---|---|---|---|---|
| O62_s0 | E1.1 s0 OMO-WM, all data ("OMO-WM (all data)" row, E41) | all v3 + v2 of both machines, 4 486 729 samples (v3 3 632 616, v2 854 113), 1 206 combinations, input-side weights | 80 000 | 0.1744 (72 000) |
| O62m_s0 / s1 / s2 | E1.1m matched OMO-WM (Table I / II OMO-WM row, E41) | per-step subset K = 2500 (workstation roots), about 0.94 M samples, train61 defaults (--plain) | 80 000 / 40 000 / 40 000 | 0.1983 (34 000) / 0.1996 (26 000) / 0.2027 (26 000) |
| P62_l1dit_s0 | E1.2 s0 per-step diffusion WM | per-tick data of the same subset (924 926 episodes, 29.76 M ticks) | 80 000 | 0.2603 (78 000) (l162 metric; not comparable with the OMO-WM loss) |
| P62_l1mlp_s0 | E1.3 s0 per-step PETS-style ensemble | same | 80 000 | 0.5664 (80 000) (l162 metric) |

## 2. Table II -- offline prediction error of O62_s0 (all-data OMO-WM), run results/phase_6_2/evalood (evalood61, 12-01 15:50)

Rows: planning-time inputs of recorded candidates (pc55b.build). in_domain = train61 validation roots (sha256(cell|task|root) % 32 == 7,
never trained on); the four OOD splits = E2.1 OOD candidate set (208 roots, oodset61). Prediction = most likely mode of 8 DDIM samples.
Baseline "no motion" = the object stays where it is. Errors are medians over non-lost transitions.

| Split | n | Rotation error, deg (ours / no motion) | Rotation error on face changes, deg (ours / no motion) | COM error, cm (ours / no motion) | Face-change AUROC | Face-change accuracy (ours / no motion) | Loss AUROC |
|---|---|---|---|---|---|---|---|
| in-domain v3 | 113 736 | 13.8 / 22.8 | 23.2 / 90.0 | 2.18 / 4.80 | 0.926 | 0.892 / 0.793 | 0.958 |
| in-domain v1 / v2 | 31 685 | 16.2 / 22.8 | 53.7 / 89.9 | 2.39 / 5.18 | 0.886 | 0.890 / 0.852 | 0.955 |
| unseen combination | 5 069 | 15.8 / 20.1 | 77.4 / 90.7 | 2.54 / 5.04 | 0.871 | 0.932 / 0.917 | 0.959 |
| held-out physics | 2 108 | 15.6 / 21.4 | 67.8 / 91.3 | 2.59 / 4.69 | 0.857 | 0.852 / 0.829 | 0.917 |
| OOD tool | 7 023 | 16.2 / 23.7 | 50.1 / 89.4 | 2.48 / 4.87 | 0.912 | 0.890 / 0.821 | 0.931 |
| OOD object | 4 721 | 18.9 / 23.8 | 88.2 / 90.5 | 3.15 / 5.55 | 0.755 | 0.805 / 0.797 | 0.897 |

### 2b. Matched OMO-WM O62m_s0 (the Table II OMO-WM row, E41), same rows and metrics

| Split | n | Rotation error, deg | Rotation error on face changes, deg | COM error, cm | Face-change AUROC | Face-change accuracy | Loss AUROC |
|---|---|---|---|---|---|---|---|
| in-domain v3 | 113 736 | 15.1 | 28.1 | 2.35 | 0.920 | 0.887 | 0.938 |
| in-domain v1 / v2 | 31 685 | 17.4 | 59.2 | 2.53 | 0.881 | 0.885 | 0.939 |
| unseen combination | 5 069 | 17.1 | 77.5 | 2.68 | 0.850 | 0.926 | 0.867 |
| held-out physics | 2 108 | 16.0 | 68.7 | 2.67 | 0.850 | 0.850 | 0.918 |
| OOD tool | 7 023 | 17.8 | 58.5 | 2.67 | 0.906 | 0.880 | 0.914 |
| OOD object | 4 721 | 17.3 | 89.6 | 3.06 | 0.748 | 0.812 | 0.913 |

Matched (0.94 M samples) vs all data (4.49 M): rotation error 1-2 deg higher on most splits (in-domain v3 15.1 vs 13.8; OOD tool 17.8 vs 16.2;
OOD object 17.3 vs 18.9), face-change AUROC within 0.02 except unseen combination (0.850 vs 0.871), loss AUROC lower on unseen combination
(0.867 vs 0.959). Single seed each; no significance claimed.

Pending for Table II: per-step DiT (running), GiC flow matching (laptop, after E3.1), Spearman rho and
regret (rank62, laptop).

## 3. Table I -- planning success of O62_s0 at H = 1 (run E16h1_O62_s0, PARTIAL)

Phase 6.1 Ours controller (scripts/v61/wscheck61.py --method wm, v3 generator --contact3, 48 decisions, hinge selection, pool-mult 2,
kin-check), TEST62 (frozen), scored = first 72 trials with a valid goal per split in TEST62 order (in-order prefix; invalid goals excluded);
seed 0. Outputs results/phase_6_1/checks/E16h1_O62_s0/, per-tick logs kept.

| Split | Success (scored) | State |
|---|---|---|
| in_domain | 48 / 72 (66.7 %) | final |
| unseen_combination | 43 / 72 (59.7 %) | final |
| ood_tool | 24 / 47 so far | partial |
| ood_object, heldout_physics | -- | pending |

By task (in_domain + unseen_combination, all valid finished trials): reposition 48 / 63, reorient 34 / 49, repose 22 / 52. No baseline on
TEST62 yet (matched O62m_s0 queued next; oracle, per-step DiT, PETS-style, DP pending), so no comparison is claimed.
