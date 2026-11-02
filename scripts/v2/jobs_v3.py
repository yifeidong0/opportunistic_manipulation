"""All evaluation jobs of split v3 for the retrained models: locked test and training for ours, every baseline and ablation on the merged test set, development suite (ours, world model only, outcome model only, on the same trial list as before minus the removed objects), generality probes, decision regret, then the rest of the Phase 2.7 baseline on training objects. One queue file, ours first.  python scripts/v2/jobs_v3.py"""
import json, os, re, subprocess
SPLIT = "docs/cross_object_2_8b/SPLIT_V3.json"; S = json.load(open(SPLIT)); A = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json")); F = json.load(open("docs/cross_object_2_8b/FROZEN_V3.json")); T = S["tools"]; WM, POM = F["checkpoint"], F["pom"]; P = json.dumps(F["planner"]); Pw = {k: v for k, v in F["planner"].items() if k != "w_wm"}; L = []; Po = json.dumps(Pw); Ps = json.dumps({k: v for k, v in Pw.items() if k != "w_time"})
def final(name, pol, split, *extra):
    subprocess.run(["python3", "scripts/v2/final.py", name, pol, "--split", split, *extra], check=True); return [l for l in open(f"jobs/p3_final_{name}_{split}.txt").read().splitlines() if not l.startswith("#")]
L += final("ours", F["policy"], "test") + final("ours", F["policy"], "train")
for name, pol, pl in (("w", "wm", Po), ("p", "pom", Po), ("rand", "random", Po), ("sim", "oracle", Ps)):
    L += [] if name == "sim" and os.path.exists("jobs/p3_sim.txt") else final(name, pol, "test", "--planner", pl, "--video-every", "0")
C = [(o, T[i % 8], 20 + i % 6, "train") for i, o in enumerate(A["train"])] + [(o, T[(i + 3) % 8], 20 + (i + 3) % 6, "train") for i, o in enumerate(A["train"])] + [(o, T[j], 20 + j // 2, "exposed") for o in A["dev_exposed"] for j in (0, 2, 4, 6)]
C = [c for c in C if c[0] in S["train"] + S["dev_exposed"]]
for name, pol, pl, extra in (("h", "pom", P, f" --checkpoint {WM} --pom {POM}"), ("w", "wm", Po, f" --checkpoint {WM}"), ("p", "pom", Po, f" --checkpoint {WM} --pom {POM}")):
    for n, (o, t, k, g) in enumerate(C):
        e = t.split(":")[1]; L.append(f"p3_fi_dv_{name}_{n:03d} 3G -- env OPLAY_SPLIT={SPLIT} python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {pol} --starts {k} --planner-json '{pl}' --out results/oplay28c/dev/{name}/{g}/{o}/{e} --video-every 0{extra}")
for l in open("jobs/p2b_stress.txt"):
    if l.startswith("#"):
        continue
    l = l.replace("SPLIT_V2.json", "SPLIT_V3.json").replace("results/oplay28b/wm/a0", WM).replace("results/oplay28b/pom/p1", POM).replace("results/oplay28b/stress/frozen", "results/oplay28c/stress/frozen").replace("p2b_st_", "p3_fi_st_"); L.append(l.rstrip())
for n, ck in (("a", WM), ("a0", "results/oplay28b/wm/a0")):
    L.append(f"p3_fi_sh_{n} 5G -- env OPLAY_SPLIT={SPLIT} python scripts/v2/wm_shadow.py --ckpt {ck} --roots results/oplay28c/practice/r1 --states 400 --out results/oplay28c/wm/shadow_{n}.json")
L += [l for l in final("b0", "legacy", "train", "--planner", "{}", "--checkpoint", "results/oplay25/wm/w40", "--library", "results/oplay28/lib/l40_paths.txt", "--video-every", "0") if not os.path.exists(re.search(r"--out (\S+)", l).group(1) + "/eval.json")]
open("jobs/p3_all.txt", "w").write("\n".join(L) + "\n"); print(len(L), "jobs")
