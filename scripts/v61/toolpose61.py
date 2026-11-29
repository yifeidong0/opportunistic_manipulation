"""Candidate preparation failures in the collected Phase 6.1 data: for every candidate primitive of every decision of every collected root
(results/phase_6_1/data/rec/<cell>/<task>/T61/root_*.json, decisions[*].cands[*]: ok / why), the share rejected as no_tool_pose (no
collision-free tool contact pose found by the candidate generator), kin_pre (arm cannot reach the approach) and other reasons, per tool x
object, per tool, per object, per grasp and per primitive family.  python scripts/v61/toolpose61.py -> results/phase_6_1/toolpose61.json"""
import glob, json, collections
from pathlib import Path
C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["cells"]; I = json.loads(Path("results/phase_6_1/inactive.json").read_text())
agg = {k: collections.defaultdict(collections.Counter) for k in ("pair", "tool", "object", "grasp", "family", "size")}
for f in glob.glob("results/phase_6_1/data/rec/*/*/T61/root_*.json"):
    c = f.split("/")[4]; R = json.loads(Path(f).read_text()); cd = C[c]; size = R["phase61"]["variant"]["start"].get("size_class", "v1")
    for d in R.get("decisions", []):
        for x in d.get("cands", []):
            w = "ok" if x["ok"] else x["why"]
            for k, key in (("pair", (cd["tool"], cd["object"])), ("tool", cd["tool"]), ("object", cd["object"]), ("grasp", cd["grasp"]), ("family", x["family"]), ("size", size)):
                agg[k][key][w] += 1; agg[k][key]["_n"] += 1
out = {k: {"|".join(key) if isinstance(key, tuple) else key: dict(v) for key, v in d.items()} for k, d in agg.items()}
Path("results/phase_6_1/toolpose61.json").write_text(json.dumps(out, indent=1))
def show(k, top=None, sort="ntp"):
    rows = sorted(agg[k].items(), key=lambda kv: -kv[1]["no_tool_pose"] / kv[1]["_n"])
    print(f"== by {k}: n candidates, ok, no_tool_pose, kin_pre, other")
    for key, v in rows[:top]:
        n = v["_n"]; o = n - v["ok"] - v["no_tool_pose"] - v["kin_pre"]
        lab = " x ".join(key) if isinstance(key, tuple) else key
        extra = " [switched off: " + ",".join(sorted(cc for cc in I if (C[cc]["tool"], C[cc]["object"]) == key)) + "]" if k == "pair" and any((C[cc]["tool"], C[cc]["object"]) == key for cc in I) else ""
        print(f"  {lab:60s} {n:8d}  ok {v['ok']/n:5.1%}  no_tool_pose {v['no_tool_pose']/n:5.1%}  kin_pre {v['kin_pre']/n:5.1%}  other {o/n:5.1%}{extra}")
show("tool"); show("object"); show("family"); show("size"); show("pair", 25)
