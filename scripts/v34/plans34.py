"""Phase 3.4 mosaic plans (curated qualitative evidence from counted records; never a rate). Every plan has nine panels and no blank slot.
  overall  : one selector's test episodes (default wm_TGF), dealt round robin over (chosen tool, task stratum) to nine panels; per panel the first
             two thirds of the slots are successes, the rest failures (CLAUDE.md); episodes with a manipulation log only (acquisition failures have none).
  ranking  : dev crossed matrix, one dev task per slot, panel k = the configuration the world model ranks k-th for that task (frozen variant), so a
             row of panels shows how outcome changes down the ranking; informative tasks (mixed outcomes), all shown in task order.
  compare  : test tasks where the universal fixed configuration, the geometry selector and the WM selector chose different configurations; slot = three
             tasks (rows), columns = fixed / geometry / WM; tasks where WM succeeds and fixed fails first, then the reverse, then the rest.
  fixture  : test episodes where a WM arm installed a wall (any arm), dealt round robin over (tool, stratum); successes first; force style.
  transfer : WM TGF on the transfer objects (if run).
  python scripts/v34/plans34.py --kind overall --sel main --name ours --target-s 420"""
import argparse, json
from pathlib import Path

import numpy as np
import sys
sys.path.insert(0, "scripts/v34")
from lib34 import BYID, CID, RES, TOOLS, J, admissible, eff, exec_id, load_scores, tasks

FIXN = dict(none="no fixture", wall_px="wall +x", wall_my="wall -y"); TN = {t: t[8:].replace("phillips_screwdriver", "screwdriver") for t in TOOLS}


def cname(cid):
    c = BYID[cid]; return f"{TN[c['tool']]} :{c['grasp_id'].split(':')[1]} · {FIXN[c['fixture']]}"


def rec(set_, x):
    f = RES / "eval" / set_ / "physical" / f"{x}.json"; return json.load(open(f)) if f.exists() else None


def shown(r, cap=600):
    return min(len(r["log"]["q"]), cap + 1)


def deal(items, n_pan, key):
    by = {}
    for x in items:
        by.setdefault(key(x), []).append(x)
    order = []; ks = sorted(by)
    while any(by[k] for k in ks):
        for k in ks:
            if by[k]:
                order.append(by[k].pop(0))
    return [order[j::n_pan] for j in range(n_pan)]


def fit_slots(panels_ok, panels_fail, target_s):
    """Largest N (2/3 successes then 1/3 failures per panel) with every slot filled, capped by the target duration."""
    best = None
    for N in range(2, 200):
        n_ok = round(2 * N / 3); n_f = N - n_ok
        if any(len(o) < n_ok or len(f) < n_f for o, f in zip(panels_ok, panels_fail)):
            break
        cols = [o[:n_ok] + f[:n_f] for o, f in zip(panels_ok, panels_fail)]; enc = sum(max(shown(c[k][2]) for c in cols) for k in range(N)) / 10 + 0.4 * N; best = (N, n_ok, cols, enc)
        if enc >= target_s:
            break
    return best


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kind", required=True); ap.add_argument("--sel", default="main"); ap.add_argument("--selector", default="wm_TGF"); ap.add_argument("--name", required=True); ap.add_argument("--target-s", type=float, default=420.0); ap.add_argument("--max-slots", type=int, default=0); a = ap.parse_args()
    out = RES / "videos" / a.name; out.mkdir(parents=True, exist_ok=True); SEL = json.load(open(RES / f"selections_{a.sel}.json")) if (RES / f"selections_{a.sel}.json").exists() else None; Tm = {t["id"]: t for t in tasks()}; panels = []
    if a.kind in ("overall", "fixture", "transfer"):
        set_ = "test" if a.kind != "transfer" else "xfer"; items = []
        for tid, s in SEL["per_task"].items():
            keys = ([a.selector] if a.selector in s else []) if a.kind != "fixture" else [k for k in ("wm_F", "wm_TF", "wm_GF", "wm_TGF") if k in s and BYID[s[k]]["fixture"] != "none"]
            for k in keys[:1]:
                x = exec_id(tid, s[k]); r = rec(set_, x)
                if r is not None and r.get("log") and not r.get("acquisition_failed"):
                    items.append((x, tid, r, s[k]))
        key = lambda it: (BYID[it[3]]["tool"], Tm[it[1]]["strat"])
        po = deal([it for it in items if it[2]["success"]], 9, key); pf = deal([it for it in items if not it[2]["success"]], 9, key); best = fit_slots(po, pf, a.target_s)
        assert best is not None, "not enough episodes for a no-blank 3x3"
        N, n_ok, cols, enc = best
        for j in range(9):
            panels.append(dict(title=f"panel {j + 1}", episodes=[dict(set=set_, id=it[0], label=f"{'WM chose' if a.selector.startswith('wm') else a.selector + ':'} {cname(it[3])} · {Tm[it[1]]['strat']} · {'success' if it[2]['success'] else 'failure'}") for it in cols[j]]))
        rule = f"selector {a.selector} on {set_}; per panel first {n_ok} of {N} slots successes, then failures; dealt round robin over (tool, stratum)"
    elif a.kind == "ranking":
        S, _ = load_scores([0]); var = SEL["variant"]; rows = []
        for t in tasks("dev"):
            C = [c for c in CID if admissible(t, c)]; R_ = {c: rec("dev", exec_id(t["id"], c)) for c in C}
            if any(v is None for v in R_.values()) or t["id"] not in S:
                continue
            y = [R_[c]["success"] for c in C]
            if not (0 < np.mean(y) < 1):
                continue
            order = sorted(C, key=lambda c: J(S[t["id"]][c], var, BYID[c]["grasp_id"]))[:9]
            if all(R_[c].get("log") for c in order):
                rows.append((t, order, R_))
        if a.max_slots and len(rows) > a.max_slots:                             # spread over strata (round robin in task order), no outcome-based pick
            by = {}
            for r_ in rows:
                by.setdefault(r_[0]["strat"], []).append(r_)
            pick = []; ks = sorted(by)
            while len(pick) < a.max_slots and any(by[k] for k in ks):
                for k in ks:
                    if by[k] and len(pick) < a.max_slots:
                        pick.append(by[k].pop(0))
            rows = sorted(pick, key=lambda r_: r_[0]["id"])
        for j in range(9):
            panels.append(dict(title=f"WM rank {j + 1}", episodes=[dict(set="dev", id=exec_id(t["id"], o[j]), label=f"rank {j + 1}/{len([c for c in CID if admissible(t, c)])} · {cname(o[j])} · {t['strat']} · {'success' if R_[o[j]]['success'] else 'failure'}") for t, o, R_ in rows]))
        rule = f"dev crossed matrix, informative tasks; panel k = k-th configuration by the frozen WM score {var}"
    elif a.kind == "universal":                                                # block-B tasks where the two universal configurations disagree, in the measured proportion
        T0, T1 = [], []
        for tid, s in SEL["per_task"].items():
            if Tm[tid].get("block") != "B" or not all(k in s for k in ("fixed", "wm_univ", "wm_TGF")):
                continue
            cs = [s["fixed"], s["wm_univ"], s["wm_TGF"]]; R_ = [rec("test", exec_id(tid, c)) for c in cs]
            if any(r is None or not r.get("log") for r in R_) or R_[0]["success"] == R_[1]["success"] or len(set(cs)) < 3:
                continue
            (T0 if R_[1]["success"] else T1).append((tid, cs, R_))
        n_rows = 3 * (a.max_slots or 4); n1 = max(1, round(n_rows * len(T1) / max(1, len(T0) + len(T1)))); T = sorted(T0)[:n_rows - n1] + sorted(T1)[:n1]; T = T[:3 * (len(T) // 3)]
        names = ["universal fixed (dev outcomes)", "universal by WM average", "WM per task"]
        for row in range(3):
            for col in range(3):
                panels.append(dict(title=names[col], episodes=[dict(set="test", id=exec_id(T[3 * k + row][0], T[3 * k + row][1][col]), label=f"{names[col]}: {cname(T[3 * k + row][1][col])} · {Tm[T[3 * k + row][0]]['strat']} · {'success' if T[3 * k + row][2][col]['success'] else 'failure'}") for k in range(len(T) // 3)]))
        rule = f"block-B tasks where the two universal configurations disagree ({len(T0)} where only the WM-average choice succeeds, {len(T1)} where only the dev-outcome choice succeeds); rows sampled in that proportion; columns = dev-outcome universal / WM-average universal / WM per task (three different configurations)"
    elif a.kind == "compare":
        T = []
        for tid, s in SEL["per_task"].items():
            cs = [s.get("fixed"), s.get("geo"), s.get("wm_TGF")]
            if None in cs or len(set(cs)) < 3:                                  # three different configurations on the same task (no episode shown twice)
                continue
            R_ = [rec(SEL["split"], exec_id(tid, c)) for c in cs]
            if any(r is None or not r.get("log") for r in R_):
                continue
            pri = 0 if (R_[2]["success"] and not R_[0]["success"]) else (2 if (R_[0]["success"] and not R_[2]["success"]) else 1); T.append((pri, tid, cs, R_))
        T.sort(key=lambda x: (x[0], x[1])); names = ["universal fixed", "geometry selector", "WM selector (ours)"]
        if a.max_slots:                                                        # balanced: WM-only successes and fixed-only successes in equal numbers first, then the rest
            cap = 3 * a.max_slots; g0 = [x for x in T if x[0] == 0]; g2 = [x for x in T if x[0] == 2]; g1 = [x for x in T if x[0] == 1]; k = min(len(g0), len(g2), cap // 3)
            T = g0[:k] + g2[:k] + g1[:max(0, cap - 2 * k)]; T = (T + g0[k:] + g2[k:])[:cap] if len(T) < cap else T
        n = 3 * (len(T) // 3); T = T[:n]
        for row in range(3):
            for col in range(3):
                panels.append(dict(title=names[col], episodes=[dict(set=SEL["split"], id=exec_id(T[3 * k + row][1], T[3 * k + row][2][col]), label=f"{names[col]}: {cname(T[3 * k + row][2][col])} · {Tm[T[3 * k + row][1]]['strat']} · {'success' if T[3 * k + row][3][col]['success'] else 'failure'}") for k in range(n // 3)]))
        rule = "rows = three different test tasks per slot; columns = universal fixed / geometry / WM on the same task (three different configurations); equal numbers of tasks where only the WM choice succeeds and where only the fixed choice succeeds come first, then other tasks"
    elif a.kind in ("tools", "fixtures"):                                       # dev crossed matrix: one choice varies inside a row, the other two fixed
        rows = []; Td = tasks("dev")
        for t in Td:
            if a.kind == "fixtures":
                for t_ in TOOLS:
                    for g in [c["grasp_id"] for c in BYID.values() if c["tool"] == t_ and c["fixture"] == "none"]:
                        cs = [f"{t_[4:]}|{g.split(':')[1]}|{f}" for f in ("none", "wall_px", "wall_my")]
                        if not all(admissible(t, c) for c in cs):
                            continue
                        R_ = [rec("dev", exec_id(t["id"], c)) for c in cs]
                        if any(r is None or not r.get("log") for r in R_) or len({r["success"] for r in R_}) < 2:
                            continue
                        support = any(r["success"] and (r.get("env_ticks") or 0) > 20 for r in R_[1:]) and not R_[0]["success"]
                        rows.append((0 if support else (2 if R_[0]["success"] else 1), t["id"] + t_, t, cs, R_))
            else:
                ref = {t_: next(c for c in BYID if BYID[c]["tool"] == t_ and BYID[c]["fixture"] == "none" and BYID[c]["grasp_id"] == SEL["gref"][t_]) for t_ in TOOLS}
                R_ = {t_: rec("dev", exec_id(t["id"], ref[t_])) for t_ in TOOLS}
                if any(r is None or not r.get("log") for r in R_.values()):
                    continue
                ok = [t_ for t_ in TOOLS if R_[t_]["success"]]; bad = [t_ for t_ in TOOLS if not R_[t_]["success"]]
                if ok and bad:
                    pick = (ok + bad)[:3] if len(ok) >= 2 else ok[:1] + bad[:2]; pick = sorted(pick, key=TOOLS.index)
                    rows.append((0, t["id"], t, [ref[t_] for t_ in pick], [R_[t_] for t_ in pick]))
        by = {}
        for r_ in sorted(rows, key=lambda x: (x[0], x[1])):
            by.setdefault(r_[2]["id"], r_)                                     # at most one row per task
        rows = sorted(by.values(), key=lambda x: (x[0], x[1]))
        n = 3 * min(len(rows) // 3, a.max_slots or 99); rows = rows[:n]
        for row in range(3):
            for col in range(3):
                panels.append(dict(title=f"row {row + 1} col {col + 1}", episodes=[dict(set="dev", id=exec_id(rows[3 * k + row][2]["id"], rows[3 * k + row][3][col]), label=f"{cname(rows[3 * k + row][3][col])} · {rows[3 * k + row][2]['strat']} · {'success' if rows[3 * k + row][4][col]['success'] else 'failure'}") for k in range(n // 3)]))
        rule = ("rows = three dev tasks per slot; columns = no fixture / wall +x / wall -y with the same tool and grasp; rows where a wall succeeds with fixture contact and no fixture fails first, then rows where no fixture succeeds and a wall fails" if a.kind == "fixtures"
                else "rows = three dev tasks per slot; columns = three different tools (each with its reference grasp, no fixture) on the same task, at least one success and one failure per row")
    plan = dict(name=a.name, out=str(out), title=a.kind, rule=rule, style="slimforce", panels=panels); (out / "plan.json").write_text(json.dumps(plan, indent=1)); print(a.name, a.kind, "slots", min(len(p["episodes"]) for p in panels), rule)


if __name__ == "__main__":
    main()
