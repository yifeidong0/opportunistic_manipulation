"""Phase 3.12 Gate A (implementation sanity, PLAN_312 §8) on one checkpoint, held-out chunks only:
 1. reconstruction: decoding the clean (unnoised) future / action tokens reproduces the recorded poses (rotation / position round trip);
 2. validity of sampled futures: decoded rotations are proper (det = +1 by construction), predicted COM does not sink below the support
    (COM z vs the object's half extent), no NaN;
 3. action-mask samples: decoded pre-contact pose and waypoints inside the workspace, above the table, finite; share of feasible samples per start;
 4. multimodality at known boundaries: held-out sibling groups whose branches include both support changes and no change -> 16 futures of one
    branch: number of distinct landing faces (support direction clusters, 30 deg) and the share predicting a support change;
 5. latency / memory: wall time of one local-planner call (24 candidates x N samples x DDIM steps) on this CPU with the given OMP threads.
  PYTHONPATH=src OMP_NUM_THREADS=1 python scripts/v312/gateA312.py --model results/phase_3_12/models/dit_s0 --tag dit_s0"""
import argparse, json, os, sys, time, resource
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase312 import chunks312 as C, dit312 as M
from opportunistic_play.models import so3
from opportunistic_play.envs.robot_controller import in_workspace

OUT = Path("results/phase_3_12/analysis/gateA")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--n", type=int, default=512); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--steps", type=int, default=10); a = ap.parse_args()
    dev = "cpu"; D = C.Data312(C.ROOTS38 + C.ROOTS311, max_ctx=None); model = M.load(a.model, dev); rng = np.random.default_rng(3); res = dict(model=a.model, tag=a.tag, n_params=model.n_params(), det=model.det)
    spec = D.sample(a.n, rng, split=None, mid_frac=0.0, nat_frac=1.0); tok = D.build(spec, dev); B = len(spec["ep"]); meta = tok["meta"]
    # 1 reconstruction
    com, Rw = C.decode_future(tok["fut"], meta); last = D.e["off"][spec["ep"]] + np.minimum(spec["t0"] + meta["tau"][:, -1], D.e["T"][spec["ep"]] - 1)
    res["reconstruction"] = dict(rot_deg_max=float(torch.rad2deg(so3.geodesic(Rw[:, -1], D.s["cR"][torch.as_tensor(last)])).max()), pos_mm_max=float((com[:, -1] - D.s["com"][torch.as_tensor(last)]).norm(dim=-1).max() * 1000))
    pre_p, pre_R, P, _ = C.decode_action(tok["appr"], tok["act"], meta); res["reconstruction"]["appr_mm_max"] = float((pre_p - meta["tp0"]).norm(dim=-1).max() * 1000)
    # 2 validity of futures
    flags = M.make_flags(B, "future", tok["hist_ok"], dev); tp = M.prepare(tok, "future", rng, dev); gen = torch.Generator(); gen.manual_seed(0); t_ = time.time()
    S = M.sample(model, tp, flags, "future", n=a.samples, steps=a.steps, gen=gen)["fut"]; t_f = time.time() - t_
    half = D.feat.Ot["half"][torch.as_tensor(D.e["oid"][spec["ep"]])].min(-1).values; below = []; dets = []
    for i in range(S.shape[0]):
        c_, R_ = C.decode_future(S[i], meta); below.append((c_[..., 2] < -0.5 * half[:, None]).float().mean()); dets.append(torch.linalg.det(R_).sub(1).abs().max())
    res["future_validity"] = dict(nan=bool(torch.isnan(S).any()), share_com_below_support=float(torch.stack(below).mean()), det_dev_max=float(torch.stack(dets).max()), sample_s_per_chunk=t_f / B / a.samples)
    # 3 action-mask feasibility
    flags_a = M.make_flags(B, "action", tok["hist_ok"], dev, goal_present=True); tpa = M.prepare(tok, "action", rng, dev, goal_mode="both"); gen.manual_seed(1)
    Sa = M.sample(model, tpa, flags_a, "action", n=4, steps=a.steps, gen=gen); feas = []; motion = []
    for i in range(Sa["appr"].shape[0]):
        pp, pR, Pk, Rk = C.decode_action(Sa["appr"][i][:, 0], Sa["act"][i], meta); ok = torch.isfinite(pp).all(-1) & torch.isfinite(Pk).all(-1).all(-1)
        ws = torch.as_tensor([in_workspace(p.numpy()) and all(in_workspace(q.numpy()) for q in Pk[j]) for j, p in enumerate(pp)]); above = (Pk[..., 2] > -0.01).all(-1)
        feas.append((ok & ws & above).float()); motion.append((Pk[:, -1] - pp).norm(dim=-1))
    feas = torch.stack(feas); motion = torch.stack(motion); res["action_feasibility"] = dict(share_feasible_samples=float(feas.mean()), share_starts_with_feasible=float((feas.sum(0) > 0).float().mean()), share_nontrivial=float((motion > 0.02).float().mean()), motion_cm_median=float(motion.median() * 100))
    # 4 multimodality at mixed sibling groups
    e = D.e; ho = np.where(e["split"] > 0)[0]; by = {}
    for i in ho:
        by.setdefault(e["grp"][i], []).append(i)
    mixed = [v for v in by.values() if len(v) >= 3 and any(e["face"][v]) and not all(e["face"][v])][:48]
    if mixed:
        eps = np.array([v[int(np.argmax(e["face"][v]))] for v in mixed]); sp2 = D.fixed(eps); tok2 = D.build(sp2, dev); B2 = len(eps); fl2 = M.make_flags(B2, "future", tok2["hist_ok"], dev); tp2 = M.prepare(tok2, "future", rng, dev); gen.manual_seed(2)
        S2 = M.sample(model, tp2, fl2, "future", n=16, steps=a.steps, gen=gen)["fut"]; d0 = -tok2["meta"]["R_d"][:, 2, :]; faces = []; pf = []
        for b in range(B2):
            dirs = torch.stack([(-C.decode_future(S2[i, b:b + 1], {k: (v[b:b + 1] if torch.is_tensor(v) else v[b:b + 1]) for k, v in tok2["meta"].items() if k in ("RF", "com_d", "R_d")})[1][0, -1, 2, :]) for i in range(16)])
            cl = []
            for d in dirs:
                if not any((d @ c) > np.cos(np.radians(30)) for c in cl):
                    cl.append(d)
            faces.append(len(cl)); pf.append(float(((dirs @ d0[b]) < np.cos(np.radians(30))).float().mean()))
        res["multimodality"] = dict(groups=len(mixed), distinct_faces_mean=float(np.mean(faces)), share_ge2_faces=float(np.mean(np.array(faces) >= 2)), p_face_change_mean=float(np.mean(pf)), truth_face_change=1.0)
    # 5 latency of one local-planner call: 24 candidates x samples
    sp3 = D.sample(24, rng, split=None, mid_frac=0.0, nat_frac=0.0, h_inf_frac=1.0); tok3 = D.build(sp3, dev); fl3 = M.make_flags(24, "future", tok3["hist_ok"], dev); tp3 = M.prepare(tok3, "future", rng, dev); torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "1")))
    t_ = time.time(); M.sample(model, tp3, fl3, "future", n=a.samples, steps=a.steps, gen=gen); t_call = time.time() - t_; t_ = time.time(); M.sample(model, tp3, fl3, "future", n=a.samples, steps=a.steps, gen=gen); t_call = min(t_call, time.time() - t_)
    res["latency"] = dict(call_s=t_call, candidates=24, samples=a.samples, steps=a.steps, threads=torch.get_num_threads(), max_rss_gb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)
    OUT.mkdir(parents=True, exist_ok=True); f = OUT / f"{a.tag}.json"; t = f.with_suffix(".tmp"); t.write_text(json.dumps(res, indent=1)); os.replace(t, f); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
