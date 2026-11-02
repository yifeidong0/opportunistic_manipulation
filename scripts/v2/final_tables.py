"""Tables of the locked evaluation from finished cells only: overall, per goal, object and tool, Wilson intervals, held rate, losses, invalid starts, worst group. Unfinished cells are counted as such, never estimated. Writes docs/cross_object_2_8b/FINAL_TABLES.json and prints a summary.  python scripts/v2/final_tables.py"""
import collections, glob, json, math
from pathlib import Path
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return [round(100 * (c - h), 1), round(100 * (c + h), 1)]
def table(run, split):
    F = glob.glob(f"results/oplay28c/final/{run}/{split}/*/*/eval.json"); G = collections.defaultdict(lambda: [0, 0]); O = collections.defaultdict(lambda: [0, 0]); T = collections.defaultdict(lambda: [0, 0]); OG = collections.defaultdict(lambda: [0, 0]); k = n = h = lost = inv = force = nc = 0; R = collections.Counter(); pl = []
    for f in F:
        p = f.split("/"); o, t = p[-3], p[-2]; e = json.load(open(f)); pl.append(e["summary"]["mean_plan_ms"]); nc += e["summary"]["no_contact_success"]
        for x in e["trials"]:
            if x["invalid_start"]:
                inv += 1; continue
            s = bool(x["success30"]); n += 1; k += s; h += s and x["th_final_deg"] <= 30; lost += x["reason"] == "cube_lost"; force += (x.get("peak_force") or 0) > 80; R[str(x["reason"])] += 1
            for D, key in ((G, x["goal"]), (O, o), (T, t), (OG, f"{o}|{x['goal']}")):
                D[key][0] += s; D[key][1] += 1
    w = min(O.items(), key=lambda kv: kv[1][0] / max(1, kv[1][1])) if O else None
    return dict(cells=len(F), planned_cells=len(S[split]) * 8, k=k, n=n, rate=round(100 * k / max(1, n), 1), ci=wilson(k, n), held=h, held_rate=round(100 * h / max(1, n), 1), lost=lost, invalid=inv, high_force=force, no_contact=nc, reasons=dict(R), by_goal={a: b for a, b in G.items()}, by_object={a: b for a, b in O.items()}, by_tool={a: b for a, b in T.items()}, by_object_goal={a: b for a, b in OG.items()}, worst_object=w, plan_ms=round(sum(pl) / max(1, len(pl))))
Out = {r: {s: table(r, s) for s in ("train", "test")} for r in ("ours", "b0", "w", "p", "rand", "sim")}; Path("docs/cross_object_2_8b/FINAL_TABLES.json").write_text(json.dumps(Out, indent=1))
for r, v in Out.items():
    for s, t in v.items():
        print(r, s, f"cells {t['cells']}/{t['planned_cells']}", f"{t['k']}/{t['n']} ({t['rate']} %) CI {t['ci']} held {t['held']} lost {t['lost']} invalid {t['invalid']}", t["by_goal"], "worst", t["worst_object"])
