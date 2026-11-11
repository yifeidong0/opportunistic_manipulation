"""Phase 3.6 selection job lists for scripts/guard/queue.py (one line per job: <name> <mem> -- <command>; names deterministic).
  python scripts/v36/jobs36_sel.py wmfeat --set cross_dev  --chunk 2 --out jobs/p36_wf_dev.txt       (all executed configs of each task; skips existing records)
  python scripts/v36/jobs36_sel.py wmfeat --set cross_test --chunk 2 --out jobs/p36_wf_test.txt
  python scripts/v36/jobs36_sel.py wmfeat --set deploy --k 16 --chunk 1 --freeze-shortlist --out jobs/p36_wf_dep.txt   (frozen geometry-only shortlist per task,
        written once to results/phase_3_6/selection/shortlist_deploy.json: SEL-GEO top-k if selection/models.json exists, else the Phase 3.5 geometry rule)
  python scripts/v36/jobs36_sel.py deploy --plan results/phase_3_6/selection/plan.json --ctrl ours36 --out jobs/p36_dep.txt   (deduplicated over arms)
Deploy executions: scripts/v36/eval36.py --set deploy --ids <task> --cfg <grasp_id> -> results/phase_3_6/eval/deploy/<ctrl>/<task>__<cfg ':'->'-'>.json"""
import argparse, hashlib, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_6"); ENV = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"
CAT = json.load(open("docs/cross_effector_wm_3_5/CATALOG_35.json")); CFGS = [g for g, v in CAT["grasps"].items() if CAT["tools"][v["tool"]]["status"] == "ok"]


def tasks(name):
    out = {}
    for t in json.load(open(D / f"MANIFEST_36_{name}.json"))["trials"]:
        out.setdefault(t.get("task_id", t.get("pair_id", t["id"])), []).append(t)
    return out


def perm(ids, salt):
    return sorted(ids, key=lambda i: hashlib.sha1((salt + i).encode()).hexdigest())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["wmfeat", "deploy"]); ap.add_argument("--set", default="cross_dev", choices=["cross_dev", "cross_test", "deploy"]); ap.add_argument("--chunk", type=int, default=2); ap.add_argument("--k", type=int, default=16)
    ap.add_argument("--ctrl", default="ours36_w32"); ap.add_argument("--plan", default="results/phase_3_6/selection/plan.json"); ap.add_argument("--out", required=True); ap.add_argument("--mem", default="4G"); ap.add_argument("--salt", default="p36s"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ids", nargs="*", default=None); ap.add_argument("--freeze-shortlist", action="store_true", help="deploy: write the frozen geometry-only shortlist now (wmfeat36.shortlist) so queued jobs share it"); a = ap.parse_args()
    lines = []
    if a.what == "wmfeat":
        T = tasks(a.set); W = Path(f"results/phase_3_6/wmfeat/{a.set}"); done = {f.stem for f in W.glob("*.json")} if W.exists() else set(); todo = []
        S = None
        if a.set == "deploy":
            sf = Path("results/phase_3_6/selection/shortlist_deploy.json"); S = json.load(open(sf)) if sf.exists() else None
            if S is None and a.freeze_shortlist:
                import sys; sys.path.insert(0, "scripts/v36"); import wmfeat36; S = wmfeat36.shortlist({ts[0]["id"]: ts[0] for ts in T.values()}, a.k)
        for tid in (a.ids or perm(list(T), a.salt)):
            if a.set == "deploy":
                cf = S["tasks"][tid] if S else None
                if cf is None or any(f"{tid}__{c.replace(':', '-')}" not in done for c in cf):
                    todo.append(tid)
            elif any(f"{tid}__{t['grasp_id'].replace(':', '-')}" not in done for t in T[tid]):
                todo.append(tid)
        cfgs = "shortlist --k " + str(a.k) if a.set == "deploy" else "all"
        for k in range(0, len(todo), a.chunk):
            ch = todo[k:k + a.chunk]; name = f"{a.salt}_wf_{a.set[:3]}_" + hashlib.sha1("|".join(ch).encode()).hexdigest()[:10]
            lines.append(f"{name} {a.mem} -- {ENV} python scripts/v36/wmfeat36.py --set {a.set} --ctrl {a.ctrl} --ids {' '.join(ch)} --cfgs {cfgs} --seed {a.seed}")
        print(f"{a.set}: {len(T)} tasks, {len(todo)} with missing wmfeat records" + ("" if S or a.set != "deploy" else " (no shortlist file yet: every task listed; wmfeat36 writes it on first use)"))
    else:
        P = json.load(open(a.plan)); out_dir = f"results/phase_3_6/eval/deploy/{a.ctrl}" + (f"_s{a.seed}" if a.seed else ""); done = {f.name for f in Path(out_dir).glob("*.json")} if Path(out_dir).exists() else set()
        items = sorted({(t, c) for arm in P["arms"].values() for t, c in arm.items() if c}); items = [(t, c) for t, c in perm_items(items, a.salt) if f"{t}__{c.replace(':', '-')}.json" not in done]
        for t, c in items:
            name = f"{a.salt}_dep_{a.ctrl}_" + hashlib.sha1(f"{t}|{c}|{a.seed}".encode()).hexdigest()[:10]
            lines.append(f"{name} {a.mem} -- {ENV} python scripts/v36/eval36.py --set deploy --ctrl {a.ctrl} --ids {t} --cfg {c} --seed {a.seed} --out {out_dir}")
        print(f"deploy plan {a.plan}: {sum(len(v) for v in P['arms'].values())} arm choices, {len({(t, c) for arm in P['arms'].values() for t, c in arm.items() if c})} distinct (task, cfg), {len(items)} not yet executed")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text("".join(l + "\n" for l in lines)); print(a.out, len(lines), "jobs")


def perm_items(items, salt):
    return sorted(items, key=lambda x: hashlib.sha1((salt + x[0] + x[1]).encode()).hexdigest())


if __name__ == "__main__":
    main()
