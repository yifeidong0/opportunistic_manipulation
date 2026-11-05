"""Phase 2.13 post-hoc oracle probe (privileged, diagnostic only; never used by any policy): at saved decision states of finished play sessions,
sample 100 candidate contacts with the play sampler, execute every instantiable + IK-feasible one from the identical restored state, and record
whether any branch tips the object with tool contact (oracle_available_tip), how many, and how many used the fixture. Gives P(tip candidate exists |
state reached) for the states each arm actually visited. Selection rule (DESIGN_213.json metrics.oracle): per (arm, seed, context) the decision
states sorted by geometric tipping ease, split in terciles, the first and the middle state of each tercile (6 per session); checkpointed every 20
branches and resumable; the probe's simulator ticks are reported separately and never charged to an arm.
  python scripts/v213/probe213.py --arm G0 --seed 1 --ctx A-1-i [--n 100]"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v213")
from opportunistic_play.bench210b.atlas210b import mode_of
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.diag212.lab import atomic, play_args
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.scenes29 import env_fixtures
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.play.play210b import Collector210b
from play213 import D, nest_state

ROOT = Path("results/phase_2_13/play"); OUT = Path("results/phase_2_13/probe")


def select_states(I):
    dec = [(i, p["decision"], p["node"]["tip_ease"], p["node"]["key"]) for i, sc in enumerate(I["scenes"]) for p in sc.get("path", [])]
    dec = [x for x in dec if (ROOT_D / f"states_{x[0]:05d}.npz").exists()]
    if not dec:
        return []
    dec.sort(key=lambda x: (x[2], x[0], x[1])); n = len(dec); out = []
    for t in range(3):
        grp = dec[t * n // 3:(t + 1) * n // 3] or dec[-1:]
        for j in sorted({0, len(grp) // 2}):
            out.append(dict(scene=grp[j][0], decision=grp[j][1], ease=grp[j][2], key=grp[j][3], tercile=t))
    return out


def main():
    global ROOT_D
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--ctx", required=True); ap.add_argument("--n", type=int, default=100); x = ap.parse_args()
    ROOT_D = ROOT / x.arm / f"s{x.seed}" / x.ctx; I = json.loads((ROOT_D / "index.json").read_text()); assert I.get("status") == "COMPLETE", "probe only finished sessions"
    ctx = D["contexts"][x.ctx]; out = OUT / x.arm / f"s{x.seed}" / x.ctx; out.mkdir(parents=True, exist_ok=True); sel = select_states(I); split = json.loads(split_file().read_text())
    a = play_args(ctx["object"], ctx["tool"], "A", x.seed); a.fixtures = "train"; C = Collector210b(a, split); mask = C.g.fixed_aperture is not None
    from opportunistic_play.planning.mpc28 import make_planner
    for st in sel:
        f = out / f"{st['scene']:05d}_{st['decision']}.json"; rec = json.loads(f.read_text()) if f.exists() else dict(state=st, arm=x.arm, seed=x.seed, ctx=x.ctx, n=x.n, branches=[], complete=False, ticks=0)
        if rec["complete"]:
            continue
        sc = I["scenes"][st["scene"]]; z = np.load(ROOT_D / f"states_{st['scene']:05d}.npz"); sd = nest_state({k.split("/", 1)[1]: z[k] for k in z.files if k.startswith(f"{st['decision']}/")})
        fx = env_fixtures(sc); q = sc["q_start_xyzw"]; env = make_env(ctx["tool"], step=False, object_spec=C.spec, fixtures=fx); u = env.unwrapped; t0 = time.time()
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=1); settle(env, u); u.set_state_dict(sd); m = u.measure(); perm, _ = canon_perm(u.obj.hull); node = node_of(u.obj, m, sc["fixtures"], perm)
            rec["node_restored"] = node["key"]; rng = np.random.default_rng(int(sc["seed"]) + 1000 * st["decision"] + 7)
            pl = make_planner("oracle", env, u, C.g, u.obj, ctx["tool"], None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=mask)
            pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; pl.z_rest = float(m["p"][2]); agg = aggregate_pairs(m); pl.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
            saved = u.get_state_dict(); Rc = wxyz_to_R(m["q"]); R_goal = C.intention(rng, Rc); th_all = [pl.gen.sample_theta(m, rng) for _ in range(x.n)]
            for j in range(len(rec["branches"]), x.n):
                u.set_state_dict(saved); c = pl.gen.instantiate(m, th_all[j], source="probe"); b = dict(j=j, stage="instantiate")
                if c is not None:
                    qp = C.walk(pl, c, m); b["stage"] = "ik"
                    if qp is not None:
                        r, tl, e1, e2 = C.rollout(pl, c, saved, R_goal, qp, sc, mask); e = r["effect"]; contact = e["contact"] > 0
                        b.update(stage="executed", contact=bool(contact), mode=(mode_of(r["graph"], e) if contact else "no contact"), tip_onset=bool(e["tilt_peak"] >= 25), face_change=bool(e["tilt_settled"] >= 25), env=bool(e["env"]), tilt_settled=round(float(e["tilt_settled"]), 1), force=round(float(e["force"]), 1), ticks=int(e["ticks"] + e.get("settle_ticks", 0)), family=c["meta"].get("source"))
                        rec["ticks"] += b["ticks"]
                rec["branches"].append(b)
                if (j + 1) % 20 == 0:
                    atomic(f, rec)
            ex = [b for b in rec["branches"] if b["stage"] == "executed"]
            rec.update(complete=True, executed=len(ex), tips=sum(b["face_change"] and b["contact"] for b in ex), fixture_tips=sum(b["face_change"] and b["contact"] and b["env"] for b in ex), onsets=sum(b["tip_onset"] for b in ex), oracle_available_tip=any(b["face_change"] and b["contact"] for b in ex), wall=round(time.time() - t0, 1)); atomic(f, rec)
            print(f"[probe {x.arm} s{x.seed} {x.ctx}] scene {st['scene']} dec {st['decision']} ease {st['ease']} node {node['key']}: executed {len(ex)}/{x.n}, tips {rec['tips']}, fixture tips {rec['fixture_tips']}, {rec['ticks']} ticks, {rec['wall']} s", flush=True)
        finally:
            env.close()


if __name__ == "__main__":
    main()
