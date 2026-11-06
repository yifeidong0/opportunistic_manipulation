"""Post-hoc (2026-11-06) stratification of the Phase 2.13 graph-MPC trials by the measured start state: the start node (gravity cell, tipping ease) of
every trial is computed from the first logged object pose of the baseline record with graph213.binning.node_of, and the paired M1 - M0 (and M2, M3)
success differences are reported for flat starts (tipping ease < 1) and tippable starts (>= 1), overall and on the support-face stratum, with a
bootstrap over trials. Also the graph-candidate execution funnel per start class. -> results/phase_2_13/mpc_by_start.json
  python scripts/v213/mpc_start213.py"""
import json, sys
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

M = json.load(open("docs/cross_effector_wm_2_13/MANIFEST_213.json")); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); R = Path("results/phase_2_13/mpc")


def boot(v, n=4000, seed=0):
    v = np.asarray(v, float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 4), round(float(np.percentile(b, 2.5)), 4), round(float(np.percentile(b, 97.5)), 4), len(v)]


def main():
    objs = {}; rows = []
    for cid, c in M["cells"].items():
        for t in c["trials"]:
            recs = {k: json.loads((R / k / f"{t['id']}.json").read_text()) for k in ("M0", "M1", "M2", "M3") if (R / k / f"{t['id']}.json").exists()}
            if "M0" not in recs or not recs["M0"]["log"]["q"]:
                continue
            if t["asset"] not in objs:
                o = ObjectModel.from_spec(object_spec(TB, t["asset"])); objs[t["asset"]] = (o, canon_perm(o.hull)[0])
            o, perm = objs[t["asset"]]; L = recs["M0"]["log"]; nd = node_of(o, dict(p=L["p"][0], q=L["q"][0]), t["boxes"], perm)
            rows.append(dict(id=t["id"], ctx=cid, asset=t["asset"], family=t["family"], stratum=t.get("stratum"), start_cell=nd["cell"], start_ucell=nd["ucell"], tip_ease=nd["tip_ease"], gap_bin=nd["gap_bin"], cls="tippable" if nd["tip_ease"] >= 1.0 else "flat",
                             **{f"ok_{k}": (None if r["invalid_start"] else bool(r["success"])) for k, r in recs.items()}, **{f"gexec_{k}": r["funnel"]["executed_graph"] for k, r in recs.items() if k != "M0"}, **{f"ndec_{k}": r["funnel"]["decisions"] for k, r in recs.items()}))
    out = dict(n=len(rows), rows=rows, strata={})
    for name, sel in (("all", lambda r: True), ("face", lambda r: r["stratum"] == "face"), ("yaw", lambda r: r["stratum"] == "yaw"), ("reposition", lambda r: r["family"] == "reposition"), ("repose", lambda r: r["family"] == "repose")):
        for cls in ("flat", "tippable", "any"):
            S = [r for r in rows if sel(r) and (cls == "any" or r["cls"] == cls)]; d = {}
            for k in ("M1", "M2", "M3"):
                P = [r for r in S if r.get(f"ok_{k}") is not None and r.get("ok_M0") is not None]
                if P:
                    d[f"{k}-M0"] = boot([float(r[f"ok_{k}"]) - float(r["ok_M0"]) for r in P]); d[f"{k}_ok"] = f"{sum(r[f'ok_{k}'] for r in P)}/{len(P)}"; d[f"M0_ok_vs_{k}"] = f"{sum(r['ok_M0'] for r in P)}/{len(P)}"
                    d[f"{k}_graph_exec"] = f"{sum(r.get(f'gexec_{k}', 0) for r in P)}/{sum(r.get(f'ndec_{k}', 0) for r in P)} decisions"
            out["strata"][f"{name}|{cls}"] = dict(n=len(S), ease_mean=round(float(np.mean([r["tip_ease"] for r in S])), 2) if S else None, cells=sorted({r["start_ucell"] for r in S}), **d)
    Path("results/phase_2_13/mpc_by_start.json").write_text(json.dumps(out, indent=1))
    for k, v in out["strata"].items():
        print(k, {kk: vv for kk, vv in v.items() if kk != "cells"})


if __name__ == "__main__":
    main()
