"""P3 summary: the lying cylinder (mesh atlas, 24 patches), turn 90 deg about z, arms goal_only / wvm_task_WVM / wvm_teacher_WVM, runs tagged _p3_s<k>.
Writes results/wvm/p3_cylinder.{json,html}: per-arm held-out mean over seeds, rollouts to first success, LP-feasible patch counts.
  python scripts/contact_redistribution/wvm_p3_summary.py
"""
import glob, html, json
from pathlib import Path

import numpy as np

R = Path("results/wvm"); PL = Path("results/contact_redistribution/plans")


def main():
    runs = {}
    for f in sorted(glob.glob(str(PL / "*_p3*_s*" / "plans.json"))):
        d = json.loads(Path(f).read_text()); task = Path(f).parent.name; base = task.rsplit("_s", 1)[0]
        cands = d.get("wvm_candidates") or {}
        for m, r in d["methods"].items():
            pf = Path(f).parent / f"{m}_{r['best_graph'].replace('+', '_')}.json"; pred = json.loads(pf.read_text())["predicted"]
            cpu = Path(f).parent / f"cpu_heldout_{m}.json"
            runs.setdefault(base, {}).setdefault(m, []).append(dict(heldout=r["heldout"]["success_rate"], rtfs=pred.get("rollouts_to_first_success"),
                                                                 n_feasible=len([c for c in cands.get(m, []) if c.get("feasible")]) if isinstance(cands.get(m), list) else None,
                                                                 cpu=json.loads(cpu.read_text())["success_rate"] if cpu.exists() else None, backend=d["budget"].get("backend", "")))
    out = {}; parts = []
    for base, arms in runs.items():
        out[base] = {}
        rows = []
        for m, lst in arms.items():
            hs = [v["heldout"] for v in lst]; rt = [v["rtfs"] for v in lst]; found = [x for x in rt if x is not None]; cs = [v["cpu"] for v in lst if v["cpu"] is not None]
            out[base][m] = dict(seeds=len(lst), heldout_mean=float(np.mean(hs)), per_seed=hs, rtfs=rt, found=len(found), n_feasible=lst[0]["n_feasible"], cpu_mean=float(np.mean(cs)) if cs else None)
            rows.append("<tr><td>%s</td><td>%d</td><td>%d/%d</td><td>%s</td><td><b>%.2f</b></td><td>%s</td><td>%s</td></tr>" % (
                html.escape(m), len(lst), len(found), len(lst), html.escape(str(rt)), float(np.mean(hs)), html.escape(str([round(h, 2) for h in hs])),
                "–" if not cs else "%.2f" % float(np.mean(cs))))
        parts.append("<h3>%s</h3><div class='tbl'><table><thead><tr><th>arm</th><th>seeds</th><th>seeds with a success during planning</th><th>rollouts to first success per seed</th><th>held-out mean</th><th>per seed</th><th>CPU re-check</th></tr></thead><tbody>%s</tbody></table></div>" % (html.escape(base), "".join(rows)))
    if not out:
        print("no P3 runs yet"); return
    (R / "p3_cylinder.json").write_text(json.dumps(out, indent=1)); (R / "p3_cylinder.html").write_text("".join(parts))
    print(json.dumps({b: {m: (a["found"], round(a["heldout_mean"], 2)) for m, a in arms.items()} for b, arms in out.items()}))


if __name__ == "__main__":
    main()
