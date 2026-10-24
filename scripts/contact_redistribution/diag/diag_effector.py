"""Diagnostic: roll out random plans for one effector and tabulate the failure flags (CPU pool)."""
import sys, numpy as np
from bdex.contact_redistribution.sim_pool import PoolSim
from bdex.contact_redistribution import planner as PL
from bdex.contact_redistribution.schemas import ContactGraph


def main():
    eff = sys.argv[1]; cub = sys.argv[2] if len(sys.argv) > 2 else "cuboid_01"
    n = 48
    sim = PoolSim(dict(cuboid=cub, effector=eff, wall="wall"), n, 16)
    pc = PL.PlannerConfig(method="goal_only", pop=n, seed=1)
    g = ContactGraph("x", ["jaw_pad", "table", "wall"], {})
    pl = PL.CEMPlanner(sim, None, None, pc, g)
    P = pl.sample(*pl.init_distribution(), n)
    m, _ = pl.rollout(P)
    keys = ["success", "fail", "fell", "tool_dropped", "unsafe_impulse", "physics_violation", "in_region"]
    print(eff, {k: round(float(m[k].mean()), 2) for k in keys})
    print("contact in phase (any):", float((m["contact"].max(1) > 0).mean()), " wall in phase:", float((m["wall"].max(1) > 0).mean()))
    print("yaw_err mean %.1f  yaw_progress mean %.2f  max_f_robot mean %.1f max %.1f  d_xy mean %.3f tilt %.1f" % (m["yaw_err_deg"].mean(), m["yaw_progress"].mean(), m["max_f_robot"].mean(), m["max_f_robot"].max(), m["d_xy"].mean(), m["tilt_deg"].mean()))
    print("dyaw per phase (deg) mean abs:", np.degrees(np.abs(m["dyaw"])).mean(0))
    sim.close()


if __name__ == "__main__":
    main()
