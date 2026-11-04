"""Phase 2.10b closed-loop trials: the Phase 2.10 trial runner (bench210/eval210.run_trial) with the 2.10b protocol: absolute random stable goals,
30 deg / 3 cm, stop at the validated success (3 settled ticks; no extra ticks), episode cap 600 control ticks unless given. Validity comes from the
controller-free pass (scripts/v210b/validity210b.py) and is copied into each record (valid_manifest); the runner's own checks are kept as diagnostics.
  python -m opportunistic_play.bench210b.eval210b --manifest dev --ctrl ours210 --max-actions 600 --out results/oplay210b/eval/ours210/dev_t600 --ids ..."""
from __future__ import annotations

import argparse, json, time
from pathlib import Path

from opportunistic_play.bench210.eval210 import atomic_json, load_ctrl, run_trial

D = Path(__file__).resolve().parents[3] / "docs" / "cross_effector_wm_2_11"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", required=True); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--ctrl", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--record", action="store_true"); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(); M = json.loads((D / f"MANIFEST_210B_{a.manifest}.json").read_text()); T = {t["id"]: t for c in M["cells"].values() for t in c["trials"]}
    vf = D / f"VALIDITY_210B_{a.manifest}.json"; V = json.loads(vf.read_text())["trials"] if vf.exists() else {}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); C, wm, pom = load_ctrl(a.ctrl); C["name"] = a.ctrl
    for i in a.ids:
        f = out / f"{i}.json"
        if f.exists():
            continue
        t0 = time.time(); r = run_trial(dict(T[i], seed=a.seed), C, wm, pom, out, a.max_actions, 0, a.record, post_success=0)
        r.update(manifest=a.manifest, manifest_sha=M["sha256"], max_actions=a.max_actions, valid_manifest=(V[i]["valid"] if i in V else None), stratum=T[i].get("stratum"), rot=T[i].get("rot"), d_cm=T[i].get("d_cm"), ctrl_cfg=C)
        atomic_json(r, f)
        print(f"[eval210b {a.ctrl}] {i} {T[i]['family']} nfix={T[i]['n_fix']} ok={r['success']} t={r['t_success']} valid={r['valid_manifest']} eR={r['eR_final']:.0f} ep={100*r['ep_final']:.1f}cm n={r['n_actions']} {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
