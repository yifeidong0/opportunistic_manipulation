"""Gate B summary table over results/phase_3_12/analysis/gateB/*.json (+ the promotion check of PLAN_312 §8 Gate B against l1_38b).
  python3 scripts/v312/gateB_table312.py"""
import json, os
from pathlib import Path

D = Path("results/phase_3_12/analysis/gateB"); R = {f.stem: json.loads(f.read_text()) for f in sorted(D.glob("*.json"))}
ORDER = ["l1_38b", "l1_38b_all", "l1_G2_s0", "det_s0", "dit_fo_s0", "dit_nohist_s0", "dit_f10_s0", "dit_f30_s0", "dit_s0", "smoke"]
LAB = dict(l1_38b="Historical ensemble L1 (anchor's; roots F+Fd)", l1_38b_all="Ensemble L1 on the whole 3.8 pool", l1_G2_s0="Ensemble L1 fine-tuned on 3.11 play (ours311's route model)", det_s0="Deterministic Transformer (same tokens, data, budget)", dit_fo_s0="DiT, future mask only", dit_nohist_s0="DiT, no history", dit_f10_s0="DiT, 10 % episodes", dit_f30_s0="DiT, 30 % episodes", dit_s0="DiT, multi-mask (primary)", smoke="(80-step smoke, pipeline test)")
f1 = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"
L = ["| model | n | HO-3.8 support change: median / mean (°) | HO-3.8 elsewhere mean (°) | HO-3.11 support change: median / mean (°) | HO-3.11 elsewhere (°) | pos cm (3.11) | closest sample (3.11 face) | spread (3.11) | face Brier (3.11) | landing face @1 / @N (3.11 face) | NLL (3.11) | rank ρ / regret / top-1 (3.11) | rank ρ / regret (3.8) | pred s |",
     "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for k in [k for k in ORDER if k in R] + [k for k in R if k not in ORDER]:
    s = R[k]["summary"]; g = lambda a, b, d=1: f1(s.get(a, {}).get(b), d); r1 = s.get("rank_ho311", {}); r0 = s.get("rank_ho38", {})
    L.append(f"| {LAB.get(k, k)} | {R[k]['n']} | {g('ho38_face', 'rot_median')} / {g('ho38_face', 'rot_mean')} | {g('ho38_noface', 'rot_mean')} | {g('ho311_face', 'rot_median')} / {g('ho311_face', 'rot_mean')} | {g('ho311_noface', 'rot_mean')} | {g('ho311', 'pos_cm')} | {g('ho311_face', 'best_rot')} | {g('ho311', 'spread')} | {g('ho311', 'face_brier', 3)} | {g('ho311_face', 'land1', 2)} / {g('ho311_face', 'landN', 2)} | {g('ho311', 'nll', 2)} | {f1(r1.get('rho'), 2)} / {f1(r1.get('regret'))} / {f1(r1.get('top1'), 2)} | {f1(r0.get('rho'), 2)} / {f1(r0.get('regret'))} | {f1(R[k].get('pred_s'), 0)} |")
nm = next((R[k]["summary"] for k in R if "ho311_face" in R[k]["summary"]), None)
if nm:
    L.append(f"| No motion | | {f1(nm['ho38_face']['nm_rot_median'])} / {f1(nm['ho38_face']['nm_rot_mean'])} | {f1(nm['ho38_noface']['nm_rot_mean'])} | {f1(nm['ho311_face']['nm_rot_median'])} / {f1(nm['ho311_face']['nm_rot_mean'])} | {f1(nm['ho311_noface']['nm_rot_mean'])} | {f1(nm['ho311']['nm_pos_cm'])} | | | | | | | | |")
if "l1_38b" in R and "dit_s0" in R:
    a = R["l1_38b"]["summary"]; b = R["dit_s0"]["summary"]; out = {}
    for ho in ("ho311", "ho38"):
        fa, fb = a[f"{ho}_face"]["rot_mean"], b[f"{ho}_face"]["rot_mean"]; na, nb = a[f"{ho}_noface"]["rot_mean"], b[f"{ho}_noface"]["rot_mean"]; ra, rb = a.get(f"rank_{ho}", {}), b.get(f"rank_{ho}", {})
        out[ho] = dict(face_change_rel=(fb - fa) / fa, elsewhere_rel=(nb - na) / na, rho_gain=(rb.get("rho", 0) - ra.get("rho", 0)), regret_rel=((rb.get("regret", 0) - ra.get("regret", 0)) / ra["regret"]) if ra.get("regret") else None)
    L += ["", "Promotion rule (PLAN §8 Gate B, vs the historical ensemble l1_38b): (i) ≥ 10 % lower support-change error without > 10 % regression elsewhere, or (ii) ≥ +0.05 ranking ρ / 10 % lower regret, plus valid samples:", json.dumps(out)]
    for ho in out:
        o = out[ho]; crit_i = o["face_change_rel"] <= -0.10 and o["elsewhere_rel"] <= 0.10; crit_ii = (o["rho_gain"] >= 0.05) or (o["regret_rel"] is not None and o["regret_rel"] <= -0.10)
        L.append(f"- {ho}: (i) {'met' if crit_i else 'not met'} (support change {100 * o['face_change_rel']:+.1f} %, elsewhere {100 * o['elsewhere_rel']:+.1f} %); (ii) {'met' if crit_ii else 'not met'} (ρ {o['rho_gain']:+.2f}, regret {100 * o['regret_rel']:+.1f} %)" if o["regret_rel"] is not None else f"- {ho}: (i) {'met' if crit_i else 'not met'}")
md = "\n".join(L) + "\n"; f = Path("results/phase_3_12/analysis/gateB.md"); t = f.with_suffix(".tmp"); t.write_text(md); os.replace(t, f); print(md)
