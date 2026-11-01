"""Phase 2.8 evaluation job file from a frozen configuration: python scripts/p28_eval.py <name> --config docs/cross_object_2_8/FROZEN.json [--set train|test|all] [--video-goals N] [--starts 0 1 2]
Sealed objects are only reachable through a configuration marked frozen, and only once: a second sealed run under a different configuration is refused. The file writes jobs/p28_final_<name>.txt; run it with
scripts/guard/queue.py jobs/p28_final_<name>.txt --parallel 4 --global-prefix p28_fi_<name> --min-free-gb 7"""
import argparse, json, subprocess
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--config", required=True); ap.add_argument("--set", default="train", choices=["train", "test", "all"]); ap.add_argument("--starts", nargs="+", default=None); ap.add_argument("--video-every", type=int, default=0); ap.add_argument("--mem", default="3G"); ap.add_argument("--max-actions", type=int, default=300)
a = ap.parse_args(); S = json.load(open("docs/cross_object_2_8/SPLIT.json")); C = json.load(open(a.config)); O = dict(train=S["train"], test=S["test"], all=S["train"] + S["test"])[a.set]; root = Path(f"results/oplay28/final/{a.name}")
if a.set != "train":
    assert C.get("frozen") is True, "sealed objects need a configuration marked frozen"
    if not C.get("baseline"):                                                   # labelled baselines take no tuning from sealed results and stay outside the one-configuration rule
        reg = Path("results/oplay28/final/SEALED_RUNS.json"); runs = json.loads(reg.read_text()) if reg.exists() else {}; h = subprocess.check_output(["sha256sum", a.config]).decode().split()[0]
        assert all(v == h for k, v in runs.items() if k != a.name), f"a sealed run with a different configuration exists: {runs}"
        runs[a.name] = h; reg.parent.mkdir(parents=True, exist_ok=True); reg.write_text(json.dumps(runs, indent=1))
root.mkdir(parents=True, exist_ok=True); (root / "CONFIG.json").write_text(json.dumps(dict(C, commit=subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()), indent=1)); starts = a.starts or C.get("starts", ["0", "1"]); L = [f"# final {a.name}: {C}"]
for o in O:
    for t in S["tools"]:
        e = t.split(":")[1]; c = f"python -m opportunistic_play.planning.eval28 --asset {o} --tool {t} --policy {C['policy']} --starts {' '.join(map(str, starts))} --planner-json '{json.dumps(C.get('planner', {}))}' --out {root}/{o}/{t.replace(':', '_')} --max-actions {a.max_actions}"
        for k, flag in (("checkpoint", "--checkpoint"), ("library", "--library"), ("pom", "--pom")):
            c += f" {flag} {C[k]}" if C.get(k) else ""
        c += f" --video-every {a.video_every}" if a.video_every else ""; L.append(f"p28_fi_{a.name}_{o}_{e} {a.mem} -- {c}")
open(f"jobs/p28_final_{a.name}.txt", "w").write("\n".join(L) + "\n"); print(len(L) - 1, "cells", len(starts), "starts")
