"""Evaluation job lists of Phase 2.9 from the frozen method. Refuses to write test jobs without docs/cross_effector_wm_2_9/FROZEN_29.json. Jobs run from the frozen worktree ../om_locked_29.
Panel A: the Phase 2.8 cells unchanged. Panels B and C: cells of PANELS.json. Controllers: ours29 = frozen 2.9; ours28 = the frozen Phase 2.8 models and planner, with multi-box scoring plumbing only.
  python scripts/v2/jobs29_eval.py"""
import json
from pathlib import Path
SP = "docs/cross_object_2_8b/SPLIT_V3.json"; S = json.load(open(SP)); F = json.loads(Path("docs/cross_effector_wm_2_9/FROZEN_29.json").read_text()); assert F.get("frozen"); C = json.loads(Path("docs/cross_effector_wm_2_9/PANELS.json").read_text())["cells"]; T = S["tools"]; F8 = json.load(open("docs/cross_object_2_8b/FROZEN_V3.json")); P9 = json.dumps(F["planner"]); P8 = json.dumps(F8["planner"]); WM9, OM9, WM8, OM8 = F["checkpoint"], F["om"], F8["checkpoint"], F8["pom"]
def strip(p, *ks):
    d = json.loads(p); [d.pop(k, None) for k in ks]; return json.dumps(d)
M = dict(ours29=("pom", P9, WM9, OM9), ours28=("pom", P8, WM8, OM8), w29=("wm", strip(P9, "w_wm"), WM9, None), o29=("pom", strip(P9, "w_wm"), None, OM9), rand29=("random", strip(P9, "w_wm"), WM9, None), sim29=("oracle", strip(P9, "w_wm", "w_time"), None, None))
def tail(m):
    pol, pl, ck, om = M[m]; return f"--policy {pol} --planner-json '{pl}' --video-every 0" + (f" --checkpoint {ck}" if ck else "") + (f" --pom {om}" if om else "")
def panel_a(m, split):
    L = []; n = 0
    for i, t in enumerate(T):
        for o in S[split]:
            L.append(f"p29a_{m}_{split}_{n:03d} 4G -- env OPLAY_SPLIT={SP} python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --starts {2 * i} {2 * i + 1} --out results/oplay29/final/A/{m}/{split}/{o}/{t.split(':')[1]} {tail(m)}"); n += 1
    return L
def panel_c(p, m, keep=lambda c: True):
    return [f"p29{p.lower()}_{m}_{k} 4G -- env OPLAY_SPLIT={SP} python -m opportunistic_play.planning.eval29 --cell {k} --out results/oplay29/final/{p}/{m}/{k} {tail(m)}" for k, c in C.items() if c["panel"] == p and keep(c)]
J = dict(a_ours_test=panel_a("ours29", "test"), a_ours_train=panel_a("ours29", "train"), a_w_test=panel_a("w29", "test"), a_o_test=panel_a("o29", "test"), a_rand_test=panel_a("rand29", "test"), a_sim_test=panel_a("sim29", "test"), b_ours29_test=panel_c("B", "ours29", lambda c: c["split"] == "test"), b_ours28_test=panel_c("B", "ours28", lambda c: c["split"] == "test"), b_ours29_train=panel_c("B", "ours29", lambda c: c["split"] == "train"), b_ours28_train=panel_c("B", "ours28", lambda c: c["split"] == "train"), c_ours29=panel_c("C", "ours29"), c_ours28=panel_c("C", "ours28"), b_sim29_sub=panel_c("B", "sim29", lambda c: c["split"] == "test" and c["s"] == 0 and c["tool"] in T[::2]))
for k, L in J.items():
    open(f"jobs/p29_eval_{k}.txt", "w").write("\n".join(L) + "\n"); print(k, len(L))
