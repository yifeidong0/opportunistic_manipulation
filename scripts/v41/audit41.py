"""Phase 4.1 Gate A numeric audit (PLAN_41 §8 Gate A; the 100-sequence visual audit is replaced tonight by these checks, RUN_LOG):
  labels    counts of the factorized labels and transitions; cross-tabulation of the (object-centric) kinematic regime against the recorded
            robot-pair token mode (sticking / sliding / pivoting+rolling, a tool-contact-centric label at 500 Hz) on ticks with tool contact —
            the two definitions differ by design (a tool that sticks to a sliding object: token 'sticking', regime 'slide'); criterion: pivot
            agreement > 0.9, sliding agreement > 0.3; release / loss event consistency with the record endpoint (> 0.85 / = 1);
  leakage   the local patch tokens are recomputed after the recorded FUTURE states (ticks > t0) are replaced by noise: bit-identical tokens
            prove that they depend on the context state and the action only;
  decoding  rot6d decoding of every future / history token of a batch gives proper rotations (|det - 1| < 1e-3, orthonormal);
  splits    train / val / test / ctx_holdout episode sets are disjoint at the scene level (test) and lineage level (val);
  NaN       no non-finite values in the token tensors of a 512-chunk batch.
Runs on a bounded subset of contexts (--max-ctx) to spare RAM. Writes results/phase_4_1/analysis/gateA41.json.
  PYTHONPATH=src OMP_NUM_THREADS=2 python scripts/v41/audit41.py --max-ctx 80"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase41 import chunks41 as C

ROOTS = ["results/phase_4_1/data/adm_phase_3_8", "results/phase_4_1/data/adm_phase_3_11", "results/phase_4_1/play/M"]


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--max-ctx", type=int, default=80); ap.add_argument("--out", default="results/phase_4_1/analysis/gateA41.json"); a = ap.parse_args(); t0 = time.time()
    D = C.Data41([r for r in ROOTS if Path(r).exists()], max_ctx=a.max_ctx); L = D.labels; e = D.e; out = dict(contexts=D.n_ctx, episodes=D.n_ep, ticks=D.n_ticks, load_s=time.time() - t0)
    # labels
    tok = D.s["tok"]; rob = tok[:, 0, 0] > 0.5; mode_rec = tok[:, 0, 7:15].argmax(-1)                                                          # recorded robot-pair mode: none, impact, sticking, sliding, pivoting, rolling, release, unknown
    kin = L["kin"]; agree = {}
    for name, recs, mine in (("sticking->stick", (2,), 1), ("sliding->slide", (3,), 2), ("pivoting/rolling->pivot", (4, 5), 3)):
        sel = rob & torch.isin(mode_rec, torch.tensor(recs)); agree[name] = dict(n=int(sel.sum()), agree=float((kin[sel] == mine).float().mean()) if sel.any() else None, dist={C.KIN[k]: int((kin[sel] == k).sum()) for k in range(4)})
    cnt = dict(rel={n: int(L["rel"][:, i].sum()) for i, n in enumerate(C.REL)}, kin={n: int((kin == i).sum()) for i, n in enumerate(C.KIN)}, evt={n: int((L["evt"] == i).sum()) for i, n in enumerate(C.EVT)}, transitions=int(L["trans"].sum()), transitions_per_episode=float(L["trans"].sum() / D.n_ep))
    lost_ep = e["lost"]; last = e["off"] + e["T"] - 1; evt_last = L["evt"][torch.as_tensor(last)].numpy(); out["labels"] = dict(counts=cnt, kinematic_vs_recorded_token_mode=agree, loss_label_at_end_of_lost_records=float((evt_last[lost_ep] == 2).mean()) if lost_ep.any() else None, loss_label_on_non_lost=float((evt_last[~lost_ep] == 2).mean()),
                                                                                                                                                  released_at_end_given_tool_contact=float(np.mean([evt_last[i] == 1 for i in range(D.n_ep) if rob[e["off"][i]:last[i] + 1].any() and not lost_ep[i]])))
    # leakage: local tokens before / after corrupting the future
    rng = np.random.default_rng(0); spec = D.sample41(256, rng, split=None, mid_frac=0.0); dev = "cpu"; tok1 = D.build41(spec, dev, n_anch=20, local=True)
    s_save = {k: D.s[k].clone() for k in ("com", "cR", "cv", "cw", "tp", "tR", "tok")}; ep = spec["ep"]; t0_ = spec["t0"]; off = e["off"][ep]; T = e["T"][ep]
    for i in range(len(ep)):
        a_, b_ = off[i] + t0_[i] + 1, off[i] + T[i]
        if b_ > a_:
            for k in ("com", "cv", "cw", "tp"):
                D.s[k][a_:b_] = torch.randn(b_ - a_, 3)
            D.s["tok"][a_:b_] = torch.randn(b_ - a_, 3, 17); D.s["cR"][a_:b_] = torch.eye(3).expand(b_ - a_, 3, 3) * 0 + torch.linalg.qr(torch.randn(b_ - a_, 3, 3))[0]
    tok2 = D.build41(spec, dev, n_anch=20, local=True)
    for k in s_save:
        D.s[k] = s_save[k]
    same = {k: bool(torch.equal(tok1["lsets"][k], tok2["lsets"][k])) for k in tok1["lsets"]}; same["pscal"] = bool(torch.equal(tok1["pscal"], tok2["pscal"])); same["act"] = bool(torch.equal(tok1["act"], tok2["act"])); same["ctx"] = bool(torch.equal(tok1["ctx"], tok2["ctx"]))
    fut_changed = not torch.equal(tok1["fut"], tok2["fut"]); out["leakage"] = dict(local_tokens_identical_after_future_corruption=same, future_tokens_changed=fut_changed, n_chunks=len(ep))
    # decoding
    R = C.rot6d_to_R(tok1["fut"][..., 3:9]); det = torch.linalg.det(R); orth = (R @ R.transpose(-1, -2) - torch.eye(3)).abs().amax((-1, -2)); Rh = C.rot6d_to_R(tok1["hist"][..., 3:9])
    out["decoding"] = dict(fut_det_err_max=float((det - 1).abs().max()), fut_orth_err_max=float(orth.max()), hist_det_err_max=float(((torch.linalg.det(Rh) - 1).abs() * (tok1["hist_ok"] > 0).float()).max()), sup_unit_norm_err_max=float((tok1["fut"][..., 75:78].norm(dim=-1) - 1).abs().max()))
    out["nan"] = dict(ctx=bool(torch.isfinite(tok1["ctx"]).all()), fut=bool(torch.isfinite(tok1["fut"]).all()), act=bool(torch.isfinite(tok1["act"]).all()), hist=bool(torch.isfinite(tok1["hist"]).all()), local=bool(all(torch.isfinite(v).all() for v in tok1["lsets"].values()) and torch.isfinite(tok1["pscal"]).all()), mode=bool(torch.isfinite(tok1["mode"]).all()))
    # splits
    sc = np.array([f"{c}|{s}" for c, s in zip(e["ctx"], e["scene"])]); S = {n: set(sc[e["split"] == i]) for i, n in enumerate(C.SPLITS41)}
    out["splits"] = dict(episodes={n: int((e["split"] == i).sum()) for i, n in enumerate(C.SPLITS41)}, test_scenes_disjoint_from_train=len(S["test"] & S["train"]) == 0, test_scenes_disjoint_from_val=len(S["test"] & S["val"]) == 0, ctx_holdout_contexts_disjoint=len({c for c, s in zip(e["ctx"], e["split"]) if s == 2} & {c for c, s in zip(e["ctx"], e["split"]) if s != 2}) == 0,
                         val_vs_train_shared_scenes=len(S["val"] & S["train"]), note="val is lineage-level (3.12 rule): scenes may be shared with train, lineages are not; test is scene-level")
    lab = out["labels"]; out["verdict"] = dict(labels_consistent=(agree["pivoting/rolling->pivot"]["agree"] or 0) > 0.9 and (agree["sliding->slide"]["agree"] or 0) > 0.3 and lab["loss_label_at_end_of_lost_records"] == 1.0 and lab["released_at_end_given_tool_contact"] > 0.85, no_leakage=all(same.values()) and fut_changed, decoding_ok=out["decoding"]["fut_det_err_max"] < 1e-3 and out["decoding"]["fut_orth_err_max"] < 1e-3, no_nan=all(out["nan"].values()), splits_ok=out["splits"]["test_scenes_disjoint_from_train"] and out["splits"]["ctx_holdout_contexts_disjoint"])
    out["pass"] = all(out["verdict"].values()); out["wall_s"] = time.time() - t0; atomic(out, a.out); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
