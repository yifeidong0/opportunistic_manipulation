"""Ablation job files on the dev suite (training objects only): python scripts/p28_ablation.py <pom dir> [tag]. Same 6 objects x 2 tools x 2 starts x 3 goals (72 trials) for every row."""
import json, subprocess, sys
pom = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else "f"; o = dict(candidates=24, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, mem=True, rising=True)
R = {  # name: (policy, planner, extra flags)
    "b0_27_cube": ("legacy", {}, "--checkpoint results/oplay25/wm/w40 --library results/oplay28/lib/l40_paths.txt --mem 4G"),
    "b1_27_retrained": ("legacy", {}, "--checkpoint results/oplay28/wm/wobj28 --library results/oplay28/lib/w12_paths.txt --mem 5G"),
    "a_wm_old_proposals": ("hyb", dict(candidates=24, frac_arc=0.0, frac_chain=0.25, frac_direct=0.4), "--checkpoint results/oplay28/wm/s1 --library results/oplay28/lib/l2.npz"),
    "c_retrieval_only": ("lib", dict(candidates=24, frac_arc=0.0, frac_chain=0.25, frac_direct=0.4), "--library results/oplay28/lib/l2.npz"),
    "d_wm_new_proposals": ("hyb", dict(o, mem=False), "--checkpoint results/oplay28/wm/s1"),
    "e_random_rank": ("random", dict(o, mem=False), ""),
    "o_ours": ("pom", o, f"--pom {pom}"),
    "o_no_memory": ("pom", dict(o, mem=False), f"--pom {pom}"),
    "o_no_rising": ("pom", dict(o, rising=False), f"--pom {pom}"),
    "o_no_arcs": ("pom", dict(o, frac_arc=0.0), f"--pom {pom}"),
    "s_oracle": ("oracle", dict(o, candidates=12), ""),
}
L = []
for k, (pol, pl, fl) in R.items():
    subprocess.check_call(f"python scripts/p28_dev.py {tag}_{k} {pol} '{json.dumps(pl)}' --starts 0 1 --tools ycb:013_apple ycb:030_fork {fl}", shell=True); L += open(f"jobs/p28_dev_{tag}_{k}.txt").read().splitlines()
open(f"jobs/p28_ablation_{tag}.txt", "w").write("\n".join(x for x in L if not x.startswith("#")) + "\n"); print(len(R), "rows")
