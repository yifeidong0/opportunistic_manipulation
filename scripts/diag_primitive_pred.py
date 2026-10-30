"""Phase 2.1 diagnostic: for one effector and start state, propose whole primitives (H=30) and compare the world model's open-loop
prediction (kinematic / projected TCP) with the real simulator rolling out the same action sequences. Prints per-candidate rotation
magnitude and whether a flip (down-face change) is predicted / happens.  python scripts/diag_primitive_pred.py <wm_dir> <effector> [near_step 0|1]"""
import sys, json, numpy as np, torch
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import wxyz_to_R, R_to_wxyz, load_config
from opportunistic_play.contacts.extract import aggregate_pairs, label_modes
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.effectors import EffectorGeometry
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.models.ensemble_world_model import EnsembleWorldModel
from opportunistic_play.models.features import state_from_measure
from opportunistic_play.play.candidate_generator import CandidateGenerator
from opportunistic_play.play.collector import rest_quats
from opportunistic_play.planning.cem_mpc import SimOracleModel

wm_dir, eff = sys.argv[1], sys.argv[2]; near = len(sys.argv) > 3 and sys.argv[3] == "1"
cfg = load_config("src/opportunistic_play/configs/phase21_step.yaml")
env = make_env(eff, step=True, render=False, step_spec=cfg["step_spec"], fixtures=None); u = env.unwrapped; obj = u.obj; g = EffectorGeometry(eff)
wm = EnsembleWorldModel.load(wm_dir); ei = wm.effector_ids.index(eff)
rng = np.random.default_rng(0); gen = CandidateGenerator(g, obj, horizon=30, step=None, rng=rng)
q0 = list(rest_quats(obj).values())[0]; p0 = np.array([-0.10, 0.045 if near else 0.0, 0.03])
u.set_start(p0, q0, 0.0); env.reset(seed=5); gen.step = u.step_geometry()
m = u.measure(); agg = aggregate_pairs(m); modes, _ = label_modes(None, agg, m["w"], DT)
cands = []
for fam, n in (("press_drag", 10), ("step_climb", 6), ("approach", 6), ("sweep", 4)):
    k = 0
    while len([c for c in cands if c["family"] == fam]) < n and k < 60:
        k += 1; c = getattr(gen, fam)(m) if fam != "approach" else gen.approach(m, None)
        if c is not None: cands.append(c)
from opportunistic_play.planning.skill_mpc import SkillMPC
from opportunistic_play.envs.robot_controller import waypoint_actions
gen.H = 50; full = np.stack([waypoint_actions(m["tcp_p"], wxyz_to_R(m["tcp_q"]), c["wps"], 50, c["jaw"]) for c in cands]).astype(np.float32)
A = np.stack([c["actions"] for c in cands]).astype(np.float32)
if g.fixed_aperture is not None: A[..., 6] = 0; full[..., 6] = 0
st = state_from_measure(m, agg, modes, g, u.step_geometry(), ei)
R0 = wxyz_to_R(m["q"]); d0 = obj.pose_bin(R0)[0]
sk = SkillMPC(wm, g, gen, None, obj, u.step_geometry(), mode="model")
K = len(cands); core = np.zeros_like(A); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32)
for i, c in enumerate(cands):
    nn = int(c["meta"].get("n_nav", 0)); p0, Rr = (c["wps"][nn][0], c["wps"][nn][1]) if nn > 0 else (m["tcp_p"], wxyz_to_R(m["tcp_q"]))
    core[i] = waypoint_actions(p0, Rr, c["wps"][nn:], 30, c["jaw"]); tp0[i] = p0; tR0[i] = Rr.as_matrix()
out = {}
for mode in ("kinematic", "projected"):
    wm.tcp_mode = mode; out[mode] = sk._rollout_core(st, core, tp0, tR0)
oracle = SimOracleModel(env, obj); ro_true = oracle.rollout(st, full)
def rot(Rm): return np.degrees((R0.inv() * R.from_matrix(Rm)).magnitude())
print(f"{'family':11s} {'exp':6s} | true rot  flip | kin rot flip dis | proj rot flip dis | members-proj flips")
for i, c in enumerate(cands):
    t = rot(ro_true["cube_R"][i, -1]); ft = obj.pose_bin(ro_true["cube_R"][i, -1])[0] != d0
    k = rot(out["kinematic"]["cube_R"][i, -1]); fk = obj.pose_bin(out["kinematic"]["cube_R"][i, -1])[0] != d0
    p = rot(out["projected"]["cube_R"][i, -1]); fp = obj.pose_bin(out["projected"]["cube_R"][i, -1])[0] != d0
    mf = sum(obj.pose_bin(out["projected"]["cube_R_members"][mi, i, -1])[0] != d0 for mi in range(wm.n_members))
    print(f"{c['family']:11s} {c['expected']['kind']:6s} | {t:6.0f} {int(ft):5d} | {k:5.0f} {int(fk):4d} {out['kinematic']['disagreement'][i].mean():.3f} | {p:5.0f} {int(fp):4d} {out['projected']['disagreement'][i].mean():.3f} | {mf}/{wm.n_members}")
env.close()
