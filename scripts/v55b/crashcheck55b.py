"""Phase 5.5b power-loss integrity check (2026-11-26 restart).

The runners write each trial atomically (tmp + os.replace) but without fsync, so after a power loss the files renamed in the last
seconds can be zero-length or truncated. A trial is complete only if root_<id>.json parses and every file it references (record,
snapshots, log, goal pickle) loads. Broken trials are moved (not deleted) to <tag dir>/_crash_quarantine_<stamp>/ so the resumable
queues rerun them; leftover files of trials that never finished (no json) are moved there too, because they are rewritten on rerun.

  python scripts/v55b/crashcheck55b.py --since "2026-11-26 14:30" [--apply] <tag dir> ...
"""
import argparse, json, re, shutil, sys, time, zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import torch


def ok_file(p: Path):
    if not p.exists():
        return "missing"
    if p.stat().st_size == 0:
        return "zero-length"
    try:
        if p.suffix == ".json":
            json.loads(p.read_text())
        elif p.suffix == ".npz":
            with zipfile.ZipFile(p) as z:
                bad = z.testzip()
            if bad:
                return f"bad zip member {bad}"
            with np.load(p, allow_pickle=True) as z:
                for k in z.files:
                    z[k]
        elif p.suffix == ".pt":
            torch.load(p, map_location="cpu", weights_only=False)
    except Exception as e:  # report the exact load failure; nothing is skipped silently
        return f"{type(e).__name__}: {e}"[:160]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--since", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    t0 = datetime.strptime(a.since, "%Y-%m-%d %H:%M").timestamp()
    stamp = time.strftime("%Y%m%d_%H%M")
    n_ok = n_bad = n_orphan = 0
    for d in map(Path, a.dirs):
        if not d.is_dir():
            continue
        files = [f for f in d.iterdir() if f.is_file() and f.name.startswith("root_")]
        ids = sorted({re.match(r"root_(\d+)", f.name).group(1) for f in files})
        for i in ids:
            group = [f for f in files if re.match(rf"root_{i}(\.|_)", f.name)]
            if max(f.stat().st_mtime for f in group) < t0:
                continue
            js = d / f"root_{i}.json"
            reason = None
            if js.exists():
                reason = ok_file(js)
                if reason is None:
                    res = json.loads(js.read_text())
                    for k in ("record", "snapshots", "log", "goal_pickle"):
                        if isinstance(res.get(k), str):
                            r2 = ok_file(d / res[k])
                            if r2:
                                reason = f"{res[k]}: {r2}"; break
                if reason is None:
                    n_ok += 1; continue
                n_bad += 1; kind = "BROKEN"
            else:
                bad = [f.name for f in group if ok_file(f)]
                n_orphan += 1; kind = "UNFINISHED"; reason = f"no json; unreadable: {bad}" if bad else "no json"
            print(f"{kind} {d}/root_{i}: {reason}")
            if a.apply:
                q = d / f"_crash_quarantine_{stamp}"; q.mkdir(exist_ok=True)
                for f in group:
                    shutil.move(str(f), q / f.name)
    print(f"checked complete={n_ok} broken={n_bad} unfinished={n_orphan} applied={a.apply}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
