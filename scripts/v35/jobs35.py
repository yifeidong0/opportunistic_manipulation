"""Phase 3.5 job lists for scripts/guard/queue.py. One line per job: <name> <mem> -- <command>. Names are deterministic (set, ctrl, chunk hash).
  python scripts/v35/jobs35.py --set core --ctrl a1f --chunk 4 --out jobs/p35_core_a1f.txt [--order interleaved]
  python scripts/v35/jobs35.py --set selection --ctrl t35 --plan results/phase_3_5/scores/selections.json --out jobs/p35_sel.txt"""
import argparse, hashlib, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_5"); ENV = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1"
SETS = dict(core="MANIFEST_35_full.json", smoke="MANIFEST_35_smoke.json", confirm="MANIFEST_35_dev.json", selection="MANIFEST_35_selection.json")


def ids_of(name):
    M = json.load(open(D / SETS[name]))
    if name == "confirm":
        return [t["id"] for t in M["confirm"]]
    if name == "selection":
        return [t["id"] for t in M["tasks"]]
    return [t["id"] for t in M["trials"]]


def perm(ids, salt):
    return sorted(ids, key=lambda i: hashlib.sha1((salt + i).encode()).hexdigest())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--ctrl", required=True); ap.add_argument("--chunk", type=int, default=4); ap.add_argument("--out", required=True); ap.add_argument("--mem", default="3G")
    ap.add_argument("--plan", default=None, help="selection: json {task_id: [cfg, ...]} (arms' configurations per task, deduplicated)"); ap.add_argument("--salt", default="p35"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ids", nargs="*", default=None); a = ap.parse_args()
    lines = []; out_dir = f"results/phase_3_5/eval/{a.set}/{a.ctrl}" + (f"_s{a.seed}" if a.seed else "")
    if a.plan:
        P = json.load(open(a.plan)); items = [(t, c) for t in perm(list(P), a.salt) for c in P[t]]
        done = {f.name for f in Path(out_dir).glob("*.json")} if Path(out_dir).exists() else set(); items = [(t, c) for t, c in items if f"{t}__{c.replace(':', '-')}.json" not in done]
        for t, c in items:
            name = f"{a.salt}_{a.set[:3]}_{a.ctrl}_" + hashlib.sha1(f"{t}|{c}|{a.seed}".encode()).hexdigest()[:10]
            lines.append(f"{name} {a.mem} -- {ENV} python scripts/v35/eval35.py --set {a.set} --ctrl {a.ctrl} --ids {t} --cfg {c} --seed {a.seed} --out {out_dir}")
    else:
        ids = a.ids or perm(ids_of(a.set), a.salt); done = {f.stem for f in Path(out_dir).glob("*.json")} if Path(out_dir).exists() else set(); ids = [i for i in ids if i not in done]
        for k in range(0, len(ids), a.chunk):
            ch = ids[k:k + a.chunk]; name = f"{a.salt}_{a.set[:3]}_{a.ctrl}_" + hashlib.sha1(("|".join(ch) + str(a.seed)).encode()).hexdigest()[:10]
            lines.append(f"{name} {a.mem} -- {ENV} python scripts/v35/eval35.py --set {a.set} --ctrl {a.ctrl} --ids {' '.join(ch)} --seed {a.seed} --out {out_dir}")
    Path(a.out).write_text("".join(l + "\n" for l in lines)); print(a.out, len(lines), "jobs")


if __name__ == "__main__":
    main()
