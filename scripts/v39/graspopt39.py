"""Phase 3.9 grasp choice (H2): per core tool, the G39 grasp with the highest repertoire capability = mean simulated progress of the best
route candidate over the tool's shared training states (results/phase_3_9/graspcap/<tool>.json; an infeasible start counts as progress 0),
ties broken by more feasible states, then smaller |roll|. Uses no DEV39 / LOCKED39 trial. Writes docs/cross_effector_wm_3_9/GRASP_OPT_39.json.
  python scripts/v39/graspopt39.py"""
import json, os, time
from pathlib import Path

import numpy as np

D = Path("docs/cross_effector_wm_3_9"); C = json.load(open(D / "CATALOG_39.json"))


def main():
    choice = {}; detail = {}
    for tool in C["core39"]:
        f = Path("results/phase_3_9/graspcap") / f"{tool[4:]}.json"
        if not f.exists():
            print("missing", tool); continue
        R = json.loads(f.read_text()); rows = []
        for gid, S in R["grasps"].items():
            if not S:
                continue
            P = [v.get("progress", 0.0) if v.get("feasible") else 0.0 for v in S.values()]; feas = sum(v.get("feasible", False) for v in S.values())
            rows.append(dict(grasp=gid, family=C["grasps"][gid]["family"], capability=round(float(np.mean(P)), 4), feasible=feas, n=len(S), roll=abs(C["grasps"][gid]["roll_deg"])))
        rows.sort(key=lambda r: (-r["capability"], -r["feasible"], r["roll"])); choice[tool] = rows[0]["grasp"]; ref = C["tools"][tool]["reference_grasp"]
        detail[tool] = dict(ranking=rows, reference=ref, reference_rank=[r["grasp"] for r in rows].index(ref) + 1 if ref in [r["grasp"] for r in rows] else None, complete=R.get("status") == "COMPLETE")
        print(f"{tool[4:]:26s} chosen {rows[0]['grasp']:28s} {rows[0]['family']:9s} cap {rows[0]['capability']:.3f} | reference {ref} rank {detail[tool]['reference_rank']} cap {next((r['capability'] for r in rows if r['grasp'] == ref), None)} | bank mean {np.mean([r['capability'] for r in rows]):.3f}")
    out = D / "GRASP_OPT_39.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(rule=__doc__.split("\n")[0:4], created=time.strftime("%Y-%m-%d %H:%M"), choice=choice, detail=detail), indent=1)); os.replace(tmp, out)


if __name__ == "__main__":
    main()
