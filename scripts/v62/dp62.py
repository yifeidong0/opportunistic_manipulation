"""Phase 6.2 Diffusion Policy baseline (paper Table I row "Diffusion Policy" [Chi et al. 2023], model-free; EXECUTION_62 E1.4 training,
E1.9 evaluation "snapped to the feasible pool"; DECISIONS_62 E41 matched data). OUR skill-level re-implementation, not the original code.

Data (decision level, small in memory): every teacher decision of the workstation's v3 + v2 records (results/phase_6_1/data/rec, roots >= 50000)
whose root is in the per-step subset (train62.in_step_subset, k = 2500: the matched roots of O62m / P62_l1dit / F62m). Action = the
teacher-executed skill (decision "selected" = the simulation-best candidate in every checked record). Validation = train61's split
(sha256(cell|task|root) % 32 == 7).
  observation (OBS_DIM): task one-hot, goal kind one-hot (pos, full, yaw, tilt), needs_face, scored_pos, current object rotation (6D) and COM,
  goal rotation relative to the current one (Rg R^T, 6D), goal xy - COM xy, current / goal support face one-hot, fixture (presence, centre -
  COM, half extents, sin / cos yaw: the controller's fx8), TCP position - COM. Same quantities at test time from the controller's ctx.
  geometry: the OMO-WM PointNet tables (train61.tables, results/phase_6_1/geom61.npz) through a fresh train61.Geo61 encoder trained jointly
  (object system id, tool grasp id, fixture kind as train62 maps it), so DP sees geometry exactly as OMO-WM does (needed for the OOD splits).
  action (ACT_DIM): family one-hot (x2 - 1) + skill parameters (s, a, d, psi, delta, L, Phi, ms, th_crit, yaw_sign, eflip5 parameters),
  standardized over the training set (a parameter absent from a family is 0 = the mean).
Model: conditional DDPM (100 steps, cosine schedule, epsilon prediction) with an MLP denoiser on [x_t, t embedding, obs MLP, geometry];
DDIM with 10 steps at test time. 40 000 steps, batch 256, best validation checkpoint (fixed-noise validation loss every 2 000 steps).
Test time (E1.9): K = 8 action samples per decision; the controller's own feasible pool (v3 generator, kin-check, pool-mult 2) is scored by
the smallest standardized parameter distance to a sample of the SAME family (+1e3 if no sample has the candidate's family); the controller
picks the nearest candidate because DPPred returns P["risk"] = 0 for it and +1e9 for every other candidate (the existing
`J = J + P["risk"]` line of mpc57s.run_root). The outcome fields of P are a dummy "object stays" prediction that never decides (risk dominates);
no world model is evaluated. Per decision the record gets dp = {sample families, snapped index, distance}.
  python scripts/v62/dp62.py data                                   -> results/phase_6_2/dp/data_k2500.npz (resumable: rebuilt if missing)
  OPLAY_DEVICE=cuda python scripts/v62/dp62.py train --tag DP62m_s0 --seed 0 --steps 40000   -> results/phase_6_2/models/<tag>/model.pt
  python scripts/v62/wscheck_dp62.py --method wm --tag E19h1_DP62m_s0 --model results/phase_6_2/models/DP62m_s0 --trials docs/cross_effector_wm_6_2/TEST62.json \\
      --decisions 48 --contact3 --collect 0 --restore 0 --units N     (each trial: scripts/v62/q62dp.sh -> python scripts/v62/dp62.py run <mpc61 args>)"""
import glob, hashlib, json, math, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v61"); sys.path.insert(0, "scripts/v62")
REC = Path("results/phase_6_1/data/rec"); OUT = Path("results/phase_6_2/dp"); MD = Path("results/phase_6_2/models"); K_SUB = 2500
TASKS = ("reorient", "reposition", "repose"); KINDS = ("pos", "full", "yaw", "tilt"); FACES = ("+c0", "-c0", "+c1", "-c1", "+c2", "-c2")
FAMS = ("tpivot", "hpivot", "eflip5", "seat", "to_edge", "yawarc", "slide", "poke")
PAR = [("s", 3), ("a", 3), ("d", 3), ("psi", 1), ("delta", 1), ("L", 1), ("Phi", 1), ("ms", 1), ("th_crit", 1), ("yaw_sign", 1), ("ext_aligned_m", 1), ("overhang_frac", 1), ("y_frac", 1), ("side_b", 3)]
NF, NP = len(FAMS), sum(n for _, n in PAR); ACT_DIM = NF + NP; FIXK = ("rail10", "rail20", "step8", "wall40", "rail15", "ledge15", "ledge12")


def r6(Rm):
    return np.asarray(Rm, float)[:, :2].T.reshape(-1)


def onehot(v, keys):
    o = np.zeros(len(keys))
    if v in keys:
        o[keys.index(v)] = 1.0
    return o


def obs_vec(task, goal, Rm, com, face_now, fx8, tcp_p):
    """Observation from the same quantities in records and at test time. goal: kind, needs_face, scored_pos, Rg (3x3), xy, face."""
    Rg = np.asarray(goal["Rg"], float); gk = goal["kind"]; xy = np.asarray(goal.get("xy") if goal.get("xy") is not None else com[:2], float)[:2]
    fx = np.asarray(fx8, float).ravel()[:8]; pres = float(fx[0] > 0.5); yaw = float(fx[7])
    fixv = np.r_[pres, (fx[1:4] - com) * pres, fx[4:7] * pres, math.sin(yaw) * pres, math.cos(yaw) * pres]
    return np.r_[onehot(task, TASKS), onehot(gk, KINDS), float(bool(goal.get("needs_face"))), float(bool(goal.get("scored_pos"))), r6(Rm), com,
                 r6(Rg @ Rm.T), xy - com[:2], onehot(face_now, FACES), onehot(goal.get("face"), FACES), fixv, np.asarray(tcp_p, float) - com].astype(np.float32)


OBS_DIM = len(obs_vec("reorient", dict(kind="pos", Rg=np.eye(3), xy=[0, 0]), np.eye(3), np.zeros(3), "+c0", np.zeros(8), np.zeros(3)))


def act_raw(u):
    """(family index, raw parameter vector with NaN for parameters this skill does not have)."""
    v = []
    for k, n in PAR:
        x = u.get(k)
        v += (list(np.asarray(x, float).ravel()[:n]) if x is not None and np.size(x) >= n else [np.nan] * n)
    return FAMS.index(u["family"]), np.asarray(v, float)


def fix_kind(kind, half=None):
    if kind and kind in FIXK:
        return kind
    if half is not None and np.any(np.asarray(half) > 0):
        import pred61 as PR61
        return min(PR61.FIX, key=lambda k: float(np.abs(np.asarray(PR61.FIX[k]) - np.asarray(half)).sum()))
    return "rail10"


# ---------------------------------------------------------------- data
def data():
    from train62 import in_step_subset
    OUT.mkdir(parents=True, exist_ok=True); C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]
    O, F, P, G, S, V, KEY = [], [], [], [], [], [], []; n_root = 0; t0 = time.time()
    for f in sorted(glob.glob(str(REC / "*" / "*" / "T61" / "root_*.json"))):
        if f.endswith("_goal.json"):
            continue
        p = Path(f); cell, task = p.parent.parent.parent.name, p.parent.parent.name; root = int(p.stem.split("_")[1])
        if cell not in C or not in_step_subset(cell, task, root, K_SUB):
            continue
        try:
            r = json.loads(p.read_text())
        except Exception:
            continue
        var = (r.get("phase61") or {}).get("variant") or {}
        if var.get("collection_version") not in ("v3", "v2") or r.get("status") != "DONE" or not r.get("goal") or not r.get("record"):
            continue
        z = np.load(p.parent / r["record"]); g = r["goal"]; goal = dict(g, Rg=R.from_quat(np.r_[g["q_wxyz"][1:], g["q_wxyz"][0]]).as_matrix())
        fk = fix_kind((var.get("fixture") or {}).get("kind")); val = int(hashlib.sha256(f"{cell}|{task}|{root}".encode()).hexdigest(), 16) % 32 == 7; n_root += 1
        for D in r["decisions"]:
            d = int(D["decision"]); sel = D.get("selected")
            if sel is None or f"d{d}/m_q" not in z.files:
                continue
            q = z[f"d{d}/m_q"]; Rm = R.from_quat(np.r_[q[1:], q[0]]).as_matrix(); fx = z[f"d{d}/st_fix"][0, 0] if f"d{d}/st_fix" in z.files else np.zeros(8)
            fi, pv = act_raw(D["cands"][int(sel)]["u"])
            O.append(obs_vec(task, goal, Rm, np.asarray(D["com0"], float), D.get("face_now"), fx, z[f"d{d}/tcp_p"])); F.append(fi); P.append(pv)
            G.append((C[cell]["system"], C[cell]["grasp"], fk)); V.append(val); KEY.append(f"{cell}|{task}|{root}|{d}")
    G = np.asarray(G); P = np.asarray(P)
    np.savez(OUT / "data_k2500.tmp.npz", obs=np.asarray(O, np.float32), fam=np.asarray(F), par=P, geo=G, val=np.asarray(V), key=np.asarray(KEY))
    os.replace(OUT / "data_k2500.tmp.npz", OUT / "data_k2500.npz")
    print("DP62_DATA", len(O), "decisions from", n_root, "roots,", len(set(k.split("|")[0] for k in KEY)), "cells, val", int(np.sum(V)), round(time.time() - t0), "s", flush=True)


# ---------------------------------------------------------------- model
def build(dev):
    import torch, torch.nn as nn
    import train61 as T61

    class DP(nn.Module):
        def __init__(self, h=512):
            super().__init__(); self.geo = T61.Geo61(); self.ob = nn.Sequential(nn.Linear(OBS_DIM, 256), nn.SiLU(), nn.Linear(256, 256)); self.te = nn.Sequential(nn.Linear(32, 64), nn.SiLU())
            self.net = nn.Sequential(nn.Linear(ACT_DIM + 64 + 256 + 96, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, h), nn.SiLU(), nn.Linear(h, ACT_DIM))

        def cond(self, obs, oid, gid, fid, T):
            return torch.cat([self.ob(obs), self.geo(oid, gid, fid, T)], -1)

        def forward(self, x, t, c):
            f = torch.exp(-math.log(1000) * torch.arange(16, device=x.device) / 16); e = t[:, None].float() * f[None]
            return self.net(torch.cat([x, self.te(torch.cat([e.sin(), e.cos()], -1)), c], -1))
    return DP().to(dev)


NT = 100


def sched(dev):
    import torch
    s = torch.linspace(0, 1, NT + 1, device=dev); ab = torch.cos((s + 0.008) / 1.008 * math.pi / 2) ** 2; ab = (ab / ab[0])[1:].clamp(1e-5, 1); return ab


def to_x(fam, par, mu, sd):
    x = np.zeros((len(fam), ACT_DIM), np.float32); x[:, :NF] = -1.0; x[np.arange(len(fam)), fam] = 1.0
    x[:, NF:] = np.nan_to_num((par - mu) / sd, nan=0.0); return x


def train(tag, seed, steps):
    import torch
    import train61 as T61
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); torch.manual_seed(seed); rng = np.random.default_rng(seed)
    Dz = np.load(OUT / "data_k2500.npz"); tr, va = ~Dz["val"], Dz["val"]
    mu = np.nanmean(Dz["par"][tr], 0); sd = np.nan_to_num(np.nanstd(Dz["par"][tr], 0), nan=1.0); mu = np.nan_to_num(mu); sd = np.where(sd < 1e-6, 1.0, sd)
    T, ids = T61.tables(dev); geo = Dz["geo"]
    oid = torch.as_tensor([ids["obj"][s] for s in geo[:, 0]], device=dev); gid = torch.as_tensor([ids["grasp"][s] for s in geo[:, 1]], device=dev); fid = torch.as_tensor([ids["fix"][s] for s in geo[:, 2]], device=dev)
    om = Dz["obs"][tr].mean(0); osd = Dz["obs"][tr].std(0) + 1e-3
    obs = torch.as_tensor((Dz["obs"] - om) / osd, dtype=torch.float32, device=dev); X = torch.as_tensor(to_x(Dz["fam"], Dz["par"], mu, sd), device=dev)
    itr, iva = np.where(tr)[0], np.where(va)[0]; ab = sched(dev); model = build(dev); opt = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    out = MD / tag; out.mkdir(parents=True, exist_ok=True); best = (np.inf, None, 0); log = []; t0 = time.time()

    def loss_of(b, g=None):
        t = torch.randint(0, NT, (len(b),), device=dev, generator=g); e = torch.randn(len(b), ACT_DIM, device=dev, generator=g); a = ab[t][:, None]
        xt = a.sqrt() * X[b] + (1 - a).sqrt() * e; c = model.cond(obs[b], oid[b], gid[b], fid[b], T); return ((model(xt, t, c) - e) ** 2).mean()
    for step in range(steps):
        lr = 3e-4 * min(1.0, (step + 1) / 300) * (0.5 * (1 + math.cos(math.pi * step / steps)) * 0.9 + 0.1)
        for gp in opt.param_groups:
            gp["lr"] = lr
        model.train(); b = torch.as_tensor(rng.choice(itr, 256), device=dev); L = loss_of(b); opt.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step()
        if (step + 1) % 2000 == 0 or step == steps - 1:
            model.eval(); g = torch.Generator(device=dev).manual_seed(123)
            with torch.no_grad():
                v = float(np.mean([float(loss_of(torch.as_tensor(iva[i:i + 4096], device=dev), g)) for i in range(0, len(iva), 4096)]))
            log.append(dict(step=step + 1, loss=float(L), val=v, s=round(time.time() - t0)))
            if v < best[0]:
                best = (v, {k: t_.detach().cpu().clone() for k, t_ in model.state_dict().items()}, step + 1)
            print(tag, json.dumps(log[-1]), flush=True)
    blob = dict(family="dp62", state=best[1], best_val=best[0], best_step=best[2], mu=mu, sd=sd, om=om, osd=osd, log=log, seed=seed, steps=steps,
                n_train=int(len(itr)), n_val=int(len(iva)), data=str(OUT / "data_k2500.npz"))
    torch.save(blob, out / "model.tmp.pt"); os.replace(out / "model.tmp.pt", out / "model.pt"); print("DP62_DONE", tag, "best", best[0], "@", best[2], flush=True)


# ---------------------------------------------------------------- test-time hook (E1.9)
class DPPred:
    """Planner adapter: K = 8 DDIM samples of the executed-skill vector, snapped to the controller's feasible pool via P["risk"]."""
    needs_nominal = False

    def __init__(self, path, system, grasp, K=8, steps=10, seed=0):
        import torch
        import train61 as T61
        self.torch = torch; B = torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu"); self.B = B; self.model = build("cpu"); self.model.load_state_dict(B["state"]); self.model.eval()
        self.T, ids = T61.tables("cpu"); self.oi, self.gi, self.fids = ids["obj"][system], ids["grasp"][grasp], ids["fix"]; self.K, self.steps, self.seed = K, steps, seed
        self.path = f"{path}|{system}|{grasp}"; self.ckpt = "model.pt"; self.lat = []; self.head = "face"; self.prior_ratio = None; self.n = 0

    def sample(self, o, fk):
        torch = self.torch; g = torch.Generator().manual_seed(self.seed * 100003 + self.n); self.n += 1; ab = sched("cpu")
        c = self.model.cond(torch.as_tensor(((o - self.B["om"]) / self.B["osd"])[None], dtype=torch.float32).repeat(self.K, 1),
                            torch.full((self.K,), self.oi), torch.full((self.K,), self.gi), torch.full((self.K,), self.fids[fk]), self.T)
        x = torch.randn(self.K, ACT_DIM, generator=g); ts = np.linspace(NT - 1, 0, self.steps).round().astype(int)
        with torch.no_grad():
            for i, t in enumerate(ts):
                a = ab[t]; e = self.model(x, torch.full((self.K,), int(t)), c); x0 = (x - (1 - a).sqrt() * e) / a.sqrt()
                a2 = ab[ts[i + 1]] if i + 1 < len(ts) else torch.tensor(1.0); x = a2.sqrt() * x0 + (1 - a2).sqrt() * e
        x = x.numpy(); return x[:, :NF].argmax(1), x[:, NF:]

    def __call__(self, ctx):
        t_ = time.time(); vc, m, goal, bx, com_b = ctx["cands"], ctx["m"], ctx["goal"], ctx["bx"], ctx["com_b"]; X_ = __import__("mpc61"); M7 = X_.M7
        Rm = M7.wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ np.asarray(com_b, float); fx8 = np.zeros(8)
        if bx:
            fx8[0] = 1.0; fx8[1:4] = bx[0]["center"]; fx8[4:7] = bx[0]["half"]; fx8[7] = float(bx[0].get("yaw", 0.0))
        g = dict(goal, Rg=goal["Rg"].as_matrix()); o = obs_vec(TASK[0], g, Rm, com, M7.face_of(Rm), fx8, m["tcp_p"])
        fk = fix_kind(None, bx[0]["half"] if bx else None); sf, sp = self.sample(o, fk); mu, sd = self.B["mu"], self.B["sd"]; dist = np.full(len(vc), np.inf)
        for i, u in enumerate(vc):
            fi, pv = act_raw(u); z = (pv - mu) / sd; have = ~np.isnan(z); best = np.inf
            for k in range(self.K):
                dk = float(np.sqrt(np.sum((z[have] - sp[k][have]) ** 2))) + (0.0 if sf[k] == fi else 1e3); best = min(best, dk)
            dist[i] = best
        j = int(np.argmin(dist)); K_ = len(vc); risk = np.full(K_, 1e9); risk[j] = 0.0
        P = dict(com=np.repeat(com[None], K_, 0), R=np.repeat(Rm[None], K_, 0), p_lost=np.zeros(K_), spread=np.zeros(K_),
                 members=dict(com=np.repeat(com[None], K_, 0)[None], R=np.repeat(Rm[None], K_, 0)[None]),
                 modes=dict(prob=np.ones((K_, 1)), com=np.repeat(com[None], K_, 0)[:, None], R=np.repeat(Rm[None], K_, 0)[:, None]), risk=risk)
        LOG.append(dict(sample_families=[FAMS[int(f)] for f in sf], snapped_j=j, dist=float(dist[j]), n_pool=K_, wall_s=round(time.time() - t_, 3)))
        self.lat.append(time.time() - t_); return P


LOG = []; TASK = ["reorient"]


def run():
    """Entry point of a trial job (scripts/v62/q62dp.sh): mpc61 with the g61 predictor of a dp62 model replaced by DPPred."""
    import torch
    import mpc61 as X
    M7 = X.M7; argv = sys.argv[2:]; sys.argv = [sys.argv[0]] + argv; TASK[0] = argv[argv.index("--task") + 1] if "--task" in argv else "reorient"; _m7 = M7.main

    def m7_main_dp():
        _load, _run = M7.load_predictor, M7.run_root

        def load_predictor(spec, seed=0):
            if spec.startswith("g61:"):
                path, system, grasp = spec.split(":", 1)[1].split("|")
                if torch.load(Path(path) / "model.pt", weights_only=False, map_location="cpu").get("family") == "dp62":
                    return DPPred(path, system, grasp, seed=seed)
            return _load(spec, seed)

        def run_root(a, C, models, r, out_dir, start=None):
            f = Path(out_dir) / f"root_{r:03d}.json"; existed = f.exists(); LOG.clear(); res = _run(a, C, models, r, out_dir, start)
            if existed:
                return res
            res["dp62"] = dict(entry="scripts/v62/dp62.py", sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16], K=8, ddim_steps=10, rule="nearest feasible candidate of the same family")
            wm_decs = [d for d in res.get("decisions", []) if any("wm" in c for c in d.get("cands", []))]
            for d, rec in zip(wm_decs, LOG):
                vi = [c["i"] for c in d["cands"] if "wm" in c]; d["dp"] = dict(rec, snapped_i=vi[rec["snapped_j"]])
            res["dp62"]["n_records"] = len(LOG); res["dp62"]["n_wm_decisions"] = len(wm_decs); M7.M.atomic(res, f); return res
        M7.load_predictor, M7.run_root = load_predictor, run_root
        return _m7()
    M7.main = m7_main_dp; X.main()


def selftest():
    f, p = act_raw(dict(family="slide", s=[1, 2, 3], a=[0, 0, 1], d=[1, 0, 0], psi=0.1, delta=0.01, L=0.05, Phi=0.0, ms=0.5))
    assert f == FAMS.index("slide") and p.shape == (NP,) and int(np.isnan(p).sum()) == 8, p
    o = obs_vec("repose", dict(kind="full", Rg=np.eye(3), xy=[0.1, 0.0], face="+c1"), np.eye(3), np.array([0, 0, 0.02]), "+c0", np.r_[1, 0.1, 0, 0, 0.15, 0.01, 0.01, 0.3], np.zeros(3))
    assert o.shape == (OBS_DIM,) and o[:3].tolist() == [0, 0, 1]
    x = to_x(np.array([f]), p[None], np.zeros(NP), np.ones(NP)); assert x[0, f] == 1 and x[0, :NF].sum() == 1 - (NF - 1) and not np.isnan(x).any()
    print("DP62_SELFTEST_OK obs", OBS_DIM, "act", ACT_DIM)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "selftest":
        selftest()
    elif mode == "data":
        data()
    elif mode == "train":
        a = sys.argv; train(a[a.index("--tag") + 1], int(a[a.index("--seed") + 1]) if "--seed" in a else 0, int(a[a.index("--steps") + 1]) if "--steps" in a else 40000)
    elif mode == "run":
        run()
