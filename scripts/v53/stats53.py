"""Phase 5.3 variant comparison from metrics52 outputs (several --metrics files, e.g. the 5.3 dev runs and the 5.2 dev references at the same
budget): per arm mean ± sd of the efficiency metrics — contact face changes per 1k ticks, distinct contact transitions, stable face changes,
stable / transient orientation cells, reached cells, signature cells, effective signatures per 1k, loss — plus the 5.3 collector counters
(target hits, constructed sources rejected as unstable) from index.json. -> <out>/table.md + table.json
  python3 scripts/v53/stats53.py --metrics results/phase_5_3/analysis/dev/metrics.json results/phase_5_2/analysis/dev2/metrics.json --out results/phase_5_3/analysis/dev"""
import argparse, json
from collections import defaultdict
from pathlib import Path

import numpy as np

COLS = [("contact face changes / 1k", lambda r: r["state"].get("face_changes_contact_per_1k", float("nan")), 2), ("contact face changes", lambda r: r["state"].get("face_changes_contact", float("nan")), 1), ("distinct contact transitions", lambda r: r["state"].get("support_transitions_contact_distinct", float("nan")), 1), ("contact-transition AUC", lambda r: r["state"].get("support_transition_contact_auc", float("nan")), 1),
        ("registered face changes", lambda r: r["state"]["face_changes_stable"], 1), ("stable support faces", lambda r: r["state"]["support_faces_stable_n"], 1), ("orientation cells", lambda r: r["state"]["orient_cells"], 1), ("stable orientation cells", lambda r: r["state"]["orient_cells_stable"], 1), ("orient AUC", lambda r: r["state"]["orient_auc"], 1), ("reached cells", lambda r: r["state"]["reached_cells"], 1), ("constructed-only cells", lambda r: r["state"]["orient_cells_constructed_only"], 1),
        ("signature cells", lambda r: r["action"]["signature_cells"], 0), ("eff. signatures / 1k", lambda r: r["action"]["unique_effective_signatures_per_1k"], 1), ("near-dup", lambda r: r["action"]["near_duplicate_rate_excl_boundary"], 2), ("loss", lambda r: r["action"]["loss_rate"], 3), ("executed transitions (edges)", lambda r: r["state"].get("edges", float("nan")), 0)]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--metrics", nargs="+", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    by = defaultdict(list); extra = {}
    for f in a.metrics:
        M = json.loads(Path(f).read_text())
        for r in M["runs"]:
            I = json.loads((Path(r["dir"]) / "index.json").read_text()); arm = I.get("arm53") or r["arm"]; by[arm].append(r)
            if "stats53" in I:
                extra.setdefault(arm, []).append(dict(I["stats53"], tcount_pairs=len(I.get("tcount", {})), route_ticks=I.get("route_ticks53")))
    rows = {}
    for arm, rs in by.items():
        rows[arm] = {name: dict(mean=float(np.nanmean([fn(r) for r in rs])), sd=float(np.nanstd([fn(r) for r in rs])), n=len(rs)) for name, fn, _ in COLS}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); (out / "table.json").write_text(json.dumps(dict(rows=rows, extra=extra), indent=1))
    L = ["| arm | n | " + " | ".join(c[0] for c in COLS) + " |", "|---|---:|" + "---:|" * len(COLS)]
    for arm in sorted(rows, key=lambda k: -rows[k]["contact face changes / 1k"]["mean"]):
        L.append(f"| {arm} | {rows[arm][COLS[0][0]]['n']} | " + " | ".join(f"{rows[arm][c[0]]['mean']:.{c[2]}f} ± {rows[arm][c[0]]['sd']:.{c[2]}f}" for c in COLS) + " |")
    for arm, xs in extra.items():
        L.append(f"\n{arm} counters: " + "; ".join(json.dumps(x) for x in xs))
    (out / "table.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
