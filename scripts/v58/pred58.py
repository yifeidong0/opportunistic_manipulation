"""Phase 5.8 planner adapters for the Gate A smoke arms (EXECUTION_58 §2 Gate A, §3; DECISIONS_58 I9-I12). Both return the dict the Phase 5.6
controller (scripts/v56/mpc56x.py, unchanged) expects from a predictor: com / R (representative post-primitive pose), p_lost, spread, members and
outcome modes (equally weighted members / samples, scored by the controller's expected stage cost exactly as the DiT outcome model's samples).

L1Pred  (spec l158:<model dir>[:samples:steps]) -- L1-only world-model planning. Candidate tokens are built exactly as mpc55b.PCPred builds them
        (the outcome model's planning-time inputs). Start state = l158.plan_state (object at the decision pose, TCP at the intended pre-contact pose,
        first-tick contact modes = training-split marginal). The L1 model rolls out every candidate tick by tick on the nominal dry-run command until
        its predicted termination (cumulative end probability > 0.5) with the state clamped to the training mean +- 8 sd; the end state of every
        member (MLP) / sample (DiT) is a post-primitive pose; p_lost = members' mean of the max per-tick loss probability.
HPred   (spec h58:<l1 dir>|<outcome spec>[|samples:steps]) -- hybrid: the same L1 rollout acts as a contact-viability gate, the outcome model ranks.
        A candidate is gated when (i) fewer than half of the L1 members predict any tool contact (impact / sticking / sliding / pivoting / rolling
        with probability > 0.5 on some tick), (ii) the L1 loss probability > 0.5, or (iii) the L1 member spread of the end rotation exceeds the
        validation 95th percentile (gate58.json). A gated candidate gets p_lost = 1 in the outcome model's prediction, i.e. the controller's loss
        penalty; it remains selectable only when every candidate is worse. Per-call gate counts are appended to results/phase_5_8/gates/<tag>.jsonl.
The outcome model is never called recursively and L1 never sees terminal labels."""
import json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import l158 as L
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.phase54.model54 import rot6d_inv

SEG_C = ((0, 304), (304, 313), (653, 705)); CONTACT = (1, 2, 3, 4, 5); M0_PRIOR = Path("results/phase_5_8/models/m0_prior_ga58.json"); GATE = Path("results/phase_5_8/models/gate58.json")


def features(ctx, flat):
    """mpc55b.PCPred.__call__ token construction, verbatim -> raw flat features (K, 705), token meta, nominal mask."""
    from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
    st = ctx["st"]; K = st["com"].shape[0]
    tok = C5.build_tokens5(st, ctx["A"], np.full(K, W.H41), ctx["hraw"], np.full(K, ctx["edge_y"], float), "cpu"); tok = M5.prepare5(tok, "cpu"); tok["desc"] = torch.as_tensor(np.asarray(ctx["desc"], np.float32))
    for k in ("ctx", "hist", "appr", "act"):
        tok[k] = tok[k].clamp(-8.0, 8.0)
    nom = np.asarray(ctx["nominal"], bool); meta = tok["meta"]; raw = torch.as_tensor(np.stack([W.prim_raw(u, 0.0, False, bool(n)) for u, n in zip(ctx["cands"], nom)])); tok["prim"] = W.prim_tokens(raw, meta["R_d"], meta["RF"]).clamp(-8, 8); tok["nominal"] = torch.as_tensor(nom)
    return flat.flat(tok).numpy(), meta, nom


def world_pose(S, RF, com0):
    """S (M, K, 30) frame-F states -> world COM (M, K, 3) and rotation (M, K, 3, 3) (as scripts/v58/eval58.world_pose)."""
    S = torch.as_tensor(S, dtype=torch.float64); RF = torch.as_tensor(np.asarray(RF), dtype=torch.float64); com0 = torch.as_tensor(np.asarray(com0), dtype=torch.float64)
    com = com0 + torch.einsum("bij,mbj->mbi", RF, 0.1 * S[..., 0:3]); Rw = RF @ rot6d_inv(S[..., 3:9]); return com.numpy(), Rw.numpy()


def window(A, H=40):
    A = torch.as_tensor(np.asarray(A), dtype=torch.float32)
    return A[:, :H] if A.shape[1] >= H else torch.cat([A, torch.zeros(A.shape[0], H - A.shape[1], A.shape[2])], 1)


class L1Core:
    def __init__(self, path, samples=1, steps=2, seed=0):
        self.model, self.blob = L.load(path, "cpu"); self.m0 = np.asarray(json.loads(M0_PRIOR.read_text())["prior"]); self.samples = samples; self.steps = steps; self.seed = seed
        self.flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)

    @torch.no_grad()
    def run(self, ctx):
        x, meta, nom = features(ctx, self.flat); C = torch.as_tensor(np.concatenate([x[:, a:b] for a, b in SEG_C], 1), dtype=torch.float32); s0, m0 = L.plan_state(C, self.m0)
        o = L.rollout(self.model, s0, m0, window(ctx["A"]), torch.as_tensor(nom), C, samples=self.samples, steps=self.steps, seed=self.seed, end_rule="cum", clamp=True, record=True)
        com, Rw = world_pose(o["S_end"], meta["RF"].numpy(), meta["com_d"].numpy()); Rw = D7.proj_so3(Rw); pl = o["p_lost"].mean(0).numpy()
        tool = o["M_seq"][:, :, :, 0, list(CONTACT)].sum(-1)                                        # (M, K, T) P(tool pair in contact)
        alive = torch.arange(tool.shape[2])[None, None] < o["n_ticks"][..., None]; contact = ((tool > 0.5) & alive).any(-1).float().mean(0).numpy()
        return dict(com=com, R=Rw, p_lost=pl, contact=contact, n_ticks=o["n_ticks"].float().mean(0).numpy())


class L1Pred:
    def __init__(self, path, samples=1, steps=2, seed=0):
        self.core = L1Core(path, samples, steps, seed); self.path = str(path); self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.head = "face"; self.prior_ratio = None

    def __call__(self, ctx):
        t_ = time.time(); r = self.core.run(ctx); P = D7.plan_dict(r["com"], r["R"], r["p_lost"])
        out = dict(com=P["com"], R=P["R"], p_lost=P["p_lost"], spread=P["spread"], members=P["members"], modes=P["modes"]); self.lat.append(time.time() - t_); return out


class HPred:
    def __init__(self, l1_path, o_spec, samples=1, steps=2, seed=0, tag="H"):
        import mpc56x as X
        self.core = L1Core(l1_path, samples, steps, seed); self.o = X.load_predictor(o_spec, seed); g = json.loads(GATE.read_text())[Path(l1_path).name]; self.spread_th = g["spread_p95"]
        self.path = f"{l1_path}|{getattr(self.o, 'path', o_spec)}"; self.ckpt = "model.pt"; self.lat = []; self.needs_nominal = False; self.head = "face"; self.prior_ratio = None
        self.log = Path("results/phase_5_8/gates") / f"{tag}_{os.getpid()}.jsonl"; self.log.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, ctx):
        t_ = time.time(); out = self.o(ctx); r = self.core.run(ctx); sp = D7.plan_dict(r["com"], r["R"], r["p_lost"])["spread"]
        g_nc = r["contact"] < 0.5; g_lost = r["p_lost"] > 0.5; g_unc = sp > self.spread_th; g = g_nc | g_lost | g_unc
        if g.all():
            g = np.zeros_like(g)                                                                    # every candidate gated -> gate inactive for this decision (logged)
        out = dict(out); out["p_lost"] = np.where(g, 1.0, np.asarray(out["p_lost"], float))
        with open(self.log, "a") as f:
            f.write(json.dumps(dict(t=round(time.time(), 2), K=int(len(g)), gated=int(g.sum()), no_contact=int(g_nc.sum()), lost=int(g_lost.sum()), unc=int(g_unc.sum()), all_gated=bool((g_nc | g_lost | g_unc).all()))) + "\n")
        self.lat.append(time.time() - t_); return out


def make(spec, seed=0):
    kind, rest = spec.split(":", 1)
    if kind == "l158":
        p = rest.split(":"); return L1Pred(p[0], int(p[1]) if len(p) > 1 else 1, int(p[2]) if len(p) > 2 else 2, seed)
    if kind == "h58":                                                                                 # h58:<l1 dir>|<outcome spec>|<tag>[|samples:steps]
        p = rest.split("|"); ss = p[3].split(":") if len(p) > 3 else ("1", "2"); return HPred(p[0], p[1], int(ss[0]), int(ss[1]), seed, p[2] if len(p) > 2 else "H")
    raise ValueError(spec)
