"""Tables for RESULTS.md from finished cells only: docs/cross_object_2_8/RESULTS_TABLES.csv and a Markdown fragment on stdout. Unfinished rows stay out; Wilson 95 % intervals; denominators always shown."""
import csv, glob, json, math, sys
from pathlib import Path
RES = Path("results/oplay28"); S = json.load(open("docs/cross_object_2_8/SPLIT.json"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return ((c - h) / d, (c + h) / d)


def trials(root):
    out = []
    for f in sorted(glob.glob(str(root / "*" / "*" / "eval.json"))):
        o, e = f.split("/")[-3:-1]
        for t in json.load(open(f))["trials"]:
            out.append(dict(obj=o, tool=e, goal=t["goal"], ok=bool(t["success30"]), ok15=bool(t["success15"]), held=bool(t["success30"]) and t["th_final_deg"] <= 30, inv=bool(t["invalid_start"]), nc=bool(t["no_contact_success"]), reason=t.get("reason"), env=t["env_ticks"], F=t["peak_force"]))
    return out


def row(name, T):
    V = [t for t in T if not t["inv"]]; n = len(V); k = sum(t["ok"] for t in V); h = sum(t["held"] for t in V); lo, hi = wilson(k, n); G = {g: (sum(t["ok"] for t in V if t["goal"] == g), sum(t["goal"] == g for t in V)) for g in ("yaw90", "yaw180", "reorient")}
    return dict(run=name, n=n, success=k, rate=round(k / max(n, 1), 3), ci_lo=round(lo, 3), ci_hi=round(hi, 3), held=h, within15=sum(t["ok15"] for t in V), invalid=len(T) - n, no_contact=sum(t["nc"] for t in T), lost=sum(t["reason"] == "cube_lost" for t in V), yaw90=f"{G['yaw90'][0]}/{G['yaw90'][1]}", yaw180=f"{G['yaw180'][0]}/{G['yaw180'][1]}", reorient=f"{G['reorient'][0]}/{G['reorient'][1]}")


R = []
G = {}
for d in sorted(x for x in (RES / "final").glob("*") if x.is_dir()) if (RES / "final").exists() else []:
    G.setdefault(d.name.split("_s")[0], []).extend(trials(d))
for g, T in G.items():
    for name, objs in (("train", S["train"]), ("sealed", S["test"])):
        X = [t for t in T if t["obj"] in objs]
        if X:
            R.append(row(f"final {g} {name}", X))
for d in sorted((RES / "dev").glob("f_*")):
    T = trials(d)
    if T:
        R.append(row(f"dev {d.name}", T))
if R:
    with open("docs/cross_object_2_8/RESULTS_TABLES.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(R[0])); w.writeheader(); w.writerows(R)
    print("| run | success | 95 % CI | held | yaw 90 | yaw 180 | reorient | invalid | lost |\n|---|---|---|---|---|---|---|---|---|")
    for r in R:
        print(f"| {r['run']} | {r['success']}/{r['n']} ({100 * r['rate']:.0f} %) | {100 * r['ci_lo']:.0f}-{100 * r['ci_hi']:.0f} % | {r['held']} | {r['yaw90']} | {r['yaw180']} | {r['reorient']} | {r['invalid']} | {r['lost']} |")
