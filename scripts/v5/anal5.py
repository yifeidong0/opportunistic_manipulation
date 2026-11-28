"""Phase 5 interaction audit of one fixed-system dataset (5.03–5.06, 5.12 transition matrix): per primitive family the proposed / entry-failed /
executed counts, endpoints, measured rotation magnitude (start → end of the record, geodesic), support-face changes, losses and sibling-group
statistics (groups, size, rotation spread inside a group). -> <ctx>/audit5.json and a markdown block.
  python3 scripts/v5/anal5.py --ctx results/phase_5/5.01/B/r0"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctx", required=True); a = ap.parse_args(); d = Path(a.ctx); I = json.loads((d / "index.json").read_text()); fam = defaultdict(lambda: dict(proposed=0, entry_fail=0, executed=0, endpoints=Counter(), face=0, lost=0, theta=[], ticks=[])); groups = []
    for si in range(len(I["scenes"])):
        rf = d / f"rec_{si:05d}.json"
        if not rf.exists():
            continue
        R_ = json.loads(rf.read_text()); S = np.load(d / f"sc_{si:05d}.npz") if (d / f"sc_{si:05d}.npz").exists() else None; by = defaultdict(list)
        for r in R_:
            f = r.get("fam41") or r["family"]; F = fam[f]; F["proposed"] += 1
            if r["endpoint"] == "entry_fail":
                F["entry_fail"] += 1; continue
            F["executed"] += 1; F["endpoints"][r["endpoint"]] += 1; F["face"] += int(bool(r.get("face_change"))); F["lost"] += int(r["endpoint"] in ("lost", "safety")); F["ticks"].append(r.get("ticks", 0))
            if S is not None and r.get("traj") is not None:
                q = S[f"{r['traj']}/cube_q"]; th = float(np.degrees((R.from_quat(q[0][[1, 2, 3, 0]]).inv() * R.from_quat(q[-1][[1, 2, 3, 0]])).magnitude())); F["theta"].append(th); by[(r.get("decision"), r.get("parent"))].append(th)
        for k, v in by.items():
            if len(v) >= 3:
                groups.append(dict(scene=si, decision=k[0], parent=k[1], n=len(v), theta_spread=float(np.ptp(v)), theta_max=float(max(v))))
    out = dict(ctx=str(d), status=I["status"], scenes=len(I["scenes"]), episodes=len(I["episodes"]), ticks=I["ticks"], seconds=I["seconds"], stat_total=I["stat_total"], families={f: dict(proposed=F["proposed"], entry_fail=F["entry_fail"], executed=F["executed"], endpoints=dict(F["endpoints"]), face_changes=F["face"], lost=F["lost"], theta_median=float(np.median(F["theta"])) if F["theta"] else None, theta_p90=float(np.percentile(F["theta"], 90)) if F["theta"] else None, theta_ge30=int(sum(t >= 30 for t in F["theta"])), ticks_median=float(np.median(F["ticks"])) if F["ticks"] else None) for f, F in fam.items()},
               groups=dict(n=len(groups), size_mean=float(np.mean([g["n"] for g in groups])) if groups else None, spread_median=float(np.median([g["theta_spread"] for g in groups])) if groups else None, informative_ge10=int(sum(g["theta_spread"] >= 10 for g in groups))))
    (d / "audit5.json").write_text(json.dumps(out, indent=1)); L = [f"| family | proposed | entry fail | executed | endpoints | face changes | lost | θ median / p90 (°) | ≥ 30° |", "|---|---:|---:|---:|---|---:|---:|---|---:|"]
    for f, F in sorted(out["families"].items()):
        L.append(f"| {f} | {F['proposed']} | {F['entry_fail']} | {F['executed']} | {', '.join(f'{k} {v}' for k, v in sorted(F['endpoints'].items()))} | {F['face_changes']} | {F['lost']} | {F['theta_median'] if F['theta_median'] is None else round(F['theta_median'], 1)} / {F['theta_p90'] if F['theta_p90'] is None else round(F['theta_p90'], 1)} | {F['theta_ge30']} |")
    L.append(f"\nSibling groups (≥ 3 executed): {out['groups']['n']}, mean size {out['groups']['size_mean']}, median rotation spread {out['groups']['spread_median']}°, groups with spread ≥ 10°: {out['groups']['informative_ge10']}. Episodes {out['episodes']}, charged ticks {out['ticks']}, wall {out['seconds']:.0f} s, status {out['status']}.")
    (d / "audit5.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
