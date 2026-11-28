"""Phase 3.11b offline world-model metrics for one tick model (one part per call, each written atomically to results/phase_3_11b/analysis/<part>/<tag>.json):
  play311  scripts/v311/wmeval311.py unchanged: 300 held-out Phase 3.11 play segments (seed 0, lineage split val / ctx_holdout of collectors U P G1 G2;
           74 with a support-cell change), free-running open-loop replay of the recorded actions from the first tick; settled rotation / position
           error at the segment end vs the no-motion prediction. Play the ladder models never saw (other scene, other executors): a transfer test.
  rank311  scripts/v311/wmrank311.py unchanged except the output path: 117 same-start sibling groups, Spearman rho and top-1 regret.
  val38    in-distribution: free-running open-loop error at 1 / 5 / 10 / 20 ticks on the Phase 3.8 play pool's validation shards (shard-level split
           of the loader, never trained on by ANY ladder model), a fixed 3 % episode sample (tick_limit hash), contact and all ticks, with the
           object no-motion baseline on the same windows; freeze_rel as at planning time.
  PYTHONPATH=src python scripts/v311b/wmoff311b.py --part val38 --model results/phase_3_11b/models/l1_x1 --tag x1"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v38")
OUT = Path("results/phase_3_11b/analysis")


def atomic(obj, f):
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def val38(model, tag):
    import torch
    import opportunistic_play.models.train28 as T28
    from opportunistic_play.models import so3
    from opportunistic_play.models.wm28 import load_any
    from train311s import ROOTS
    wm = load_any(model); wm.to("cpu"); dirs = sorted(p.parent for r in ROOTS for p in Path(r).glob("*/index.json"))
    D = T28.Data(wm, dirs, "cpu", seed=0, tick_limit=0.03); wm._stack(); wm.freeze_rel = True; res = dict(model=model, ticks_loaded=int(len(D.w)), ticks_val=int(np.asarray(D.val).sum()))
    with torch.no_grad():
        for regime in ("contact", "all"):
            H = 20; hz = (1, 5, 10, 20); M = wm.n_members; rng = np.random.default_rng(7); ok = np.asarray(D.val) & (D.left_np >= H)
            if regime == "contact":
                ok = ok & D.contact
            idx = rng.choice(np.where(ok)[0], min(1024, int(ok.sum())), replace=False); i0 = torch.as_tensor(np.tile(idx, M)); s = D.state(i0); s0 = dict(s); out = {}; wm.net.eval()
            for k in range(H):
                y, RF, aux = wm.predict(s, D.a[i0 + k]); s = wm.compose(s, D.a[i0 + k], y, RF, aux, hard=True)
                if k + 1 in hz:
                    t = D.state(i0 + k + 1); rm = so3.mean_rotation(s["cR"].reshape(M, -1, 3, 3), 0); tR = t["cR"].reshape(M, -1, 3, 3)[0]
                    e = torch.rad2deg(so3.geodesic(rm, tR)).numpy(); p = (100 * (s["com"].reshape(M, -1, 3).mean(0) - t["com"].reshape(M, -1, 3)[0]).norm(dim=-1)).numpy()
                    e0 = torch.rad2deg(so3.geodesic(s0["cR"].reshape(M, -1, 3, 3)[0], tR)).numpy(); p0 = (100 * (s0["com"].reshape(M, -1, 3)[0] - t["com"].reshape(M, -1, 3)[0]).norm(dim=-1)).numpy()
                    out[f"h{k + 1}"] = dict(rot_mean=float(e.mean()), rot_median=float(np.median(e)), pos_cm_mean=float(p.mean()), nm_rot_mean=float(e0.mean()), nm_pos_cm_mean=float(p0.mean()), n=int(len(idx)))
            res[regime] = out
    print(json.dumps(res), flush=True); atomic(res, OUT / "val38" / f"{tag}.json")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--part", required=True); ap.add_argument("--model", required=True); ap.add_argument("--tag", required=True); a = ap.parse_args()
    if a.part == "val38":
        return val38(a.model, a.tag)
    if a.part == "play311":
        import wmeval311 as W
        sys.argv = ["wmeval311", "--seed", "0", "--models", a.model, "--n", "300", "--out", str(OUT / "play311" / f"{a.tag}.json")]; return W.main()
    if a.part == "rank311":
        import wmrank311 as W
        f = OUT / "rank311" / f"{a.tag}.json"
        if not f.exists():
            atomic({}, f)
        RP = W.Path; W.Path = lambda s: RP(f) if "wmeval311_s" in str(s) else RP(s)
        sys.argv = ["wmrank311", "--seed", "0", "--models", a.model]; return W.main()


if __name__ == "__main__":
    main()
