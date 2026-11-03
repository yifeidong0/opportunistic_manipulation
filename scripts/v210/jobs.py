"""Evaluation job lists of Phase 2.10, rebuilt from outputs on disk (a trial file present = done; queue .done files are not trusted).
  python scripts/v210/jobs.py --ctrl base29 tw --manifest dev [--cells dev_rot_none ...] [--chunk 4] [--snap TAG] -> jobs/p210_<name>.txt
Each job imports the source snapshot results/oplay210/snap/<TAG>/src (made with --snap, or the newest), never the working tree."""
import argparse, json, shutil, subprocess, time
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--manifest", default="dev"); ap.add_argument("--cells", nargs="*"); ap.add_argument("--chunk", type=int, default=4); ap.add_argument("--snap"); ap.add_argument("--name", required=True); ap.add_argument("--root", default="results/oplay210/eval"); ap.add_argument("--mem", default="3G"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--interleave", action="store_true", help="order jobs cell by cell across controllers so paired comparisons advance together"); ap.add_argument("--manifests", nargs="*", default=None, help="several manifests in one list")
a = ap.parse_args(); M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json").read_text())
snaps = Path("results/oplay210/snap")
if a.snap and not (snaps / a.snap).exists():
    (snaps / a.snap).mkdir(parents=True); shutil.copytree("src", snaps / a.snap / "src", ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree("docs/cross_effector_wm_2_10", snaps / a.snap / "docs210")
    for x in ("assets", "configs", "docs", "results"):                      # repo paths resolve through links, as in Phase 2.9; CONTROLLERS.json entries are append-only
        (snaps / a.snap / x).symlink_to(Path.cwd() / x)
    (snaps / a.snap / "COMMIT").write_text(subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout + subprocess.run(["git", "status", "--short", "src"], capture_output=True, text=True).stdout)
snap = a.snap or sorted(snaps.iterdir(), key=lambda p: p.stat().st_mtime)[-1].name
import subprocess as _sp
running = set()                                                                # trials of jobs running right now (any p210 unit): never listed twice
act = {l.split()[0].replace("bdex-", "").replace(".service", "") for l in _sp.run(["systemctl", "--user", "list-units", "bdex-p210*", "--no-legend", "--state=active"], capture_output=True, text=True).stdout.splitlines() if l.strip()}
for jf_ in Path("jobs").glob("p210_*.txt"):
    for l in jf_.read_text().splitlines():
        if l.split() and l.split()[0] in act and "--ids" in l:
            running |= set(l.split("--ids")[1].split())
L = []; n_done = n_todo = 0
MANS = a.manifests or [a.manifest]
pending = []
for man in MANS:
  M = json.loads(Path(f"docs/cross_effector_wm_2_10/MANIFEST_{man}.json").read_text())
  for ctrl in a.ctrl:
    out = Path(a.root) / ctrl / (man + ("" if a.seed == 0 else f"_s{a.seed}"))
    for ci, (cn, c) in enumerate(M["cells"].items()):
        if a.cells and not any(cn.startswith(x) for x in a.cells):
            continue
        todo = [t["id"] for t in c["trials"] if not (out / f"{t['id']}.json").exists() and t["id"] not in running]; n_done += len(c["trials"]) - len(todo); n_todo += len(todo)
        for i in range(0, len(todo), a.chunk):
            ids = todo[i:i + a.chunk]
            pending.append(((ci, i) if a.interleave else (0, 0), f"p210_{a.name}_{ctrl}_{ids[0]} {a.mem} -- env PYTHONPATH=results/oplay210/snap/{snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python -m opportunistic_play.bench210.eval210 --manifest docs/cross_effector_wm_2_10/MANIFEST_{man}.json --ctrl {ctrl} --seed {a.seed} --out {out} --ids {' '.join(ids)}"))
L = [x[1] for x in sorted(pending, key=lambda x: x[0])] if a.interleave else [x[1] for x in pending]
for ctrl in []:
    out = Path(a.root) / ctrl / (a.manifest + ("" if a.seed == 0 else f"_s{a.seed}"))
    for cn, c in M["cells"].items():
        if a.cells and not any(cn.startswith(x) for x in a.cells):
            continue
        todo = [t["id"] for t in c["trials"] if not (out / f"{t['id']}.json").exists()]; n_done += len(c["trials"]) - len(todo); n_todo += len(todo)
        for i in range(0, len(todo), a.chunk):
            ids = todo[i:i + a.chunk]
            L.append(f"p210_{a.name}_{ctrl}_{ids[0]} {a.mem} -- env PYTHONPATH=results/oplay210/snap/{snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json python -m opportunistic_play.bench210.eval210 --manifest docs/cross_effector_wm_2_10/MANIFEST_{a.manifest}.json --ctrl {ctrl} --seed {a.seed} --out {out} --ids {' '.join(ids)}")
jf = Path(f"jobs/p210_{a.name}.txt"); jf.write_text("\n".join(L) + "\n"); done_f = Path(str(jf) + ".done")
if done_f.exists():
    done_f.unlink()
print(jf, len(L), "jobs,", n_todo, "trials to run,", n_done, "on disk; snapshot", snap)
