"""Phase 3.10 world-model accuracy without video (RESULTS §14 offline gate): the segments of the WM-versus-simulator videos (wmvid310.py's
selection, same flags: part A default --n 180 --seed 0; part B OPLAY_WM_ROOTS=rest OPLAY_WM_UNIQUE=0 --n 100 --seed 1), and for each segment the
tick model's closed-loop imagination (imagine38, the deployed executor, H = 160) under two models, A and B, from the same recorded start state
and primitive. Per segment: measured settled rotation (= no-motion error), and per model the mean over members of the geodesic error between
the predicted and measured settled orientation, as wmvid38's l1_err_deg. Atomic JSON; resumable by rerunning (finished segments are kept).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OPLAY_DEVICE=cpu python scripts/v310/wmeval310.py \\
     --root results/phase_3_10/play/P310 --wm-a results/phase_3_8/models/l1_38b --wm-b results/phase_3_10/models/l1_310c --n 180 --seed 0 --out ..."""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "src")
import wmvid310  # noqa: F401  (patches wmvid38: catalog, macro-model paths, OPLAY_WM_ROOTS selection)
W = wmvid310.W
from opportunistic_play.common import wxyz_to_R


def seg_err(E, wm, r):
    E.wm = wm; wm.set_object(E.u.obj); wm.ensure_effector(E.M["tool"]); wm.freeze_rel = True
    E.predict(); ends, _ = E.l1
    errs = [float(np.degrees((wxyz_to_R(e["m"]["q"]).inv() * wxyz_to_R(r["graph"]["q2"])).magnitude())) for e in ends if e is not None] if ends else []
    return float(np.mean(errs)) if errs else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", required=True); ap.add_argument("--wm-a", required=True); ap.add_argument("--wm-b", required=True); ap.add_argument("--n", type=int, default=180); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--limit", type=int, default=0, help="test: at most this many new segments"); x = ap.parse_args()
    out = Path(x.out); res = json.loads(out.read_text()) if out.exists() else dict(wm_a=x.wm_a, wm_b=x.wm_b, roots=os.environ.get("OPLAY_WM_ROOTS", "val"), segments=[])
    done = {(s["ctx"], s["scene"], s["root"], s["family"]) for s in res["segments"]}
    A = W.load_any(x.wm_a); B = W.load_any(x.wm_b); rows = W.pick_rows(x.root, x.n, x.seed)
    n_new = 0
    for d, si, r in rows:
        if x.limit and n_new >= x.limit:
            break
        key = (d.name, si, r.get("root"), r["family"])
        if key in done:
            continue
        E = W.Episode(d, si, r, A, None, None); E.open()
        try:
            R0 = wxyz_to_R(E.L["cube_q"][0]); meas = float(np.degrees((R0.inv() * wxyz_to_R(r["graph"]["q2"])).magnitude()))
            ea = seg_err(E, A, r); eb = seg_err(E, B, r)
        finally:
            E.close()
        res["segments"].append(dict(ctx=d.name, scene=si, root=r.get("root"), family=r["family"], face_change=bool(r.get("face_change")), measured_deg=meas, err_a=ea, err_b=eb))
        tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1)); os.replace(tmp, out)
        print(json.dumps(res["segments"][-1]), flush=True); n_new += 1
    print("done", len(res["segments"]))


if __name__ == "__main__":
    main()
