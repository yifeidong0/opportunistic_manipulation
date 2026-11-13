"""Route attribution for the hybrid controllers (exploratory, not pre-registered): per controller and evaluation seed, how often the gated
macro-model route ran (planner.counts.route_executions), success with vs without a route, by stratum, which primitive families ran, and how
the trials that a hybrid wins or loses against ours36 (paired, same seed) split by route use. Reads only immutable records.
  python scripts/v38/routes38.py [--ctrls hyb38 ours38b_s ...] [--ids-file docs/cross_effector_wm_3_8/FACE121_dev_ids.txt] [--json results/phase_3_8/analysis/routes38.json]"""
import argparse, json, os
from collections import Counter
from pathlib import Path

D = Path("docs/cross_effector_wm_3_8"); M = {t["id"]: t for t in json.loads((D / "MANIFEST_38_full.json").read_text())["trials"]}
DEV = [l.strip() for l in open(D / "SMOKE38_DEV_ids.txt") if l.strip()]; EV = Path("results/phase_3_8/eval")


def load(s, c):
    R = {}
    for i in DEV:
        f = EV / s / c / f"{i}.json"
        if f.exists():
            R[i] = json.loads(f.read_text())
    return R


def stratum(i):
    t = M[i]
    return "reposition" if t["family"] == "reposition" else t.get("stratum")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ctrls", nargs="*", default=["hyb38", "hyb38_w36", "ours38b_s", "ours38b_all_s"]); ap.add_argument("--json", default=None); ap.add_argument("--ids-file", default=None); x = ap.parse_args(); out = {}
    global DEV
    if x.ids_file:
        DEV = [l.strip() for l in open(x.ids_file) if l.strip()]
    for s in ("dev", "dev_s1"):
        ref = load(s, "ours36")
        for c in x.ctrls:
            R = load(s, c)
            if len(R) < len(DEV):
                continue
            rt = {i: int(r["planner"]["counts"].get("route_executions", 0)) for i, r in R.items()}; ok = {i: bool(r["success"]) for i, r in R.items()}
            row = dict(n=len(R), plans=sum(r["planner"]["counts"].get("route_plans", 0) for r in R.values()), executions=sum(rt.values()), trials_with_route=sum(v > 0 for v in rt.values()),
                       families=dict(Counter(p["family"] for r in R.values() for p in r["prims"])), endpoints=dict(Counter(p.get("endpoint") for r in R.values() for p in r["prims"])), strata={})
            for st in ("face", "yaw", "reposition"):
                I = [i for i in R if stratum(i) == st]; W = [i for i in I if rt[i]]; N = [i for i in I if not rt[i]]
                row["strata"][st] = dict(n=len(I), with_route=len(W), success_with_route=sum(ok[i] for i in W), without_route=len(N), success_without_route=sum(ok[i] for i in N))
            face = Counter(); piv_theta = []
            for i in R:
                if stratum(i) != "face":
                    continue
                fam = {q["family"] for q in R[i]["prims"]}; k = "pivot_or_seat" if fam & {"tpivot", "hpivot", "seat"} else ("slide_or_poke_only" if fam else "no_route")
                face[f"{k}/{'success' if ok[i] else 'failure'}"] += 1
                if ok[i] and k == "pivot_or_seat":
                    piv_theta.append(round(max(q.get("theta_max_deg", 0.0) for q in R[i]["prims"] if q["family"] in ("tpivot", "hpivot", "seat")), 1))
            row["face_by_route"] = dict(face); row["face_success_pivot_theta_max_deg"] = sorted(piv_theta)
            if len(ref) == len(DEV):
                bw = [i for i in R if ok[i] and not ref[i]["success"]]; aw = [i for i in R if ref[i]["success"] and not ok[i]]
                row["vs_ours36"] = dict(hybrid_only=len(bw), hybrid_only_with_route=sum(rt[i] > 0 for i in bw), ours36_only=len(aw), ours36_only_with_route=sum(rt[i] > 0 for i in aw))
            out[f"{s}/{c}"] = row
            v = row.get("vs_ours36", {}); st = row["strata"]
            print(f"{s:6s} {c:14s} route plans {row['plans']:4d} executed {row['executions']:4d} trials with route {row['trials_with_route']:3d}/{row['n']}  "
                  + "  ".join(f"{k} {d['success_with_route']}/{d['with_route']} vs {d['success_without_route']}/{d['without_route']}" for k, d in st.items())
                  + (f"  | wins vs ours36 {v['hybrid_only']} (route {v['hybrid_only_with_route']}), losses {v['ours36_only']} (route {v['ours36_only_with_route']})" if v else ""))
            print("        families", row["families"], "endpoints", row["endpoints"])
            print("        face trials by route type", row["face_by_route"], "pivot tip angle in face successes", row["face_success_pivot_theta_max_deg"])
    if x.json:
        p = Path(x.json); t = p.with_suffix(".tmp"); t.write_text(json.dumps(out, indent=1)); os.replace(t, p)


if __name__ == "__main__":
    main()
