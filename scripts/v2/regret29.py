"""Decision test on frozen candidate sets: proposals simulated from one saved state, on objects no model trained on. Every predictor ranks the same set, so a difference is a ranking difference, not a proposal difference.
Goals of a state: the sampling intention, and settled poses proposals of that state really reached (hindsight), so a tilt goal always has at least one proposal that reaches it. Metrics per goal kind (tilt needed above 25 deg, or not): regret of the top pick in degrees, share of picks within 30 deg of the goal, among states where some proposal gets there.
  python scripts/v2/regret29.py --roots results/oplay29/play/dv --om results/oplay29/om/o1 --wm results/oplay28c/wm/a --pom results/oplay28c/pom/p --out x.json"""
import argparse, glob, json, os
from pathlib import Path
import numpy as np
import torch
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.fixtures import boxes, nearest_point
from opportunistic_play.models.om29 import OM29, aabb
from opportunistic_play.models.pom28 import POM
from opportunistic_play.objects import ObjectModel
ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--om", nargs="*", default=[]); ap.add_argument("--wm", nargs="*", default=[]); ap.add_argument("--pom"); ap.add_argument("--blend", nargs="*", default=[], help="om:wm:weight"); ap.add_argument("--out"); ap.add_argument("--max-states", type=int, default=1500); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
SP = json.loads(Path(os.environ["OPLAY_SPLIT"]).read_text()); dev = os.environ.get("OPLAY_DEVICE", "cpu"); rng = np.random.default_rng(a.seed); OMS = {p: OM29.load(p) for p in a.om}; PO = POM.load(a.pom) if a.pom else None; from opportunistic_play.models.wm28 import load_any
WMS = {p: load_any(p).to(dev) for p in a.wm}
for w in WMS.values():
    w.tcp_mode = "projected"
States = []
for root in a.roots:
    for f in sorted(glob.glob(f"{root}/*/*/ds/index.json")):
        d = Path(f).parent; I = json.loads(Path(f).read_text()); obj = ObjectModel.from_spec(I["manifest"]["object_spec"]); eps = {}
        for j, e in enumerate(I["episodes"]):
            eps.setdefault(e["scene"], []).append(e)
        for i, sc in enumerate(I["scenes"]):
            rf = d / f"rec_{i:05d}.json"
            if not rf.exists():
                continue
            G = {}
            for r in json.loads(rf.read_text()):
                G.setdefault(r["decision"], []).append(r)
            for k, rs in G.items():
                if len(rs) >= 6:
                    States.append((obj, sc, rs, d / f"sc_{i:05d}.npz"))
rng.shuffle(States); States = States[:a.max_states]; print(len(States), "states", flush=True)
geo = lambda Rg, Rx: np.degrees((Rg * Rx.inv()).magnitude())
M = {}; Z_ = {}
def add(name, kind, pick, et):
    v = M.setdefault(name, {}).setdefault(kind, [[], []]); v[0].append(float(et[pick] - et.min()))
    if et.min() <= 30:
        v[1].append(float(et[pick] <= 30))
for si, (obj, sc, rs, zf) in enumerate(States):
    tool = rs[0]["eff"]; g0 = rs[0]["graph"]; Rc = wxyz_to_R(g0["q0"]); com = np.asarray(g0["p0"]) + Rc.apply(np.asarray(obj.hull.center_mass, float)); fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]; R2 = R.from_quat(np.array([r["graph"]["q2"] for r in rs])[:, [1, 2, 3, 0]]); ths = [{k: (np.asarray(v) if isinstance(v, list) else v) for k, v in r["theta"].items()} for r in rs]; pres = [(np.asarray(r["graph"]["pre_p"]), wxyz_to_R(r["graph"]["pre_q"])) for r in rs]; tilt = np.array([r["effect"]["tilt_settled"] for r in rs]); th_goals = [wxyz_to_R(g0["q_goal"])] + [R2[int(j)] for j in rng.permutation(np.where(tilt > 25)[0])[:2]]
    if not (tilt > 25).any():
        th_goals.append(R2[int(rng.integers(len(rs)))])
    O = {}
    for p, om in OMS.items():
        O[p] = om.predict(obj, tool, Rc, com, ths, pres, fx)
    Pp = None
    if PO is not None:
        B = boxes(fx); fc = fh = None
        if B:
            P = obj.world_vertices(Rc, np.asarray(g0["p0"])); b = min(B, key=lambda x: float(nearest_point(P, x)[1].min())); fc, fh = aabb(b)
        Pp = PO.predict(obj, tool, Rc, com, ths, pres, fc, fh)
    W = {}
    if WMS and zf.exists():
        if zf not in Z_:
            Z_.clear(); z = dict(np.load(zf, allow_pickle=True)); ix = {}
            for k_ in z:
                if k_.endswith("/cube_q"):
                    j = k_.split("/")[0]; ix.setdefault(tuple(np.round(z[k_][0], 4)), []).append(j)
            Z_[zf] = (z, ix)
        z, ix = Z_[zf]; cand = ix.get(tuple(np.round(np.asarray(rs[0]["graph"]["q0"], np.float32), 4)), []); L = {}
        for j in cand:
            L.setdefault(len(z[f"{j}/action"]), []).append(j)
        pick = {}
        for ri, r in enumerate(rs):
            n_ = r["effect"]["ticks"] + r["effect"]["settle_ticks"]
            for d_ in (0, 1):                                                 # an arm reset adds one idle tick before the log starts or not
                if L.get(n_ + d_):
                    pick[ri] = L[n_ + d_].pop(); break
        if len(pick) >= 4:
            H = max(len(z[f"{j}/action"]) for j in pick.values()); I_ = sorted(pick); A = np.zeros((len(I_), H, 7), np.float32); tp = np.zeros((len(I_), 3), np.float32); tR = np.zeros((len(I_), 3, 3), np.float32)
            for n_, ri in enumerate(I_):
                j = pick[ri]; x = z[f"{j}/action"]; A[n_, :len(x)] = x; tp[n_] = z[f"{j}/tcp_p"][0]; tR[n_] = wxyz_to_R(z[f"{j}/tcp_q"][0]).as_matrix()
            j = pick[I_[0]]; m = dict(p=z[f"{j}/cube_p"][0], q=z[f"{j}/cube_q"][0], v=z[f"{j}/cube_v"][0], w=z[f"{j}/cube_w"][0], tcp_p=z[f"{j}/tcp_p"][0], tcp_q=z[f"{j}/tcp_q"][0], tcp_v=z[f"{j}/tcp_v"][0], tcp_w=z[f"{j}/tcp_w"][0])
            for p, wm in WMS.items():
                wm.set_object(obj); wm.ensure_effector(tool); wm.to(dev); ro = wm.rollout_core(wm.state_from_measure(m, fx or None), A, tp, tR); W[p + "#R"] = {ri: ro["cube_R"][n_, -1] for n_, ri in enumerate(I_)}
    for gi, Rg in enumerate(th_goals):
        et = geo(Rg, R2); th_now = float(geo(Rg, Rc)); g_ = np.array([0, 0, -1.0]); a_ = Rc.inv().apply(g_); b_ = Rg.inv().apply(g_); need = np.degrees(np.arctan2(np.linalg.norm(np.cross(a_, b_)), a_ @ b_)); kind = "tilt" if need > 25 else "yaw"
        if kind == "tilt":
            E_ = SP["objects"][obj.name]; dn = Rc.inv().apply([0, 0, -1.0]); pz = E_["poses"][int(np.argmax(np.array([x["down_b"] for x in E_["poses"]]) @ dn))]; rt = 0.6 * pz["height"] / max(pz["margin_m"], 1e-3); kind = ("I" if gi == 0 else "H") + ("<1.2" if rt < 1.2 else "1.2-2" if rt < 2 else ">2")
        add("random", kind, int(rng.integers(len(rs))), et); add("oracle", kind, int(np.argmin(et)), et)
        for p, o in O.items():
            es = np.stack([geo(Rg, R.from_rotvec(o["rv_stay"][m]) * Rc) for m in range(o["p_tip"].shape[0])]); e2 = np.stack([geo(Rg, R.from_rotvec(o["rv_tip"][m]) * Rc) for m in range(o["p_tip"].shape[0])]); e = (o["p_tip"] * e2 + (1 - o["p_tip"]) * (o["p_move"] * es + (1 - o["p_move"]) * th_now)); add(f"om:{p}", kind, int(np.argmin(e.mean(0))), et); O_e = e.mean(0)
            if OMS[p].q is not None:
                oq = OMS[p].predict(obj, tool, Rc, com, ths, pres, fx, R_goal=Rg); eq = oq["e_q"].mean(0); add(f"q:{p}", kind, int(np.argmin(eq)), et); add(f"q+om:{p}", kind, int(np.argmin(eq + 0.5 * e.mean(0))), et); pr = oq["p_reach"].mean(0); erm = (1 - pr) * eq; add(f"reach:{p}", kind, int(np.argmin(erm)), et)
                if f"{a.wm[0] if a.wm else ''}#R" in W and len(W[f"{a.wm[0]}#R"]) >= 4:
                    I_ = sorted(W[f"{a.wm[0]}#R"]); Ew = np.array([geo(Rg, R.from_matrix(W[f"{a.wm[0]}#R"][i])) for i in I_]); z_ = lambda x: (x - x.mean()) / max(x.std(), 1e-6)
                    for wt in (0.25, 0.5):
                        add(f"q+wm{wt}:{p}", kind, I_[int(np.argmin(wt * z_(Ew) + (1 - wt) * z_(eq[I_])))], et); add(f"reach+wm{wt}:{p}", kind, I_[int(np.argmin(wt * z_(Ew) + (1 - wt) * z_(erm[I_])))], et)
            for bl in a.blend:
                pm, pw, wt = bl.split("=")[0], bl.split("=")[1], float(bl.split("=")[2])
                if pm == p and f"{pw}#R" in W and len(W[f"{pw}#R"]) >= 4:
                    I_ = sorted(W[f"{pw}#R"]); Ew = np.array([geo(Rg, R.from_matrix(W[f"{pw}#R"][i])) for i in I_]); z_ = lambda x: (x - x.mean()) / max(x.std(), 1e-6); add(f"blend:{bl}", kind, I_[int(np.argmin(wt * z_(Ew) + (1 - wt) * z_(O_e[I_])))], et)
        if Pp is not None:
            rv, _, pm, _, _, _ = Pp; es = np.stack([geo(Rg, R.from_rotvec(rv[m]) * Rc) for m in range(rv.shape[0])]); add("pom28", kind, int(np.argmin((pm * es + (1 - pm) * th_now).mean(0))), et)
        for p in WMS:
            if f"{p}#R" in W and len(W[f"{p}#R"]) >= 4:
                I_ = sorted(W[f"{p}#R"]); Ew = np.array([geo(Rg, R.from_matrix(W[f"{p}#R"][i])) for i in I_]); add(f"wm:{p}", kind, I_[int(np.argmin(Ew))], et)
    if si % 200 == 0:
        print(si, flush=True)
T = {n: {k: dict(n=len(v[0]), regret=round(float(np.mean(v[0])), 2), reach=round(float(np.mean(v[1])), 3) if v[1] else None, n_reach=len(v[1])) for k, v in d.items()} for n, d in M.items()}
for n, d in T.items():
    print(f"{n:48s}", d, flush=True)
if a.out:
    t = a.out + ".tmp"; json.dump(T, open(t, "w"), indent=1); os.replace(t, a.out)
