# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-14 00:30 CET. Status: **all planned runs FINAL; no unit running. Two-seed result: ours36 / hyb38 / ours38b_s within noise (RESULTS §5.12). Diagnostic D1: privileged route ranking inside the hybrid solves 48 vs 32 of 121 face trials (p 0.002) — the learned route ranking is the bottleneck (RESULTS §5.14). Main page republished (v6, 00:30).**

## State
- Results (development third, 360 trials): RESULTS §5.9 (hierarchy 214, flat 210, seed 0), §5.10b (hyb38 231 = promoted ours38), §5.10c (hyb38_w36 229), §5.11c (ours38b_s 243, ours38b_all_s 239), §5.12 seed 1 (ours36 236, hyb38 237, ours38b_s 243; pooled differences ≤ 2.5 pp, none significant), §5.13 route attribution (exploratory), §5.14 D1 (pre-registered, FINAL).
- Gates: A passed on count; B not met for the macro model (audit §4.9, verdict unchanged); C not met; D not run — LOCKED38 (673) untouched, needs the user's decision.
- REPORT_38.md answers 1–11, §3 closure and next steps current. CONTROLLERS_38.json holds every controller incl. hyb38b_orc (PRIVILEGED).
- Pages: main https://claude.ai/artifact/J2KtTQKHiYzZVdW2b545Ve (v6, 00:30; seed-1 column, §5.12–5.14; html republished, 42 assets unchanged); companion https://claude.ai/artifact/UM95kFXwCV486K8acctTwd (v5). URLs in ARTIFACT_URLS_38.json.
- FAILURES_38.md is from 20:36 (seed 0 only); regenerate with `python scripts/v38/failures38.py` if seed-1 rows are wanted.

## Resume (every command skips finished outputs; delete the matching jobs/*.done before relaunching a queue)
```
scripts/guard/launch.sh q38_orc2 1G -- python scripts/guard/queue.py jobs/p38_dev_orcroute.txt --parallel 10 --min-free-gb 14   # D1 (done)
scripts/guard/launch.sh q38_s1 1G -- python scripts/guard/queue.py jobs/p38_dev_s1.txt --parallel 10 --min-free-gb 14           # seed 1 (done)
python scripts/v38/cmp38.py --set dev --a ours38b_s --b hyb38b_orc; python scripts/v38/seeds38.py --a ours36 --b ours38b_s
python scripts/v38/routes38.py --ctrls ours38b_s hyb38b_orc --ids-file docs/cross_effector_wm_3_8/FACE121_dev_ids.txt
python scripts/v38/site38.py; python scripts/v38/site38.py media
```

## Next (by expected information value)
1. Decision for the user: Gate D (one evaluation of ours36, hyb38 and ours38b_s on LOCKED38).
2. Locate where the learned route ranking loses the oracle's pivots (L2 shortlist, L1 re-ranking, or the uncertainty gate) by logging learned and simulated scores of the same candidates at the same states, then test the matching deployable fix on the 121 face trials.
3. A route ranker trained listwise on simulator-labelled candidate sets from play states (no development-trial labels), evaluated between ours38b (32 / 121) and the D1 bound (48 / 121).
