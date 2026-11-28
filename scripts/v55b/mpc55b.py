"""Phase 5.5b closed-loop wrapper: scripts/v55/mpc55x.py unchanged, with one extra predictor spec `pc55b:<model dir>` for the planning-consistent
outcome models of scripts/v55b/pc55b.py. The adapter builds the candidate tokens exactly as Predictor54 does at decision time (decision state,
intended pre-contact pose, dry-run nominal commands, decision history, descriptor, primitive tokens), flattens them as Ens54.flat and decodes
the settled outcome. Face head: the MPC's mixture scoring uses P(landing face) and the per-face poses (expected stage cost over the six faces) plus
180 x p(loss); term head: the single predicted pose.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v55b/mpc55b.py --task reorient --arm wm --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_face --tag PC_face --roots 200-223 --log --out results/phase_5_5/eval/dev55"""
import sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import mpc55x as X
import pc55b as PC
from opportunistic_play.phase54 import model54 as W


class PCPred:
    def __init__(self, path, prior_ratio=None):
        self.prior_ratio = prior_ratio; M = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); self.head = M["head"]; self.mu = M["mu"]; self.sd = M["sd"]; self.path = str(path); self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False
        self.nets = [PC.Net(M["d_in"], self.head) for _ in M["nets"]]
        for n, sd in zip(self.nets, M["nets"]):
            n.load_state_dict(sd); n.eval()
        self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

    @torch.no_grad()
    def __call__(self, ctx):
        from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
        t_ = time.time(); st = ctx["st"]; K = st["com"].shape[0]
        tok = C5.build_tokens5(st, ctx["A"], np.full(K, W.H41), ctx["hraw"], np.full(K, ctx["edge_y"], float), "cpu"); tok = M5.prepare5(tok, "cpu"); tok["desc"] = torch.as_tensor(np.asarray(ctx["desc"], np.float32))
        for k in ("ctx", "hist", "appr", "act"):
            tok[k] = tok[k].clamp(-8.0, 8.0)
        nom = np.asarray(ctx["nominal"], bool); meta = tok["meta"]; raw = torch.as_tensor(np.stack([W.prim_raw(u, 0.0, False, bool(n)) for u, n in zip(ctx["cands"], nom)])); tok["prim"] = W.prim_tokens(raw, meta["R_d"], meta["RF"]).clamp(-8, 8); tok["nominal"] = torch.as_tensor(nom)
        x = self.flat.flat(tok).numpy(); xn = torch.as_tensor(np.clip((x - self.mu) / self.sd, -8, 8), dtype=torch.float32)
        Y = [dict(RF=meta["RF"][k].numpy().astype(float), R0=meta["R_d"][k].numpy().astype(float), com0=meta["com_d"][k].numpy().astype(float)) for k in range(K)]
        outs = torch.stack([n(xn) for n in self.nets]); P = PC.decode(outs, Y, self.head, self.prior_ratio)
        out = dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=np.zeros(K), members=dict(com=P["com"][None], R=P["R"][None]))
        if self.head == "face":
            out["modes"] = dict(prob=P["face_prob"], com=P["cf"], R=P["Rf"])
        self.lat.append(time.time() - t_); return out


_orig = X.load_predictor


def load_predictor(spec, seed=0):
    if spec.startswith("pc55b:"):
        parts = spec.split(":"); return PCPred(parts[1], float(parts[2]) if len(parts) > 2 else None)     # pc55b:<dir>[:<prior ratio>]
    return _orig(spec, seed)


X.load_predictor = load_predictor

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    X.main()
