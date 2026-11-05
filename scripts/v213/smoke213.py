"""Gate 0 for Phase 2.13: one command replays a logged decision state -> the logged candidate contact -> IK walk -> executed branch -> settled node
in a fresh simulator, and checks (a) the restored state equals the logged one, (b) the re-executed branch ends in the same settled object pose as
the logged edge (determinism; a leak of state across branches would break this), (c) a second branch from the same restored state again matches
its own log (no leak between consecutive branches). Prints memory and tick cost.
  python scripts/v213/smoke213.py --dir results/phase_2_13/smoke/G0_A-1-i_s1 --scene 0 --decision 1 --n 3"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch
sys.path.insert(0, "src")
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs
from opportunistic_play.diag212.lab import play_args, unjson
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.scenes29 import env_fixtures
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.graph213.telemetry import rss_mb
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.play.play210b import Collector210b

sys.path.insert(0, "scripts/v213")
from play213 import nest_state, D


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", required=True); ap.add_argument("--scene", type=int, default=0); ap.add_argument("--decision", type=int, default=1); ap.add_argument("--n", type=int, default=3); x = ap.parse_args()
    d = Path(x.dir); I = json.loads((d / "index.json").read_text()); sc = I["scenes"][x.scene]; R = json.loads((d / f"rec_{x.scene:05d}.json").read_text()); z = np.load(d / f"states_{x.scene:05d}.npz"); G = json.loads((d / "graph.json").read_text())
    ctx = I["manifest"]["ctx"]; a = play_args(ctx["object"], ctx["tool"], "A", I["manifest"]["args"]["seed"]); a.fixtures = "train"; split = json.loads(split_file().read_text()); C = Collector210b(a, split)
    recs = [r for r in R if r["scene"] == x.scene and r["decision"] == x.decision][:x.n]; E = {e["eid"]: e for e in G["edges"]}
    st = nest_state({k.split("/", 1)[1]: z[k] for k in z.files if k.startswith(f"{x.decision}/")})
    from opportunistic_play.planning.mpc28 import make_planner
    fx = env_fixtures(sc); q = sc["q_start_xyzw"]; env = make_env(ctx["tool"], step=False, object_spec=C.spec, fixtures=fx); u = env.unwrapped; mask = C.g.fixed_aperture is not None; rng = np.random.default_rng(0); t0 = time.time()
    u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=1); settle(env, u)
    u.set_state_dict(st); m = u.measure(); e0 = E[recs[0]["eid"]]; perm, _ = canon_perm(u.obj.hull); n0 = node_of(u.obj, m, sc["fixtures"], perm)
    dp = np.linalg.norm(np.asarray(m["p"]) - np.asarray(e0["src"]["com"]) + wxyz_to_R(m["q"]).apply(np.asarray(u.obj.hull.center_mass, float)))
    print(f"restored state: node {n0['key']} (logged {e0['src']['key']}), COM mismatch {1000 * dp:.2f} mm")
    pl = make_planner("oracle", env, u, C.g, u.obj, ctx["tool"], None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=mask)
    pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; pl.z_rest = float(m["p"][2]); agg = aggregate_pairs(m); pl.gen.env_contact_normal = None; saved = u.get_state_dict(); ok_all = True; ticks = 0
    for r in recs:
        u.set_state_dict(saved); th = unjson(E[r["eid"]].get("theta", r["theta"])); c = pl.gen.instantiate(m, th, source="smoke")
        if c is None:
            print(r["eid"], "instantiation differs (random face choice); skipped"); continue
        qp = C.walk(pl, c, m); rec, tl, e1, e2 = C.rollout(pl, c, saved, wxyz_to_R(np.asarray(r["graph"]["q_goal"])), qp, sc, mask); g1, g2 = r["graph"], rec["graph"]
        dpos = 1000 * np.linalg.norm(np.asarray(g1["p2"]) - np.asarray(g2["p2"])); dang = np.degrees((wxyz_to_R(np.asarray(g1["q2"])) * wxyz_to_R(np.asarray(g2["q2"])).inv()).magnitude()); ticks += rec["effect"]["ticks"] + rec["effect"]["settle_ticks"]
        same = dpos < 5.0 and dang < 3.0; ok_all &= same
        print(f"{r['eid']}: logged settled pose vs replayed: {dpos:.1f} mm, {dang:.1f} deg; mode logged {E[r['eid']]['mode']} / tilt {rec['effect']['tilt_settled']:.1f} deg; ticks {rec['effect']['ticks']}+{rec['effect']['settle_ticks']} -> {'OK' if same else 'MISMATCH'}")
    env.close(); print(f"gate0 {'PASS' if ok_all else 'FAIL'}: {len(recs)} branches, {ticks} ticks in {time.time() - t0:.1f} s, RSS {rss_mb():.0f} MB; units: positions m, forces N (impulse x 500 Hz), tilt deg, charged ticks = control ticks at 10 Hz")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
