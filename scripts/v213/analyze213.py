"""Phase 2.13 analysis -> results/phase_2_13/summary.json. Units: a session = (arm, seed, context); every session is truncated at the context's
charged-tick budget (edges whose charged_after <= budget), so all arms are compared at identical simulated cost, counterfactual branches included.
Per session: distinct reached nodes (settled end states of executed branches, key = gravity cell | gap bin | yaw bin) and their discovery curve,
distinct transitions (source cell, realised mode, destination cell), executed branches by mode, tool-induced settled face changes (settled tilt
>= 25 deg with tool contact), fixture-assisted ones (also touching the fixture), tip onsets, the first tool-induced face change (censored),
decision states and their geometric tipping ease, high-force ticks, the proposal funnel and (G1 / G1s) the mapped-edge funnel by alignment kind.
Paired contrasts over (context, seed) with a cluster bootstrap (2,000 resamples). Status per session: COMPLETE / PARTIAL / MISSING.
  python scripts/v213/analyze213.py"""
import json
from collections import Counter
from pathlib import Path

import numpy as np

import argparse, os
_ap = argparse.ArgumentParser(); _ap.add_argument("--root", default="results/phase_2_13/play"); _ap.add_argument("--arms", nargs="+", default=["U", "S", "G0", "G1", "G1s"]); _ap.add_argument("--seeds", nargs="+", type=int, default=None); _ap.add_argument("--out", default="results/phase_2_13/summary.json"); _a = _ap.parse_args()
D = json.load(open("results/phase_2_13/DESIGN_213.json")); ROOT = Path(_a.root); ARMS = _a.arms; SEEDS = _a.seeds or (D["seeds"] + D.get("seeds_extension", []))
GRID = 20


def session(arm, seed, ctx):
    d = ROOT / arm / f"s{seed}" / ctx; f = d / "index.json"; B = D["contexts"][ctx]["budget"]
    if not f.exists():
        return None
    I = json.loads(f.read_text()); G = json.loads((d / "graph.json").read_text()) if (d / "graph.json").exists() else dict(edges=[], visits={})
    E = [e for e in G["edges"] if e["charged_after"] <= B]; status = "COMPLETE" if I.get("status") == "COMPLETE" else "PARTIAL"
    nodes, trans, curve_n, curve_t = set(), set(), [], []; first = None; first_fix = None
    for e in sorted(E, key=lambda e: e["charged_after"]):
        L = e["labels"]; tool_tip = L["face_change"] and L["contact"]
        nodes.add(e["dst"]["key"]); nodes.add(e["src"]["key"]); trans.add((e["src"]["cell"], e["mode"], e["dst"]["cell"])); curve_n.append((e["charged_after"], len(nodes))); curve_t.append((e["charged_after"], len(trans)))
        if tool_tip and first is None:
            first = e["charged_after"]
        if tool_tip and L["env"] and first_fix is None:
            first_fix = e["charged_after"]
    grid = np.linspace(0, B, GRID + 1)[1:]; at = lambda c: [next((v for t, v in reversed(c) if t <= g), 0) for g in grid]; cn, ct = at(curve_n), at(curve_t)
    modes = Counter(e["mode"] for e in E); path_nodes = set(); dec = []
    for sc in I["scenes"]:
        for p in sc.get("path", []):
            dec.append(dict(scene=sc.get("seed"), decision=p["decision"], key=p["node"]["key"], cell=p["node"]["cell"], ease=p["node"]["tip_ease"], gap=p["node"]["gap_bin"])); path_nodes.add(p["node"]["key"])
    tr = []
    for i in range(len(I["scenes"])):
        tf = d / f"trace_{i:05d}.json"
        if tf.exists():
            tr += json.loads(tf.read_text())
    mp = [m for t in tr for m in t.get("mapped", [])]; fun = dict(proposed=sum(len(t["proposed"]) for t in tr), walked=sum(len(t["walked"]) for t in tr), feasible=sum(sum(t["walked"].values()) for t in tr), selected=sum(len(t["selected"] or []) for t in tr), executed=len(E))
    mapped = {}
    for al in ("flip", "swap", None):
        M = [m for m in mp if m.get("align") == al]
        mapped["same" if al is None else al] = dict(retrieved=len(M), instantiated=sum(m["inst"] for m in M), ik=sum(bool(m.get("ik")) for m in M), executed=sum(m["executed"] for m in M), same_mode=sum(bool(m.get("same_mode")) for m in M), face_change=sum(bool(m.get("face_change")) for m in M))
    gm = [e for e in E if e["family"] == "gmap"]; go = [e for e in E if e["family"] == "gown"]
    disp = {}                                                                # first-contact displacement: intended contact point (theta s, object frame) vs the first logged tool-object contact point (force > 0.5 N), cm
    try:
        from scipy.spatial.transform import Rotation as Rot
        zs = {}
        for e in E:
            if not e["labels"]["contact"] or "theta" not in e:
                continue
            if e["scene"] not in zs:
                tf = d / f"ticks_{e['scene']:05d}.npz"
                if not tf.exists():
                    continue
                zs[e["scene"]] = np.load(tf)
            z = zs[e["scene"]]; k = e["tick_key"]
            if f"{k}/Fr" not in z.files:
                continue
            Fr = z[f"{k}/Fr"]; j = next((i for i in range(len(Fr)) if not np.isnan(Fr[i][0]) and Fr[i][0] > 0.5), None)
            if j is None:
                continue
            q = z[f"{k}/q"][j]; pp = z[f"{k}/p"][j]; Rj = Rot.from_quat([q[1], q[2], q[3], q[0]]); x_b = Rj.inv().apply(np.asarray(Fr[j][4:7], float) - np.asarray(pp, float)); s_b = np.asarray(e["theta"]["s"], float)
            disp.setdefault(e["family"], []).append(100 * float(np.linalg.norm(x_b - s_b)))
    except Exception as ex:
        disp = dict(error=str(ex))
    first_contact_cm = {k: (round(float(np.median(v)), 2) if isinstance(v, list) else v) for k, v in disp.items()}; first_contact_n = {k: (len(v) if isinstance(v, list) else 0) for k, v in disp.items()}
    sc_all = len(I["scenes"]); sc_cut = sum(1 for sc in I["scenes"] if sc["stat"]["decisions"] < 6 and sc["wall"] >= 140); sc_short = sum(1 for sc in I["scenes"] if sc["stat"]["decisions"] < 6)
    return dict(arm=arm, seed=seed, ctx=ctx, status=status, ticks=int(min(I["ticks"], B)), budget=B, edges=len(E), scenes=sc_all, scenes_wall_cut=sc_cut, scenes_short=sc_short, mean_scene_wall=round(float(np.mean([sc["wall"] for sc in I["scenes"]])), 1) if I["scenes"] else None, nodes=len(nodes), transitions=len(trans), path_nodes=len(path_nodes), modes=dict(modes),
                tool_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in E), fixture_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] and e["labels"]["env"] for e in E), onsets=sum(e["labels"]["tip_onset"] for e in E),
                passive_tips=sum(e["labels"]["face_change"] and not e["labels"]["contact"] for e in E), fixture_contacts=sum(e["labels"]["env"] for e in E), first_tool_tip=first, first_fixture_tip=first_fix,
                curve_nodes=cn, curve_trans=ct, auc_nodes=round(float(np.mean(cn)), 3), auc_trans=round(float(np.mean(ct)), 3), nodes_per_1k=round(1000 * len(nodes) / max(B, 1), 3), trans_per_1k=round(1000 * len(trans) / max(B, 1), 3),
                decisions=len(dec), tippable_decisions=sum(x["ease"] >= 1.0 for x in dec), touch_decisions=sum(x["gap"] == "touch" for x in dec), ease_mean=round(float(np.mean([x["ease"] for x in dec])), 3) if dec else None,
                hi_force_per_1k=round(1000 * sum(e["hi_force_ticks"] for e in E) / max(B, 1), 1), funnel=fun, mapped=mapped, gmap_edges=len(gm), gmap_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in gm), gown_edges=len(go),
                cells=sorted({e["src"]["cell"] for e in E} | {e["dst"]["cell"] for e in E}), rss_peak_mb=I.get("rss_peak_mb"), seconds=round(I.get("seconds", 0)), library=I["manifest"].get("library", []),
                nearest_dist=(min((x["dist"] for x in I["manifest"].get("library", [])), default=None)), first_contact_cm=first_contact_cm, first_contact_n=first_contact_n, mapped_total={k: sum(mapped[al][k] for al in mapped) for k in ("retrieved", "instantiated", "ik", "executed", "same_mode", "face_change")})


def boot(vals, n=2000, seed=0):
    v = np.asarray([x for x in vals if x is not None], float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def main():
    S = {}
    for arm in ARMS:
        for s in SEEDS:
            for c in D["curriculum"]:
                r = session(arm, s, c)
                if r is not None:
                    S[(arm, s, c)] = r
    for k, v in S.items():                                                    # ticks to reach 80 % of uniform play's final distinct-node count on the same (seed, context); censored at the budget
        ref = S.get(("U",) + k[1:]); v["ticks_to_ref"] = None
        if ref is not None and ref["status"] == "COMPLETE" and v["status"] == "COMPLETE":
            target = 0.8 * ref["nodes"]; grid = np.linspace(0, v["budget"], GRID + 1)[1:]; hit = [g for g, c in zip(grid, v["curve_nodes"]) if c >= target]; v["ticks_to_ref"] = int(hit[0]) if hit else int(v["budget"]); v["ref_reached"] = bool(hit)
    keys = ["nodes", "transitions", "tool_tips", "fixture_tips", "onsets", "auc_nodes", "auc_trans", "tippable_decisions", "fixture_contacts", "path_nodes", "ticks_to_ref"]
    arms = {}
    for arm in ARMS:
        V = [v for k, v in S.items() if k[0] == arm and v["status"] == "COMPLETE"]
        if not V:
            continue
        modes = Counter()
        for v in V:
            modes.update(v["modes"])
        arms[arm] = dict(sessions=len(V), partial=sum(1 for k, v in S.items() if k[0] == arm and v["status"] != "COMPLETE"), ticks=sum(v["ticks"] for v in V), edges=sum(v["edges"] for v in V), **{k: sum(v[k] for v in V) for k in ("nodes", "transitions", "tool_tips", "fixture_tips", "onsets", "passive_tips", "fixture_contacts", "decisions", "tippable_decisions", "touch_decisions")},
                         mean_nodes=round(float(np.mean([v["nodes"] for v in V])), 2), mean_trans=round(float(np.mean([v["transitions"] for v in V])), 2), auc_nodes=round(float(np.mean([v["auc_nodes"] for v in V])), 3), auc_trans=round(float(np.mean([v["auc_trans"] for v in V])), 3),
                         nodes_per_1k=round(float(np.mean([v["nodes_per_1k"] for v in V])), 3), trans_per_1k=round(float(np.mean([v["trans_per_1k"] for v in V])), 3), hi_force_per_1k=round(float(np.mean([v["hi_force_per_1k"] for v in V])), 1),
                         first_tool_tip=[v["first_tool_tip"] for v in V], sessions_with_tool_tip=sum(v["tool_tips"] > 0 for v in V), sessions_with_fixture_tip=sum(v["fixture_tips"] > 0 for v in V), mode_share={m: round(c / max(sum(modes.values()), 1), 3) for m, c in modes.items()},
                         funnel={k: sum(v["funnel"][k] for v in V) for k in V[0]["funnel"]}, mapped={al: {k: sum(v["mapped"][al][k] for v in V) for k in V[0]["mapped"][al]} for al in V[0]["mapped"]}, gmap_edges=sum(v["gmap_edges"] for v in V), gmap_tips=sum(v["gmap_tips"] for v in V), gown_edges=sum(v["gown_edges"] for v in V),
                         rss_peak_mb=max((v["rss_peak_mb"] or 0) for v in V), scenes=sum(v["scenes"] for v in V), scenes_wall_cut=sum(v["scenes_wall_cut"] for v in V), scenes_short=sum(v["scenes_short"] for v in V), mean_scene_wall=round(float(np.mean([v["mean_scene_wall"] for v in V if v["mean_scene_wall"]])), 1), first_contact_cm={fam: round(float(np.median([v["first_contact_cm"][fam] for v in V if fam in v["first_contact_cm"] and isinstance(v["first_contact_cm"][fam], float)])), 2) for fam in sorted({f for v in V for f in v["first_contact_cm"] if f != "error"})}, curve_nodes=np.mean([v["curve_nodes"] for v in V], 0).round(2).tolist(), curve_trans=np.mean([v["curve_trans"] for v in V], 0).round(2).tolist())
    pairs = {}
    for a, b in [(x, y) for x, y in (("G0", "U"), ("G1", "U"), ("S", "U"), ("G1", "G0"), ("G1", "G1s"), ("G1s", "G0"), ("G1s", "U"), ("G2", "U"), ("G2n", "U"), ("G2", "G2n"), ("G2", "G0"), ("G2n", "G0"), ("GS", "U"), ("GS", "G0"), ("GS", "S"), ("G0c", "U"), ("G0l", "U"), ("G0c", "G0"), ("G0l", "G0"), ("G0l", "G0c"), ("S", "G0")) if x in ARMS and y in ARMS]:
        ks = [k for k in S if k[0] == b and (a,) + k[1:] in S and S[k]["status"] == "COMPLETE" and S[(a,) + k[1:]]["status"] == "COMPLETE"]
        row = dict(n=len(ks), contexts=sorted({k[2] for k in ks}))
        for m in keys:                                                        # ticks_to_ref is None while the U reference session is not complete (partial runs)
            d = [S[(a,) + k[1:]][m] - S[k][m] for k in ks if S[(a,) + k[1:]][m] is not None and S[k][m] is not None]; row[m] = boot(d); row[m + "_wins"] = [sum(x > 0 for x in d), sum(x == 0 for x in d), sum(x < 0 for x in d)]
        ks_t = [k for k in ks if k[2] != "A-1-i"]; row["n_transfer"] = len(ks_t)                                     # contexts where G1 has a source (every context but the anchor)
        for m in ("nodes", "transitions", "tool_tips", "auc_nodes"):
            row[m + "_transfer"] = boot([S[(a,) + k[1:]][m] - S[k][m] for k in ks_t])
        pairs[f"{a}-{b}"] = row
    axes = {}                                                                 # first-step contexts: which factor changed from the anchor
    for name, cs in (("tool", ["B-1-i", "C-1-i"]), ("object", ["A-2-i", "A-3-i"]), ("fixture", ["A-1-ii", "A-1-iii"]), ("anchor", ["A-1-i"]), ("later", [c for c in D["curriculum"][7:]])):
        axes[name] = {arm: dict(n=len([k for k in S if k[0] == arm and k[2] in cs and S[k]["status"] == "COMPLETE"]), **{m: round(float(np.mean([S[k][m] for k in S if k[0] == arm and k[2] in cs and S[k]["status"] == "COMPLETE"])), 2) for m in ("nodes", "transitions", "tool_tips", "fixture_tips")}) for arm in ARMS if any(k[0] == arm and k[2] in cs and S[k]["status"] == "COMPLETE" for k in S)}
    anchor_det = {}                                                           # G0 / G1 / G1s must coincide on the anchor (no source there): determinism check
    for s in SEEDS:
        v = [S.get((a, s, "A-1-i")) for a in ("G0", "G1", "G1s")]
        if all(x is not None for x in v):
            anchor_det[str(s)] = dict(edges=[x["edges"] for x in v], nodes=[x["nodes"] for x in v], tool_tips=[x["tool_tips"] for x in v], identical=len({(x["edges"], x["nodes"], x["tool_tips"], x["transitions"]) for x in v}) == 1)
    transfer = []                                                              # H5: per transferred G1 session, geometry distance of the nearest source vs what the mapped edges did
    for k, v in S.items():
        if k[0] in ("G1", "G1s") and k[2] != "A-1-i" and v["status"] == "COMPLETE":
            mt = v["mapped_total"]; transfer.append(dict(arm=k[0], seed=k[1], ctx=k[2], nearest_dist=v["nearest_dist"], **mt, same_mode_rate=(round(mt["same_mode"] / mt["executed"], 3) if mt["executed"] else None), exec_rate=(round(mt["executed"] / mt["retrieved"], 3) if mt["retrieved"] else None), gmap_tips=v["gmap_tips"], tool_tips=v["tool_tips"]))
    out = dict(n_sessions=len(S), transfer=transfer, complete=sum(v["status"] == "COMPLETE" for v in S.values()), partial=sum(v["status"] != "COMPLETE" for v in S.values()), arms=arms, paired=pairs, axes=axes, anchor_determinism=anchor_det,
               sessions={"|".join(map(str, k)): {kk: vv for kk, vv in v.items() if kk not in ("curve_nodes", "curve_trans")} for k, v in S.items()}, curves={"|".join(map(str, k)): dict(nodes=v["curve_nodes"], trans=v["curve_trans"]) for k, v in S.items()})
    Path(_a.out).write_text(json.dumps(out, indent=1)); print(json.dumps(dict(n=len(S), complete=out["complete"], arms={a: {k: v for k, v in x.items() if k in ("sessions", "partial", "nodes", "transitions", "tool_tips", "fixture_tips", "onsets", "passive_tips", "auc_nodes", "tippable_decisions", "decisions", "gmap_edges", "gmap_tips")} for a, x in arms.items()}, paired={k: {m: v[m] for m in ("n", "nodes", "transitions", "tool_tips", "auc_nodes")} for k, v in pairs.items()}, anchor=anchor_det)))


if __name__ == "__main__":
    main()
