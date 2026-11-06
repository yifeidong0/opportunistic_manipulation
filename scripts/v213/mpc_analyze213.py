"""Phase 2.13 MPC analysis (H3) -> results/phase_2_13/mpc_summary.json. Trials of MANIFEST_213.json run by eval213 (records results/phase_2_13/mpc/<ctrl>/<id>.json).
Per controller: valid trials (controller-free start validity as judged by the runner), successes by family and stratum (face-change = reorientation 'face' and
repose 'face'), paired contrasts vs M0 on the trials both completed (trial-cluster bootstrap, 95 % interval), time to success, planning ms per decision,
and the graph-candidate funnel (retrieved -> instantiated -> executed decisions). Incomplete cells are reported as pending, never filled.
  python scripts/v213/mpc_analyze213.py"""
import json
from pathlib import Path

import numpy as np

M = json.load(open("docs/cross_effector_wm_2_13/MANIFEST_213.json")); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}; R = Path("results/phase_2_13/mpc"); CTRL = ["M0", "M1", "M2", "M3"]


def load(ctrl):
    out = {}
    for f in (R / ctrl).glob("*.json") if (R / ctrl).exists() else []:
        r = json.loads(f.read_text()); out[r["id"]] = r
    return out


def boot(vals, n=2000, seed=0):
    v = np.asarray(vals, float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def strata(t):
    fam = t["family"]; st = t.get("stratum"); return fam, ("face-change" if (fam != "reposition" and st == "face") else ("yaw" if fam != "reposition" else "move"))


def main():
    D = {c: load(c) for c in CTRL}; out = dict(n_manifest=len(T), controllers={}, paired={}, by_context={})
    for c, rec in D.items():
        if not rec:
            continue
        val = {i: r for i, r in rec.items() if not r["invalid_start"]}; rows = dict(records=len(rec), valid=len(val), invalid=len(rec) - len(val), pending=len(T) - len(rec), success=sum(r["success"] for r in val.values()))
        for key in ("reorientation", "reposition", "repose", "face-change", "yaw", "move"):
            sub = [r for i, r in val.items() if key in strata(T[i])]; rows[key] = [sum(r["success"] for r in sub), len(sub)]
        rows["t_success_median"] = float(np.median([r["t_success"] for r in val.values() if r["success"]])) if any(r["success"] for r in val.values()) else None
        rows["plan_ms"] = round(float(np.mean([r["plan_ms"] for r in val.values()])), 1) if val else None
        fun = {k: sum((r.get("funnel") or {}).get(k, 0) for r in val.values()) for k in ("decisions", "executed_graph", "graph_retrieved", "graph", "graph_need_face", "graph_trusted")}; rows["funnel"] = fun
        rows["reasons"] = {}
        for r in val.values():
            k = r.get("reason") or ("success" if r["success"] else "no success within cap"); rows["reasons"][k] = rows["reasons"].get(k, 0) + 1
        out["controllers"][c] = rows
    base = D.get("M0", {})
    for c in ("M1", "M2", "M3"):
        rec = D.get(c, {}); ids = [i for i in rec if i in base and not rec[i]["invalid_start"] and not base[i]["invalid_start"]]
        if not ids:
            continue
        d = [int(rec[i]["success"]) - int(base[i]["success"]) for i in ids]; row = dict(n=len(ids), delta_pp=boot([100 * x for x in d]), only_c=sum(x > 0 for x in d), only_m0=sum(x < 0 for x in d), both=sum(rec[i]["success"] and base[i]["success"] for i in ids))
        for key in ("face-change", "yaw", "move"):
            sub = [i for i in ids if key in strata(T[i])]; row[key] = dict(n=len(sub), c=sum(rec[i]["success"] for i in sub), m0=sum(base[i]["success"] for i in sub), delta_pp=boot([100 * (int(rec[i]["success"]) - int(base[i]["success"])) for i in sub]))
        out["paired"][f"{c}-M0"] = row
    for cid in M["cells"]:
        out["by_context"][cid] = {c: [sum(r["success"] for i, r in D[c].items() if T[i]["ctx"] == cid and not r["invalid_start"]), sum(1 for i, r in D[c].items() if T[i]["ctx"] == cid and not r["invalid_start"])] for c in CTRL if D.get(c)}
    Path("results/phase_2_13/mpc_summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(dict(controllers={c: {k: v for k, v in x.items() if k in ("records", "valid", "success", "face-change", "yaw", "move", "plan_ms")} for c, x in out["controllers"].items()}, paired={k: {kk: vv for kk, vv in v.items() if kk in ("n", "delta_pp", "only_c", "only_m0", "face-change")} for k, v in out["paired"].items()})))


if __name__ == "__main__":
    main()
