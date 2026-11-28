"""Phase 6.1 privileged ceiling on the periodic test route: the same 94 trials as scripts/v61/check61.py (same cells, tasks, roots, physics
mode, goal rule), planned with the SIMULATOR instead of a learned model (--arm sim --rank-all: every candidate simulated, best executed),
Ours 5.6 controller and budgets otherwise identical. Tag S61, output results/phase_6_1/checks/<tag>/... and a row in checks.md.
  python scripts/v61/simroute61.py --tag SIM_L100 --units 6"""
import argparse, json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v61")
import check61 as C

CTL_SIM = "--arm sim --rank-all --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --sel-cost hinge --pool-mult 2"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default="SIM_L100"); ap.add_argument("--units", type=int, default=6); a = ap.parse_args()
    T = C.trials(); out = C.CK / a.tag; pend = list(T); live = {}; started = time.strftime("%Y-%m-%d %H:%M:%S")
    while pend or live:
        for u in [u for u in live if not C.unit_active(u)]:
            live.pop(u)
        while pend and len(live) < a.units:
            e = pend.pop(0); u = f"p61_s_{a.tag}_{e['suite'][:4]}_{e['cell']}_{dict(reorient='reori', reposition='repos', repose='rpose')[e['task']]}_{e['root']}".replace(".", "")
            f = out / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
            if f.exists() or C.unit_active(u):
                continue
            cmd = ["bash", "scripts/v61/q61.sh", "--cell", e["cell"], "--source", "teacher", "--phys", e["phys"], "--splits", json.dumps(dict(suite=e["suite"])), "--task", e["task"], "--roots", str(e["root"]),
                   "--system", e["system"], "--assets", C.ASSETS, "--grasp", e["grasp"]] + CTL_SIM.split() + ["--tag", "W61", "--log", "--out", str(out / e["suite"] / e["cell"])]
            subprocess.run(["bash", "scripts/guard/launch.sh", u, "4G", "--env", "opman", "--"] + cmd); live[u] = e; time.sleep(3)
        time.sleep(20)
    C.summarize(a.tag, T, started + " (privileged simulator planner)")


if __name__ == "__main__":
    main()
