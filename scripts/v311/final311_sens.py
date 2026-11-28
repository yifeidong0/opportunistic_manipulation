"""Phase 3.11 POST-HOC sensitivity of the FINAL311 principal contrasts to the evaluator crash (RESULTS_311 §7 'Evaluator crash').
Crash trials are identified from the job logs: a job of jobs/q311_final_principal.txt whose log contains the edge-flip AttributeError
("has no attribute 'a_w'") crashed on the first trial of its --ids list that has no record. Three treatments of those trials:
  A  registered rule (GATES A8): completed paired intersection, crash trials missing (= scripts/v311/final311.py)
  B  crash counted as a failure of the crashing arm (valid trial, success False)
  C  crash trials replaced by the rerun with fix311 (results/phase_3_11/eval/final_fix/<arm>/<id>.json; missing reruns -> excluded)
Same paired statistics as final311.py (exact McNemar, paired 95 % interval, Holm over the three principal contrasts).
Output results/phase_3_11/analysis/final311_sens.json (atomic).  python3 scripts/v311/final311_sens.py"""
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, "scripts/v311")
from final311 import PRINCIPAL, holm, mcnemar, paired_ci

E = Path("results/phase_3_11/eval"); MAN = json.load(open("docs/cross_effector_wm_3_11/MANIFEST_311_final.json")); IDS = sorted(t["id"] for t in MAN["trials"])
valid = lambda r: not r.get("invalid_start") and r.get("init_status", "ok") == "ok"


def crash_trials():
    out = {}
    for l in open("jobs/q311_final_principal.txt"):
        if not l.startswith("p311e_"):
            continue
        name = l.split()[0]; arm = re.match(r"p311e_(.+?)_final", name).group(1); log = Path(f"results/logs/{name}.log")
        if log.exists() and "has no attribute 'a_w'" in log.read_text(errors="ignore"):
            ids = l.split("--ids ")[1].split(); miss = [i for i in ids if not (E / "final" / arm / f"{i}.json").exists()]
            if miss:
                out.setdefault(arm, []).append(miss[0])
    return out


def load(arm, crash, mode):
    R = {i: json.loads((E / "final" / arm / f"{i}.json").read_text()) for i in IDS if (E / "final" / arm / f"{i}.json").exists()}
    for i in crash.get(arm, []):
        if mode == "B":
            R[i] = dict(success=False, reason="evaluator_crash")
        elif mode == "C" and (E / "final_fix" / arm / f"{i}.json").exists():
            R[i] = json.loads((E / "final_fix" / arm / f"{i}.json").read_text())
    return R


def main():
    crash = crash_trials(); res = dict(crash_trials=crash, treatments={})
    for mode in "ABC":
        R = {arm: load(arm, crash, mode) for arm in {a for c in PRINCIPAL for a in c}}; rows = {}
        for x, y in PRINCIPAL:
            com = [i for i in IDS if i in R[x] and i in R[y] and valid(R[x][i]) and valid(R[y][i])]
            b = sum(bool(R[x][i]["success"]) and not R[y][i]["success"] for i in com); c = sum(bool(R[y][i]["success"]) and not R[x][i]["success"] for i in com); d, ci = paired_ci(b, c, len(com))
            rows[f"{x}_vs_{y}"] = dict(n=len(com), x=sum(bool(R[x][i]["success"]) for i in com), y=sum(bool(R[y][i]["success"]) for i in com), x_only=b, y_only=c, diff_pp=d, ci95=ci, p=round(mcnemar(b, c), 4))
        for k, h in zip(rows, holm([v["p"] for v in rows.values()])):
            rows[k]["holm"] = h
        arms = {arm: dict(records=len(R[arm]), valid=sum(valid(r) for r in R[arm].values()), success=sum(bool(r["success"]) for r in R[arm].values() if valid(r))) for arm in R}
        res["treatments"][mode] = dict(arms=arms, principal=rows); print(mode, json.dumps(arms), json.dumps(rows))
    res["fix_reruns"] = {arm: {i: (json.loads((E / "final_fix" / arm / f"{i}.json").read_text()).get("success") if (E / "final_fix" / arm / f"{i}.json").exists() else None) for i in ids} for arm, ids in crash.items()}
    o = Path("results/phase_3_11/analysis/final311_sens.json"); t = o.with_suffix(".tmp"); t.write_text(json.dumps(res, indent=1)); os.replace(t, o)


if __name__ == "__main__":
    main()
