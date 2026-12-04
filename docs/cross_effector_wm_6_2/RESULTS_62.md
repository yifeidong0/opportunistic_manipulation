# Phase 6.2 results (verified numbers only)

**Updated 2026-12-01 15:55 CET (workstation).** Every number names its run, model, split and denominator. Partial runs are marked partial.
Models: results/phase_6_2/models/<tag> (train62 / l162; best-validation checkpoint). Code commit at the time of the runs: see each row.

## 1. Trained models (workstation, RTX 4090)

| Tag | Experiment | Data | Steps | Best validation loss (step) |
|---|---|---|---|---|
| O62_s0 | E1.1 s0 OMO-WM, all data ("OMO-WM (all data)" row, E41) | all v3 + v2 of both machines, 4 486 729 samples (v3 3 632 616, v2 854 113), 1 206 combinations, input-side weights | 80 000 | 0.1744 (72 000) |
| O62_s1 | E1.1 s1 OMO-WM, all data | as O62_s0 | 80 000 | 0.1729 (78 000) |
| O62_s2 | E1.1 s2 OMO-WM, all data | as O62_s0 | 80 000 | 0.1735 (78 000) |
| O62m_s0 / s1 / s2 | E1.1m matched OMO-WM (Table I / II OMO-WM row, E41) | per-step subset K = 2500 (workstation roots), about 0.94 M samples, train61 defaults (--plain) | 80 000 / 40 000 / 40 000 | 0.1983 (34 000) / 0.1996 (26 000) / 0.2027 (26 000) |
| P62_l1dit_s0 | E1.2 s0 per-step diffusion WM | per-tick data of the same subset (924 926 episodes, 29.76 M ticks) | 80 000 | 0.2603 (78 000) (l162 metric; not comparable with the OMO-WM loss) |
| P62_l1mlp_s0 | E1.3 s0 per-step PETS-style ensemble | same | 80 000 | 0.5664 (80 000) (l162 metric) |
| P62_l1dit_s1 | E1.2 s1 per-step diffusion WM | same | 80 000 | 0.2582 (80 000) (l162 metric) |
| P62_l1mlp_s1 | E1.3 s1 per-step PETS-style ensemble | same | 80 000 | 0.5677 (74 000) (l162 metric) |
| P62_l1dit_s2 | E1.2 s2 per-step diffusion WM | same | 80 000 | 0.2601 (80 000) (l162 metric) |
| P62_l1mlp_s2 | E1.3 s2 per-step PETS-style ensemble | same | 80 000 | 0.5681 (80 000) (l162 metric) |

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

### 2c. Per-step diffusion WM P62_l1dit_s0 (Table II per-step row; same subset as O62m_s0), same rows and metrics

Per-step predictions as at planning time (2 DDIM samples rolled out tick by tick from the plan state on the nominal command; evalood61 / pred61).

| Split | n | Rotation error, deg | Rotation error on face changes, deg | COM error, cm | Face-change AUROC | Face-change accuracy | Loss AUROC |
|---|---|---|---|---|---|---|---|
| in-domain v3 | 113736 | 21.5 | 69.0 | 3.07 | 0.737 | 0.850 | 0.825 |
| in-domain v1 / v2 | 31685 | 21.9 | 76.3 | 3.11 | 0.632 | 0.858 | 0.820 |
| unseen combination | 5069 | 20.7 | 86.8 | 3.16 | 0.578 | 0.908 | 0.881 |
| held-out physics | 2108 | 20.2 | 86.1 | 3.38 | 0.560 | 0.817 | 0.722 |
| OOD tool | 7023 | 23.4 | 77.3 | 3.32 | 0.647 | 0.834 | 0.823 |
| OOD object | 4721 | 21.7 | 86.5 | 3.55 | 0.544 | 0.795 | 0.716 |

**H2a offline, identical training data (O62m_s0 vs P62_l1dit_s0, seed 0 each):** the skill-level OMO-WM has lower median rotation error on all
six row sets (in-domain v3 15.1 vs 21.5 deg; OOD tool 17.8 vs 23.4), lower COM error on all six (2.35 vs 3.07 cm in-domain v3), and higher
face-change AUROC on all six (0.920 vs 0.737 in-domain v3; 0.748 vs 0.544 OOD object); the per-step model's rotation error is close to the
no-motion baseline (21.5 vs 22.8 deg in-domain v3). Loss AUROC: OMO-WM higher on five of six (per-step 0.881 vs 0.867 on unseen combination).
One seed per model; seeds 1-2 pending; no significance claimed.

### 2d. GiC-style flow matching F62m_s0 (Table II GiC row; our re-implementation: same DiT57 architecture, PointNet geometry, features and matched data as O62m_s0, only the generative objective differs -- rectified flow, Euler sampler), same rows and metrics

| Split | n | Rotation error, deg | Rotation error on face changes, deg | COM error, cm | Face-change AUROC | Face-change accuracy | Loss AUROC |
|---|---|---|---|---|---|---|---|
| in-domain v3 | 113736 | 14.2 | 20.6 | 2.29 | 0.925 | 0.896 | 0.938 |
| in-domain v1 / v2 | 31685 | 16.5 | 45.9 | 2.49 | 0.891 | 0.893 | 0.935 |
| unseen combination | 5069 | 16.5 | 69.7 | 2.71 | 0.854 | 0.930 | 0.891 |
| held-out physics | 2108 | 15.6 | 62.7 | 2.75 | 0.852 | 0.853 | 0.906 |
| OOD tool | 7023 | 17.0 | 35.5 | 2.62 | 0.914 | 0.896 | 0.922 |
| OOD object | 4721 | 17.9 | 89.6 | 3.12 | 0.707 | 0.806 | 0.880 |

**Finding (offline, seed 0 each):** with identical data and architecture, the flow-matching objective is on par with or better than the OMO-WM
diffusion (DDIM) objective on most row sets: median rotation error 14.2 vs 15.1 deg in-domain v3, rotation error on face changes 20.6 vs 28.1 deg
in-domain v3 and 35.5 vs 58.5 deg OOD tool; face-change AUROC within +-0.01 except OOD object (0.707 vs 0.748, OMO-WM better); loss AUROC mixed.
Both remain far better than the per-step DiT. Closed-loop success of the GiC model is not measured yet (needs an fm-sampling planner adapter;
pred61 would sample it with DDIM).

### 2e. Table II over three training seeds (evalood61, results/phase_6_2/evalood/<tag>_s{0,1,2}.json, final 12-01 23:46)

Each cell: median rotation error over all non-lost transitions, mean +- sd over seeds (deg) / median rotation error on face changes (deg, seed
mean) / face-change AUROC (seed mean). Rows of the matched data (Table II) plus the all-data OMO-WM for reference.

| Model | seeds | in_domain_v3 | unseen_combination | heldout_physics | ood_tool | ood_object |
|---|---|---|---|---|---|---|
| OMO-WM matched | 3 | 15.6±0.5 / 32 / 0.915 | 17.4±0.3 / 79 / 0.841 | 16.6±0.5 / 70 / 0.841 | 18.7±0.8 / 61 / 0.894 | 18.3±0.9 / 90 / 0.720 |
| GiC flow matching | 3 | 14.1±0.1 / 20 / 0.925 | 16.3±0.2 / 70 / 0.856 | 15.6±0.0 / 66 / 0.848 | 16.7±0.3 / 37 / 0.916 | 18.0±0.1 / 89 / 0.734 |
| per-step DiT | 3 | 21.4±0.3 / 67 / 0.739 | 20.3±0.4 / 86 / 0.591 | 20.0±0.2 / 81 / 0.606 | 23.3±0.1 / 76 / 0.649 | 22.1±0.8 / 86 / 0.555 |
| PETS-style | 3 | 24.1±0.1 / 50 / 0.833 | 24.3±0.3 / 81 / 0.684 | 24.5±0.1 / 75 / 0.744 | 26.2±0.1 / 67 / 0.775 | 29.1±0.6 / 79 / 0.665 |
| OMO-WM all data | 3 | 13.6±0.2 / 22 / 0.927 | 15.9±0.2 / 77 / 0.864 | 15.5±0.1 / 68 / 0.857 | 16.1±0.1 / 49 / 0.913 | 17.9±0.9 / 89 / 0.725 |

**Findings (3 seeds):** (a) the skill-level models (OMO-WM, GiC-style flow matching) beat both per-step models on every split and metric
(H2a offline holds over seeds). (b) **GiC-style flow matching (same architecture and data as the matched OMO-WM, rectified-flow objective) is
better than the matched OMO-WM on all five splits**: rotation error 14.1 vs 15.6 deg in-domain, 16.7 vs 18.7 OOD tool; rotation error on face
changes 20 vs 32 deg in-domain and 37 vs 61 deg OOD tool; face-change AUROC higher everywhere (OOD object 0.734 vs 0.720); seed spread of
the flow-matching model is smaller. It is about as good as the all-data OMO-WM with 4.8x less data. Closed-loop success of the flow-matching
model is not measured yet.

### 2f. Table II ranking columns (rank62, seed 0 models, workstation GPU, final 12-02 04:26)

Decision groups = all simulated candidates of one recorded decision (same rows as 2a-2e). Spearman rho between predicted and true goal cost; regret = true cost of the model's choice minus the best (deg / weighted cm); top-1 = choice within 5 of the best; random-choice regret = expected regret of a uniform choice.

### in_domain_v3: 2836 decision groups (random-choice regret 34.6494)

| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |
|---|---|---|---|---|---|
| O62m_s0 | 0.4563 | 0.4864 | 20.3565 | 6.6036 | 0.4545 |
| F62m_s0 | 0.4848 | 0.5125 | 18.1316 | 5.3674 | 0.4866 |
| P62_l1dit_s0 | 0.3706 | 0.3848 | 22.8126 | 8.127 | 0.4136 |
| P62_l1mlp_s0 | 0.3725 | 0.3965 | 20.8785 | 7.8926 | 0.4076 |

### unseen_combination: 129 decision groups (random-choice regret 38.6792)

| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |
|---|---|---|---|---|---|
| O62m_s0 | 0.4377 | 0.4756 | 23.4288 | 8.9305 | 0.3721 |
| F62m_s0 | 0.4643 | 0.4878 | 23.1162 | 9.4254 | 0.3411 |
| P62_l1dit_s0 | 0.3861 | 0.4088 | 27.7128 | 12.8316 | 0.2481 |
| P62_l1mlp_s0 | 0.3678 | 0.3809 | 25.5576 | 11.4257 | 0.2791 |

### heldout_physics: 55 decision groups (random-choice regret 35.1416)

| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |
|---|---|---|---|---|---|
| O62m_s0 | 0.5037 | 0.5308 | 19.5637 | 6.3775 | 0.4182 |
| F62m_s0 | 0.5229 | 0.5992 | 15.4355 | 3.5172 | 0.5818 |
| P62_l1dit_s0 | 0.4825 | 0.5511 | 24.051 | 6.4636 | 0.4545 |
| P62_l1mlp_s0 | 0.4859 | 0.5085 | 23.288 | 6.7523 | 0.4182 |

### ood_tool: 165 decision groups (random-choice regret 38.1594)

| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |
|---|---|---|---|---|---|
| O62m_s0 | 0.44 | 0.4824 | 22.2848 | 8.5372 | 0.3939 |
| F62m_s0 | 0.465 | 0.5253 | 20.6637 | 11.1721 | 0.3515 |
| P62_l1dit_s0 | 0.3929 | 0.4095 | 22.0756 | 9.8773 | 0.3697 |
| P62_l1mlp_s0 | 0.3699 | 0.3976 | 23.7662 | 12.2823 | 0.3333 |

### ood_object: 124 decision groups (random-choice regret 41.6452)

| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |
|---|---|---|---|---|---|
| O62m_s0 | 0.4173 | 0.4092 | 31.7242 | 16.9328 | 0.3629 |
| F62m_s0 | 0.4317 | 0.4597 | 28.6646 | 11.9253 | 0.3468 |
| P62_l1dit_s0 | 0.3866 | 0.384 | 22.7342 | 9.4617 | 0.4274 |
| P62_l1mlp_s0 | 0.3574 | 0.3704 | 23.4768 | 8.581 | 0.3871 |


Pending for Table II: per-step DiT seeds 1-2, GiC flow matching (laptop, after E3.1), Spearman rho and
regret (rank62, laptop).

### 2g. Table II ranking columns over three training seeds (rank62: seed 0 results/phase_6_2/rank, seeds 1-2 results/phase_6_2/rank_s12, final 12-02 09:30)

Spearman rho mean / regret mean (cost units), mean ± std over seeds 0-2; same decision groups as 2f. DAgger O62d_s0 (one seed) in rank_s12/summary.md.

| Model (3 seeds) | in_domain_v3 | unseen_combination | heldout_physics | ood_tool | ood_object |
|---|---|---|---|---|---|
| Ours: flow matching F62m | 0.485±0.001 / 18.3±0.1 | 0.459±0.006 / 23.6±0.4 | 0.526±0.010 / 17.6±1.6 | 0.470±0.006 / 21.0±0.4 | 0.435±0.009 / 28.2±0.8 |
| Ablation: DDIM objective O62m | 0.445±0.009 / 20.8±0.4 | 0.427±0.008 / 24.1±3.8 | 0.497±0.007 / 20.5±1.0 | 0.435±0.004 / 22.0±0.3 | 0.410±0.007 / 30.2±1.1 |
| Per-step DiT | 0.370±0.007 / 22.6±0.4 | 0.367±0.015 / 25.6±3.0 | 0.503±0.016 / 20.9±2.7 | 0.392±0.001 / 23.7±1.1 | 0.387±0.008 / 25.4±2.1 |
| PETS-style | 0.367±0.004 / 20.8±0.5 | 0.363±0.017 / 24.8±0.6 | 0.478±0.011 / 23.9±4.5 | 0.370±0.004 / 25.2±3.0 | 0.356±0.005 / 25.7±2.7 |

### 2h. Table II with the per-step flow-matching row (evalood61, three training seeds each, 03:30)

Median rotation error (deg, mean ± std over seeds) / median rotation error on face changes (deg) / face-change AUROC:

| Model | in_domain_v3 | unseen_combination | heldout_physics | ood_tool | ood_object |
|---|---|---|---|---|---|
| Ours: flow matching (skill-level) | 14.1±0.1 / 20 / 0.925 | 16.3±0.1 / 70 / 0.856 | 15.6±0.0 / 66 / 0.848 | 16.7±0.2 / 37 / 0.916 | 18.0±0.1 / 89 / 0.734 |
| Ablation: DDIM objective (skill-level) | 15.6±0.4 / 32 / 0.915 | 17.4±0.3 / 79 / 0.841 | 16.6±0.4 / 70 / 0.841 | 18.7±0.6 / 61 / 0.894 | 18.3±0.7 / 90 / 0.720 |
| Per-step flow matching (new row, E57) | 21.4±0.3 / 63 / 0.779 | 20.6±0.2 / 87 / 0.614 | 22.1±0.6 / 81 / 0.679 | 22.7±0.4 / 72 / 0.724 | 23.6±1.1 / 86 / 0.620 |
| Per-step diffusion DiT | 21.4±0.2 / 67 / 0.739 | 20.3±0.3 / 86 / 0.591 | 20.0±0.2 / 81 / 0.606 | 23.3±0.1 / 76 / 0.649 | 22.1±0.7 / 86 / 0.555 |
| PETS-style | 24.1±0.1 / 50 / 0.833 | 24.3±0.3 / 81 / 0.684 | 24.5±0.1 / 75 / 0.744 | 26.2±0.1 / 67 / 0.775 | 29.1±0.5 / 79 / 0.666 |

2 x 2 reading: the skill-level vs per-step gap (about 5-7 deg overall rotation error, face-change AUROC 0.92 vs 0.74-0.78 in-domain)
is much larger than the flow-matching vs diffusion gap; flow matching helps at both levels on face-change prediction (AUROC +0.04-0.08
per-step, +0.01-0.02 skill-level) but not on per-step overall rotation error. Per-step FM ranking columns (rank62) are running.

## 3. Table I -- planning success of O62_s0 (OMO-WM, all data) at H = 1 (run E16h1_O62_s0, FINAL 12-01 16:47)

Phase 6.1 Ours controller (scripts/v61/wscheck61.py --method wm, v3 generator --contact3, 48 decisions, hinge selection, pool-mult 2,
kin-check), TEST62 (frozen), scored = first 72 trials with a valid goal per split in TEST62 order (invalid goals excluded); seed 0 (training
and planning). Outputs results/phase_6_1/checks/E16h1_O62_s0/, per-tick logs kept. 95 % Wilson intervals.

| Split | Success | 95 % CI | reorient | reposition | repose |
|---|---|---|---|---|---|
| in_domain | 48 / 72 (66.7 %) | 55-76 % | 17 / 21 | 20 / 28 | 11 / 23 |
| unseen_combination | 43 / 72 (59.7 %) | 48-70 % | 14 / 22 | 20 / 27 | 9 / 23 |
| heldout_physics | 48 / 72 (66.7 %) | 55-76 % | 12 / 19 | 23 / 27 | 13 / 26 |
| ood_tool | 36 / 72 (50.0 %) | 39-61 % | 11 / 24 | 17 / 26 | 8 / 22 |
| ood_object | 45 / 72 (62.5 %) | 51-73 % | 13 / 21 | 19 / 26 | 13 / 25 |
| **all five** | **220 / 360 (61.1 %)** | | 67 / 107 | 99 / 134 | 54 / 119 |

This is the "OMO-WM (all data)" row (E41). Baselines on the same trials are running (oracle E15h1_SIM) or queued (per-step DiT E17h1, matched
OMO-WM E16h1_O62m_s0, PETS-style E18h1); no comparison is claimed before they finish. Curated video of 50 of these rollouts:
interesting_results/62/E16h1_O62_s0_50trials.mp4.

### 3b. Same TEST62 trials, H = 1, same controller (runs E15h1_SIM, E16h1_O62m_s0, E17h1_P62_l1dit_s0, E18h1_P62_l1mlp_s0, E16h1_O62_s0; all final)

| Split | Oracle MPC (privileged simulator dynamics) E15h1_SIM | **OMO-WM matched data (fair H2a row) O62m_s0** E16h1 | Per-step diffusion WM P62_l1dit_s0 E17h1 | Per-step PETS-style P62_l1mlp_s0 E18h1 | OMO-WM all data O62_s0 (3.) |
|---|---|---|---|---|---|
| in_domain | 63 / 72 (87.5 %) | **50 / 72 (69.4 %)** | 42 / 72 (58.3 %) | 46 / 72 (63.9 %) | 48 / 72 (66.7 %) |
| unseen_combination | 57 / 72 (79.2 %) | **39 / 72 (54.2 %)** | 38 / 72 (52.8 %) | 37 / 72 (51.4 %) | 43 / 72 (59.7 %) |
| heldout_physics | 63 / 72 (87.5 %) | **47 / 72 (65.3 %)** | 44 / 72 (61.1 %) | 44 / 72 (61.1 %) | 48 / 72 (66.7 %) |
| ood_tool | 62 / 72 (86.1 %) | **39 / 72 (54.2 %)** | 35 / 72 (48.6 %) | 34 / 72 (47.2 %) | 36 / 72 (50.0 %) |
| ood_object | 62 / 72 (86.1 %) | **44 / 72 (61.1 %)** | 41 / 72 (56.9 %) | 38 / 72 (52.8 %) | 45 / 72 (62.5 %) |
| **all five** | **307 / 360 (85.3 %)** | **219 / 360 (60.8 %)** | **200 / 360 (55.6 %)** | **199 / 360 (55.3 %)** | 220 / 360 (61.1 %) |
| by task (all five) | reorient 94 / 107, reposition 125 / 134, repose 88 / 119 | | | | reorient 67 / 107, reposition 99 / 134, repose 54 / 119 |

**H2a, closed loop, identical training data (all final, 12-01 21:16):** matched OMO-WM 219 / 360 (60.8 %) vs per-step DiT 200 / 360 (55.6 %),
+5.3 percentage points. Paired on the same 360 trials (exact two-sided McNemar test on discordant trials): OMO-WM-only successes 44, per-step-only
25, p = 0.029. All-data OMO-WM vs per-step DiT: 41 vs 21, p = 0.015. Matched vs all-data OMO-WM: 26 vs 27, p = 1.0 (no difference). Oracle vs
matched OMO-WM: 92 vs 4, p < 1e-20. **Caveat:** one training seed and one planning seed per method -- the test captures trial-to-trial variation
only, not seed-to-seed variation; seeds 1-2 of the closed-loop runs are needed before the paper states significance.
PETS-style (final 22:15): 199 / 360 (55.3 %); matched OMO-WM vs PETS-style 42 vs 22 discordant, p = 0.017; per-step DiT vs PETS-style 31 vs 30, p = 1.0.

The fair H2a row is the matched OMO-WM O62m_s0 (E41); the all-data row is shown for reference only.




### 3b-DP. Diffusion Policy (skill-level, model-free, matched decisions) on TEST62, run E19h1_DP62m_s0 (laptop, synced 07:50)

Workstation scorer (same as every Table I row): in_domain 17, unseen_combination 10, heldout_physics 16, ood_tool 13, ood_object 14 of 72 =
**70 / 360 (19.4 %)** (reconciled 07:56: the laptop's first count, 56, had included no-goal trials in the 72-trial prefixes; corrected).

### 3c. Ours planner variants on TEST62 (matched OMO-WM O62m_s0, same trials; E44)

DAgger (E53, final 08:30): E16h1_O62d_s0 = **220 / 360** (in_domain 45, unseen 44, heldout 48, ood_tool 38, ood_object 45 of 72); paired vs matched DDIM 27 / 26, p = 1.0; vs flow matching 29 / 29, p = 1.0. D1 (12-02 08:15, user): our method = flow matching F62m.

DAgger model offline (evalood61, results/phase_6_2/evalood/O62d_s0.json, 08:27), rotation median deg / face-change rotation median deg / face-change AUROC / COM median cm, splits in_domain_v3 | unseen | heldout | ood_tool | ood_object:
O62d_s0 16.0/30/0.916/2.53 | 17.2/75/0.860/2.82 | 16.6/67/0.843/2.78 | 19.1/57/0.901/2.91 | 17.9/89/0.737/3.16;
O62m_s0 (DDIM, no DAgger) 15.1/28/0.920/2.35 | 17.1/77/0.850/2.68 | 16.0/69/0.850/2.67 | 17.8/58/0.906/2.67 | 17.3/90/0.748/3.06.
DAgger rows do not improve offline error either (slightly worse rotation / COM in 4 of 5 splits); consistent with the closed-loop tie.

| Variant | Success | Paired vs default E16h1_O62m_s0 (219 / 360): variant-only / default-only, exact McNemar p |
|---|---|---|
| (1) uncertainty-aware selection, --risk spread (lambda 0.5, predeclared), E16h1spread_O62m_s0, final 01:01 | 202 / 360 (56.1 %): in_domain 45, unseen 40, heldout 43, ood_tool 35, ood_object 39 of 72 | 23 / 40, p = 0.043 (worse) |
| (2) H = 2 beam (B 3, N2 12, K2 4, gamma 0.9; scripts/v62/h2_62.py), E16h2_O62m_s0, all five 72-trial prefixes final 04:47 | 209 / 360 (58.1 %): in_domain 49, unseen 39, heldout 44, ood_tool 40, ood_object 37 of 72; reorient 65 / 107, reposition 98 / 134, repose 46 / 119 (H = 1: 66 / 101 / 52) | 24 / 34, p = 0.24 (no gain; slightly fewer successes, also on repose) |
| flow-matching model F62m_s0 (GiC-style, matched data) at H = 1, E16h1_F62m_s0 (E50), final 03:47 | 220 / 360 (61.1 %): in_domain 45, unseen 43, heldout 48, ood_tool 41, ood_object 43 of 72; reorient 70 / 107, reposition 103 / 134, repose 47 / 119 | 29 / 28, p = 1.0 (no difference); vs per-step DiT 39 / 19, p = 0.012; oracle vs flow matching 91 / 4 |


## 4. Table III seed 0 -- coverage-driven play vs our counterfactual play at equal simulation budget (flow matching, E3.5; workstation)

Data: results/phase_6_2/tab3 (laptop tab3_62.py, 12-02 09:22-09:40): per combination the budget coverage actually reached (capped at L300 =
300 of ours' transitions in simulated steps); coverage = both machines' coverage transitions in collection-time order, ours = the v3
counterfactual-play prefix with at most the same steps. L300: coverage 385 647 samples / 16.38 M steps, ours 358 826 / 16.33 M steps, 1206
combinations each. Models F62t3_{cov,ours}_L300_s0: fm62, 40k steps, --plain --versions all, best-validation checkpoint (cov 0.678 at 24k,
ours 0.613 at 22k; each on its own held-out rows, not comparable). Closed loop: TEST62_T3.json = the TEST62 trials of in_domain and
unseen_combination, scored as TEST62 (first 72 with a valid goal per split), H = 1, 48 decisions, same controller as Table I.

| Split | Coverage-driven play (E31h1_F62t3_cov_L300_s0, final 11:32) | Counterfactual play, ours (E31h1_F62t3_ours_L300_s0, final 11:56) | Reference: ours on the matched Table I data (F62m_s0, about 0.94 M samples) |
|---|---|---|---|
| in_domain | 44 / 72 (61.1 %) | 45 / 72 (62.5 %) | 45 / 72 |
| unseen_combination | 42 / 72 (58.3 %) | 42 / 72 (58.3 %) | 43 / 72 |
| both | 86 / 144 (59.7 %) | 87 / 144 (60.4 %) | 88 / 144 |
| by task (both splits) | reorient 26 / 43, reposition 40 / 55, repose 20 / 46 | reorient 27 / 43, reposition 41 / 55, repose 19 / 46 | |

Paired on the same 144 trials (exact McNemar): ours-only successes 9, coverage-only 8, p = 1.0 -- **no difference in planning success at
L300 for seed 0.** The reference column uses different (larger) training data and is not part of the Table III comparison. Offline metrics
(E3.4, common rows) and L200 / L100 follow; the closed loop is planned for the L300 pair only (EXECUTION E3.5).

### 4b. Table III seed 0 ranking columns (E3.4, rank62 on the same decision groups as Table II 2f; results/phase_6_2/rank_tab3, final 14:38)

Spearman rho mean, ours (counterfactual play) / coverage-driven play:

| Level | in_domain_v3 | unseen_combination | heldout_physics | ood_tool | ood_object |
|---|---|---|---|---|---|
| L300 | 0.466 / 0.445 | 0.442 / 0.430 | 0.500 / 0.520 | 0.446 / 0.428 | 0.418 / 0.399 |
| L200 | 0.448 / 0.433 | 0.426 / 0.424 | 0.509 / 0.501 | 0.423 / 0.408 | 0.391 / 0.366 |
| L100 | 0.431 / 0.417 | 0.429 / 0.400 | 0.502 / 0.488 | 0.410 / 0.411 | 0.393 / 0.350 |

Ours ranks candidates better in 13 of 15 level x split cells (exceptions: heldout_physics L300, ood_tool L100); mean regret is mixed
(rank_tab3/summary.md). Together with the offline errors (laptop P27: ours lower overall rotation error, coverage better on face changes)
and the tied closed loop at L300, the data schemes trade strengths; no uniform advantage.

### 4c. Table III seed 0, L100 pair on all five TEST62 splits (E59; workstation, final 16:12; same scorer as Table I)

Models F62t3_{cov,ours}_L100_s0 (coverage 130 490 samples / 5.54 M steps, ours 123 941 / 5.50 M steps), H = 1, 48 decisions.

| Split | Coverage-driven play (E31h1_F62t3_cov_L100_s0) | Counterfactual play, ours (E31h1_F62t3_ours_L100_s0) |
|---|---|---|
| in_domain | 44 / 72 | 46 / 72 |
| unseen_combination | 39 / 72 | 43 / 72 |
| heldout_physics | 40 / 72 | 46 / 72 |
| ood_tool | 36 / 72 | 37 / 72 |
| ood_object | 41 / 72 | 40 / 72 |
| all five | **200 / 360 (55.6 %)** | **212 / 360 (58.9 %)** |
| by task | reorient 57 / 107, reposition 103 / 134, repose 40 / 119 | reorient 63 / 107, reposition 103 / 134, repose 46 / 119 |

Paired on the same 360 trials: ours-only 34, coverage-only 22, exact McNemar p = 0.14 (not significant; ours ahead on 4 of 5 splits).
The L300 pair on all five splits is running on the laptop (E59).

### 4d. Table III seed 0, L300 pair on all five TEST62 splits (E59; laptop ran heldout / ood_tool / ood_object, synced 17:01; workstation scorer)

| Split | Coverage-driven play (E31h1_F62t3_cov_L300_s0) | Counterfactual play, ours (E31h1_F62t3_ours_L300_s0) |
|---|---|---|
| in_domain | 44 / 72 | 45 / 72 |
| unseen_combination | 42 / 72 | 42 / 72 |
| heldout_physics | 49 / 72 | 48 / 72 |
| ood_tool | 42 / 72 | 36 / 72 |
| ood_object | 39 / 72 | 47 / 72 |
| all five | **216 / 360 (60.0 %)** | **218 / 360 (60.6 %)** |
| by task | reorient 65 / 107, reposition 104 / 134, repose 47 / 119 | reorient 70 / 107, reposition 103 / 134, repose 45 / 119 |

Paired on the same 360 trials: ours-only 29, coverage-only 27, exact McNemar p = 0.89 -- no difference at L300 (matches the laptop's
unofficial 216 vs 218). Summary of Table III seed 0 (closed loop, all five splits): L300 218 vs 216 (p = 0.89), L100 212 vs 200 (p = 0.14).
Ours is better on ood_object at L300 (47 vs 39) and worse on ood_tool (36 vs 42).

### 4e. Table III L100 offline prediction error over three training seeds (evalood61, results/phase_6_2/evalood_tab3, final 21:00)

Median rotation error (deg) / median rotation error on face-change transitions (deg) / face-change AUROC, mean ± std over seeds 0-2:

| Split | Counterfactual play (ours) | Coverage-driven play |
|---|---|---|
| in_domain_v3 | 16.4±0.2 / 28±1 / 0.907±0.001 | 18.2±0.1 / 25±0 / 0.910±0.001 |
| unseen_combination | 17.9±0.2 / 78±1 / 0.813±0.003 | 19.5±0.1 / 60±3 / 0.850±0.001 |
| heldout_physics | 17.1±0.6 / 64±3 / 0.832±0.002 | 18.8±0.7 / 57±2 / 0.825±0.007 |
| ood_tool | 20.1±0.3 / 59±1 / 0.875±0.004 | 21.4±0.1 / 41±0 / 0.894±0.006 |
| ood_object | 20.3±0.4 / 87±2 / 0.757±0.024 | 22.1±0.4 / 83±2 / 0.752±0.009 |

Same pattern as the L300 seed-0 result (laptop P27): ours has the lower overall rotation error on all five splits (by 1.3-1.8 deg, larger
than the seed spread), coverage-driven play is better on face-change transitions (lower face-change error on all five splits, higher
AUROC on 3 of 5). Ranking columns (rank62) for the three L100 seeds are running.

### 4f. Table III L100 closed loop over training seeds (all five TEST62 splits, same scorer)

| Seed | Counterfactual play (ours) | Coverage-driven play | Paired ours-only / coverage-only, exact McNemar p |
|---|---|---|---|
| 0 | 212 / 360 | 200 / 360 | 34 / 22, p = 0.14 |
| 1 (final 00:12) | 207 / 360 (in_domain 45, unseen 40, heldout 44, ood_tool 36, ood_object 42) | 208 / 360 (40, 41, 46, 39, 42) | 30 / 30, p = 1.0 |
| 2 (final 01:37) | 210 / 360 (in_domain 46, unseen 37, heldout 42, ood_tool 41, ood_object 44) | 217 / 360 (46, 42, 47, 37, 45) | 26 / 32, p = 0.51 |
| **mean ± std over seeds** | **209.7 ± 2.1 / 360 (58.2 %)** | **208.3 ± 6.9 / 360 (57.9 %)** | pooled 1080 paired trials: 90 / 84, p = 0.71 |

**Table III (L100, three seeds, final): no difference in closed-loop success between counterfactual play and coverage-driven play at an
equal simulation budget** (209.7 vs 208.3 / 360; ours has the smaller seed spread). Offline (4e): ours lower overall rotation error, coverage
better on face changes.

### 4g. Table III row "goal-free play" at L100 (E71; same budget, recipe, controller and scorer as 4f) -- FINAL 12-04 05:17, three seeds

Data: goal-free play (scripts/v62/gf62.py = coverage play with uniform random start and skill choice), both machines, collected 12-03 19:04 to
12-04 01:34; subset gf_L100 = time-ordered prefix within each combination's L100 simulation budget: **126 900 samples / 5 534 635 simulated
steps over 1 206 combinations** (coverage 130 490 / 5 539 518, ours 123 941 / 5 500 130; results/phase_6_2/tab3/summary_gf.json). Models
F62t3_gf_L100_s0-s2 (fm62, 40k steps, best-validation checkpoint). Closed loop E31h1_F62t3_gf_L100_s<k> on TEST62 (scripts/v62/score_test62.py).

| Seed | Goal-free play | Counterfactual play (ours) | Coverage-driven play | Paired goal-free-only / other-only, exact McNemar p |
|---|---|---|---|---|
| 0 (final 12-04 03:49) | 215 / 360 (in_domain 46, unseen 46, heldout 44, ood_tool 40, ood_object 39) | 212 / 360 | 200 / 360 | vs ours 30 / 27, p = 0.79; vs coverage 37 / 22, p = 0.067 |
| 1 (final 12-04 04:50) | 202 / 360 (in_domain 47, unseen 39, heldout 44, ood_tool 36, ood_object 36) | 207 / 360 | 208 / 360 | vs ours 26 / 31, p = 0.60; vs coverage 31 / 36 on 354 common trials, p = 0.63 |
| 2 (final 12-04 05:17) | 212 / 360 (in_domain 46, unseen 44, heldout 45, ood_tool 38, ood_object 39) | 210 / 360 | 217 / 360 | vs ours 28 / 27 on 357 common trials, p = 1.0; vs coverage 31 / 37 on 355 common trials, p = 0.55 |
| **mean ± sample SD over seeds** | **209.7 ± 6.8 / 360 (58.2 %)** | 209.7 ± 2.1 / 360 | 208.3 ± 6.9 / 360 | pooled vs ours 84 / 85, p = 1.0; pooled vs coverage 99 / 95, p = 0.83 (same tasks recur in each seed: indicative only) |

**Table III with the goal-free row (L100, three seeds, final): the three data schemes give the same closed-loop success at an equal simulation
budget** (goal-free 209.7, counterfactual play 209.7, coverage-driven play 208.3 of 360). The seed-to-seed spread of one scheme (up to 13-17
successes) is larger than any difference between schemes; H2b (counterfactual play gives better data at equal budget) is not supported in
closed loop at this budget.

Offline prediction error of the goal-free models (same evaluation rows and format as 4e; median rotation error (deg) / median rotation error
on face-change transitions (deg) / face-change AUROC, mean ± sample SD over seeds 0-2; results/phase_6_2/evalood_tab3/F62t3_gf_L100_s*.json):

| Split | Goal-free play | Counterfactual play (ours, 4e) | Coverage-driven play (4e) |
|---|---|---|---|
| in_domain_v3 | 18.4±0.1 / 25±1 / 0.913±0.001 | 16.4±0.2 / 28±1 / 0.907±0.001 | 18.2±0.1 / 25±0 / 0.910±0.001 |
| unseen_combination | 19.2±0.1 / 62±5 / 0.869±0.006 | 17.9±0.2 / 78±1 / 0.813±0.003 | 19.5±0.1 / 60±3 / 0.850±0.001 |
| heldout_physics | 19.2±0.5 / 57±7 / 0.830±0.005 | 17.1±0.6 / 64±3 / 0.832±0.002 | 18.8±0.7 / 57±2 / 0.825±0.007 |
| ood_tool | 21.9±0.2 / 43±3 / 0.891±0.002 | 20.1±0.3 / 59±1 / 0.875±0.004 | 21.4±0.1 / 41±0 / 0.894±0.006 |
| ood_object | 23.5±1.5 / 76±4 / 0.768±0.021 | 20.3±0.4 / 87±2 / 0.757±0.024 | 22.1±0.4 / 83±2 / 0.752±0.009 |

Goal-free play behaves like coverage-driven play offline: overall rotation error 1.3-3.2 deg above ours on every split, lower error on
face-change transitions than ours on every split. Ranking columns (Spearman, regret, top-1) of the three goal-free models:
results/phase_6_2/rank_tab3_gf/summary.md (not tabulated here).

## 5. Table IV seed 0 -- configuration selection with ours (flow matching F62m_s0), run SEL62_EXEC_F62m_s0 (workstation, final 12:24)

Protocol: scripts/v62/sel62.py (SEL62.json frozen: 84 configurations = 28 tool-grasps x 3 supports; 24 selection + 72 evaluation tasks,
categories box / non-box). Selection by predicted best cost J* from the score pass (2016 trials) -> select.json (box: 043_phillips_screwdriver
g61_1, non-box: 037_scissors g61_0, cross-category: 005_tomato_soup_can g61_1; 2 selection tasks without any valid goal dropped, E58);
joint support choice per evaluation task from the joint pass (432 trials). Execution: 360 trials (5 rows x 72), H = 1, 48 decisions, --log.
9 of 72 evaluation tasks had no valid goal in any configuration tried in this experiment (the given one and the selected tool-grasps with
all 3 supports); they are excluded from every row. "Config-invalid" = the row's configuration gives no valid goal for that task (mostly the
goal overlaps the chosen support).

| Row | Success, config-invalid counted as failure (n = 63) | Success over valid trials only | Config-invalid |
|---|---|---|---|
| (a) Given configuration (random, seeded) | 28 / 63 (44.4 %) | 28 / 41 (68.3 %) | 22 |
| (b) Tool selection only, per-category | 24 / 63 (38.1 %) | 24 / 41 (58.5 %) | 22 |
| (b) Tool selection only, cross-category | 31 / 63 (49.2 %) | 31 / 41 (75.6 %) | 22 |
| (c) Joint selection, per-category | 42 / 63 (66.7 %) | 42 / 63 (66.7 %) | 0 |
| (c) Joint selection, cross-category | 44 / 63 (69.8 %) | 44 / 63 (69.8 %) | 0 |

Paired (same 63 tasks, exact McNemar, config-invalid = failure): joint per-category vs given 16 / 2, p = 0.0013; joint cross vs given 18 / 2,
p = 0.0004; tool per-category vs given 2 / 6, p = 0.29; tool cross vs given 5 / 2, p = 0.45; joint vs tool per-category 18 / 0, p < 1e-4;
joint vs tool cross 15 / 2, p = 0.0023. Rows (a) and (b) share the given support, so their config-invalid trials coincide. **Scoring rule
pending user confirmation** (proposed: config-invalid = failure, task-level invalid excluded; valid-only shown for reference).

## 6. Table I seeds 1-2 (H = 1, TEST62, same scorer; E56 order)

| Row | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|
| **Ours, flow matching (F62m)** | 220 / 360 | 223 / 360 (E16h1_F62m_s1, final 12:26; in_domain 48, unseen 46, heldout 43, ood_tool 45, ood_object 41) | 211 / 360 (E16h1_F62m_s2, final; in_domain 43, unseen 43, heldout 44, ood_tool 39, ood_object 42) |
| Per-step PETS-style (P62_l1mlp) | 199 / 360 | 211 / 360 (E18h1_P62_l1mlp_s1, laptop, final 12:24; in_domain 44, unseen 38, heldout 46, ood_tool 36, ood_object 47) | 210 / 360 (E18h1_P62_l1mlp_s2, laptop, synced 18:36; in_domain 42, unseen 41, heldout 41, ood_tool 43, ood_object 43) |
| Ablation: DDIM objective (O62m) | 219 / 360 | 216 / 360 (E16h1_O62m_s1, final 04:46; in_domain 49, unseen 40, heldout 45, ood_tool 40, ood_object 42) | 226 / 360 (E16h1_O62m_s2, final 07:38; in_domain 47, unseen 43, heldout 47, ood_tool 42, ood_object 47) |
| Diffusion Policy (DP62m, skill-level, model-free) | 70 / 360 | 77 / 360 (E19h1_DP62m_s1, laptop, synced by 12:37; in_domain 16, unseen 14, heldout 15, ood_tool 20, ood_object 12) | 69 / 360 (E19h1_DP62m_s2, laptop, synced 03:56; in_domain 14, unseen 9, heldout 13, ood_tool 15, ood_object 18) |
| Per-step diffusion (P62_l1dit) | 200 / 360 | 204 / 360 (E17h1_P62_l1dit_s1, final 12-03 14:45; in_domain 46, unseen 38, heldout 41, ood_tool 38, ood_object 41) | 189 / 360 (E17h1_P62_l1dit_s2, final 12-03 18:40; in_domain 38, unseen 36, heldout 37, ood_tool 36, ood_object 42) |

Three-seed means: ours 218.0 ± 6.2, DDIM ablation 220.3 ± 5.1, PETS-style 206.7 ± 6.7 (sample SD). Ours vs DDIM ablation, paired per seed (discordant ours-only / ablation-only, exact McNemar): s0 29 / 28, p = 1.0; s1 31 / 24, p = 0.42; s2 18 / 33, p = 0.049; pooled 78 / 85, p = 0.64 -- no evidence that the flow-matching objective changes closed-loop success.

Seed 1 paired, ours vs PETS-style: 44 / 32 discordant, exact McNemar p = 0.21 (seed 0: 41 / 20, p = 0.010).

Seed 1 paired, per-step diffusion (204) on the same 360 trials (diffusion-only / other-only, exact McNemar; scripts/v62/score_test62.py): vs ours F62m_s1 (223) 29 / 48, p = 0.040; vs per-step flow matching P62_l1fm_s1 (209) 34 / 39, p = 0.64; vs PETS-style P62_l1mlp_s1 (211) 35 / 42, p = 0.49. The three per-step models stay within 7 successes of each other at seed 1 and below the skill-level flow-matching model.

Seed 2 paired, per-step diffusion (189; added 12-03 18:58, scripts/v62/score_test62.py): vs ours F62m_s2 (211) 33 / 55, p = 0.025; vs per-step flow matching P62_l1fm_s2 (197) 40 / 48, p = 0.46; vs PETS-style P62_l1mlp_s2 (210) 25 / 46, p = 0.017. **Per-step diffusion, three training seeds: 200 / 204 / 189 of 360, mean 197.7 ± 7.8 (sample SD)** against ours 218.0 ± 6.2; paired vs ours per seed (diffusion-only / ours-only) s0 19 / 39, p = 0.012; s1 29 / 48, p = 0.040; s2 33 / 55, p = 0.025; pooled 81 / 142, exact McNemar p = 5.3e-05 (the same 360 tasks recur in each seed, so the pooled p-value is indicative only). Table I now has three seeds in every learned row.

### 5b. Table IV (E64 design) seed 0 -- selection phase (SEL64_SEL_F62m_s0, 10 050 executions, complete 03:00)

67 tool-grasps x 50 selection tasks per category (box / small / medium), fixed step8, our controller at cap 16 / K 4 / 5 Euler steps;
score = success rate over the category's tasks with a valid goal (about 40-46 of 50). results/phase_6_2/sel64/F62m_s0/select.json.

| Choice | Selected | Selection success | Runners-up |
|---|---|---|---|
| joint, box | banana, grasp 1 | 30 / 40 (0.75) | tomato-soup can g3 0.72, scissors g2 0.72 |
| joint, small | tomato-soup can, grasp 3 | 34 / 46 (0.74) | pear g0 0.74, pear g4 0.74 (tie rule) |
| joint, medium | mug, grasp 1 | 32 / 42 (0.76) | tomato-soup can g3 0.76, sponge g0 0.76 (tie rule) |
| joint, cross-category | tomato-soup can, grasp 3 | 0.74 | pear 0.71, cracker box 0.70; worst mustard 0.53 |
| tool only, box / small / medium | cracker box / pear / sponge | 0.68 / 0.70 / 0.72 | |
| tool only, cross-category | cracker box | 0.68 | tomato-soup can 0.67, sponge 0.67; worst banana / mustard 0.59 |

Configuration success spans about 0.53-0.76; the top few per category are within one or two successes (standard error about 7 pp at
n = 40-46), so the evaluation on NEW tasks (900 executions, Table I planner) decides; selection scores are reported next to it.

### 6b. Table I new row: per-step flow-matching WM (E57), seed 0, E21h1_P62_l1fm_s0 (final 04:21, same TEST62 trials and controller)

**205 / 360 (56.9 %)**: in_domain 46, unseen 34, heldout 43, ood_tool 41, ood_object 41 of 72. Paired on the common trials (exact McNemar):
vs ours F62m_s0 30 / 44, p = 0.13 (ours ahead, not significant at seed 0); vs per-step diffusion P62_l1dit_s0 42 / 36, p = 0.57; vs PETS-style
P62_l1mlp_s0 35 / 28, p = 0.45. In closed loop the per-step FM row sits with the other per-step models (diffusion 200, PETS 199), below the
skill-level flow-matching model (220), consistent with Table II 2h (the skill-level vs per-step gap dominates the objective gap).
**Seed 1 (E21h1_P62_l1fm_s1, final 09:15): 209 / 360** (in_domain 44, unseen 35, heldout 44, ood_tool 42, ood_object 44); paired vs ours F62m_s1 (223) 38 / 24, p = 0.098 (ours ahead, not significant). **Seed 2 (E21h1_P62_l1fm_s2, final 12-03 12:22): 197 / 360** (in_domain 39, unseen 35, heldout 43, ood_tool 36, ood_object 44); paired vs ours F62m_s2 (211) 32 / 46, p = 0.14; vs PETS-style P62_l1mlp_s2 (210) 34 / 47, p = 0.18. **Three training seeds: 205 / 209 / 197 of 360, mean 203.7 ± 6.1 (sample SD)** against ours 218.0 ± 6.2; pooled paired over the three seeds (per-step-FM-only / ours-only) 86 / 128, exact McNemar p = 0.0049 (trials of different seeds pooled as if independent; the same 360 tasks recur in each seed, so this p-value is indicative only). Scorer: scripts/v62/score_test62.py.

### 5c. Table IV (E64 design) seed 0 -- evaluation on 180 NEW tasks (SEL64_EVAL_F62m_s0, 900 executions, Table I planner, final 05:02)

158 of 180 evaluation tasks are valid and finished in every row (same tasks in every row; paired exact McNemar vs the random row):

| Row | Success / 158 | vs random (row-only / random-only, p) |
|---|---|---|
| Joint tool + grasp, per category | 109 (69.0 %) | 13 / 7, p = 0.26 |
| **Joint tool + grasp, cross-category** (tomato-soup can, grasp 3) | **114 (72.2 %)** | **16 / 5, p = 0.027** |
| Tool only (random grasp), per category | 101 (63.9 %) | 10 / 12, p = 0.83 |
| Tool only (random grasp), cross-category | 107 (67.7 %) | 15 / 11, p = 0.56 |
| Random tool + grasp | 103 (65.2 %) | -- |

Winner's-curse check (selection success -> evaluation success of the same choice): box banana g1 0.75 -> 34 / 48 (0.71); small tomato-soup
can g3 0.74 -> 43 / 58 (0.74); medium mug g1 0.76 -> 32 / 52 (0.62, the per-category choice that did not hold up); cross-category
tomato-soup can g3 95 / 128 (0.74) -> 114 / 158 (0.72). Reading: selecting the tool AND the grasp by closed-loop success beats a random
configuration (significant for the cross-category choice, which rests on 3x more selection data); choosing only the tool (grasp random) does
not -- the grasp matters as much as the tool. Seeds 1 and 2 (models F62m_s1 / s2) are running.

### 5d. Table IV (E64 design) seed 1 -- selection phase (SEL64_SEL_F62m_s1, 10 050 executions, complete 12-03 11:37)

Same protocol as 5b with model F62m_s1 (67 training tool-grasps x 50 selection tasks per category, fixed step8, cap 16 / K 4 / 5 Euler
steps; 0 missing records; workstation 6000 + laptop 4050). results/phase_6_2/sel64/F62m_s1/select.json. Grasp index = g61_<k>.

| Choice | Selected | Selection success | Runners-up |
|---|---|---|---|
| joint, box | apple g2 | 28 / 40 (0.70) | softball g3 28/40 (0.70), banana g3 28/41 (0.68) |
| joint, small | sponge g0 | 38 / 46 (0.83) | tomato soup can g3 35/46 (0.76), pear g0 34/46 (0.74) |
| joint, medium | cracker box g2 | 29 / 38 (0.76) | apple g3 32/42 (0.76), softball g3 32/42 (0.76) |
| joint, cross-category | softball g3 | 91 / 128 (0.71) | tomato soup can g3 91/128 (0.71), banana g3 89/129 (0.69); worst mustard bottle g0 0.50 |
| tool only, box | cracker box | 79 / 118 (0.67) | tomato soup can 128/202 (0.63), pear 128/206 (0.62) |
| tool only, small | sponge | 167 / 230 (0.73) | pear 157/230 (0.68), softball 154/230 (0.67) |
| tool only, medium | cracker box | 83 / 115 (0.72) | apple 149/210 (0.71), fork 148/210 (0.70) |
| tool only, cross-category | cracker box | 251 / 370 (0.68) | sponge 431/643 (0.67), tomato soup can 422/642 (0.66); worst mustard bottle 0.59 |

Compared with seed 0 (5b): all four joint choices differ; the tool-only choice is unchanged for box and cross-category (cracker box)
and differs for small and medium. Several leading configurations are tied or within one or two successes (ties resolved by the tie
rule of sel64.py), so the selected identity is not stable across model seeds. Evaluation on the 180 new tasks: 5e.

### 5e. Table IV (E64 design) seed 1 -- evaluation on the same 180 NEW tasks (SEL64_EVAL_F62m_s1, 900 executions, Table I planner, final 12-03 14:15)

**The seed-0 gain of joint cross-category selection does not replicate at seed 1.** 158 of 180 evaluation tasks are valid and finished in every
row (paired exact McNemar vs the random row; results/phase_6_2/sel64/F62m_s1/table.txt; model F62m_s1, choices of 5d):

| Row | Success / 158 | vs random (row-only / random-only, p) |
|---|---|---|
| Joint tool + grasp, per category (apple g2 / sponge g0 / cracker box g2) | 108 (68.4 %) | 17 / 11, p = 0.34 |
| Joint tool + grasp, cross-category (softball, grasp 3) | 102 (64.6 %) | 14 / 14, p = 1.0 |
| Tool only (random grasp), per category | 113 (71.5 %) | 21 / 10, p = 0.071 |
| Tool only (random grasp), cross-category (cracker box) | 108 (68.4 %) | 19 / 13, p = 0.38 |
| Random tool + grasp | 102 (64.6 %) | -- |

No row differs significantly from the random configuration at seed 1; the row order also changes (tool-only per category is highest here and
was lowest at seed 0, 5c). Two seeds side by side (success / 158): joint per category 109, 108; joint cross 114, 102; tool per category 101, 113;
tool cross 107, 108; random 103, 102. Discordant counts summed over the two seeds (the same 158 tasks recur, so these p-values are indicative
only): joint per category 30 / 18, p = 0.11; joint cross 30 / 19, p = 0.15; tool per category 31 / 22, p = 0.27; tool cross 34 / 24, p = 0.24.
Every selected row is at or above random in both seeds except tool per category at seed 0 (-2); the largest margin is +11 tasks of 158; with the selection scores of the
leading configurations tied or within one or two successes (5b, 5d), the measured effect of selection is small and not stable across model
seeds. Seed 2 (model F62m_s2) selection started 14:15.

### 5f. Table IV (E64 design) seed 2 -- evaluation on the same 180 NEW tasks (SEL64_EVAL_F62m_s2, 900 executions, Table I planner, final 12-03 23:08)

**No selection row is above the random configuration at seed 2 either.** Selection SEL64_SEL_F62m_s2 complete 10 050 / 10 050 (0 missing);
154 of 180 evaluation tasks are valid and finished in every row (paired exact McNemar vs the random row;
results/phase_6_2/sel64/F62m_s2/table.txt and select.json; model F62m_s2):

| Row | Success / 154 | vs random (row-only / random-only, p) |
|---|---|---|
| Joint tool + grasp, per category | 105 (68.2 %) | 13 / 10, p = 0.68 |
| Joint tool + grasp, cross-category | 105 (68.2 %) | 13 / 10, p = 0.68 |
| Tool only (random grasp), per category | 105 (68.2 %) | 10 / 7, p = 0.63 |
| Tool only (random grasp), cross-category | 101 (65.6 %) | 14 / 15, p = 1.0 |
| Random tool + grasp | 102 (66.2 %) | -- |

Three seeds, joint cross-category vs random: 114 vs 103 of 158 (p = 0.027), 102 vs 102 of 158 (p = 1.0), 105 vs 102 of 154 (p = 0.68).
The seed-0 gain is not replicated in seeds 1 and 2; H3 (selection beats a random configuration) is not supported by the three-seed evidence.
