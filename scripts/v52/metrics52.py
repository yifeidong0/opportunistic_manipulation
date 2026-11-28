"""Phase 5.2 coverage / action / route metrics from the registries (CLAUDE_INSTRUCTIONS_52 §8), truncated at the registered budget. Per run:
state coverage — SE(3) cells (desc51 10 mm / 15 deg), SO(3) orientation cells (rotation-vector 15 deg bins, translation ignored; raw and
symmetry-reduced), stable support faces, support transition matrix, contact combinations, contact-mode cells (support x pair-mode), route-stage
transitions, stable face changes per 1k ticks, reached vs constructed, transient vs stable, AUC of orientation cells and of (orientation +
support-transition) vs charged ticks; action coverage — signature cells and entropy, unique per 1k, object patch / direction / magnitude /
duration / pivot-axis coverage, effective-action rate and unique EFFECTIVE signatures per 1k, near-duplicate rates, no-contact / no-motion /
abort / loss rates; route table — attempted, entry-valid, contact, pivot, face change, stable, lost, ticks per stable face change (+ by source
class).   PYTHONPATH=src python scripts/v52/metrics52.py --runs results/phase_5_2/runs/confirm --budget 40000 --out results/phase_5_2/analysis/confirm"""
import argparse, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v51")
from opportunistic_play.phase51 import desc51 as D, density51 as DEN, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry
import metrics51 as M51

ROUTES = ("table", "fixture", "edge")


def load_run(d, budget):
    r = Registry(d, Path(d).name); r.n["annotation"] = r.count("annotation"); S = [s for s in r.load("state") if s["tick"] <= budget]; T = [t for t in r.load("transition") if t["tick_at_end"] <= budget]; A = {a["transition_id"]: a for a in r.load("annotation")}
    for t in T:
        t.update({k: v for k, v in A.get(t["transition_id"], {}).items() if k not in ("transition_id", "run_id", "t_wall", "tick")})
    P = [p for p in r.load("proposal") if p["tick"] <= budget]; Q = [q for q in r.load("reset") if q["tick"] <= budget]; C = [c for c in r.load("charge") if c["tick"] <= budget]
    I = json.loads((Path(d) / "index.json").read_text()) if (Path(d) / "index.json").exists() else {}; adapt = [json.loads(l) for l in (Path(d) / "registry/adapt.jsonl").read_text().splitlines() if l.strip().endswith("}")] if (Path(d) / "registry/adapt.jsonl").exists() else []
    return dict(dir=str(d), arm=I.get("arm52", I.get("manifest", {}).get("arm")), seed=I.get("manifest", {}).get("args", {}).get("seed"), S=S, T=T, P=P, Q=Q, C=C, wall=I.get("seconds"), charged=min(I.get("ticks", 0), budget), adapt=adapt)


def orient_key(d, reduced=True, deg=15.0):
    rv = np.asarray(d["rotvec_red" if reduced else "rotvec"], float); return tuple(np.floor(rv / np.radians(deg)).astype(int).tolist())


def curve(items, budget):
    """items: (key, tick) -> (ticks, count) step curve of distinct keys."""
    seen = set(); t_ = []; c_ = []
    for k, t in sorted(items, key=lambda x: x[1]):
        if k in seen:
            continue
        seen.add(k); t_.append(t); c_.append(len(seen))
    return np.array(t_), np.array(c_)


def state_metrics(run, budget):
    S = run["S"]; T = run["T"]; sid = {s["state_id"]: s for s in S}; out = {}
    out["cells_se3"] = len({D.cell_key(s["phi_raw"], 1) for s in S}); out["cells_se3_red"] = len({D.cell_key(s["phi_raw"], 1, reduced=True) for s in S})
    ok = [(orient_key(s["phi_raw"], True), s["tick"]) for s in S]; t, c = curve(ok, budget); out["orient_cells"] = int(c[-1]) if len(c) else 0; out["orient_auc"] = DEN.auc(t, c, budget); out["orient_curve"] = [[int(a), int(b)] for a, b in zip(t, c)]
    out["orient_cells_raw"] = len({orient_key(s["phi_raw"], False) for s in S}); out["orient_cells_5deg"] = len({orient_key(s["phi_raw"], True, 5.0) for s in S}); out["orient_cells_30deg"] = len({orient_key(s["phi_raw"], True, 30.0) for s in S})
    stable = [s for s in S if s["phi_raw"]["stable"]]; out["support_faces_stable"] = sorted({s["phi_raw"]["support"] for s in stable}); out["support_faces_stable_n"] = len(out["support_faces_stable"]); out["support_faces_stable_red"] = sorted({s["phi_raw"]["support_red"] for s in stable})
    mat = Counter(); fc = []
    for t_ in T:
        a = sid.get(t_["source_state_id"]); b = sid.get(t_["destination_state_id"])
        if a and b and t_.get("face_change") and b["phi_raw"]["stable"]:
            mat[(a["phi_raw"]["support"], b["phi_raw"]["support"])] += 1; fc.append(((a["phi_raw"]["support"], b["phi_raw"]["support"]), t_["tick_at_end"]))
    out["support_transition_matrix"] = {f"{a}->{b}": n for (a, b), n in mat.items()}; out["support_transitions_distinct"] = len(mat); out["face_changes_stable"] = sum(mat.values()); out["face_changes_per_1k"] = out["face_changes_stable"] / (max(run["charged"], 1) / 1000.0)
    matc = {}; fcc = []
    for t_ in T:
        a = sid.get(t_["source_state_id"]); b = sid.get(t_["destination_state_id"])
        if a and b and t_.get("face_change") and t_.get("stable_after_release") and t_.get("contact_established") and b["phi_raw"]["stable"]:
            k = (a["phi_raw"]["support"], b["phi_raw"]["support"]); matc[k] = matc.get(k, 0) + 1; fcc.append((k, t_["tick_at_end"]))
    out["face_changes_contact"] = sum(matc.values()); out["face_changes_contact_per_1k"] = out["face_changes_contact"] / (max(run["charged"], 1) / 1000.0); out["support_transitions_contact_distinct"] = len(matc); out["support_transition_matrix_contact"] = {f"{a}->{b}": n for (a, b), n in matc.items()}
    tc, cc = curve(fcc, budget); out["support_transition_contact_auc"] = DEN.auc(tc, cc, budget)
    t2, c2 = curve(fc, budget); out["support_transition_auc"] = DEN.auc(t2, c2, budget); out["orient_support_auc"] = out["orient_auc"] + out["support_transition_auc"]
    out["contact_combos"] = len({(s["phi_raw"]["table"], s["phi_raw"]["fixture"], s["phi_raw"]["tool"]) for s in S}); out["mode_cells"] = len({(s["phi_raw"]["support"], s["phi_raw"]["tool_mode"], s["phi_raw"]["table"], s["phi_raw"]["fixture"], s["phi_raw"]["tool"]) for s in S})
    modes = Counter()
    for t_ in T:
        b = sid.get(t_["destination_state_id"])
        if b:
            m = b["phi_raw"]["tool_mode"]; modes["loss" if t_["object_lost"] else ("release" if (not b["phi_raw"]["tool"] and t_.get("contact_established")) else ("pivot" if m in ("pivoting", "rolling") else ("slide" if m == "sliding" else ("stick" if m == "sticking" else ("acquisition" if m == "impact" else "free")))))] += 1
    out["contact_modes"] = dict(modes); out["contact_modes_distinct"] = len(modes)
    G, node_of, roots, lost = GR.build(S, T); m_, reach = GR.metrics(G, roots); out["reached_cells"] = m_["reached_from_root"]; out["nodes"] = m_["nodes"]; out["edges"] = m_["edges"]
    out["orient_cells_reached"] = len({orient_key(s["phi_raw"]) for s in S if node_of.get(s["state_id"]) in reach}); out["orient_cells_constructed_only"] = len({orient_key(s["phi_raw"]) for s in S if s["origin"] == "constructed_reset"} - {orient_key(s["phi_raw"]) for s in S if node_of.get(s["state_id"]) in reach})
    out["states_stable"] = len(stable); out["states_transient"] = len(S) - len(stable); out["orient_cells_stable"] = len({orient_key(s["phi_raw"]) for s in stable}); out["orient_cells_transient"] = len({orient_key(s["phi_raw"]) for s in S if not s["phi_raw"]["stable"]})
    chains = 0
    for t_ in T:
        if t_.get("stage") == 2 and t_.get("face_change") and t_.get("stable_after_release") and t_.get("source_class") == "reached":
            chains += 1
    out["complete_route_chains"] = chains; return out


def action_metrics(run, budget):
    T = [t for t in run["T"] if t["accepted_for_discovery"]]; P = run["P"]; out = {}; k = max(run["charged"], 1) / 1000.0
    sigs = Counter(t["source_action_signature"] for t in T); out["signature_cells"] = len(sigs); out["signature_entropy"] = M51.entropy(sigs); out["unique_signatures_per_1k"] = len(sigs) / k
    eff = [t for t in T if t.get("effective")]; out["effective_rate"] = len(eff) / max(len(T), 1); out["unique_effective_signatures_per_1k"] = len({t["source_action_signature"] for t in eff}) / k
    f = lambda t, i: t["source_action_signature"].split("|")[i] if len(t["source_action_signature"].split("|")) > i else "?"
    out["patch_cells"] = len({f(t, 8) for t in T}); out["approach_cones"] = len({f(t, 10) for t in T}); out["direction_bins"] = len({f(t, 11) for t in T}); out["magnitude_bins"] = len({(f(t, 12), f(t, 13)) for t in T}); out["duration_bins"] = len({f(t, 14) for t in T}); out["pivot_axes"] = len({t.get("axis_class", "none") for t in T if t.get("axis_class", "none") != "none"})
    out["signatures_by_route"] = {r: len({t["source_action_signature"] for t in T if t.get("route") == r}) for r in ROUTES}; out["signatures_by_support"] = dict(Counter(t["source_action_signature"].split("|")[1] for t in T))
    e = M51.efficiency(run, budget); out.update(near_duplicate_rate=e["executed_near_duplicate_rate"], near_duplicate_rate_excl_boundary=e["executed_near_duplicate_rate_excl_boundary"], skipped_duplicates=e["skipped_duplicates"], proposed=e["proposed"], infeasible=e["infeasible"], budget_fractions=e["budget_fractions"])
    n = max(len(run["T"]), 1); out["no_contact_rate"] = sum(1 for t in run["T"] if not t.get("contact_established", True)) / n; out["no_motion_rate"] = sum(1 for t in run["T"] if not t.get("effective", True)) / n; out["safety_abort_rate"] = sum(bool(t["safety_abort"]) for t in run["T"]) / n; out["loss_rate"] = sum(bool(t["object_lost"]) for t in run["T"]) / n
    return out


def route_metrics(run):
    out = {}
    for r in ROUTES:
        T = [t for t in run["T"] if t.get("route") == r and not t.get("control")]; att = len(T) + sum(1 for p in run["P"] if p.get("route") == r and p["status"] == "infeasible"); fc = [t for t in T if t.get("face_change")]; st = [t for t in fc if t.get("stable_after_release")]; ticks = sum(t["duration_ticks"] for t in T)
        out[r] = dict(attempted=att, entry_valid=len(T), contact_established=sum(bool(t.get("contact_established")) for t in T), pivot_detected=sum(bool(t.get("pivot_detected")) for t in T), support_face_changed=len(fc), stable_after_release=len(st), object_lost=sum(bool(t["object_lost"]) for t in T), ticks=ticks, ticks_per_stable_face_change=(ticks / len(st) if st else None),
                      by_source={c: dict(n=sum(1 for t in T if t.get("source_class") == c), face=sum(1 for t in T if t.get("source_class") == c and t.get("face_change")), ticks=sum(t["duration_ticks"] for t in T if t.get("source_class") == c)) for c in ("reached", "constructed")}, stages={s: sum(1 for t in T if t.get("stage") == s) for s in (1, 2)})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", required=True); ap.add_argument("--budget", type=int, required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    dirs = sorted(p for p in Path(a.runs).iterdir() if (p / "registry").exists()); runs = [load_run(d, a.budget) for d in dirs]; out = Path(a.out); out.mkdir(parents=True, exist_ok=True); rows = []
    for r in runs:
        rows.append(dict(arm=r["arm"], seed=r["seed"], dir=r["dir"], charged=r["charged"], wall_s=r["wall"], state=state_metrics(r, a.budget), action=action_metrics(r, a.budget), routes=route_metrics(r), adapt=r["adapt"]))
    (out / "metrics.json").write_text(json.dumps(dict(budget=a.budget, runs=rows), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    L = ["| arm | seed | charged | SE(3) cells | orientation cells 15° (reduced) | orient AUC | stable support faces | distinct support transitions | stable face changes | per 1k | contact modes | mode cells | reached cells | complete route chains | signatures | unique eff. sig / 1k | effective rate | near-dup (excl. probes) | loss | wall s |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        s = r["state"]; c = r["action"]; L.append(f"| {r['arm']} | {r['seed']} | {r['charged']} | {s['cells_se3']} | {s['orient_cells']} | {s['orient_auc']:.1f} | {s['support_faces_stable_n']} | {s['support_transitions_distinct']} | {s['face_changes_stable']} | {s['face_changes_per_1k']:.2f} | {s['contact_modes_distinct']} | {s['mode_cells']} | {s['reached_cells']} | {s['complete_route_chains']} | {c['signature_cells']} | {c['unique_effective_signatures_per_1k']:.1f} | {c['effective_rate']:.2f} | {c['near_duplicate_rate']:.2f} ({c['near_duplicate_rate_excl_boundary']:.2f}) | {c['loss_rate']:.2f} | {r['wall_s']:.0f} |" if r["wall_s"] else "")
    L.append("\nRoute table (attempted / entry-valid / contact / pivot / face change / stable / lost / ticks per stable face change):")
    for r in rows:
        L.append(f"- {r['arm']} s{r['seed']}: " + "; ".join(f"{k}: {v['attempted']} / {v['entry_valid']} / {v['contact_established']} / {v['pivot_detected']} / {v['support_face_changed']} / {v['stable_after_release']} / {v['object_lost']} / {('%.0f' % v['ticks_per_stable_face_change']) if v['ticks_per_stable_face_change'] else '–'}" for k, v in r["routes"].items()))
    (out / "table.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
