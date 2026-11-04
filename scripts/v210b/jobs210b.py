"""Job lists for Phase 2.10b, rebuilt from files on disk (a finished trial has its record file; queue .done files are not trusted).
  python scripts/v210b/jobs210b.py validity --manifest dev official bpanel --name val --snap s0
  python scripts/v210b/jobs210b.py eval --ctrl ours210 --manifest dev --max-actions 800 --name e1 --snap s0 [--chunk 3] [--interleave]
Writes jobs/p210b_<name>.txt (deletes its .done file) for scripts/guard/queue.py."""
import argparse, json, subprocess
from pathlib import Path

D = Path("docs/cross_effector_wm_2_11")
ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["validity", "eval"]); ap.add_argument("--ctrl", nargs="*", default=[]); ap.add_argument("--manifest", nargs="+", required=True)
ap.add_argument("--max-actions", dest="max_actions", type=int, default=600); ap.add_argument("--name", required=True); ap.add_argument("--snap", required=True); ap.add_argument("--chunk", type=int, default=3)
ap.add_argument("--mem", default="3G"); ap.add_argument("--interleave", action="store_true"); ap.add_argument("--cells", nargs="*", default=None); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--stratum", default=None, help="only trials of this goal stratum (yaw / face)")
a = ap.parse_args(); E = f"env PYTHONPATH=results/oplay210b/snap/{a.snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"
running = subprocess.run(["systemctl", "--user", "list-units", "bdex-p210b_*", "--no-legend", "--plain"], capture_output=True, text=True).stdout
lines = []; todo = 0
for man in a.manifest:
    M = json.loads((D / f"MANIFEST_210B_{man}.json").read_text()); cells = [(k, c) for k, c in M["cells"].items() if a.cells is None or any(k.startswith(p) for p in a.cells)]
    if a.mode == "validity":
        out = Path("results/oplay210b/validity") / man; ids = [t["id"] for _, c in cells for t in c["trials"] if not (out / f"{t['id']}.json").exists()]; todo += len(ids)
        for j in range(0, len(ids), 40):
            lines.append((0, j, f"p210b_{a.name}_{man}_{j} 2G -- {E} python scripts/v210b/validity210b.py --manifest {man} --ids {' '.join(ids[j:j + 40])}"))
        continue
    for ci, ctrl in enumerate(a.ctrl):
        out = Path("results/oplay210b/eval") / ctrl / f"{man}_t{a.max_actions}{'' if a.seed == 0 else f'_s{a.seed}'}"
        ids = [t["id"] for _, c in cells for t in c["trials"] if not (out / f"{t['id']}.json").exists() and f"_{ctrl}_{t['id']}" not in running and (a.stratum is None or t.get("stratum") == a.stratum)]; todo += len(ids)
        for j in range(0, len(ids), a.chunk):
            ch = ids[j:j + a.chunk]
            lines.append(((j, ci) if a.interleave else (ci, j), j, f"p210b_{a.name}_{ctrl}_{ch[0]} {a.mem} -- {E} python -m opportunistic_play.bench210b.eval210b --manifest {man} --ctrl {ctrl} --seed {a.seed} --max-actions {a.max_actions} --out {out} --ids {' '.join(ch)}"))
lines.sort(key=lambda x: (x[0], x[1])); f = Path(f"jobs/p210b_{a.name}.txt"); f.write_text("".join(l[2] + "\n" for l in lines)); Path(str(f) + ".done").unlink(missing_ok=True)
print(f, len(lines), "jobs,", todo, "items to run")
