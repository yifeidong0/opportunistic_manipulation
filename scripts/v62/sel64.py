"""Phase 6.2 Table IV, redesign E64 (user 12-02 17:33; laptop answers 17:40). Tool + grasp selection by FULL controller executions.

Configurations: every active training tool x grasp combination (CELLS_61; 67 = 14 tools, up to 5 grasps). Support is not a variable: one fixed
step8 (8 mm high, 30 x 6 cm) for every trial, long axis perpendicular to the table edge (yaw 90 deg), centre x = STEP_X, near end 5 cm inside the
table edge (EDGE_Y). Categories (geometry, no names): box = asset family "box"; the non-box objects are split at the median of the middle
hull extent into small / medium (threshold and lists frozen in SEL64.json).

Task identity is independent of the configuration (`run`): start pose and physics are drawn from (object, task, root) -- if the start footprint
(+1 cm) overlaps the step, the start is redrawn deterministically (up to 32 draws, recorded) -- and the goal / candidate-pool rng is seeded by
(object, task, root), so every tool-grasp faces the same start and goal. Goals follow the normal mpc61 rule with the step as the scene fixture.
Controller: ours (flow-matching F62m, H = 1, --contact3, --log). Evaluation = the Table I planner (48 decisions, K = 8, 10 Euler steps); selection
(E65, user 17:48, cost) = 16 decisions, K = 4, 5 Euler steps, same candidate pool -- the same for every configuration.

Selection (per category, 50 selection tasks shared by all 67 tool-grasps = 67 x 150 runs; E65 user: 50 tasks): score = success rate over that category's selection
tasks with a valid goal; joint per-category = best tool-grasp per category; joint cross-category = best on the pooled 90; tool-only = best tool
by the success pooled over its grasps (estimates random-grasp performance; no separate runs). Tie rule (frozen): higher success, then lower mean
final goal cost J, then lower index in the sorted list.
Evaluation on NEW tasks (60 per category = 180 per row), same tasks in every row: joint_percat, joint_cross, tool_percat (selected tool, grasp
drawn per task, seeded), tool_cross, random (tool and grasp drawn per task, seeded). Paired McNemar vs random. The selection score of each
chosen configuration is reported next to its evaluation score (winner's curse).

  python scripts/v62/sel64.py tasks                                  -> docs/cross_effector_wm_6_2/SEL64.json (frozen)
  python scripts/v62/sel64.py sel-trials --out F.json [--part k --parts n]
  python scripts/v62/wscheck_sel64.py --method wm --tag SEL64_SEL_F62m_s0 --model results/phase_6_2/models/F62m_s0 --trials F.json \
       --decisions 48 --contact3 --collect 0 --restore 0 --units N
  python scripts/v62/sel64.py select --sel-tag SEL64_SEL_F62m_s0 --out results/phase_6_2/sel64/F62m_s0/select.json
  python scripts/v62/sel64.py eval-trials --select ... --out E.json ;  ... wscheck_sel64.py --tag SEL64_EVAL_F62m_s0 ...
  python scripts/v62/sel64.py table --select ... --eval-tag SEL64_EVAL_F62m_s0
`run` is the per-trial entry (scripts/v62/q64sel.sh)."""
import hashlib, json, random, sys
from pathlib import Path

import numpy as np

CELLS = "docs/cross_effector_wm_6_1/CELLS_61.json"; ASSETS = "docs/cross_effector_wm_6_1/ASSETS_61.json"; OUT = Path("docs/cross_effector_wm_6_2/SEL64.json")
CK = Path("results/phase_6_1/checks"); TASKS = ("reorient", "reposition", "repose"); N_SEL, N_EVAL = 50, 60; ROOT_SEL, ROOT_EVAL = 980000, 985000
EDGE_Y = -0.22; STEP_X = 0.10; STEP_HALF = [0.15, 0.030, 0.004]                       # = mpc61 FIXTURES61["step8"]
STEP = dict(kind="step8", center=[STEP_X, EDGE_Y + 0.05 + STEP_HALF[0], STEP_HALF[2]], half=STEP_HALF, yaw=float(np.pi / 2))
SUITE = "@step8"                                                                       # "@" -> unique unit names in wscheck61


def cells():
    C = json.loads(Path(CELLS).read_text())["cells"]
    return {(v["tool"], v["grasp"], v["system"]): k for k, v in C.items() if v.get("active", True)}


def tool_grasps():
    return sorted({(t, g) for (t, g, _) in cells()})


def categories():
    A = json.loads(Path(ASSETS).read_text())["systems"]; S = sorted({s for (_, _, s) in cells()})
    box = [s for s in S if A[s]["family"] == "box"]; nb = [s for s in S if A[s]["family"] != "box"]
    mid = {s: sorted(A[s]["hull_extents_m"])[1] for s in nb}; thr = float(np.median(list(mid.values())))
    return dict(box=box, small=sorted(s for s in nb if mid[s] <= thr), medium=sorted(s for s in nb if mid[s] > thr)), thr


def tasks():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists (frozen)")
    cat, thr = categories(); T = []; rng = random.Random(6400)
    for ci, (c, objs) in enumerate(sorted(cat.items())):
        for kind, n, r0 in (("selection", N_SEL, ROOT_SEL), ("evaluation", N_EVAL, ROOT_EVAL)):
            for i in range(n):
                T.append(dict(category=c, kind=kind, system=rng.choice(objs), task=TASKS[i % 3], root=r0 + 1000 * ci + i, phys="train"))
    ev = [t for t in T if t["kind"] == "evaluation"]; tg = tool_grasps(); tools = sorted({t for t, _ in tg}); g_of = {t: [g for (u, g) in tg if u == t] for t in tools}
    draw = {}
    for t in ev:                                                                       # seeded draws of the evaluation rows that need them
        k = key(t); rr = random.Random(f"sel64eval|{k}")
        draw[k] = dict(random=list(rr.choice(tg)), grasp_for_tool={u: rr.choice(g_of[u]) for u in tools})
    OUT.write_text(json.dumps(dict(kind="SEL64 Table IV tasks (E64, frozen)", categories=cat, middle_extent_threshold_m=thr, step=STEP, tool_grasps=[list(x) for x in tg],
                                   rule=__doc__.split("\n\n")[1], tasks=T, eval_draws=draw), indent=0))
    print(OUT, len(T), "tasks;", {c: len(v) for c, v in cat.items()}, "objects; threshold", round(thr, 4), ";", len(tg), "tool-grasps")


def key(t):
    return f"{t['system']}|{t['task']}|{t['root']}"


def load():
    return json.loads(OUT.read_text())


def cell_of(tool, grasp, system):
    c = cells().get((tool, grasp, system))
    return c or f"{tool.split('_')[0]}{grasp.split(':')[-1].replace('g61_', 'g')}_{system}"


def trial(t, tool, grasp, label):
    return dict(cell=cell_of(tool, grasp, t["system"]), tool=tool, grasp=grasp, system=t["system"], suite=label + SUITE, task=t["task"], root=t["root"],
                phys=t["phys"], group=label.split("|")[0])


def write(path, T):
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text(json.dumps(dict(trials=T), indent=0)); print(path, len(T), "trials")


def sel_trials(a):
    S = load(); T = [trial(t, tool, g, f"s64{t['category']}") for t in S["tasks"] if t["kind"] == "selection" for (tool, g) in map(tuple, S["tool_grasps"])]
    if a.parts > 1:
        T = T[a.part::a.parts]
    write(a.out, T)


def rec(tag, tr):
    f = CK / tag / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"
    return json.loads(f.read_text()) if f.exists() else None


def outcome(d):
    """'ok' / 'fail' (valid goal, executed) / 'invalid' (no valid goal or start) / None (not run)."""
    if d is None:
        return None
    if d.get("status") != "DONE" or not d.get("goal"):
        return "invalid"
    return "ok" if d.get("success") else "fail"


def final_J(d):
    return float(((d or {}).get("final") or {}).get("J", np.inf))


def select(a):
    S = load(); tg = [tuple(x) for x in S["tool_grasps"]]; sel = [t for t in S["tasks"] if t["kind"] == "selection"]; res = dict(sel_tag=a.sel_tag, missing=0)
    stat = {}                                                                          # (tg index, category) -> [successes, valid, sum J]
    for i, (tool, g) in enumerate(tg):
        for t in sel:
            d = rec(a.sel_tag, trial(t, tool, g, f"s64{t['category']}")); o = outcome(d)
            if o is None:
                res["missing"] += 1; continue
            if o == "invalid":
                continue
            s = stat.setdefault((i, t["category"]), [0, 0, 0.0]); s[0] += o == "ok"; s[1] += 1; s[2] += final_J(d)

    def score(idx, cats):
        a_ = [stat.get((i, c), [0, 0, 0.0]) for i in idx for c in cats]; n = sum(x[1] for x in a_)
        return (sum(x[0] for x in a_) / n if n else 0.0, sum(x[2] for x in a_) / n if n else np.inf, sum(x[0] for x in a_), n)

    def best(groups, cats):                                                            # tie rule: success desc, mean final J asc, index asc
        sc = {name: score(idx, cats) for name, idx in groups.items()}
        b = min(sc, key=lambda k: (-sc[k][0], sc[k][1], k)); return b, sc
    joint = {f"{t}|{g}": [i] for i, (t, g) in enumerate(tg)}; tools = {}
    for i, (t, g) in enumerate(tg):
        tools.setdefault(t, []).append(i)
    cats = sorted(S["categories"]); res["joint_percat"], res["tool_percat"] = {}, {}
    for c in cats:
        b, sc = best(joint, [c]); res["joint_percat"][c] = dict(config=b, selection_success=sc[b][2], selection_n=sc[b][3], scores={k: v[:1] + v[2:] for k, v in sc.items()})
        b, sc = best(tools, [c]); res["tool_percat"][c] = dict(tool=b, selection_success=sc[b][2], selection_n=sc[b][3], scores={k: v[:1] + v[2:] for k, v in sc.items()})
    b, sc = best(joint, cats); res["joint_cross"] = dict(config=b, selection_success=sc[b][2], selection_n=sc[b][3], scores={k: v[:1] + v[2:] for k, v in sc.items()})
    b, sc = best(tools, cats); res["tool_cross"] = dict(tool=b, selection_success=sc[b][2], selection_n=sc[b][3], scores={k: v[:1] + v[2:] for k, v in sc.items()})
    Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))
    print("missing", res["missing"], "| joint per-cat", {c: (v["config"], v["selection_success"], v["selection_n"]) for c, v in res["joint_percat"].items()},
          "| joint cross", res["joint_cross"]["config"], "| tool per-cat", {c: v["tool"] for c, v in res["tool_percat"].items()}, "| tool cross", res["tool_cross"]["tool"])


def rows_of(R, S, t):
    d = S["eval_draws"][key(t)]; c = t["category"]; jp = R["joint_percat"][c]["config"].split("|"); jc = R["joint_cross"]["config"].split("|")
    tp = R["tool_percat"][c]["tool"]; tc = R["tool_cross"]["tool"]
    return dict(joint_percat=tuple(jp), joint_cross=tuple(jc), tool_percat=(tp, d["grasp_for_tool"][tp]), tool_cross=(tc, d["grasp_for_tool"][tc]), random=tuple(d["random"]))


def eval_trials(a):
    S = load(); R = json.loads(Path(a.select).read_text()); T = []
    for t in S["tasks"]:
        if t["kind"] == "evaluation":
            for row, (tool, g) in rows_of(R, S, t).items():
                T.append(trial(t, tool, g, f"e64{row}"))
    write(a.out, T)


def table(a):
    from math import comb
    S = load(); R = json.loads(Path(a.select).read_text()); ev = [t for t in S["tasks"] if t["kind"] == "evaluation"]; O = {}
    for t in ev:
        for row, (tool, g) in rows_of(R, S, t).items():
            O.setdefault(row, {})[key(t)] = outcome(rec(a.eval_tag, trial(t, tool, g, f"e64{row}")))
    rows = list(O); keep = [key(t) for t in ev if all(O[r][key(t)] not in (None, "invalid") for r in rows)]
    print(f"evaluation tasks {len(ev)}; valid and finished in every row {len(keep)}")
    for r in rows:
        s = sum(O[r][k] == "ok" for k in keep); x = sum(O[r][k] == "ok" and O["random"][k] != "ok" for k in keep); y = sum(O["random"][k] == "ok" and O[r][k] != "ok" for k in keep)
        n = x + y; p = min(1.0, 2 * sum(comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
        print(f"{r:13s} {s} / {len(keep)} ({100 * s / max(1, len(keep)):.1f} %)   vs random: {x} / {y}, p = {p:.4f}")


# ---------------------------------------------------------------- per-trial entry: mpc61 with a fixed step and configuration-independent task identity
def run():
    sys.path.insert(0, "scripts/v61")
    import mpc61 as X
    M7 = X.M7; argv = sys.argv[2:]; val = lambda k: argv[argv.index(k) + 1]
    system, task = val("--system"), val("--task"); _draw = X.draw_variant
    if json.loads(val("--splits")).get("suite", "").startswith("s64"):                   # E65: selection runs use K = 4 samples, 5 Euler steps
        import os; os.environ["FM_K"] = "4"; os.environ["FM_STEPS"] = "5"                # (decision cap 16 comes from wscheck --decisions 16)
    assert X.EDGE_Y == EDGE_Y and list(X.FIXTURES61["step8"]) == STEP_HALF
    cor = X.rect_corners(np.asarray(STEP["center"][:2]), STEP["half"], STEP["yaw"])

    def draw_variant(cell, task_, r, source, poses, obj, phys_mode="train", coverage=None):
        for k in range(32):                                                            # start + physics keyed by (object, task, root, k), not by tool
            v = _draw(f"sel64:{system}", task_, int(r) * 64 + k, "teacher", poses, obj, phys_mode, None)
            rad = float(v["start"]["footprint_radius_m"]); xy = np.asarray(v["start"]["xy"], float)
            circ = xy + (rad + 0.01) * np.stack([np.cos(np.linspace(0, 2 * np.pi, 24)), np.sin(np.linspace(0, 2 * np.pi, 24))], 1)
            if not X.sat_overlap(cor, circ):
                break
        else:
            raise SystemExit("sel64: no start clear of the step in 32 draws")
        return dict(v, root=int(r), fixture=dict(STEP), sel64=dict(start_draw=k, task_key=f"{system}|{task_}|{r}"))
    _m7 = M7.main

    def m7_main():
        _run = M7.run_root

        def run_root(a, C, models, r, out_dir, start=None):
            if not getattr(C, "_sel64", False):
                _s5 = C.scene5

                def scene5(i):
                    sc = _s5(i); sc["seed"] = int(hashlib.sha256(f"sel64:{system}:{task}:{i}".encode()).hexdigest(), 16) % (2 ** 31); return sc   # goal / pool rng: same for every tool
                C.scene5 = scene5; C._sel64 = True
            return _run(a, C, models, r, out_dir, start)
        M7.run_root = run_root; return _m7()
    X.draw_variant = draw_variant; M7.main = m7_main; sys.argv = [sys.argv[0]] + argv; X.main()


if __name__ == "__main__":
    import argparse
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run(); sys.exit()
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tasks", "sel-trials", "select", "eval-trials", "table", "selftest"])
    ap.add_argument("--out"); ap.add_argument("--part", type=int, default=0); ap.add_argument("--parts", type=int, default=1); ap.add_argument("--sel-tag")
    ap.add_argument("--select"); ap.add_argument("--eval-tag"); a = ap.parse_args()
    if a.mode == "selftest":
        cat, thr = categories(); assert len(tool_grasps()) == 67, len(tool_grasps()); assert sum(map(len, cat.values())) == 19
        assert len(cat["small"]) == len(cat["medium"]) == 6, cat; print("selftest ok:", {c: len(v) for c, v in cat.items()}, "threshold", round(thr, 4))
    else:
        dict(tasks=tasks, **{"sel-trials": lambda: sel_trials(a), "select": lambda: select(a), "eval-trials": lambda: eval_trials(a), "table": lambda: table(a)})[a.mode]() \
            if a.mode != "tasks" else tasks()
