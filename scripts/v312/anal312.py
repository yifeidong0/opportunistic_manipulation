"""Phase 3.12 closed-loop analysis (partial-safe): per arm counts with denominators (valid trials = not invalid_start, Phase 3.11 rule), Wilson
intervals, support-change tasks, object loss, no-progress timeouts, decisions, planning latency; paired contrasts with the anchor on common valid
scenes (exact McNemar, Holm over the two pre-registered primary contrasts DiT-MPC vs Anchor and DiT-Plan vs Anchor), per-stratum tables.
Anchor-MPC = the FINAL311 anchor311 records (results/phase_3_11/eval/final/anchor311; reproduced exactly on a 6-scene prefix, RUN_LOG 13:30).
  python3 scripts/v312/anal312.py --panel quarter [--arms ditmpc312 ditplan312 ...]   -> results/phase_3_12/analysis/closed_<panel>.json / .md"""
import argparse, json, os
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

MAN = {t["id"]: t for t in json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())["trials"]}
PANELS = dict(quarter="docs/cross_effector_wm_3_12/QUARTER312_ids.txt", final="docs/cross_effector_wm_3_11/FINAL311_ids.txt")
ANCHOR = Path("results/phase_3_11/eval/final/anchor311"); PRIMARY = ("ditmpc312", "ditplan312")
LAB = dict(anchor311="Anchor-MPC (historical controller of record, FINAL311 records)", ditmpc312="DiT-MPC (ours)", ditplan312="DiT-Plan (ours)", ditmpc312_mean="DiT-MPC, sample-mean scoring", detmpc312="deterministic Transformer in MPC", ditmpc312_fo="future-mask-only DiT in MPC", ditmpc312_nohist="no-history DiT in MPC")


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def load(d, ids):
    R = {}
    for i in ids:
        f = Path(d) / f"{i}.json"
        if f.exists():
            R[i] = json.loads(f.read_text())
    return R


def valid(r):
    return (not r.get("invalid_start")) and r.get("init_status", "ok") == "ok"


def arm_stats(R, ids):
    V = {i: r for i, r in R.items() if valid(r)}; S = [i for i, r in V.items() if r["success"]]; face = [i for i in V if "transition" in MAN[i]["task_class"]]
    lost = sum(1 for r in V.values() if "lost" in (r.get("reason") or "") or r.get("drop_tick") is not None); nop = sum(1 for r in V.values() if not r["success"] and r.get("n_actions", 0) >= r.get("cap_ticks", 10 ** 9))
    out = dict(records=len(R), valid=len(V), success=len(S), rate=round(100 * len(S) / len(V), 1) if V else None, ci=wilson(len(S), len(V)), face_valid=len(face), face_success=sum(1 for i in face if V[i]["success"]), lost=lost, timeout=nop,
               decisions=float(np.mean([r.get("n_decisions", 0) for r in V.values()])) if V else None, plan_ms=float(np.mean([r.get("plan_ms", 0) for r in V.values()])) if V else None, wall_h=round(sum(r.get("wall_s", 0) for r in R.values()) / 3600, 2),
               rollout_ms=float(np.mean([r["dit"]["rollout_ms_mean"] for r in V.values() if r.get("dit") and r["dit"].get("rollout_ms_mean")])) if any(r.get("dit") for r in V.values()) else None, crashed=sum(1 for r in R.values() if r.get("exit") not in ("ok", "init_collision")))
    for st in ("id", "instance_ood", "category_ood"):
        ids_s = [i for i in V if MAN[i]["stratum311"] == st]; out[st] = [sum(1 for i in ids_s if V[i]["success"]), len(ids_s)]
    for fam in ("reorientation", "reposition", "repose"):
        ids_s = [i for i in V if MAN[i]["family"] == fam]; out[fam] = [sum(1 for i in ids_s if V[i]["success"]), len(ids_s)]
    return out


def paired(A, B):
    common = [i for i in A if i in B and valid(A[i]) and valid(B[i])]; a = sum(1 for i in common if A[i]["success"]); b = sum(1 for i in common if B[i]["success"])
    ao = sum(1 for i in common if A[i]["success"] and not B[i]["success"]); bo = sum(1 for i in common if B[i]["success"] and not A[i]["success"]); p = binomtest(ao, ao + bo, 0.5).pvalue if ao + bo else 1.0
    la = sum(1 for i in common if "lost" in (A[i].get("reason") or "") or A[i].get("drop_tick") is not None); lb = sum(1 for i in common if "lost" in (B[i].get("reason") or "") or B[i].get("drop_tick") is not None)
    return dict(n=len(common), x=a, y=b, x_only=ao, y_only=bo, p=round(float(p), 4), lost_x=la, lost_y=lb)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--panel", default="quarter"); ap.add_argument("--arms", nargs="*", default=["ditmpc312", "ditplan312", "ditmpc312_mean", "detmpc312", "ditmpc312_fo", "ditmpc312_nohist"]); a = ap.parse_args()
    ids = Path(PANELS[a.panel]).read_text().split(); anc = load(ANCHOR, ids); out = dict(panel=a.panel, n_ids=len(ids), arms={"anchor311": arm_stats(anc, ids)}, contrasts={})
    for arm in a.arms:
        R = load(f"results/phase_3_12/eval/{a.panel}/{arm}", ids)
        if R:
            out["arms"][arm] = arm_stats(R, ids); out["contrasts"][f"{arm}_vs_anchor311"] = paired(R, anc)
    ps = [(k, v["p"]) for k, v in out["contrasts"].items() if k.split("_vs_")[0] in PRIMARY]
    for rank, (k, p) in enumerate(sorted(ps, key=lambda x: x[1])):
        out["contrasts"][k]["p_holm"] = round(min(1.0, p * (len(ps) - rank)), 4)
    od = Path("results/phase_3_12/analysis"); od.mkdir(parents=True, exist_ok=True); f = od / f"closed_{a.panel}.json"; t = f.with_suffix(".tmp"); t.write_text(json.dumps(out, indent=1)); os.replace(t, f)
    L = [f"# Closed loop, panel {a.panel} ({len(ids)} scenes)", "", "| arm | records | valid | success [Wilson 95 %] | lost | timeouts | support-change | ID · inst · cat | decisions | plan ms | rollout ms |", "|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for k, v in out["arms"].items():
        L.append(f"| {LAB.get(k, k)} | {v['records']} / {len(ids)} | {v['valid']} | {v['success']} ({v['rate']} %) [{v['ci'][0]}, {v['ci'][1]}] | {v['lost']} | {v['timeout']} | {v['face_success']} / {v['face_valid']} | {v['id'][0]}/{v['id'][1]} · {v['instance_ood'][0]}/{v['instance_ood'][1]} · {v['category_ood'][0]}/{v['category_ood'][1]} | {v['decisions'] and round(v['decisions'], 1)} | {v['plan_ms'] and round(v['plan_ms'])} | {v['rollout_ms'] and round(v['rollout_ms'])} |")
    L += ["", "Paired on common valid scenes (exact McNemar; Holm over the two primary contrasts):"]
    for k, v in out["contrasts"].items():
        L.append(f"- {k}: {v['x']} vs {v['y']} of {v['n']} (discordant {v['x_only']} / {v['y_only']}, p = {v['p']}" + (f", Holm {v['p_holm']}" if "p_holm" in v else "") + f"); lost {v['lost_x']} vs {v['lost_y']}")
    (od / f"closed_{a.panel}.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
