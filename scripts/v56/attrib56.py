"""Phase 5.6 failure attribution (PLAN_56 §6) for a learned controller: per failing Dev55 trial re-run with --rank-all (eval/attrib/<task>/<tag>_ra),
check the trajectory equals the original trial, then classify every decision whose learned choice has simulated regret >= R cost units
(stage cost: 1 unit ~ 1 deg, 0.5-2 units per cm): 'loss' = the chosen candidate is lost in simulation; 'face' = its simulated landing face differs
from the model's most likely face; 'pose' = same face, not lost (within-face pose / ranking error). Also: did an improving candidate exist.
  python3 scripts/v56/attrib56.py <tag> [--R 10] -> results/phase_5_6/analysis/attrib_<tag>.{json,md}"""
import collections, glob, json, os, sys
from pathlib import Path

tag = sys.argv[1]; R = float(sys.argv[sys.argv.index("--R") + 1]) if "--R" in sys.argv else 10.0
A = Path("results/phase_5_6/analysis"); rows = []; cls_all = collections.Counter(); first = collections.Counter(); same = 0; n = 0
for f in sorted(glob.glob(f"results/phase_5_6/eval/attrib/*/{tag}_ra/root_*.json")):
    s = Path(f).stem.split("_")[-1]
    if not s.isdigit():
        continue
    t = f.split("/")[-3]; r = json.loads(Path(f).read_text()); o = json.loads(Path(f"results/phase_5_6/eval/dev/{t}/{tag}/root_{s}.json").read_text()); n += 1
    eq = [d.get("selected") for d in r["decisions"]] == [d.get("selected") for d in o["decisions"]]; same += eq; fc = None; cls = collections.Counter(); improving = 0; hi = 0
    for d in r["decisions"]:
        reg = (d.get("regret") or {}).get("wm"); sel = d.get("selected")
        if reg is None or sel is None:
            continue
        c = next((x for x in d["cands"] if x["i"] == sel), None); sm = (c or {}).get("sim") or {}; wm = (c or {}).get("wm") or {}
        Js = [x["sim"]["J_stage"] for x in d["cands"] if x.get("sim") and x["sim"].get("J_stage") is not None]; Jn = d["J_now"]["J"] if isinstance(d.get("J_now"), dict) else d.get("J_now")
        if Js and Jn is not None and min(Js) < Jn:
            improving += 1
        if reg >= R:
            hi += 1; k = "loss" if sm.get("lost") else ("face" if sm.get("face_end") and wm.get("face") and sm["face_end"] != wm["face"] else "pose"); cls[k] += 1
            fc = fc or k
    cls_all.update(cls); first[fc or "none"] += 1
    rows.append(dict(task=t, root=int(s), same_trajectory=eq, outcome="lost" if r["lost"] else "failure", decisions=r["n_decisions"], high_regret=hi, classes=dict(cls), first_class=fc, improving_decisions=improving))
out = dict(tag=tag, R=R, n=n, same_trajectory=same, classes=dict(cls_all), first_high_regret_class=dict(first), rows=rows)
t_ = A / f"attrib_{tag}.json.tmp"; t_.write_text(json.dumps(out, indent=1)); os.replace(t_, A / f"attrib_{tag}.json")
L = [f"Failure attribution of {tag} on Dev55 (re-run with every candidate simulated; regret threshold {R:g} cost units). {same}/{n} re-runs reproduce the original trajectory.", "",
     f"High-regret decisions by cause: " + ", ".join(f"{k} {v}" for k, v in cls_all.most_common()) + ". First high-regret cause per failed trial: " + ", ".join(f"{k} {v}" for k, v in first.most_common()) + ".", "",
     "| Task | Root | Outcome | Decisions | High-regret decisions (loss / face / pose) | First cause | Decisions with an improving simulated candidate |", "|---|---|---|---|---|---|---|"]
for x in rows:
    c = x["classes"]; L.append(f"| {x['task']} | {x['root']} | {x['outcome']} | {x['decisions']} | {x['high_regret']} ({c.get('loss', 0)} / {c.get('face', 0)} / {c.get('pose', 0)}) | {x['first_class']} | {x['improving_decisions']} |")
t_ = A / f"attrib_{tag}.md.tmp"; t_.write_text("\n".join(L) + "\n"); os.replace(t_, A / f"attrib_{tag}.md"); print("\n".join(L))
