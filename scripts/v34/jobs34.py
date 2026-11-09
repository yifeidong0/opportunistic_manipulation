"""Phase 3.4 job lists rebuilt from disk (pending = no record yet). Kinds:
  score  : WM scorer per task (--rep, --depth2), tasks of --split;
  pilot  : crossed dev matrix, every admissible configuration of every dev task, task-major order (interruption leaves complete task rows);
  exec   : the (task, configuration) pairs listed in a selection file (--sel results/phase_3_4/selections_<name>.json, key 'execute').
  python3 scripts/v34/jobs34.py --kind pilot --name pilot"""
import argparse, json
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("--kind", required=True); ap.add_argument("--name", required=True); ap.add_argument("--split", default="dev"); ap.add_argument("--rep", type=int, default=0); ap.add_argument("--depth2", action="store_true")
ap.add_argument("--per-job", type=int, default=2); ap.add_argument("--mem", default="3G"); ap.add_argument("--sel"); ap.add_argument("--set", default="dev"); ap.add_argument("--ctrl", default="a1"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--strata", default=""); a = ap.parse_args()
D4 = Path("docs/cross_effector_wm_3_4"); CAT = json.load(open(D4 / "CATALOG_34.json")); M = json.load(open(D4 / "MANIFEST_34.json")); T = M["tasks"]
if (D4 / "XFER_34.json").exists():
    T = T + json.load(open(D4 / "XFER_34.json"))["tasks"]
E = "env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu OPLAY_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src"; L = []
if a.kind == "score":
    od = Path(f"results/phase_3_4/scores/r{a.rep}"); todo = [t["id"] for t in T if t["split"] == a.split and not (od / f"{t['id']}.json").exists()]
    L = [f"p34_{a.name}_{i} 4G -- {E} python scripts/v34/score34.py --rep {a.rep} {'--depth2 ' if a.depth2 else ''}--ids {x}" for i, x in enumerate(todo)]
else:
    if a.kind == "pilot":
        X = [f"{t['id']}__{c['id'].replace('|', '-')}" for t in T if t["split"] == "dev" and (not a.strata or t["strat"] in a.strata.split(",")) for c in CAT["configs"] if t["fixture_options"][c["fixture"]]["ok"]]
    else:
        Sx = json.load(open(a.sel)); X = Sx["execute_A"] + [x for x in Sx["execute"] if x not in set(Sx["execute_A"])]            # block A first
    sub = a.set if a.ctrl == "a1" and a.seed == 0 else f"{a.set}_{a.ctrl}_s{a.seed}"; od = Path(f"results/phase_3_4/eval/{sub}/physical"); todo = [x for x in X if not (od / f"{x}.json").exists()]
    extra = "" if a.ctrl == "a1" and a.seed == 0 else f" --ctrl {a.ctrl} --seed {a.seed}"
    if a.kind == "exec":                                                      # one episode per job, name derived from the episode id: regenerating the list never duplicates a running job
        import hashlib
        L = [f"p34_{a.name}_{hashlib.sha1(x.encode()).hexdigest()[:10]} {a.mem} -- {E} python scripts/v34/eval34.py --set {a.set}{extra} --ids {x}" for x in todo]
    else:
        L = [f"p34_{a.name}_{i // a.per_job} {a.mem} -- {E} python scripts/v34/eval34.py --set {a.set}{extra} --ids {' '.join(todo[i:i + a.per_job])}" for i in range(0, len(todo), a.per_job)]
f = Path(f"jobs/p34_{a.name}.txt")
if a.kind == "exec" and f.exists():                                           # append only the new jobs (the running queue re-reads the file)
    have = {l.split()[0] for l in f.read_text().splitlines() if l.strip()}; new = [x for x in L if x.split()[0] not in have]
    with open(f, "a") as fh:
        fh.write("".join(x + "\n" for x in new))
    print(f, len(new), "new jobs appended,", len(L), "pending in total")
else:
    f.write_text("".join(x + "\n" for x in L)); print(f, len(L), "jobs")
