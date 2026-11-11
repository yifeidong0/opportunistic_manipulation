"""Phase 3.6 mosaic / comparison plans from counted eval36 records (curated qualitative evidence, never a rate). Consumed by scripts/v36/mosaic36.py.
  main      : one controller on one set (default core): nine panels, every slot a distinct real episode, per panel the first two thirds successes then
              failures; panels 1-6 trials whose target AND tool are training-split (manifest cell), panels 7-9 trials with a test target or a test tool;
              inside a panel episodes are dealt round robin over (fixture height, object, tool) so that panels are diversified. A set without a
              train/test split (smoke / cross / deploy) fills all nine panels from one pool and says so in the rule.
  compare   : the same trial under two or three controllers side by side (columns = controllers, one row per trial, synchronised scene): rows where
              the first controller succeeds and the second fails first, then the reverse, then the rest.
  factorial : effector x fixture quartets of one controller (2x2: tool+fixture = core record of <base_id>; tool/no fixture, bare+fixture,
              bare/no fixture = eval/factorial/<ctrl>/<base_id>__tool_none|bare_fix|bare_none): rows with the full quartet; tool+fixture success and
              bare/no-fixture failure first, then by number of successes.
  python scripts/v36/plans36.py --kind main --ctrl ours36 --name main --target-s 420
  python scripts/v36/plans36.py --kind compare --ctrls ours36 a2rk_ref kpam36 --name cmp3 --max-slots 12
  python scripts/v36/plans36.py --kind factorial --ctrl ours36 --name quartet --max-slots 10"""
import argparse, json, sys
from pathlib import Path

HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parent))
D = Path("docs/cross_effector_wm_3_6"); RES = Path("results/phase_3_6")
METHOD = {"a2rk_ref": "Reference — Phase 3.5 controller (W32 model)", "ours36": "Ours — explicit filter + edge risk + graph-trained low-fixture model (W36-G)", "ours36_w32": "Ours (planner) with the reference model W32",
          "ours36_u": "Ablation — uniform-play model (W36-U)", "ours36_nostage": "Ablation — no goal staging", "ours36_legacyfilter": "Ablation — legacy filter fallbacks", "ours36_e0": "Ablation — no edge risk",
          "ours36_rand": "Ablation — random feasible ranking", "pddm36": "Baseline — PDDM optimizer adaptation (W32)", "kpam36": "Baseline — kPAM-inspired contact-frame feedback"}
COND_T = dict(tool_fix="tool + fixture", tool_none="tool, no fixture", bare_fix="bare gripper + fixture", bare_none="bare gripper, no fixture")


def rec(set_, ctrl, x):
    f = RES / "eval" / set_ / ctrl / f"{x}.json"; return json.load(open(f)) if f.exists() else None


def valid(r):
    return r is not None and bool(r.get("log")) and r.get("init_status") != "init_collision"


def shown(r, cap=600):
    return min(len(r["log"]["q"]), cap + 1)


def tool_name(t):
    import re
    return "bare" if t == "bare" else re.sub(r"^ycb:\d{3}(-[a-z])?_", "", t).replace("phillips_screwdriver", "screwdriver").replace("_", " ")


def lab(r, prefix=""):
    eff = "bare gripper" if r["tool"] == "bare" else f"{tool_name(r['tool'])} :{str(r['grasp_id']).split(':')[-1]}"; fx = r.get("fixtures") or []
    fxl = f"{(r.get('constraint') or 'fixture').replace('_', ' ')} {round(1000 * float(r.get('height_m') or 0))} mm" if fx else "no fixture"
    return f"{prefix}{eff} · {fxl} · {r['family'][:6]} {r.get('stratum') or 'pos'} · {'success' if r['success'] else 'failure'}"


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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--kind", required=True, choices=["main", "compare", "factorial"]); ap.add_argument("--ctrl", default="ours36"); ap.add_argument("--ctrls", nargs="+", default=None); ap.add_argument("--set", default="core")
    ap.add_argument("--name", required=True); ap.add_argument("--target-s", type=float, default=420); ap.add_argument("--max-slots", type=int, default=0); ap.add_argument("--style", default="slimforce"); a = ap.parse_args()
    out = RES / "videos" / a.name; out.mkdir(parents=True, exist_ok=True); M = {t["id"]: t for t in json.load(open(D / f"MANIFEST_36_{a.set}.json"))["trials"]}; plan = dict(name=a.name, out=str(out), title=a.kind, style=a.style)
    if a.kind == "main":
        items = []
        for tid, t in M.items():
            r = rec(a.set, a.ctrl, tid); c = t.get("cell") or {}
            if valid(r):
                items.append((tid, r, (c.get("target") == "train" and c.get("tool") == "train"), ("target" in c and "tool" in c)))
        key = lambda it: (round(1000 * float(it[1].get("height_m") or 0)), it[1]["asset"], it[1]["tool"]); split = all(it[3] for it in items) and any(not it[2] for it in items)
        if split:
            seen = [it for it in items if it[2]]; held = [it for it in items if not it[2]]
            po = deal([it for it in seen if it[1]["success"]], 6, key) + deal([it for it in held if it[1]["success"]], 3, key); pf = deal([it for it in seen if not it[1]["success"]], 6, key) + deal([it for it in held if not it[1]["success"]], 3, key)
            titles = ["training object and training tool"] * 6 + ["test object or test tool"] * 3
        else:
            po = deal([it for it in items if it[1]["success"]], 9, key); pf = deal([it for it in items if not it[1]["success"]], 9, key); titles = [f"{a.set} set (no train/test split)"] * 9
        best = fit_slots(po, pf, a.target_s, lambda it: it[1]); assert best is not None, "not enough episodes"; N, n_ok, cols, enc = best
        if a.max_slots:
            N = min(N, a.max_slots); n_ok = round(2 * N / 3); cols = [c[:n_ok] + [x for x in c if not x[1]["success"]][:N - n_ok] for c in cols]
        plan["panels"] = [dict(title=titles[j], episodes=[dict(set=a.set, ctrl=a.ctrl, id=it[0], label=lab(it[1])) for it in cols[j][:N]]) for j in range(9)]
        plan["rule"] = f"{METHOD.get(a.ctrl, a.ctrl)} ({a.ctrl}) on the {a.set} set; " + ("panels 1-6 training object and training tool, 7-9 test object or test tool (manifest cells); " if split else "no train/test split in this set, nine panels from one pool; ") + f"per panel first {n_ok} of {N} slots successes, then failures; dealt round robin over (fixture height, object, tool)"
        print(a.name, "slots", N, f"{enc:.0f} s")
    elif a.kind == "compare":
        C = a.ctrls or [a.ctrl, "a2rk_ref"]; assert 2 <= len(C) <= 3, "compare takes two or three controllers"; rows = []
        for tid in M:
            R_ = [rec(a.set, c, tid) for c in C]
            if all(valid(r) for r in R_):
                rows.append((tid, R_))
        rows.sort(key=lambda x: (0 if (x[1][0]["success"] and not x[1][1]["success"]) else 1 if (x[1][1]["success"] and not x[1][0]["success"]) else 2, x[0])); N = min(len(rows), a.max_slots or 12); assert N >= 1, "no common valid trials"
        plan.update(cols=len(C), columns=[dict(title=METHOD.get(c, c), set=a.set, ctrl=c) for c in C], rows=[[dict(set=a.set, ctrl=c, id=tid, label=lab(r, f"{METHOD.get(c, c).split(' ')[0]}: ")) for c, r in zip(C, R_)] for tid, R_ in rows[:N]])
        plan["rule"] = f"same {a.set} trial per row under {' / '.join(C)} (columns); rows where {C[0]} succeeds and {C[1]} fails first, then the reverse, then the rest"
        print(a.name, "rows", N, "of", len(rows))
    elif a.kind == "factorial":
        F = json.load(open(D / "MANIFEST_36_factorial.json")); rows = []
        for b in F["base_ids"]:
            Q = [("tool_fix", rec("core", a.ctrl, b))] + [(c, rec("factorial", a.ctrl, f"{b}__{c}")) for c in ("tool_none", "bare_fix", "bare_none")]
            if all(valid(r) for _, r in Q):
                rows.append((b, Q))
        rows.sort(key=lambda x: (not (x[1][0][1]["success"] and not x[1][3][1]["success"]), -sum(r["success"] for _, r in x[1]), x[0])); N = min(len(rows), a.max_slots or 10); assert N >= 1, "no complete quartet"
        plan.update(cols=2, columns=[dict(title=COND_T[c], set=("core" if c == "tool_fix" else "factorial"), ctrl=a.ctrl) for c in ("tool_fix", "tool_none", "bare_fix", "bare_none")],
                    rows=[[dict(set=("core" if c == "tool_fix" else "factorial"), ctrl=a.ctrl, id=(b if c == "tool_fix" else f"{b}__{c}"), label=lab(r, COND_T[c] + ": ")) for c, r in Q] for b, Q in rows[:N]])
        plan["rule"] = f"{METHOD.get(a.ctrl, a.ctrl)} ({a.ctrl}) effector x fixture quartets (2x2: tool+fixture, tool/no fixture / bare+fixture, bare/no fixture) of the same task; tool+fixture success and bare/no-fixture failure first, then by number of successes"
        print(a.name, "quartets", N, "of", len(rows))
    (out / "plan.json").write_text(json.dumps(plan, indent=1)); print("rule:", plan["rule"])


if __name__ == "__main__":
    main()
