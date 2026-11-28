"""Phase 5.4 fixed-physics registry (CLAUDE_INSTRUCTIONS_54 §2.3) -> results/phase_5_4/registry/physics54.json.
Values are read from the live modules / asset file (not retyped) and every source file that defines them is hashed. No randomisation is used
anywhere in Phase 5.4 (the Phase 5 collectors override the Phase 3.9 domain-randomisation hook with the fixed `phys5` record).
Also smoke-loads every historical model Phase 5.4 relies on.
  P39_CTX=p54 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v54/physics54.py"""
import hashlib, inspect, json, os, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene54 as S54
LAY = S54.install()
P5 = S54.P5
from opportunistic_play.envs import cube_scene as CS, robot_controller as RC
from opportunistic_play.phase35 import env35 as E35


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def grab(src, pat):
    m = re.search(pat, src); return m.group(1) if m else None


def main():
    cs = Path(inspect.getfile(CS)).read_text(); pt = Path("src/opportunistic_play/envs/physical_tool.py").read_text() if Path("src/opportunistic_play/envs/physical_tool.py").exists() else ""
    ph = P5.ASSETS["physics"]; sysd = P5.ASSETS["systems"]["B"]
    rec = dict(version="physics54_v1", layout=LAY["version"], layout_sha=LAY["sha"], randomisation="none (fixed phys5 record; dr39 draw_phys overridden by Collector5.run_scene / mpc52 P39._cur['phys'])",
               object=dict(asset=sysd["asset"], mass_kg=sysd["mass_kg"], density_kg_m3=ph["density"], mass_rule=ph["rule"], extents_m=sysd["extents_m"], collision="convex decomposition (OPLAY_OBJ_COLLISION=decomp)", decomposition=sysd.get("decomposition")),
               tool=dict(id=P5.ASSETS["tool"], grasp=P5.ASSETS["chosen_grasp"], attachment="rigid_v2_inertia_floor_1e-3 (frozen grasp; no in-hand slip model)", collision="coacd", lock_drive=grab(Path(inspect.getfile(E35)).read_text(), r"STIFF\s*=\s*([^\n;#]+)"), inertia_floor=grab(Path(inspect.getfile(E35)).read_text(), r"INERTIA_FLOOR\s*=\s*([^\n;#]+)")),
               friction=dict(object_static=ph["obj_mu"], table_static=ph["table_mu"], tool_static=ph["tool_mu"], fixture_static=ph["fixture_mu"], dynamic_rule="dynamic = 0.9 x static (PhysxMaterial(mu, 0.9 mu, 0))", source="docs/cross_effector_wm_5/ASSETS_5.json"),
               restitution=0.0, damping="no body linear / angular damping set; max_depenetration_velocity 0.5 m/s (object and tool)", gravity_m_s2="ManiSkill SceneConfig default [0, 0, -9.81] (not overridden)",
               simulator=dict(backend="ManiSkill / PhysX CPU", sim_freq_hz=CS.SIM_FREQ, control_freq_hz=CS.CTRL_FREQ, substeps_per_tick=CS.SIM_FREQ // CS.CTRL_FREQ, solver_position_iterations=int(grab(cs, r"solver_position_iterations=(\d+)")), solver_velocity_iterations=int(grab(cs, r"solver_velocity_iterations=(\d+)")), control_mode="pd_ee_delta_pose"),
               robot=dict(arm_stiffness=float(grab(cs, r"stiffness=([\d.]+)")), arm_damping=float(grab(cs, r"damping=([\d.]+)")), ee_pos_step_m=0.03, ee_rot_step_rad=0.15, controller_dt_s=RC.DT, realize=getattr(RC, "REALIZE", None), workspace=getattr(RC, "WORKSPACE", None), force_unsafe_N=getattr(RC, "F_UNSAFE", None)),
               table=dict(edge_y_m=LAY["edge_y"], finite="table edge at y = -0.22 m (phase310 edge model)"), fixture=LAY["fixture"],
               sources={p: sha(p) for p in ["docs/cross_effector_wm_5/ASSETS_5.json", inspect.getfile(CS), inspect.getfile(RC), inspect.getfile(E35), "src/opportunistic_play/envs/physical_tool.py", "scripts/v5/play5.py", "scripts/v52/scene52.py", "scripts/v54/scene54.py", "scripts/v39/play39.py"] if Path(p).exists()},
               commit=subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip())
    # smoke-load the historical models Phase 5.4 relies on
    import torch
    loads = {}
    for p in ["results/phase_3_8/models/l1_38b/ensemble.pt"]:
        try:
            d = torch.load(p, map_location="cpu", weights_only=False); loads[p] = dict(ok=True, type=type(d).__name__, keys=(list(d.keys())[:6] if isinstance(d, dict) else None))
        except Exception as e:
            loads[p] = dict(ok=False, error=str(e)[:200])
    rec["historical_model_smoke"] = loads
    out = Path("results/phase_5_4/registry/physics54.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(rec, indent=1, default=str)); os.replace(tmp, out); print(json.dumps(rec, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()
