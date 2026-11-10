"""Phase 3.4 shared helpers: catalog / manifest / score / record loaders, outer-score variants, effective configurations, selectors.
Selectors read ONLY declared inputs: geometry and goal of the task, catalog, WM scores (results/phase_3_4/scores), screening data of the grasp bank,
and — for the dev-chosen fixed configurations only — dev outcomes. Test outcomes are never read here."""
import hashlib, json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

D4 = Path("docs/cross_effector_wm_3_4"); RES = Path("results/phase_3_4"); CAT = json.load(open(D4 / "CATALOG_34.json")); BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"))
CFGS = CAT["configs"]; CID = [c["id"] for c in CFGS]; BYID = {c["id"]: c for c in CFGS}; TOOLS = CAT["tools"]; FIXS = CAT["fixtures"]["options"]
GRASPS = {t: [g["id"] for g in CAT["grasps"][t]] for t in TOOLS}
ACQ = {g: v["p_acq"] for g, v in json.load(open(D4 / "ACQ_PRIOR_34.json"))["grasps"].items()}      # acquisition + transport reliability per grasp (prior-phase records; disclosed)
NAMES = dict(fixed="Universal fixed configuration (dev-chosen)", objfix="Object-specific fixed configuration (dev-chosen)", stratfix="Task-type-specific fixed configuration (dev-chosen)",
             random="Random feasible configuration", geo="Geometry / screening selector (no learned dynamics)", wm_T="WM selects tool", wm_G="WM selects grasp", wm_F="WM selects fixture",
             wm_TG="WM selects tool + grasp", wm_TF="WM selects tool + fixture", wm_GF="WM selects grasp + fixture", wm_TGF="WM selects tool + grasp + fixture (ours)", seq="WM sequential tool → grasp → fixture",
             oracle="Hindsight oracle (dev only, optimistic)", wm_univ="Universal configuration chosen by the WM (mean predicted score over dev tasks, no outcomes)",
             wm_objfix="Object-specific configuration chosen by the WM (mean predicted score over the object's dev tasks)")


def tasks(split=None):
    T = json.load(open(D4 / "MANIFEST_34.json"))["tasks"]
    if (D4 / "XFER_34.json").exists():
        T = T + json.load(open(D4 / "XFER_34.json"))["tasks"]
    if (D4 / "CONFIRM_34.json").exists():
        T = T + json.load(open(D4 / "CONFIRM_34.json"))["tasks"]
    if (D4 / "XFER2_34.json").exists():
        T = T + json.load(open(D4 / "XFER2_34.json"))["tasks"]
    return [t for t in T if split is None or t["split"] == split]


def exec_id(tid, cid):
    return f"{tid}__{cid.replace('|', '-')}"


def cfg(t, g, f):
    return f"{t[4:]}|{g.split(':')[1]}|{f}"


def admissible(task, cid):
    return bool(task["fixture_options"][BYID[cid]["fixture"]]["ok"])


def eff(task, cid):
    """The configuration as executed: an inadmissible fixture falls back to no fixture (same tool and grasp)."""
    c = BYID[cid]
    return cid if admissible(task, cid) else cfg(c["tool"], c["grasp_id"], "none")


def load_scores(reps=(0,)):
    """{task: {cid: [score dicts per rep]}} plus eligibility {task: bool}."""
    S, el = {}, {}
    for r in reps:
        for f in (RES / "scores" / f"r{r}").glob("*.json"):
            d = json.load(open(f)); el[d["id"]] = el.get(d["id"], True) and bool(d["eligibility"]["eligible"])
            for cid, v in d["configs"].items():
                S.setdefault(d["id"], {}).setdefault(cid, []).append(dict(v, e0=d["e0"]))
    return S, el


RET = dict(b0=-3.5, b1=0.6)                                                   # retention model P(drop | W32-predicted slip of the first primitive, mm); refit on dev by fit_retention()
if (D4 / "RET_34.json").exists():
    RET = json.load(open(D4 / "RET_34.json"))["model"]


def fit_logistic(x, y, iters=50, l2=1e-3):
    """1-D logistic regression P(y=1|x) = sigmoid(b0 + b1 x) by Newton steps (numpy only)."""
    x = np.asarray(x, float); y = np.asarray(y, float); X = np.stack([np.ones_like(x), x], 1); b = np.zeros(2)
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p); H = X.T @ (X * W[:, None]) + l2 * np.eye(2); g = X.T @ (y - p) - l2 * b; b = b + np.linalg.solve(H, g)
    return dict(b0=float(b[0]), b1=float(b[1]))


def p_keep(slip_mm, ret=None):
    r = ret or RET; return float(1 - 1 / (1 + np.exp(-(r["b0"] + r["b1"] * float(slip_mm)))))


def J(v, variant, gid=None, ret=None):
    """Outer score of one configuration from its score dicts (one per rep; averaged). Lower = better. Suffix '+a' mixes in the acquisition
    reliability of the grasp: p_acq * J + (1 - p_acq) * e0 (a failed acquisition leaves the task at its start error)."""
    if variant.endswith("+ar"):                                                # acquisition prior x W32-predicted retention (dev-calibrated): a failure leaves the start error
        sl = float(np.mean([(s.get("d1") or {}).get("slip_mm", 0.0) for s in v])); p = ACQ[gid] * p_keep(sl, ret); return p * J(v, variant[:-3]) + (1 - p) * float(np.mean([s["e0"] for s in v]))
    if variant == "R+a":                                                       # retention-only: probability of keeping the tool through acquisition and the first primitive (higher = better)
        sl = float(np.mean([(s.get("d1") or {}).get("slip_mm", 0.0) for s in v])); return -ACQ[gid] * p_keep(sl, ret)
    if variant.endswith("+a"):
        p = ACQ[gid]; return p * J(v, variant[:-2]) + (1 - p) * float(np.mean([s["e0"] for s in v]))
    out = []
    for s in v:
        d1 = s.get("d1"); d2 = s.get("d2")
        if d1 is None:
            out.append(float(s["e0"])); continue
        sl = 0.2 * float(d1.get("slip_mm", 0.0)) / 5.0
        if variant == "J0":
            out.append(d1["e_mean"])
        elif variant == "J1":
            out.append(d1["e_mean"] + 0.5 * d1["e_std"] + sl)
        elif variant == "Jmin":
            out.append(float(s.get("emin", d1["e_mean"])))
        elif variant == "J2":
            d = d2 or d1; out.append(d["e_mean"] + 0.5 * d["e_std"] + sl + (0.2 * float(d.get("slip_mm", 0.0)) / 5.0 if (d2 and not d2.get("held")) else 0.0))
        elif variant == "J2m":
            d = d2 or d1; out.append(d["e_mean"])
        elif variant.startswith("H") and variant[1:].isdigit():               # horizon k of the imagined closed loop (dN chain): error after min(k, chain length) decisions
            ch = s.get("dN") or [dict(e_mean=d1["e_mean"], e_std=d1["e_std"])]; c_ = ch[min(int(variant[1:]), len(ch)) - 1]; out.append(c_["e_mean"] + 0.5 * c_["e_std"])
        elif variant == "J4":
            ch = s.get("dN") or [dict(e_mean=d1["e_mean"], e_std=d1["e_std"], slip_mm=d1.get("slip_mm", 0.0))]; c_ = ch[-1]; out.append(c_["e_mean"] + 0.5 * c_["e_std"] + 0.2 * sum(float(x.get("slip_mm", 0.0)) for x in ch) / 5.0)
        elif variant == "J4best":
            ch = s.get("dN") or [dict(e_mean=d1["e_mean"])]; out.append(min(c_["e_mean"] for c_ in ch))
        else:
            raise ValueError(variant)
    return float(np.mean(out))


def reach(v):
    return float(np.mean([s["kin_kept"] / max(s["kin_seen"], 1) for s in v]))


def stab(gid):
    w = BANK["grasps"][gid].get("transport_worst") or [9.0, 9.0]; return float(w[0]) + float(w[1])


def load_outcomes(sub="dev"):
    """{exec id: record summary} from the executor's records."""
    out = {}
    for f in (RES / "eval" / sub / "physical").glob("*.json"):
        r = json.load(open(f)); out[r["id"]] = dict(success=bool(r["success"]), task=bool(r.get("success_task")), reason=r.get("reason"), inv=bool(r.get("invalid_start")), drop=r.get("drop_tick") is not None,
                                                   acq_fail=bool(r.get("acquisition_failed")), t_success=r.get("t_success"), n=r.get("n_actions"), env_ticks=r.get("env_ticks", 0), contact_ticks=r.get("contact_ticks", 0), strict=bool(r.get("success_strict")),
                                                   slip_mm=r.get("slip_max_mm"), wall_s=r.get("wall_s"), eR=r.get("eR_final"), ep=r.get("ep_final"))
    return out


def tilt_dir(task):
    """Horizontal direction the object must tip toward to reach the goal's support face (unit, world), or None when the support stays."""
    if task.get("q_goal_xyzw") is None:
        return None
    Rs = R.from_quat(task["q_start_xyzw"]); Rg = R.from_quat(task["q_goal_xyzw"]); g = np.array([0, 0, -1.0]); a = Rs.inv().apply(g); b = Rg.inv().apply(g)
    cr = np.cross(a, b); n = np.linalg.norm(cr)
    if np.degrees(np.arctan2(n, a @ b)) < 25.0:
        return None
    ax = Rs.apply(cr / n); d = np.cross(ax, [0, 0, 1.0]); nd = np.linalg.norm(d)
    return d / nd if nd > 1e-9 else None


def geo_score(task, cands, S):
    """Geometry / screening selector (declared before outcomes): z(reach) + z(-transport slip) + fixture term; higher = better."""
    rc = np.array([reach(S[c]) for c in cands]); st = np.array([-stab(BYID[c]["grasp_id"]) for c in cands]); z = lambda x: (x - x.mean()) / max(float(x.std()), 1e-9)
    pa = np.array([ACQ[BYID[c]["grasp_id"]] for c in cands])
    d = tilt_dir(task); ft = []
    for c in cands:
        f = BYID[c]["fixture"]; v = 0.0
        if f != "none" and d is not None:
            phi = CAT["fixtures"]["direction_rad"][f]; v = float(np.cos(phi) * d[0] + np.sin(phi) * d[1])
        ft.append(v)
    return z(rc) + z(st) + z(pa) + np.array(ft)


def rng_for(tid, salt):
    return np.random.default_rng(int(hashlib.sha256(f"{tid}:{salt}".encode()).hexdigest(), 16) % 2 ** 32)


def random_choice(task, salt="rand34"):
    rng = rng_for(task["id"], salt); t = TOOLS[int(rng.integers(len(TOOLS)))]; g = GRASPS[t][int(rng.integers(2))]; fs = [f for f in FIXS if task["fixture_options"][f]["ok"]]; f = fs[int(rng.integers(len(fs)))]
    return cfg(t, g, f)
