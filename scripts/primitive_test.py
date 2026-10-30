"""Closed-loop unit test of one primitive family (Phase 2.1): from starts near the fixture, execute the primitive as an intention with the
same rules as play / skill-MPC and count flips, step contacts and stalls.  python scripts/primitive_test.py <effector> <family> [n=8] [video 0|1]"""
import sys, json, numpy as np, torch
from opportunistic_play.common import load_config, wxyz_to_R, dump_json
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes, PAIR_IDX
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT, SafetyMonitor, robot_force
from opportunistic_play.play.candidate_generator import CandidateGenerator
from opportunistic_play.play.collector import rest_quats
from opportunistic_play.planning import skill_mpc
from scipy.spatial.transform import Rotation as R

eff, fam = sys.argv[1], sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 8; video = len(sys.argv) > 4 and sys.argv[4] == "1"
cfg = load_config("src/opportunistic_play/configs/phase21_step.yaml")
env = make_env(eff, step=True, render=video, step_spec=cfg["step_spec"]); u = env.unwrapped; obj = u.obj; g = EffectorGeometry(eff)
rng = np.random.default_rng(1); gen = CandidateGenerator(g, obj, horizon=30, step=None, rng=rng)
skill_mpc.FAMILY_PROBS_MPC = {fam: 1.0}
pl = skill_mpc.SkillMPC(None, g, gen, None, obj, u.step_geometry(), cfg=dict(done_deg=-1.0, candidates=6), rng=rng, mask_jaw=g.fixed_aperture is not None, mode="random", record=True)
rq = list(rest_quats(obj).values()); rows = []; frames = []
for i in range(n):
    q0 = R.from_euler("z", rng.uniform(-30, 30), degrees=True) * wxyz_to_R(rq[i % len(rq)])
    p0 = np.array([-0.10 + rng.uniform(-0.03, 0.03), rng.uniform(0.0, 0.045), 0.03])
    from opportunistic_play.common import R_to_wxyz
    u.set_start(p0, R_to_wxyz(q0), 0.0); env.reset(seed=100 + i); gen.step = u.step_geometry(); pl.reset(); safety = SafetyMonitor(); safety.reset()
    m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT); prev = agg
    d0 = obj.pose_bin(wxyz_to_R(m["q"]))[0]; step_ticks = 0; t = 0; reason = None; zmax = 0; tilt_max = 0; fams = []; fmax = 0.0
    while t < 90:
        acts, info = pl.plan(m, agg, modes, R.identity(), 0); fams.append(info.get("family"))
        for a in acts:
            env.step(torch.as_tensor(np.asarray(a, np.float32))[None]); t += 1
            m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(prev, agg, m["w"], DT); prev = agg
            step_ticks += int(agg["active"][PAIR_IDX["step"]]); fmax = max(fmax, robot_force(m)); zmax = max(zmax, m["p"][2]); Rm = wxyz_to_R(m["q"]).as_matrix(); tilt_max = max(tilt_max, np.degrees(np.arccos(min(1, abs(Rm[2]).max()))))
            if video and t % 2 == 0:
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); frames.append(np.asarray(im)[..., :3].copy())
            reason = safety.check(m)
            if reason: break
        if reason or (pl.intent is None and pl.n_decisions >= 2): break
    d1 = obj.pose_bin(wxyz_to_R(m["q"]))
    ends = [d.get("end") for d in pl.trace]
    rows.append(dict(start=i, flip=bool(d1[0] != d0), tilt_final=int(d1[2]), step_ticks=step_ticks, ticks=t, zmax=round(float(zmax), 3), tilt_max=round(float(tilt_max)), fmax=round(float(fmax), 1), ends=ends, reason=reason, metas=[d["chosen"] for d in pl.trace][:1]))
    print(json.dumps(rows[-1]), flush=True)
print("FLIPS", sum(r["flip"] for r in rows), "/", n, "mean step ticks", np.mean([r["step_ticks"] for r in rows]))
if frames:
    import imageio; from pathlib import Path
    Path("results/oplay21/diag").mkdir(parents=True, exist_ok=True); imageio.mimwrite(f"results/oplay21/diag/prim_{fam}_{eff.replace(':', '_')}.mp4", frames, fps=5, codec="libx264", quality=7)
dump_json(rows, f"results/oplay21/diag/prim_{fam}_{eff.replace(':', '_')}.json")
env.close()
