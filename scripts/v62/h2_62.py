"""Phase 6.2 H = 2 receding-horizon planner with a beam (EXECUTION_62 section 1 "Planner"; paper Eq. (4)) for the learned outcome model
(OMO-WM, pred61.G61Pred). New entry point around scripts/v61/mpc61.py -- mpc57s / mpc61 / pred61 are NOT edited (running jobs import them);
everything is installed by wrapping three hooks at M7.main time (the cov62 pattern):
  load_predictor  the outcome predictor is wrapped by H2Pred; its __call__ returns P with P["risk"] = J_seq - J1, which mpc57s.run_root adds to
                  its own step-1 cost (the existing `if "risk" in P: J = J + P["risk"]` line), so the controller's arg-min becomes the H = 2 choice;
  make_pool       only records (a, C, geom) of the current decision and the underlying pool function, for the step-2 pools;
  run_root        after a root finishes, writes the per-decision H = 2 records (h2 field) and the run-level config into root_<r>.json.

Per decision (--horizon 2):
  step 1  as H = 1: the controller's pool, K = 8 DDIM samples, J1 = the hinge selection cost (mode-weighted hinge + lost penalty) -- recomputed
          here exactly as mpc57s does it (asserted equal to the controller's recorded J in the smoke test);
  beam    the --beam (3) lowest-J1 first skills with p_lost < 0.5 are expanded. Step-2 state = the MOST PROBABLE predicted mode of that skill
          (pose of the mode with the largest probability), placed by setting the object pose in the live env (planning-only, geometry only:
          robot and tool stay where they are); the full env state is saved before and restored after, and the restore is checked (abort on
          mismatch), so the executed rollout is never altered;
  step 2  pool from the same generator at that state (own seeded rng; the controller's rng and mpc61 feasibility counters untouched), the
          prepared / kinematically feasible candidates subsampled to --n2 (12), --k2 (4) samples each;
  cost    J_seq(i) = min_k [ G2_k + gamma * (prep2_k + lam * pl2_k) ] + E1[prep1_i] + lam * pl1_i  (G = hinge goal term h + 0.1 J; Eq. (4) with
          the terminal goal after step 2, step-1 prep / loss undiscounted, step-2 prep / loss discounted by --gamma 0.9);
          value(i) = min(J1_i, J_seq(i)) ("no second skill" keeps one-skill completions unpenalized); non-expanded skills keep J1.
--horizon 1 (default) installs nothing and reproduces H = 1 exactly.
  bash scripts/v62/q62h2.sh <mpc61 args> --horizon 2 --beam 3 --n2 12 --k2 4 --gamma 0.9
Resume: like q61 -- finished roots (root_<r>.json) are skipped."""
import hashlib, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v61")
import mpc61 as X

M7 = X.M7
H2 = dict(horizon=1, beam=3, n2=12, k2=4, gamma=0.9, p_lost_max=0.5, state_rule="most_probable_mode")
LOG = []                                            # per predictor call (= per decision with valid candidates), in order
POOLCTX = {}


def pop_flags(argv):
    rest, i = [], 0
    while i < len(argv):
        k = argv[i].lstrip("-").replace("-", "_")
        if argv[i].startswith("--") and k in ("horizon", "beam", "n2", "k2", "gamma"):
            H2[k] = type(H2[k])(argv[i + 1]); i += 2
        else:
            rest.append(argv[i]); i += 1
    return rest


def parts(vc, com, com_k, R_k, goal, dnow, route, need_prep, bx, edge_y, fnow):
    """(goal term, prep term) of mpc57s.hinge_modes for one mode per candidate (hinge_modes = goal + prep)."""
    Js, _ = M7.stage_cost54(vc, com, com_k, R_k, np.zeros(len(vc)), goal, dnow, route, need_prep, bx, edge_y, fnow); g = np.zeros(len(vc)); p = np.zeros(len(vc))
    for i in range(len(vc)):
        c = M7.cost54(com_k[i], R_k[i], goal, fnow); p[i] = float(Js[i]) - float(c["J"]); rot = float(c["rot"]); pos = float(c["pos_cm"])
        if goal["kind"] in ("yaw", "tilt"):
            h = max(rot - 6.0, 0.0)
        elif goal["kind"] == "pos":
            h = 2.0 * max(pos - 1.0, 0.0) + max(rot - 40.0, 0.0)
        else:
            w = M7.COST54["w_pos_per_cm"] * (M7.GOAL54["stage_pos_w"] if (goal["needs_face"] and fnow != goal["face"]) else 1.0); h = max(rot - 6.0, 0.0) + w * max(pos - 1.0, 0.0)
        g[i] = h + 0.1 * float(c["J"])
    return g, p


def situation(m, com_b, obj, bx, edge_y, goal, dnow=None):
    Rm = M7.wxyz_to_R(m["q"]).as_matrix(); com = np.asarray(m["p"], float) + Rm @ com_b; fnow = M7.face_of(Rm)
    if dnow is None:
        perm = M7.D.canon_perm(obj.hull)[0]; dnow, _ = M7.M52.desc_now(m, None, obj, bx, edge_y, perm)
    fn = goal["needs_face"] and fnow != goal["face"]
    route = M7.M52.route_decision(dnow) if fn else "table"; need_prep = bool(fn and not M7.M52.pre_pivot_ok(route, dnow)); return Rm, com, fnow, dnow, fn, route, need_prep


def expected(P, vc, com, goal, dnow, route, need_prep, bx, edge_y, fnow):
    """Mode-weighted goal and prep terms, and J (= the controller's hinge cost incl. lost penalty)."""
    pm = P["modes"]["prob"]; GP = [parts(vc, com, P["modes"]["com"][:, k], P["modes"]["R"][:, k], goal, dnow, route, need_prep, bx, edge_y, fnow) for k in range(pm.shape[1])]
    G = (pm * np.stack([x[0] for x in GP], 1)).sum(1); Pp = (pm * np.stack([x[1] for x in GP], 1)).sum(1); pl = np.asarray(P["p_lost"], float)
    return G, Pp, pl, G + Pp + M7.COST54["lost"] * pl


def step2_pool(u, m2, Rm2, com2, fn2, rt2, np2, dn2, goal, obj, bx, com_b, edge_y, seed):
    """Prepared, kinematically feasible step-2 candidates at the planning state m2 (same rules as mpc57s.run_root), subsampled to n2."""
    a, C, geom, pool = POOLCTX["a"], POOLCTX["C"], POOLCTX["geom"], POOLCTX["pool"]; rng2 = np.random.default_rng(seed)
    feas = json.loads(json.dumps(X.CUR.get("feas"))) if X.CUR.get("feas") is not None else None; in_c = getattr(C, "_in_c", None)
    try:
        C._in_c = bool(M7.aggregate_pairs(m2)["active"][M7.PI["robot"]]); c2 = pool(a, C, m2, geom, obj, bx, rng2, goal, rt2, np2, fn2, Rm2, com2)
    finally:
        C._in_c = in_c
        if feas is not None:
            X.CUR["feas"] = feas
    prep = []
    for uu in c2:
        pr_ = M7.make_prim({k: v for k, v in uu.items() if k not in ("route", "stage", "src")}, geom, obj, bx, u); ok, _ = pr_.prepare(m2)
        if ok and getattr(a, "kin_check", False) and getattr(pr_, "wps", None) and not M7.kin_walk(u, pr_.wps, m2):
            ok = False
        if not ok:
            continue
        ma = M7.M52.moment_arm(obj, m2, uu, bx); axc = M7.P52.axis_class(uu, dn2)
        if getattr(pr_, "pre_p", None) is not None:
            A, _, _ = M7.M.nominal_commands(pr_, m2); pre_p = np.asarray(pr_.pre_p, np.float32); Rt = pr_.Rt.as_matrix().astype(np.float32); nom = True
        elif a.pool == "full":
            A = M7.torch.zeros(M7.M52.H41, 7); pre_p = np.asarray(m2["tcp_p"], np.float32); Rt = M7.wxyz_to_R(m2["tcp_q"]).as_matrix().astype(np.float32); nom = False
        else:
            continue
        prep.append((uu, A, pre_p, Rt, M7.C52.descriptor_from_proposal(uu, dn2, uu["route"], uu["stage"], ma, axc), nom))
    if len(prep) > H2["n2"]:
        prep = [prep[k] for k in sorted(rng2.choice(len(prep), H2["n2"], replace=False))]
    return prep


class H2Pred:
    def __init__(self, base):
        self.base = base

    def __getattr__(self, k):                       # path, ckpt, needs_nominal, lat, ... of the wrapped predictor
        return getattr(self.base, k)

    def __call__(self, ctx):
        t0 = time.time(); P = self.base(ctx); vc, m, obj, bx, com_b, goal, edge_y = ctx["cands"], ctx["m"], ctx["obj"], ctx["bx"], ctx["com_b"], ctx["goal"], ctx["edge_y"]
        assert getattr(POOLCTX["a"], "wm_sel", "stage") == "hinge" and "modes" in P, "H2 reproduces the hinge-on-modes step-1 cost only"
        Rm, com, fnow, dnow, fn, route, need_prep = situation(m, com_b, obj, bx, edge_y, goal, ctx["dnow"])                 # the controller's dnow (with contact history)
        G1, P1, pl1, J1 = expected(P, vc, com, goal, dnow, route, need_prep, bx, edge_y, fnow); val = J1.copy()
        order = [int(j) for j in np.argsort(np.where(np.isfinite(J1), J1, 1e18)) if pl1[j] < H2["p_lost_max"]][:H2["beam"]]
        u = POOLCTX["C"]._u_env; saved = M7.to_np(u.get_state_dict()); rec = dict(J1=[float(x) for x in J1], expanded=[], n2=[], J_seq=[], wall_s=None)
        fx8 = np.zeros(8, np.float32)
        if bx:
            fx8[0] = 1.0; fx8[1:4] = bx[0]["center"]; fx8[4:7] = bx[0]["half"]; fx8[7] = float(bx[0].get("yaw", 0.0))
        K0 = getattr(self.base, "K", None)
        try:
            for j in order:
                k = int(np.argmax(P["modes"]["prob"][j])); R2 = np.asarray(P["modes"]["R"][j][k], float); c2 = np.asarray(P["modes"]["com"][j][k], float)
                if M7.phys_lost(c2, np.asarray(com, float), edge_y):
                    rec["expanded"].append(j); rec["n2"].append(0); rec["J_seq"].append(None); continue
                p2 = c2 - R2 @ com_b; q2 = np.asarray(M7.R_to_wxyz(M7.R.from_matrix(R2)), np.float32)
                u.cube.set_pose(_pose(p2, q2))
                m2 = u.measure(); Rm2, com2, f2, dn2, fn2, rt2, np2 = situation(m2, com_b, obj, bx, edge_y, goal)
                seed = int(hashlib.sha256(f"h2|{np.round(com, 4).tolist()}|{j}".encode()).hexdigest(), 16) % (2 ** 31)
                prep = step2_pool(u, m2, Rm2, com2, fn2, rt2, np2, dn2, goal, obj, bx, com_b, edge_y, seed)
                u.set_state_dict(M7.to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
                if not prep:
                    rec["expanded"].append(j); rec["n2"].append(0); rec["J_seq"].append(None); continue
                K2 = len(prep); Hh = M7.M.Hist(com_b); Hh.push_measure(m2)
                ctx2 = dict(st=M7.M.state_tensors(m2, com_b, fx8, K2, [x[2] for x in prep], [x[3] for x in prep], "cpu"), A=M7.torch.as_tensor(np.stack([np.asarray(x[1], np.float32) for x in prep])),
                            hraw=Hh.raw(K2, "cpu"), edge_y=edge_y, desc=np.stack([x[4] for x in prep]), cands=[x[0] for x in prep], m=m2, obj=obj, bx=bx, com_b=com_b, nominal=np.array([x[5] for x in prep]), dnow=dn2, goal=goal)
                if K0 is not None:
                    self.base.K = H2["k2"]
                P2 = self.base(ctx2)
                if K0 is not None:
                    self.base.K = K0
                G2, Pp2, pl2, _ = expected(P2, ctx2["cands"], com2, goal, dn2, rt2, np2, bx, edge_y, f2)
                js = float(np.min(G2 + H2["gamma"] * (Pp2 + M7.COST54["lost"] * pl2)) + P1[j] + M7.COST54["lost"] * pl1[j])
                val[j] = min(J1[j], js); rec["expanded"].append(j); rec["n2"].append(K2); rec["J_seq"].append(js)
        finally:
            if K0 is not None:
                self.base.K = K0
            u.set_state_dict(M7.to_torch(saved, u.get_state_dict())); u.agent.controller.reset()
            back = M7.to_np(u.get_state_dict())
            for kk, vv in M7.flat_state(saved).items():                                              # the executed rollout must never be altered
                assert np.allclose(np.asarray(vv, float), np.asarray(M7.flat_state(back)[kk], float), atol=1e-6), f"H2 restore mismatch at {kk}"
        P = dict(P); P["risk"] = (val - J1) + (P["risk"] if "risk" in P else 0.0)
        rec["value"] = [float(x) for x in val]; rec["choice_j"] = int(np.argmin(np.where(np.isfinite(val), val, 1e18))); rec["second_used"] = bool(val[rec["choice_j"]] < J1[rec["choice_j"]])
        rec["wall_s"] = round(time.time() - t0, 2); LOG.append(rec); return P


def _pose(p, q):
    from mani_skill.utils.structs.pose import Pose
    return Pose.create_from_pq(M7.torch.as_tensor(np.asarray(p, np.float32))[None], M7.torch.as_tensor(np.asarray(q, np.float32))[None])


def main():
    sys.argv = [sys.argv[0]] + pop_flags(sys.argv[1:]); _m7 = M7.main
    if H2["horizon"] < 2:
        return X.main()

    def m7_main_h2():
        _pool, _load, _run = M7.make_pool, M7.load_predictor, M7.run_root

        def make_pool(a, C, m, geom, *args, **kw):
            POOLCTX.update(a=a, C=C, geom=geom, pool=_pool); return _pool(a, C, m, geom, *args, **kw)

        def load_predictor(spec, seed=0):
            return H2Pred(_load(spec, seed))

        def run_root(a, C, models, r, out_dir, start=None):
            f = Path(out_dir) / f"root_{r:03d}.json"; existed = f.exists(); LOG.clear(); res = _run(a, C, models, r, out_dir, start)
            if existed:
                return res
            res["h2"] = dict(H2, entry="scripts/v62/h2_62.py", sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16])
            wm_decs = [d for d in res.get("decisions", []) if any("wm" in c for c in d.get("cands", []))]
            for d, rec in zip(wm_decs, LOG):
                vi = [c["i"] for c in d["cands"] if "wm" in c]; d["h2"] = dict(rec, expanded_i=[vi[j] for j in rec["expanded"]], choice_i=vi[rec["choice_j"]])
            res["h2"]["n_records"] = len(LOG); res["h2"]["n_wm_decisions"] = len(wm_decs); M7.M.atomic(res, f); return res
        M7.make_pool, M7.load_predictor, M7.run_root = make_pool, load_predictor, run_root
        return _m7()
    M7.main = m7_main_h2; X.main()


if __name__ == "__main__":
    main()
