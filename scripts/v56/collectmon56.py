"""Phase 5.6 targeted-data monitor (PLAN_56 §10, §12 data metrics): counts trials, decision groups, labelled (simulated) candidates and their
outcome categories (face change = simulated settled face differs from the decision face, not lost; refinement = slide / poke / yaw arc without
face change or loss; other; lost) for results/phase_5_6/data/{onpol,teach}; writes STOP when a source reaches the target.
  python3 scripts/v56/collectmon56.py [--target 6000] -> results/phase_5_6/analysis/collect56.{json,md}"""
import glob, json, os, sys
from pathlib import Path

T = int(sys.argv[sys.argv.index("--target") + 1]) if "--target" in sys.argv else 6000
A = Path("results/phase_5_6/analysis"); out = {}
for kind in ("onpol", "teach"):
    c = dict(trials=0, roots=set(), groups=0, cands=0, face=0, refine=0, other=0, lost=0, success=0)
    for f in glob.glob(f"results/phase_5_6/data/{kind}/*/*/root_*.json"):
        s = Path(f).stem.split("_")[-1]
        if not s.isdigit():
            continue
        r = json.loads(Path(f).read_text()); c["trials"] += 1; c["roots"].add((f.split("/")[-3], int(s))); c["success"] += bool(r.get("success"))
        for d in r["decisions"]:
            sims = [x for x in d.get("cands", []) if x.get("sim")]
            if sims:
                c["groups"] += 1
            for x in sims:
                sm = x["sim"]; c["cands"] += 1
                if sm.get("lost"):
                    c["lost"] += 1; c["other"] += 1
                elif sm.get("face_end") and sm["face_end"] != d.get("face_now"):
                    c["face"] += 1
                elif x["family"] in ("slide", "poke", "yawarc"):
                    c["refine"] += 1
                else:
                    c["other"] += 1
    c["roots"] = len(c["roots"]); out[kind] = c
    if c["cands"] >= T and not Path(f"results/phase_5_6/data/{kind}/STOP").exists():
        Path(f"results/phase_5_6/data/{kind}").mkdir(parents=True, exist_ok=True); Path(f"results/phase_5_6/data/{kind}/STOP").write_text(f"target {T} reached\n")
t = A / "collect56.json.tmp"; t.write_text(json.dumps(dict(target=T, **out), indent=1)); os.replace(t, A / "collect56.json")
L = [f"Target: {T} labelled candidates per source (matched budget). On-policy = improved controller (L_all settings) with every candidate simulated; teacher = T1 simulator teacher (hinge cost, refinement candidates, 24 decisions) on disjoint free training roots.", "",
     "| Source | Trials (roots) | Episode successes | Decision groups | Labelled candidates | Face changes | Refinement | Other | of which lost |", "|---|---|---|---|---|---|---|---|---|"]
for k, c in out.items():
    L.append(f"| {k} | {c['trials']} ({c['roots']}) | {c['success']} | {c['groups']} | {c['cands']} | {c['face']} | {c['refine']} | {c['other']} | {c['lost']} |")
t = A / "collect56.md.tmp"; t.write_text("\n".join(L) + "\n"); os.replace(t, A / "collect56.md"); print("\n".join(L))
