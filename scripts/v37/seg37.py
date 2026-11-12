"""Phase 3.7 macro-segment dataset from the matched Phase 3.6 play arms (U, G, GR; 32 contexts each, same proposer, K = 8).
One segment = one play episode of the inherited open-loop primitive executor ("play31-openloop"): start state at tick 0, primitive
(source + THETA_KEYS + pre-pose), measured end pose (after the primitive), settled pose (after settle ticks), TCP end / settled poses,
duration, flags (contact, fixture contact, rest, face change), termination reason. Lineage: U/G root = (context, scene); GR descendants
of an archive root belong to the scene the root was created in. Split: val = hash(context|root scene) % 5 == 0; 4 hash-selected
contexts are held out entirely ("ctx_holdout"). Also writes the observed contact-primitive graph statistics (G_prim) per arm.
  python scripts/v37/seg37.py  ->  results/phase_3_7/segments/seg37.npz + seg37.json (atomic, idempotent)"""
from __future__ import annotations
import glob, hashlib, json, os, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.contacts.extract import PAIR_IDX
from opportunistic_play.play.effect_library import THETA_KEYS

ROOT = Path("results/phase_3_6/play"); ROOTS = {"DG": Path("results/phase_3_7/play")}; OUT = Path("results/phase_3_7/segments"); OUT.mkdir(parents=True, exist_ok=True)
ARMS = ("U", "G", "GR", "DG"); SOURCES = ("arc", "rise", "cov", "geo", "slide", "drive", "brace", "pivot"); LEG2 = ("none", "continue", "maintain", "recontact", "other")
REASONS = ("none", "cube_lost", "other"); N_HOLD_CTX = 4
I_ROBOT, I_STEP, I_TABLE = PAIR_IDX["robot"], PAIR_IDX["step"], PAIR_IDX["table"]


def h16(s): return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)
def wxyz(q): q = np.asarray(q, float); return R.from_quat([q[1], q[2], q[3], q[0]])
def rv(Ra, Rb): return (Rb * Ra.inv()).as_rotvec()
def v3(x, flag=True):
    if x is None: return np.zeros(4 if flag else 3)
    a = np.asarray(x, float).reshape(3); return np.concatenate([a, [1.0]]) if flag else a


def phi(cell, touching, env, settled): return f"{cell}|{'T' if touching else '-'}|{'E' if env else '-'}|{'S' if settled else 'M'}"


def theta_vec(th):
    arc = th.get("arc") or {}
    return np.concatenate([v3(th.get("s"), False), v3(th.get("a"), False), v3(th.get("v"), False), [th.get("L") or 0.0, th.get("delta") or 0.0, th.get("ms") or 0.0],
                           v3(th.get("w"), False), [th.get("phi") or 0.0], v3(th.get("v2")), [th.get("L2") or 0.0, th.get("psi") or 0.0], np.eye(5)[LEG2.index(th.get("leg2")) if th.get("leg2") in LEG2 else 4],
                           v3(th.get("s2")), v3(arc.get("q")), v3(arc.get("u"), False), [arc.get("Phi") or 0.0]])


def gr_roots(d, recs):
    """GR lineage: rec i was executed after a reset to archive entry rec['reset_from']; an entry records the scene it was created in
    and the index (within that scene's record list) of the episode that produced it; follow produced-by -> reset-from until a root."""
    ent = {}
    for f in sorted(glob.glob(str(d / "arch_*.json"))):
        for e in json.load(open(f))["entries"]: ent[e["j"]] = e
    off = {}
    for i, r in enumerate(recs): off.setdefault(int(r["scene"]), i)
    memo = {}
    def root_of_entry(j, depth=0):
        if j in memo: return memo[j]
        e = ent[j]; memo[j] = int(e["scene"])
        if e["kind"] != "root" and e.get("rec") is not None and depth < 10000:
            gi = off.get(int(e["scene"]), 0) + int(e["rec"])
            if 0 <= gi < len(recs): memo[j] = root_of_rec(gi, depth + 1)
        return memo[j]
    def root_of_rec(i, depth=0):
        r = recs[i]; rf = r.get("reset_from")
        return int(r["scene"]) if rf is None or int(rf) not in ent else root_of_entry(int(rf), depth)
    return [root_of_rec(i) for i in range(len(recs))]


def main():
    X, Y, FL, RS, META, A8 = [], [], [], [], [], []; gprim = {a: dict(nodes=Counter(), edges=Counter(), face_edges=Counter(), ticks=0) for a in ARMS}
    ctxs = sorted(p.parent.name for p in (ROOT / "U" / "s1").glob("*/index.json"))
    # DG37 (results/phase_3_7/play/DG) shares the U/G/GR contexts, seeds and proposer; its lineage is the GR archive lineage; hold = sorted(ctxs, key=lambda c: h16("hold37|" + c))[:N_HOLD_CTX]
    oids, tids = {}, {}
    for arm in ARMS:
        for d in sorted((ROOTS.get(arm, ROOT) / arm / "s1").glob("*/")):
            ix = json.load(open(d / "index.json"))
            if ix.get("status") != "COMPLETE": continue
            ctx = d.name; recs = []
            for f in sorted(glob.glob(str(d / "rec_*.json"))): recs += json.load(open(f))
            eps = ix["episodes"]; roots = gr_roots(d, recs) if arm == "GR" else [r["scene"] for r in recs]
            gprim[arm]["ticks"] += int(ix["ticks"]); oid = oids.setdefault(ix["manifest"]["object_spec"]["name"], len(oids) + 1); tid = tids.setdefault(ix["manifest"]["tool"], len(tids) + 1)
            fx = ix["manifest"].get("args", {}).get("fixture"); zc = {}
            # sequential alignment inside each scene: episode n_ticks == effect ticks + settle ticks
            ptr = defaultdict(int); by_scene = defaultdict(list)
            for k, e in enumerate(eps): by_scene[e["scene"]].append(k)
            for i, r in enumerate(recs):
                ef, g, th = r["effect"], r["graph"], r["theta"]; want = int(ef["ticks"]) + int(ef["settle_ticks"]); sc = int(r["scene"]); lst = by_scene[sc]; k = None
                if ptr[sc] < len(lst):
                    cand = lst[ptr[sc]]; e_ = eps[cand]
                    if e_["file"] not in zc: zc[e_["file"]] = np.load(d / e_["file"])
                    if e_["n_ticks"] == want and np.allclose(zc[e_["file"]][f"{e_['key']}/cube_p"][0], g["p0"], atol=1e-5): k = cand; ptr[sc] += 1
                if k is None: continue
                e = eps[k]; fn = e["file"]; z = zc[fn]; key = e["key"]; get = lambda n: z[f"{key}/{n}"]
                p0 = get("cube_p")[0].astype(float); R0 = wxyz(get("cube_q")[0]); tp0 = get("tcp_p")[0].astype(float); Rt0 = wxyz(get("tcp_q")[0]); tok0 = get("tokens")[0]; tokL = get("tokens")[-1]
                ie = min(int(ef["ticks"]), len(get("cube_p")) - 1); R1, p1 = wxyz(g["q1"]), np.asarray(g["p1"], float); R2, p2 = wxyz(g["q2"]), np.asarray(g["p2"], float)
                tpe, Rte = get("tcp_p")[ie].astype(float), wxyz(get("tcp_q")[ie]); tps, Rts = get("tcp_p")[-1].astype(float), wxyz(get("tcp_q")[-1])
                boxes = e.get("fixtures") or []; b = boxes[0] if boxes else None
                fxv = np.concatenate([np.asarray(b["center"], float) - p0, np.asarray(b["half"], float), [np.sin(b["yaw"]), np.cos(b["yaw"]), 1.0]]) if b else np.zeros(9)
                src = r["source"]; src1 = np.eye(len(SOURCES))[SOURCES.index(src)] if src in SOURCES else np.zeros(len(SOURCES))
                pre = np.concatenate([np.asarray(g["pre_p"], float) - p0, wxyz(g["pre_q"]).as_matrix().ravel()]) if g.get("pre_p") is not None else np.zeros(12)
                x = np.concatenate([R0.as_matrix().ravel(), [p0[2]], get("cube_v")[0], get("cube_w")[0], tp0 - p0, Rt0.as_matrix().ravel(), get("tool_p")[0] - p0, wxyz(get("tool_q")[0]).as_matrix().ravel(),
                                    get("qpos")[0], tok0.ravel(), get("T_GT")[0], fxv, src1, theta_vec(th), pre])
                y = np.concatenate([rv(R0, R1), p1 - p0, rv(R0, R2), p2 - p0, tpe - tp0, rv(Rt0, Rte), tps - tp0, rv(Rt0, Rts), [np.log1p(ef["ticks"]), np.log1p(ef["settle_ticks"]), ef["tilt_peak"] / 90.0]])
                fl = np.array([ef["contact"] > 0, bool(ef["env"]), bool(ef["rest"]), bool(r.get("face_change", False))], float)
                rs = REASONS.index("none") if r.get("reason") in (None, "None") else (1 if r["reason"] == "cube_lost" else 2)
                root = int(roots[i]); split = "ctx_holdout" if ctx in hold else ("val" if h16(f"{ctx}|{root}") % 5 == 0 else "train")
                n0 = phi(r["node_src"]["cell"], tok0[I_ROBOT, 0] > 0.5, tok0[I_STEP, 0] > 0.5, True); n1 = phi(r["node_dst"]["cell"], tokL[I_ROBOT, 0] > 0.5, tokL[I_STEP, 0] > 0.5, bool(ef["rest"]))
                gp = gprim[arm]; gp["nodes"][n0] += 1; gp["nodes"][n1] += 1; gp["edges"][(n0, src, n1)] += 1
                if fl[3] > 0: gp["face_edges"][(n0, src, n1)] += 1
                a8 = np.zeros((8, 7), np.float32); aa = get("action")[:8]; a8[:len(aa)] = aa; A8.append(a8.ravel())
                X.append(x.astype(np.float32)); Y.append(y.astype(np.float32)); FL.append(fl); RS.append(rs)
                META.append(dict(arm=arm, ctx=ctx, scene=sc, root=root, decision=int(r["decision"]), group=f"{arm}/{ctx}/{sc}/{r['decision']}", src=src, kind=r["kind"], split=split, oid=oid, tid=tid, dir=str(d), file=fn, key=int(key), i_end=ie,
                                 n_ticks=int(e["n_ticks"]), phi0=n0, phi1=n1, fixture=fx or "none", height=float(e.get("height_m", 0.0)), reset_from=r.get("reset_from"), ang_settled=float(ef["ang_settled"]), q0=g["q0"], p0=g["p0"], q2=g["q2"], p2=g["p2"]))
            print(arm, ctx, len(META), flush=True)
    X, Y, FL, RS = map(np.asarray, (X, Y, FL, RS)); tmp = OUT / "seg37.tmp.npz"
    np.savez_compressed(tmp, X=X, Y=Y, FL=FL, RS=RS, A8=np.asarray(A8, np.float32), oid=np.array([m["oid"] for m in META]), tid=np.array([m["tid"] for m in META])); os.replace(tmp, OUT / "seg37.npz")
    stats = {a: dict(ticks=g["ticks"], segments=sum(g["nodes"].values()) // 2, nodes=len(g["nodes"]), edges=len(g["edges"]), face_edges=len(g["face_edges"]), face_segments=sum(g["face_edges"].values()),
                     edges_per_kticks=round(1000 * len(g["edges"]) / max(g["ticks"], 1), 3), singleton_edges=sum(1 for v in g["edges"].values() if v == 1),
                     top_edges=[("|".join(k), v) for k, v in g["edges"].most_common(8)]) for a, g in gprim.items()}
    counts = dict(n=len(META), by_arm=Counter(m["arm"] for m in META), by_split=Counter(m["split"] for m in META), by_src=Counter(m["src"] for m in META), face=int(FL[:, 3].sum()), reasons=Counter(int(r) for r in RS),
                  hold_ctx=hold, x_dim=int(X.shape[1]), y_dim=int(Y.shape[1]), oids=oids, tids=tids)
    J = dict(generated=time.strftime("%Y-%m-%d %H:%M CET"), executor_version="play31-openloop", counts=counts, gprim=stats, meta=META)
    tmpj = OUT / "seg37.tmp.json"; json.dump(J, open(tmpj, "w")); os.replace(tmpj, OUT / "seg37.json"); print(json.dumps(dict(counts=counts, gprim={a: {k: v for k, v in s.items() if k != "top_edges"} for a, s in stats.items()}), default=str, indent=0))


if __name__ == "__main__":
    main()
