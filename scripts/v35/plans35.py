"""Phase 3.5 mosaic plans (curated qualitative evidence from counted records; never a rate). Nine panels, no blank slot, 1.0x.
  main      : the final controller on the core. Panels 1-6: trials whose tool or object was development-exposed in Phase 3.5 (smoke tools / dev
              objects); panels 7-9: trials whose tool AND object were never used in Phase 3.5 development or training. Strata mixed inside panels
              (dealt round robin over (stratum, fixture)); per panel first two thirds successes, then failures.
  compare   : the same core tasks under the legacy baseline (a1f), the final controller and the final controller with the learned TG selection
              (when run): slot = three tasks (rows), columns = a1f / final / final+TG; tasks where the final succeeds and a1f fails first, then the
              reverse, then the rest (same-task comparison; curated order).
  modes     : the final controller's contact-mode sequences: panels 1-3 complete support -> rotate -> release -> settle sequences, 4-6 contact
              lost -> recovered, 7-9 pivot slip / fall-back / abort (matched failures); from core and confirmation records with skill events.
  selection : selection-suite tasks where the universal fixed configuration, the geometry rule and the learned TG selector chose different
              configurations: columns = fixed / geometry / TG, rows = tasks; TG-success-and-fixed-failure first, then the reverse, then the rest.
  python scripts/v35/plans35.py --kind main --ctrl t35 --name main --target-s 420"""
import argparse, json
from pathlib import Path

D = Path("docs/cross_effector_wm_3_5"); RES = Path("results/phase_3_5"); CAT = json.load(open(D / "CATALOG_35.json")); SM = json.load(open(D / "MANIFEST_35_smoke.json"))
DEV_TOOLS = set(CAT["smoke6"]); DEV_OBJS = set(SM["objects"]); TN = lambda t: t[8:].replace("phillips_screwdriver", "screwdriver").replace("_", " ")


def rec(set_, ctrl, x):
    f = RES / "eval" / set_ / ctrl / f"{x}.json"; return json.load(open(f)) if f.exists() else None


def shown(r, cap=600):
    return min(len(r["log"]["q"]), cap + 1)


def deal(items, n_pan, key):
    by = {}
    for x in items:
        by.setdefault(key(x), []).append(x)
    order = []; ks = sorted(by, key=str)
    while any(by[k] for k in ks):
        for k in ks:
            if by[k]:
                order.append(by[k].pop(0))
    return [order[j::n_pan] for j in range(n_pan)]


def fit_slots(panels_ok, panels_fail, target_s, getrec):
    best = None
    for N in range(2, 200):
        n_ok = round(2 * N / 3); n_f = N - n_ok
        if any(len(o) < n_ok or len(f) < n_f for o, f in zip(panels_ok, panels_fail)):
            break
        cols = [o[:n_ok] + f[:n_f] for o, f in zip(panels_ok, panels_fail)]; enc = sum(max(shown(getrec(c[k])) for c in cols) for k in range(N)) / 10 + 0.4 * N; best = (N, n_ok, cols, enc)
        if enc >= target_s:
            break
    return best


def lab(r, prefix=""):
    return f"{prefix}{TN(r['tool'])} :{r['grasp_id'].split(':')[-1]} · {r.get('constraint') or 'no fixture'} · {r['family'][:6]} {r.get('stratum') or 'pos'} · {'success' if r['success'] else 'failure'}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kind", required=True); ap.add_argument("--ctrl", required=True); ap.add_argument("--base", default="a1f"); ap.add_argument("--name", required=True); ap.add_argument("--target-s", type=float, default=420); ap.add_argument("--max-slots", type=int, default=0)
    ap.add_argument("--style", default="slimforce"); a = ap.parse_args(); out = RES / "videos" / a.name; out.mkdir(parents=True, exist_ok=True); M = {t["id"]: t for t in json.load(open(D / "MANIFEST_35_full.json"))["trials"]}; panels = []; rule = ""
    valid = lambda r: r is not None and r.get("log") and r.get("init_status") != "init_collision"
    if a.kind == "main":
        items = []
        for tid in M:
            r = rec("core", a.ctrl, tid)
            if valid(r):
                items.append((tid, r, (r["tool"] in DEV_TOOLS or r["asset"] in DEV_OBJS)))
        key = lambda it: (it[1].get("stratum") or "pos", it[1].get("constraint"))
        exp = [it for it in items if it[2]]; held = [it for it in items if not it[2]]
        po = deal([it for it in exp if it[1]["success"]], 6, key) + deal([it for it in held if it[1]["success"]], 3, key); pf = deal([it for it in exp if not it[1]["success"]], 6, key) + deal([it for it in held if not it[1]["success"]], 3, key)
        best = fit_slots(po, pf, a.target_s, lambda it: it[1]); assert best is not None, "not enough episodes"; N, n_ok, cols, enc = best
        for j in range(9):
            panels.append(dict(title=("development-exposed tool/object" if j < 6 else "held out from Phase 3.5 development"), episodes=[dict(set="core", ctrl=a.ctrl, id=it[0], label=lab(it[1])) for it in cols[j][:N]]))
        rule = f"{a.ctrl} on the core; panels 1-6 development-exposed tool or object, 7-9 never used in Phase 3.5 development; per panel first {n_ok} of {N} slots successes, then failures; dealt round robin over (stratum, fixture)"
    elif a.kind == "compare":
        sel = json.load(open(RES / "scores/selections.json")) if (RES / "scores/selections.json").exists() else None; rows = []
        for tid in M:
            r0 = rec("core", a.base, tid); r1 = rec("core", a.ctrl, tid); r2 = rec("selection", a.ctrl, f"{tid}__{sel['arms']['TG'][tid].replace(':', '-')}") if sel else None
            if valid(r0) and valid(r1) and (valid(r2) or sel is None):
                rows.append((tid, r0, r1, r2))
        rows.sort(key=lambda x: (0 if (x[2]["success"] and not x[1]["success"]) else 1 if (x[1]["success"] and not x[2]["success"]) else 2, x[0])); N = max(2, min(len(rows) // 3, a.max_slots or 12))
        cols = [[rows[3 * k + j] for k in range(N)] for j in range(3)]
        for j in range(3):
            for ci, (cname, cset, cctrl, idx) in enumerate((("legacy baseline (a1f)", "core", a.base, 1), (f"final ({a.ctrl})", "core", a.ctrl, 2), (f"final + learned TG selection", "selection", a.ctrl, 3))):
                eps = []
                for x in cols[j]:
                    r = x[idx]
                    if r is None:
                        r = x[2]; cset_ = "core"; cctrl_ = a.ctrl; eid = x[0]
                    else:
                        cset_ = cset; cctrl_ = cctrl; eid = x[0] if cset == "core" else f"{x[0]}__{sel['arms']['TG'][x[0]].replace(':', '-')}"
                    eps.append(dict(set=cset_, ctrl=cctrl_, id=eid, label=lab(r, f"{cname.split(' ')[0]}: ")))
                panels.append(dict(title=f"{cname} · task row {j + 1}", episodes=eps))
        rule = "same core tasks per row; columns baseline / final / final+TG; tasks where the final succeeds and the baseline fails first, then the reverse, then the rest"
    elif a.kind == "modes":
        items = []
        for set_ in ("core", "confirm"):
            for f in sorted((RES / "eval" / set_ / a.ctrl).glob("*.json")) if (RES / "eval" / set_ / a.ctrl).exists() else []:
                r = json.load(open(f)); sk = (r.get("planner") or {}).get("skill") or {}; ev = sk.get("events") or []
                if not valid(r) or not ev:
                    continue
                kinds = {e.get("ev") for e in ev}; stages = [e.get("stage") for e in ev if e.get("ev") == "stage"]
                cls = "recovered" if ("recover" in kinds and "RELEASE" in stages) else "complete" if ("RELEASE" in stages and "SETTLE" in stages) else "failed" if ("abort" in kinds or (sk.get("outcome") or {}).get("fell_back")) else None
                if cls:
                    items.append((set_, f.stem, r, cls))
        groups = {c: [it for it in items if it[3] == c] for c in ("complete", "recovered", "failed")}; N = max(1, min(a.max_slots or 6, *[max(1, len(groups[c]) // 3) for c in groups]))
        for c, title in (("complete", "complete support → rotate → release → settle (no recovery)"), ("recovered", "contact lost → recovered → release"), ("failed", "pivot slip / fall-back / abort (matched failure)")):
            g = sorted(groups[c], key=lambda it: (not it[2]["success"], it[1]))
            for j in range(3):
                eps = [dict(set=it[0], ctrl=a.ctrl, id=it[1], label=lab(it[2], f"{c}: ")) for it in g[j::3][:N]]
                assert len(eps) == N, f"not enough '{c}' episodes for {N} slots"
                panels.append(dict(title=title, episodes=eps))
        rule = "skill-event classes from the records' mode logs; successes first inside each class"
    elif a.kind == "selection":
        sel = json.load(open(RES / "scores/selections.json")); rows = []
        for tid in M:
            cf = {arm: sel["arms"][arm][tid] for arm in ("fixed", "geo", "TG")}
            if len(set(cf.values())) < 3:
                continue
            R = {arm: rec("selection", a.ctrl, f"{tid}__{cf[arm].replace(':', '-')}") for arm in cf}
            if all(valid(r) for r in R.values()):
                rows.append((tid, cf, R))
        rows.sort(key=lambda x: (0 if (x[2]["TG"]["success"] and not x[2]["fixed"]["success"]) else 1 if (x[2]["fixed"]["success"] and not x[2]["TG"]["success"]) else 2, x[0])); N = max(2, min(len(rows) // 3, a.max_slots or 10))
        for j in range(3):
            for arm, title in (("fixed", "universal fixed"), ("geo", "geometry rule"), ("TG", "learned TG")):
                panels.append(dict(title=f"{title} · task row {j + 1}", episodes=[dict(set="selection", ctrl=a.ctrl, id=f"{x[0]}__{x[1][arm].replace(':', '-')}", label=lab(x[2][arm], f"{title}: ")) for x in [rows[3 * k + j] for k in range(N)]]))
        rule = "selection-suite tasks where fixed / geometry / TG chose three different configurations; TG-success-fixed-failure first, then the reverse, then the rest"
    plan = dict(name=a.name, out=str(out), title=a.kind, rule=rule, style=a.style, panels=panels); (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(a.name, "slots", min(len(p["episodes"]) for p in panels), "rule:", rule)


if __name__ == "__main__":
    main()
