"""Phase 3.11 collector comparison (§8.2 analysis a): per arm, as a function of charged simulator ticks (matched budget), the coverage of the
state graph (distinct fine cells, nodes) and of the macro / contact-transition graph (distinct (source cell, family, destination cell,
endpoint) transitions; support-face changes; second-tip continuations = a face change from a state reached by a face change; edge flips that
changed the face; random-interaction share), object losses, root families and reset buckets. Reads results/phase_3_11/play/s<S>/<arm>/<ctx>.
Output results/phase_3_11/analysis/play311_s<S>.json + a Markdown table on stdout.
  python scripts/v311/playanal311.py --seed 0"""
import argparse, json, os
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--root", default="results/phase_3_11/play"); a = ap.parse_args()
    base = Path(a.root) / f"s{a.seed}"; out = dict(seed=a.seed, arms={}); curves = {}
    for arm_dir in sorted(p for p in base.iterdir() if p.is_dir()) if base.exists() else []:
        arm = arm_dir.name; tot = Counter(); cells = set(); macro = set(); fam = Counter(); ep = Counter(); roots = Counter(); buckets = Counter(); n_ctx = 0; complete = 0; curve = []; face_after_face = 0; eflip_face = 0
        for ctx in sorted(arm_dir.iterdir()):
            f = ctx / "index.json"
            if not f.exists():
                continue
            I = json.loads(f.read_text()); n_ctx += 1; complete += int(I.get("status") == "COMPLETE"); tot["ticks"] += I["ticks"]
            for si, sc in enumerate(I["scenes"]):
                rf = ctx / f"rec_{si:05d}.json"
                if not rf.exists():
                    continue
                recs = json.loads(rf.read_text()); arch = json.loads((ctx / f"arch_{si:05d}.json").read_text()) if (ctx / f"arch_{si:05d}.json").exists() else None
                after_fc = {e["j"] for e in (arch or {}).get("entries", []) if e.get("after_face_change")}
                for r in recs:
                    if r["endpoint"] == "entry_fail":
                        tot["entry_fail"] += 1; continue
                    tot["branches"] += 1; fam[r["family"]] += 1; ep[r["endpoint"]] += 1; buckets[str(r.get("bucket")).split(":")[0]] += 1
                    cells.add(f"{ctx.name}|{r.get('cell_src')}"); cells.add(f"{ctx.name}|{r.get('cell_dst')}"); macro.add(f"{ctx.name}|{r.get('cell_src')}>{r['family']}>{r.get('cell_dst')}|{r['endpoint']}")
                    if r.get("face_change"):
                        tot["face_changes"] += 1; face_after_face += int(r.get("parent") in after_fc); eflip_face += int(r["family"] in ("eflip", "eflip5"))
                    tot["lost"] += int(r["endpoint"] in ("lost", "safety"))
                for rr in (json.loads((ctx / "roots.json").read_text()) if (ctx / "roots.json").exists() else []):
                    if rr.get("scene") == si and rr.get("accepted"):
                        roots[rr["family"]] += 1
            curve.append((I["ticks"], len(macro)))
        out["arms"][arm] = dict(contexts=n_ctx, complete=complete, ticks=int(tot["ticks"]), branches=int(tot["branches"]), entry_fail=int(tot["entry_fail"]), distinct_cells=len(cells), distinct_macro=len(macro), face_changes=int(tot["face_changes"]), second_tips=face_after_face, eflip_face_changes=eflip_face,
                                lost=int(tot["lost"]), loss_rate=round(tot["lost"] / max(1, tot["branches"]), 3), families=dict(fam), endpoints=dict(ep), roots=dict(roots), buckets=dict(buckets), per_10k_ticks=dict(macro=round(1e4 * len(macro) / max(1, tot["ticks"]), 1), face=round(1e4 * tot["face_changes"] / max(1, tot["ticks"]), 1)))
    o = Path("results/phase_3_11/analysis") / f"play311_s{a.seed}.json"; o.parent.mkdir(parents=True, exist_ok=True); tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, o)
    print("| arm | contexts (complete) | charged ticks | branches | distinct cells | distinct macro transitions | face changes | second tips | edge-flip face changes | lost |"); print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm, r in out["arms"].items():
        print(f"| {arm} | {r['contexts']} ({r['complete']}) | {r['ticks']} | {r['branches']} | {r['distinct_cells']} | {r['distinct_macro']} | {r['face_changes']} | {r['second_tips']} | {r['eflip_face_changes']} | {r['lost']} ({100 * r['loss_rate']:.0f} %) |")


if __name__ == "__main__":
    main()
