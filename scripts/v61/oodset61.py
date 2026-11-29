"""Phase 6.1 OOD transition set for offline prediction-error evaluation (user request 2026-11-29 17:45): the collection teacher (same settings as
collect61 TEACH, v3, every candidate simulated and recorded) on the test cells that never appear in training -- unseen tool-object combinations
(14), OOD tools (16), OOD objects (16) and held-out physics (6 cells, --phys heldout) -- 4 roots per cell (roots 920000 + 10 * cell index + k,
tasks in turn; held-out physics: reorient / reposition only). One root per job; finished roots are skipped (resumable).
  python scripts/v61/oodset61.py --units 4 --collect 21 --restore 25   -> results/phase_6_1/oodeval/{rec,br}/<cell>/..."""
import argparse, json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v61")
import check61 as K
import collect61 as CO

OUT = Path("results/phase_6_1/oodeval"); TASKS = ("reorient", "reposition", "repose")


def jobs(n_roots=4):
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["test"]; J = []; ci = 0
    for suite in ("unseen_combination", "ood_tool", "ood_object", "heldout_physics"):
        for e in C[suite]:
            tasks = TASKS[:2] if suite == "heldout_physics" else TASKS
            for k in range(n_roots):
                J.append(dict(suite=suite, cell=e["cell"], system=e["system"], grasp=e["grasp"], phys="heldout" if suite == "heldout_physics" else "train", task=tasks[k % len(tasks)], root=920000 + 10 * ci + k))
            ci += 1
    return J


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--units", type=int, default=4); ap.add_argument("--collect", type=int, default=21); ap.add_argument("--restore", type=int, default=25); ap.add_argument("--roots-per-cell", type=int, default=4); a = ap.parse_args()
    J = jobs(a.roots_per_cell); pend = list(J); live = {}; K.set_workers(a.collect)
    done = lambda e: (OUT / "rec" / e["cell"] / e["task"] / "T61" / f"root_{e['root']:03d}.json").exists()
    try:
        while pend or live:
            for u in [u for u in live if not K.unit_active(u)]:
                live.pop(u)
            while pend and len(live) < a.units:
                e = pend.pop(0); u = f"p61_ood_{e['cell']}_{e['root']}".replace(".", "")
                if done(e) or K.unit_active(u):
                    continue
                cmd = ["bash", "scripts/v61/q61.sh", "--cell", e["cell"], "--source", "teacher", "--phys", e["phys"], "--splits", json.dumps(dict(suite=e["suite"])), "--task", e["task"], "--roots", str(e["root"]),
                       "--system", e["system"], "--assets", K.ASSETS, "--grasp", e["grasp"], "--max-decisions", str(CO.MAX_DEC)] + CO.TEACH.split() + \
                      ["--out", str(OUT / "rec" / e["cell"]), "--branch-out", str(OUT / "br" / e["cell"] / e["task"] / f"r{e['root']}")]
                subprocess.run(["bash", "scripts/guard/launch.sh", u, "3G", "--env", "opman", "--"] + cmd); live[u] = e; time.sleep(3)
            K.log("oodset done", sum(done(e) for e in J), "/", len(J), "live", len(live), "pending", len(pend)); time.sleep(60)
    finally:
        K.set_workers(a.restore)
    print("OODSET_DONE", flush=True)


if __name__ == "__main__":
    main()
