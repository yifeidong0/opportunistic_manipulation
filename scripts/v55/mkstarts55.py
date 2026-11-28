"""Phase 5.5: continuation start files from recorded teacher trials (RecoveryDev55 disturbed states).
For every trial with a labeled perturbation at decision p (mpc55 --recover-at), the recorded decision snapshot p + 1 (state after the perturbed
primitive, settled) becomes a start file {state, goal, com0, q0, ticks, cont_id, ancestor_root, task, kind="recovery_dev"} for mpc55 / mpc55x --start
and dprun55 --start-file. Trials whose perturbation did not happen, or that ended before decision p + 1, are listed as excluded.
  python scripts/v55/mkstarts55.py --src results/phase_5_5/eval/recdev55 --tag T0rec1 --out results/phase_5_5/eval/recdev55/starts"""
import argparse, glob, json, os
from pathlib import Path

import torch

OFF = dict(reorient=0, reposition=300, repose=600)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--out", required=True); ap.add_argument("--base", type=int, default=2_000_000); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); made, excl = [], []
    for f in sorted(glob.glob(f"{a.src}/*/{a.tag}/root_*.json")):
        if not Path(f).stem.split("_")[-1].isdigit():
            continue
        r = json.loads(Path(f).read_text()); d_ = Path(f).parent; p = r.get("perturbed_at")
        if p is None or not r.get("snapshots"):
            excl.append(dict(file=f, why="no perturbation" if p is None else "no snapshots")); continue
        snap = torch.load(d_ / r["snapshots"], weights_only=False); decs = {int(x["decision"]): x for x in r["decisions"]}
        if (p + 1) not in snap or (p + 1) not in decs:
            excl.append(dict(file=f, why=f"ended before decision {p + 1}")); continue
        g = torch.load(d_ / r["goal_pickle"], weights_only=False); task = r["task"]; root = int(r["root"]); cid = a.base + OFF[task] * 10 + root
        st = dict(state=snap[p + 1], goal=g["goal"], com0=g["com0"], q0=g["q0"], ticks=int(decs[p + 1]["tick"]), cont_id=int(cid), ancestor_root=root, scene_root=root, task=task, kind="recovery_dev", perturbed_at=p, J=float(decs[p + 1]["J_now"]["J"]), source_trial=f)
        fp = out / f"start_{task}_{root:04d}.pt"; torch.save(st, str(fp) + ".tmp"); os.replace(str(fp) + ".tmp", fp); made.append(dict(file=str(fp), task=task, root=root, tick=st["ticks"], J=st["J"]))
    (out / "index.json.tmp").write_text(json.dumps(dict(made=made, excluded=excl), indent=1)); os.replace(out / "index.json.tmp", out / "index.json"); print(json.dumps(dict(made=len(made), excluded=len(excl)), indent=1))


if __name__ == "__main__":
    main()
