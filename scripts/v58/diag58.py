"""Phase 5.8 Gate A diagnostic of L1 free-running rollouts on the held-out candidates of a data58 file: where does the per-tick loss
probability come from (state drift vs genuine loss), does the learned end event fire, and how far does the predicted state leave the
training range.  python scripts/v58/diag58.py --data results/phase_5_8/data/ga58.pt --model GA_L1_MLP --out results/phase_5_8/analysis/diag_<tag>.json"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v58")
import l158 as L


@torch.no_grad()
def main(a):
    torch.manual_seed(0); D = torch.load(a.data, weights_only=False); va = np.where(D["split"] == "val")[0]; tr = np.where(D["split"] == "train")[0]
    model, B = L.load(L.MD / a.model, "cpu"); s0, m0 = L.initial_state(D, va); A = torch.as_tensor(D["A_nom"][va]); nom = torch.as_tensor(D["nominal"][va]); C = torch.as_tensor(D["C"][va])
    Str = D["S"][np.concatenate([np.arange(s, s + l) for s, l in zip(D["start"][tr], D["length"][tr])])]; lo, hi = np.percentile(Str, 0.5, 0), np.percentile(Str, 99.5, 0)
    rows = []
    for i in range(0, len(va), 256):
        sl = slice(i, min(len(va), i + 256)); o = L.rollout(model, s0[sl], m0[sl], A[sl], nom[sl], C[sl], samples=a.samples, steps=a.steps, seed=0, record=True, end_rule=a.end_rule, clamp=a.clamp)
        Sq, PL = o["S_seq"].numpy(), o["PL_seq"].numpy(); nt = o["n_ticks"].numpy()          # (M, B, T, 30), (M, B, T)
        for b in range(Sq.shape[1]):
            for k in range(Sq.shape[0]):
                T = int(nt[k, b]); S = Sq[k, b, :T]; pl = PL[k, b, :T]; out = ((S < lo) | (S > hi)).any(1)
                t50 = int(np.argmax(pl > 0.5)) if (pl > 0.5).any() else -1; tout = int(np.argmax(out)) if out.any() else -1
                rows.append(dict(ep=int(va[sl][b]), k=k, n_pred=T, n_true=int(D["length"][va[sl][b]] - 1), lost_true=float(D["lost"][va[sl][b]]), p_lost=float(pl.max()), t50=t50,
                                 t_out=tout, com_max_m=float(0.1 * np.linalg.norm(S[:, 0:3], axis=1).max()), hit_cap=bool(T >= L.H_MAX)))
    R = rows; f = lambda c: float(np.mean([c(r) for r in R])) if R else None; hl = [r for r in R if r["p_lost"] > 0.5]
    res = dict(model=a.model, end_rule=a.end_rule, clamp=a.clamp, n_rollouts=len(R), hit_cap=f(lambda r: r["hit_cap"]), n_ratio_median=float(np.median([r["n_pred"] / max(1, r["n_true"]) for r in R])),
               n_pred_median=float(np.median([r["n_pred"] for r in R])), n_true_median=float(np.median([r["n_true"] for r in R])),
               left_train_range=f(lambda r: r["t_out"] >= 0), com_max_gt_0p3m=f(lambda r: r["com_max_m"] > 0.3),
               high_plost=dict(n=len(hl), true_lost=float(np.mean([r["lost_true"] for r in hl])) if hl else None, hit_cap=float(np.mean([r["hit_cap"] for r in hl])) if hl else None,
                               left_range_before_t50=float(np.mean([0 <= r["t_out"] <= r["t50"] for r in hl])) if hl else None, t50_after_true_end=float(np.mean([r["t50"] > r["n_true"] for r in hl])) if hl else None),
               true_lost=dict(n=int(sum(r["lost_true"] > 0 for r in R)), recall_p50=float(np.mean([r["p_lost"] > 0.5 for r in R if r["lost_true"] > 0])) if any(r["lost_true"] > 0 for r in R) else None))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); tmp = Path(a.out + ".tmp"); tmp.write_text(json.dumps(dict(summary=res, rows=R), default=float)); os.replace(tmp, a.out); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--model", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=1); ap.add_argument("--steps", type=int, default=2)
    ap.add_argument("--end-rule", default="hazard", choices=["hazard", "cum"]); ap.add_argument("--clamp", action="store_true"); main(ap.parse_args())
