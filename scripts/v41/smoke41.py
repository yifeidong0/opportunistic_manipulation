"""Phase 4.1 frozen development panel SMOKE41 (PLAN_41 §2.1): 96 scenes of FINAL311 (480) inside a hash-admitted subset of tool and target
CATEGORIES (ONTOLOGY_311 tool_super / target_category), fixed before any Phase 4.1 model exists.
Rule (pre-registered): categories are ordered by sha256('smoke41|tool|<cat>') and sha256('smoke41|target|<cat>'); start with ceil(1/5) of each
list (2 of 8 tool categories, 3 of 14 target categories); while any stratum311 (ID / unseen instance / unseen category) has fewer than 32
admitted scenes (tool AND target category admitted), add the next category of the list whose admitted-scene fraction is smaller. Then pick 96
scenes inside the admitted pool: 32 per stratum311, family x fixture-presence cells proportional inside the stratum (largest remainder), each cell in
sha256('smoke41|<id>') order. Gate D micro-panel = 8 per stratum, cells proportional to the panel's cells (largest remainder), first in the same order.
The admitted categories also define the Phase 4.1 development data: play contexts whose tool and target categories are both admitted.
Writes docs/cross_effector_wm_4_1/SMOKE41_ids.txt, SMOKE41_gateD_ids.txt, results/phase_4_1/manifests/smoke41.json and
results/phase_4_1/analysis/smoke41_coverage.json (incl. the Anchor-MPC FINAL311 records on the panel = previously evaluated reference).
  python3 scripts/v41/smoke41.py"""
import hashlib, json, math, os
from collections import Counter, defaultdict
from pathlib import Path

D = Path("docs/cross_effector_wm_4_1"); R = Path("results/phase_4_1"); M = json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text()); ONT = json.loads(Path("docs/cross_effector_wm_3_11/ONTOLOGY_311.json").read_text())
T = M["trials"]; TS = ONT["tool_super"]; TC = ONT["target_category"]; N = 96; N_D = 24; MIN_STRATUM = 32
h = lambda s: hashlib.sha256(s.encode()).hexdigest()


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(f.suffix + ".tmp"); t.write_text(json.dumps(obj, indent=1) if not isinstance(obj, str) else obj); os.replace(t, f)


def admitted(tc, oc):
    return [t for t in T if TS[t["tool"]] in tc and TC[t["asset"]] in oc]


def main():
    tcats = sorted({TS[t["tool"]] for t in T}, key=lambda c: h(f"smoke41|tool|{c}")); ocats = sorted({TC[t["asset"]] for t in T}, key=lambda c: h(f"smoke41|target|{c}"))
    n_t = math.ceil(len(tcats) / 5); n_o = math.ceil(len(ocats) / 5); steps = []
    while True:
        tc = tcats[:n_t]; oc = ocats[:n_o]; A = admitted(tc, oc); per = Counter(t["stratum311"] for t in A); steps.append(dict(n_tool_cats=n_t, n_target_cats=n_o, admitted=len(A), per_stratum=dict(per)))
        if all(per.get(s, 0) >= MIN_STRATUM for s in ("id", "instance_ood", "category_ood")):
            break
        ft = sum(1 for t in T if TS[t["tool"]] in tc) / len(T); fo = sum(1 for t in T if TC[t["asset"]] in oc) / len(T)
        if n_t >= len(tcats) and n_o >= len(ocats):
            break
        if (ft <= fo and n_t < len(tcats)) or n_o >= len(ocats):
            n_t += 1
        else:
            n_o += 1
    cells = defaultdict(list)
    for t in A:
        cells[(t["stratum311"], t["family"], int(t["n_fix"] > 0))].append(t["id"])
    base = {}
    for s_ in ("id", "instance_ood", "category_ood"):                                              # 32 scenes per stratum; family x fixture cells proportional inside the stratum
        ks = [k for k in cells if k[0] == s_]; n_s = sum(len(cells[k]) for k in ks); quota = {k: len(cells[k]) * (N // 3) / n_s for k in ks}; b = {k: int(q) for k, q in quota.items()}; rem = N // 3 - sum(b.values())
        for k in sorted(quota, key=lambda k: -(quota[k] - b[k]))[:rem]:
            b[k] += 1
        base.update(b)
    key = lambda i: h(f"smoke41|{i}"); sel = []; detail = {}; gd = []
    for k, ids in sorted(cells.items()):
        pick = sorted(ids, key=key)[:base[k]]; sel += pick; detail["|".join(map(str, k))] = dict(admitted=len(ids), picked=len(pick))
    bd = {}
    for s_ in ("id", "instance_ood", "category_ood"):                                              # Gate D: 8 per stratum, same proportional rule
        ks = [k for k in detail if k.startswith(s_ + "|")]; qd = {k: detail[k]["picked"] * (N_D // 3) / (N // 3) for k in ks}; b = {k: int(q) for k, q in qd.items()}; remd = N_D // 3 - sum(b.values())
        for k in sorted(qd, key=lambda k: -(qd[k] - b[k]))[:remd]:
            b[k] += 1
        bd.update(b)
    for k, ids in sorted(cells.items()):
        kk = "|".join(map(str, k)); gd += sorted(ids, key=key)[:bd[kk]]; detail[kk]["gateD"] = bd[kk]
    sel = sorted(sel, key=key); gd = sorted(gd, key=key); assert len(sel) == N and len(set(sel)) == N and len(gd) == N_D and set(gd) <= set(sel)
    MAN = {t["id"]: t for t in T}; S = [MAN[i] for i in sel]
    cov = dict(n=N, n_gateD=N_D, admitted_scenes=len(A), tool_categories=tc, target_categories=oc, frac_tool_categories=len(tc) / len(tcats), frac_target_categories=len(oc) / len(ocats),
               frac_scenes_tool_admitted=sum(1 for t in T if TS[t["tool"]] in tc) / len(T), frac_scenes_target_admitted=sum(1 for t in T if TC[t["asset"]] in oc) / len(T), growth=steps,
               panel={k: dict(Counter(f(t) for t in S)) for k, f in dict(stratum311=lambda t: t["stratum311"], family=lambda t: t["family"], task_class=lambda t: t["task_class"], n_fix=lambda t: t["n_fix"], support_change=lambda t: bool((t.get("rot") or {}).get("support_change")) or "transition" in t["task_class"], region=lambda t: t["region"], constraint=lambda t: t["constraint"], tool_category=lambda t: TS[t["tool"]], target_category=lambda t: TC[t["asset"]]).items()},
               unique_tools=len({t["tool"] for t in S}), unique_targets=len({t["asset"] for t in S}), unique_tools_full=len({t["tool"] for t in T}), unique_targets_full=len({t["asset"] for t in T}), cells=detail)
    # Anchor-MPC (FINAL311 records, previously evaluated) on the panel
    anc = Path("results/phase_3_11/eval/final/anchor311"); rec = {}
    for i in sel:
        f = anc / f"{i}.json"
        if f.exists():
            r = json.loads(f.read_text()); rec[i] = dict(success=bool(r.get("success")), invalid=bool(r.get("invalid_start")), lost=("lost" in (r.get("reason") or "")) or r.get("drop_tick") is not None, face="transition" in MAN[i]["task_class"])
    val = {i: r for i, r in rec.items() if not r["invalid"]}
    cov["anchor311_on_panel"] = dict(records=len(rec), valid=len(val), success=sum(r["success"] for r in val.values()), lost=sum(r["lost"] for r in val.values()), face_valid=sum(r["face"] for r in val.values()), face_success=sum(r["success"] for r in val.values() if r["face"]),
                                     by_stratum={s: [sum(1 for i, r in val.items() if r["success"] and MAN[i]["stratum311"] == s), sum(1 for i, r in val.items() if MAN[i]["stratum311"] == s)] for s in ("id", "instance_ood", "category_ood")})
    gdv = {i: r for i, r in val.items() if i in set(gd)}; cov["anchor311_on_gateD"] = dict(valid=len(gdv), success=sum(r["success"] for r in gdv.values()))
    D.mkdir(parents=True, exist_ok=True); atomic("\n".join(sel) + "\n", D / "SMOKE41_ids.txt"); atomic("\n".join(gd) + "\n", D / "SMOKE41_gateD_ids.txt")
    atomic(dict(kind="smoke41", rule=__doc__.split("\n")[2:10], manifest_sha=M.get("sha256"), ontology_sha=ONT.get("sha256"), tool_categories=tc, target_categories=oc, ids=sel, gateD_ids=gd, cells=detail), R / "manifests/smoke41.json")
    atomic(cov, R / "analysis/smoke41_coverage.json")
    print(json.dumps({k: v for k, v in cov.items() if k not in ("cells", "growth")}, indent=1)); print("growth", steps)


if __name__ == "__main__":
    main()
