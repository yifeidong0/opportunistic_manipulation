"""Decision test of a world model on labelled proposals: at each practice state every proposal was simulated, so the model can be scored on the choice it would make.
Regret = end error of the model's pick minus end error of the best proposal; random = mean end error minus best. Uses the same cost as the planner (risk-averse rollout).
  python scripts/v2/wm_shadow.py --ckpt results/oplay28/wm/s1 --roots results/oplay28/practice/p4 results/oplay28/practice/p5 --states 300 --out x.json"""
import argparse, collections, hashlib, json
from pathlib import Path
import numpy as np, torch
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import dump_json, wxyz_to_R
from opportunistic_play.envs.robot_controller import waypoint_actions
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.cem_mpc import goal_error_deg, stage_cost
from opportunistic_play.play.arc import arc_points
ap = argparse.ArgumentParser(); ap.add_argument("--ckpt", required=True); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--states", type=int, default=300); ap.add_argument("--out", default=None); ap.add_argument("--H", type=int, default=40); ap.add_argument("--objects", nargs="*"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--soft", action="store_true"); ap.add_argument("--hit", type=float, default=35.0); ap.add_argument("--dump", default=None); ap.add_argument("--pom", default=None); ap.add_argument("--features", default=None, help="write one row per proposal for a learned combiner"); ap.add_argument("--tilt", choices=["any", "tilt", "yaw"], default="any", help="tilt: states whose goal needs a gravity-direction change above 30 deg"); a = ap.parse_args()
wm = load_any(a.ckpt); wm.cfg["soft_gate"] = a.soft; wm.to(torch.device("cuda") if torch.cuda.is_available() and False else "cpu"); torch.set_num_threads(3); G = collections.OrderedDict(); Objs = {}
for f in sorted(p for r in a.roots for p in Path(r).glob("*/*/ds/effect_library.json")):
    d = f.parent; o = d.parent.parent.name; e = "ycb:" + d.parent.name
    if a.objects and o not in a.objects:
        continue
    Objs.setdefault(o, json.loads((d / "index.json").read_text())["manifest"]["object_spec"])
    for r in json.loads(f.read_text())["records"]:
        g = r.get("graph") or {}
        if g.get("q_goal"):
            G.setdefault((o, e, tuple(g["q0"])), []).append(r)
from opportunistic_play.planning.mpc28 import tilt_yaw
keys = [k for k, v in G.items() if len(v) >= 6 and (a.tilt == "any" or (float(tilt_yaw(wxyz_to_R(v[0]["graph"]["q0"]), wxyz_to_R(v[0]["graph"]["q_goal"]))[0][0]) > 30) == (a.tilt == "tilt"))]; keys.sort(key=lambda k: hashlib.sha256(str((k, a.seed)).encode()).hexdigest()); keys = keys[:a.states]; print(len(G), "states,", len(keys), "used", flush=True); P = {o: ObjectModel.from_spec(s) for o, s in Objs.items()}; rg = []; rn = []; top3 = []; rows = []; MODES = ("cvar", "mean", "best"); RM = {x: [] for x in MODES}; HIT = {x: 0 for x in MODES}; CAN = 0
DUMP = []; FE = []; POM_ = None
if a.pom:
    from opportunistic_play.models.pom28 import POM
    POM_ = POM.load(a.pom)
goal_c = dict(w_R=1.0, w_p=2.0, w_risk=3.0, hold_penalty=0.3, xy_lim=0.3, z_hi=0.2)
for o, e, q0 in keys:
    obj = P[o]; RS = G[(o, e, q0)]; wm.set_object(obj); wm.ensure_effector(e); g0 = RS[0]["graph"]; Rc = wxyz_to_R(g0["q0"]); pc = np.asarray(g0["p0"], float); Rg = wxyz_to_R(g0["q_goal"]); m = dict(q=np.asarray(g0["q0"]), p=pc, v=np.zeros(3), w=np.zeros(3), tcp_p=np.zeros(3), tcp_q=np.array([1.0, 0, 0, 0]), tcp_v=np.zeros(3), tcp_w=np.zeros(3)); sg = dict(center=g0["fix_c"], half=g0["fix_h"]) if g0.get("fix_c") else None
    st = wm.state_from_measure(m, sg); core = []; tp = []; tR = []; et = []
    for r in RS:
        th = r["theta"]; g = r["graph"]; pre = np.asarray(g["pre_p"], float); Rp = wxyz_to_R(g["pre_q"]); aw = Rc.apply(th["a"]); con = pre + (0.025 + float(th["delta"])) * aw; ms = float(th["ms"]); wps = [(pre, Rp), (con, Rp, (0.5, 0.5, 0.25))]
        if th.get("arc"):
            for x in arc_points(con, Rc.apply(np.asarray(th["arc"]["q"], float)) + pc, Rc.apply(th["arc"]["u"]), float(th["arc"]["Phi"])):
                wps.append((np.asarray(x), Rp, min(1.0, ms)))
        else:
            wps.append((con + float(th["L"]) * Rc.apply(th["v"]), Rp, min(1.0, ms)))
        core.append(waypoint_actions(pre, Rp, wps, a.H, 0.0, gain=1.0)); core[-1][..., 6] = 0; tp.append(pre); tR.append(Rp.as_matrix()); et.append(float(np.degrees((Rg * wxyz_to_R(g["q1"]).inv()).magnitude())))
    ro = wm.rollout_core(st, np.stack(core).astype(np.float32), np.stack(tp), np.stack(tR)); thm = goal_error_deg(ro["cube_R_members"], Rg.as_matrix()); Jm = stage_cost(thm, ro["cube_p_members"], goal_c); n_w = max(1, int(round(0.4 * Jm.shape[0]))); J = np.sort(Jm, 0)[-n_w:].mean(0); et = np.array(et); CAN += float(et.min()) <= a.hit
    if a.features:
        th0_ = float(np.degrees((Rg * Rc.inv()).magnitude())); com = pc + Rc.apply(np.asarray(obj.hull.center_mass, float)); tm = thm.mean(0); dis = ro["disagreement"].mean(1); cp = ro["contact_prob"].mean(1); rvp, dpp, pm_, pe_, fo_, pf_ = POM_.predict(obj, e, Rc, com, [{k: (np.asarray(v) if isinstance(v, list) else v) for k, v in r["theta"].items()} for r in RS], [(np.asarray(r["graph"]["pre_p"], float), wxyz_to_R(r["graph"]["pre_q"])) for r in RS], g0.get("fix_c"), g0.get("fix_h"))
        ep_ = np.stack([np.degrees((Rg * (R.from_rotvec(rvp[mi]) * Rc).inv()).magnitude()) for mi in range(rvp.shape[0])]); pm2 = pm_.mean(0); ep2 = pm2 * ep_.mean(0) + (1 - pm2) * th0_; ti0, ya0, _ = tilt_yaw(Rc, Rg); end_R = ro["cube_R"][:, -1]; Fe = R.from_matrix(end_R); ti1, ya1, _ = tilt_yaw(Fe, Rg)
        FE.append(np.stack([np.full(len(et), len(FE)), np.full(len(et), hash(o) % 100000), np.full(len(et), th0_), et, tm.min(-1), tm[..., -1], tm[..., -5:].mean(-1), J, Jm.std(0), dis, cp, ep2, pm2, ep_.std(0), pe_, np.log1p(fo_), np.full(len(et), ti0[0]), np.full(len(et), ya0[0]), ti1, ya1, np.array([float(r["theta"]["ms"]) for r in RS]), np.array([float(r["theta"]["L"]) for r in RS]), np.array([float(bool(r["theta"].get("arc"))) for r in RS]), np.array([float(r.get("source") == "rise") for r in RS]), np.array([float(r.get("source") == "mem") for r in RS])], 1))
    if a.dump:
        th0_ = float(np.degrees((Rg * Rc.inv()).magnitude())); DUMP.append(np.stack([np.full(len(et), th0_), et, thm.mean(0).min(-1), thm.mean(0)[..., -1], thm.min(0).min(-1), np.full(len(et), len(rows))], 1))
    for mo, Jx in (("cvar", J), ("mean", Jm.mean(0)), ("best", np.sort(Jm, 0)[:n_w].mean(0))):
        ix = int(Jx.argmin()); RM[mo].append(et[ix] - et.min()); HIT[mo] += float(et[ix]) <= a.hit
    i = int(J.argmin()); rg.append(et[i] - et.min()); rn.append(et.mean() - et.min()); top3.append(et[i] <= np.sort(et)[2]); rows.append((o, float(rg[-1]), float(rn[-1])))
    if len(rg) % 50 == 0:
        print(len(rg), round(float(np.mean(rg)), 1), round(float(np.mean(rn)), 1), flush=True)
B = collections.defaultdict(list)
for o, x, y in rows:
    B[o].append(x)
res = dict(by_risk={m: dict(regret=round(float(np.mean(RM[m])), 2), reach_goal=HIT[m]) for m in MODES}, can_reach_goal=CAN, ckpt=a.ckpt, states=len(rg), regret=float(np.mean(rg)), regret_random=float(np.mean(rn)), top3=float(np.mean(top3)), by_object={k: round(float(np.mean(v)), 1) for k, v in B.items()}); print(json.dumps(res), flush=True)
if a.dump:
    np.save(a.dump, np.concatenate(DUMP))
if a.features:
    np.save(a.features, np.concatenate(FE))
if a.out:
    dump_json(res, a.out)
