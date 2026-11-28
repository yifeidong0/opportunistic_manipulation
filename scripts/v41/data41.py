"""Phase 4.1 development data admission (PLAN_41 §2.2): symlink every Phase 3.8 / 3.11 play context whose tool AND target categories are
admitted by SMOKE41 into results/phase_4_1/data/adm_phase_3_8/<root>__<ctx> and adm_phase_3_11/<arm>__<ctx> (the chunks312 loader reads
<root>/*/index.json; the root name keeps the source id: 'phase_3_11' in the path = source 1). The Phase 4.1 matched-sibling play
(results/phase_4_1/play/M) is a third root (source 2). Writes results/phase_4_1/manifests/data41.json (admitted contexts, counts).
  python3 scripts/v41/data41.py"""
import json, os
from pathlib import Path

ONT = json.loads(Path("docs/cross_effector_wm_3_11/ONTOLOGY_311.json").read_text()); SM = json.loads(Path("results/phase_4_1/manifests/smoke41.json").read_text()); TS = ONT["tool_super"]; TC = ONT["target_category"]
R38 = [f"results/phase_3_8/play/{r}" for r in ("A", "B", "C", "D", "E", "E2", "Ep", "Ep2", "F", "Fd")]; R311 = [f"results/phase_3_11/play/s0/{a}" for a in ("U", "P", "G1", "G2")]
OUT = Path("results/phase_4_1/data"); ROOTS41 = [str(OUT / "adm_phase_3_8"), str(OUT / "adm_phase_3_11")]; ROOT_M = "results/phase_4_1/play/M"


def main():
    tc = set(SM["tool_categories"]); oc = set(SM["target_categories"]); man = dict(tool_categories=sorted(tc), target_categories=sorted(oc), roots=[], contexts=[], excluded=0, episodes=0, episodes_excluded=0)
    for roots, sub in ((R38, "adm_phase_3_8"), (R311, "adm_phase_3_11")):
        d = OUT / sub; d.mkdir(parents=True, exist_ok=True); man["roots"].append(str(d))
        for root in roots:
            for f in sorted(Path(root).glob("*/index.json")):
                I = json.loads(f.read_text()); m = I["manifest"]; spec = m["object_spec"]; asset = spec.get("asset") or spec["name"].split("@")[0]; tool = m["tool"]; n = len(I["episodes"])
                if TS.get(tool) in tc and TC.get(asset) in oc:
                    name = f"{Path(root).name}__{f.parent.name}"; link = d / name; target = os.path.relpath(f.parent.resolve(), d.resolve())
                    if not link.is_symlink():
                        os.symlink(target, link)
                    man["contexts"].append(dict(name=name, src=root, tool=tool, asset=asset, tool_cat=TS[tool], target_cat=TC[asset], grasp=m.get("grasp_id"), fixture=m.get("fixture"), episodes=n)); man["episodes"] += n
                else:
                    man["excluded"] += 1; man["episodes_excluded"] += n
    man["n_contexts"] = len(man["contexts"]); man["unique_tools"] = len({c["tool"] for c in man["contexts"]}); man["unique_targets"] = len({c["asset"] for c in man["contexts"]}); man["root_M"] = ROOT_M
    Path("results/phase_4_1/manifests/data41.json").write_text(json.dumps(man, indent=1)); print({k: v for k, v in man.items() if k != "contexts"})


if __name__ == "__main__":
    main()
