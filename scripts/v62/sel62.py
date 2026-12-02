"""Phase 6.2 Table IV: configuration selection with the learned OMO-WM (EXECUTION_62 E4.1-E4.4; paper Eq. (2b) / tool-selection Eq. and H3,
Table tab:h3_initial: rows Given configuration / Tool selection only / Joint selection, columns Per-category / Cross-category).

Configurations c = (tool, grasp, support): the 14 training tools x grasps g61_0, g61_1 (= 28 tool-grasps) x support {none, rail15, step8}
= 84 (EXECUTION section 1), all offered for every task: each training tool has one held-out object (CELLS_61), so some (tool, object) pairs
are unseen combinations (training tools only, as E25); cross-category selection would otherwise have no tool available for all 19 objects.
Categories (E11): asset family from ASSETS_61 -- box vs non-box (irregular + elongated); this defines the evaluation protocol only, the
selector never sees it.

Task identity is independent of the configuration (this file's mpc61 hook, `run`): the start pose, physics and goal of a task are drawn from
(object system, task, root) instead of the cell (mpc61 seeds them by cell, i.e. by tool), so every configuration faces the same start and goal;
the goal is drawn without fixtures and then checked against the configuration's fixture (an overlapping goal makes that configuration
infeasible for the task); the support is placed deterministically next to the start (seeded by task and support kind, mpc61's placement rule
with the near-fixture gap). The support kind and the task key travel in the trial's `suite` field: "<label>@<support>".

Selection score (paper: "the skill-level planner evaluates the best achievable predicted cost under each configuration"): J*(c, task) = min
over the planner's feasible first-decision candidates of the controller's own predicted selection cost (the recorded cands[*].wm.J of decision
0, model --model, H = 1 controller as E16h1); a configuration without a valid goal or candidate gets +inf.
  per-category: one tool-grasp per category = argmin of the mean J* over that category's 12 selection tasks (support = argmin per task);
  cross-category: one tool-grasp for both categories = argmin of the mean over all 24 selection tasks;
  rows: (a) Given configuration = a configuration drawn at random (seeded, from all 84) per evaluation task, the same in both columns
  (H3: "outperform a random configuration"); (b) Tool selection only = the selected tool-grasp with the given configuration's support;
  (c) Joint selection = the selected tool-grasp with the support chosen per evaluation task by J* (paper: "the support is still selected per
  task"; needs a J* scoring pass of the 3 supports on the evaluation tasks -- planning-time prediction only, no execution outcome is used).
Execution: rows x columns on 72 evaluation tasks (36 per category); (a) is shared by both columns -> 72 + 2 x 72 + 2 x 72 = 360 trials.

  python scripts/v62/sel62.py tasks                         -> docs/cross_effector_wm_6_2/SEL62.json (frozen)
  python scripts/v62/sel62.py score-trials --out F.json     -> score trials (84 cfg x 24 selection tasks) in wscheck61 trials format
  bash scripts/guard/launch.sh p62_sel_score 2G --env opman -- env $ENV python scripts/v62/wscheck_sel62.py --method wm --tag SEL62_SCORE_<m> \
       --model results/phase_6_2/models/<m> --trials F.json --decisions 1 --contact3 --collect 0 --restore 0 --units N
  python scripts/v62/sel62.py select --score-tag SEL62_SCORE_<m> --out results/phase_6_2/sel/<m>/select.json
  python scripts/v62/sel62.py joint-trials --select ... --out J.json    (support scoring on evaluation tasks; run like score, tag SEL62_JOINT_<m>)
  python scripts/v62/sel62.py exec-trials --select ... --joint-tag SEL62_JOINT_<m> --out E.json  -> 360 execution trials (decisions 48)
  python scripts/v62/sel62.py table --select ... --exec-tag SEL62_EXEC_<m>                      -> Table IV numbers
`run` is the per-trial entry (scripts/v62/q62sel.sh); everything else is offline bookkeeping. Resumable: wscheck skips finished roots."""
import hashlib, json, random, sys
from pathlib import Path

import numpy as np

CELLS = "docs/cross_effector_wm_6_1/CELLS_61.json"; ASSETS = "docs/cross_effector_wm_6_1/ASSETS_61.json"; OUT = Path("docs/cross_effector_wm_6_2/SEL62.json")
SUPPORTS = ("none", "rail15", "step8"); TASKS = ("reorient", "reposition", "repose"); N_SEL, N_EVAL = 12, 36; ROOT_SEL, ROOT_EVAL = 970000, 975000
CK = Path("results/phase_6_1/checks")


def cells():
    C = json.loads(Path(CELLS).read_text())["cells"]; out = {}
    for k, v in C.items():
        g = int(v["grasp"].split("_")[-1])
        if v.get("active", True) and g <= 1:
            out[(v["tool"], g, v["system"])] = dict(cell=k, grasp=v["grasp"])
    return out


def categories():
    A = json.loads(Path(ASSETS).read_text())["systems"]; S = sorted({s for (_, _, s) in cells()})
    return dict(box=[s for s in S if A[s]["family"] == "box"], nonbox=[s for s in S if A[s]["family"] != "box"])


def tool_grasps():
    return sorted({(t, g) for (t, g, _) in cells()})


def tasks():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists (frozen)")
    cat = categories(); T = []
    for ci, (c, objs) in enumerate(sorted(cat.items())):
        for kind, n, r0 in (("selection", N_SEL, ROOT_SEL), ("evaluation", N_EVAL, ROOT_EVAL)):
            for i in range(n):
                T.append(dict(category=c, kind=kind, system=objs[i % len(objs)], task=TASKS[i % 3], root=r0 + 1000 * ci + i, phys="train"))
    OUT.write_text(json.dumps(dict(kind="SEL62 Table IV tasks (frozen)", categories=cat, supports=SUPPORTS, tool_grasps=[list(x) for x in tool_grasps()],
                                   n_configurations=len(tool_grasps()) * len(SUPPORTS), rule=__doc__.split("\n")[0], tasks=T), indent=0))
    print(OUT, len(T), "tasks;", {c: len(v) for c, v in cat.items()}, "objects;", len(tool_grasps()) * len(SUPPORTS), "configurations")


def cell_of(tool, g, system):
    """The training cell if the pair exists, else the held-out pair's key in the same naming (only a seed / output-path key in `run`)."""
    return cells().get((tool, g, system)) or dict(cell=f"{tool.split('_')[0]}g{g}_{system}", grasp=f"{tool}:g61_{g}", heldout_pair=True)


def trial(t, tool, g, support, label):
    c = cell_of(tool, g, t["system"])
    return dict(cell=c["cell"], tool=tool, grasp=c["grasp"], system=t["system"], suite=f"{label}@{support}", task=t["task"], root=t["root"], phys=t["phys"], group=label)


def write(path, T):
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_text(json.dumps(dict(trials=T), indent=0)); print(path, len(T), "trials")


def load_sel():
    return json.loads(OUT.read_text())


def score_trials(a):
    S = load_sel(); T = []
    for t in S["tasks"]:
        if t["kind"] == "selection":
            T += [trial(t, tool, g, s, f"sel{t['category']}") for (tool, g) in tool_grasps() for s in SUPPORTS]
    if a.limit:
        T = T[:a.limit]
    write(a.out, T)


def jstar(tag, tr):
    f = CK / tag / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"
    if not f.exists():
        return None                                                                                 # not run (yet)
    d = json.loads(f.read_text()); D = d.get("decisions") or []
    J = [c["wm"]["J"] for c in (D[0].get("cands", []) if D else []) if c.get("wm") and c["wm"].get("J") is not None]
    return float(min(J)) if J else float("inf")


def select(a):
    S = load_sel(); res = dict(model_tag=a.score_tag, per_category={}, cross_category=None, missing=0)
    sel = [t for t in S["tasks"] if t["kind"] == "selection"]

    def best_support(t, tool, g):
        js = {s: jstar(a.score_tag, trial(t, tool, g, s, f"sel{t['category']}")) for s in SUPPORTS}
        res["missing"] += sum(v is None for v in js.values()); js = {s: (np.inf if v is None else v) for s, v in js.items()}
        return min(js.values())

    def choose(ts):
        cand = tool_grasps(); M = {(id(t), tg): best_support(t, *tg) for t in ts for tg in cand}
        dropped = [f"{t['system']}|{t['task']}|{t['root']}" for t in ts if not any(np.isfinite(M[(id(t), tg)]) for tg in cand)]
        ts = [t for t in ts if f"{t['system']}|{t['task']}|{t['root']}" not in dropped]   # 12-02 10:10: a task with no valid goal under ANY configuration
        res["dropped_no_valid_goal"] = sorted(set(res.get("dropped_no_valid_goal", [])) | set(dropped))            # is configuration-independent
        score = {tg: float(np.mean([M[(id(t), tg)] for t in ts])) for tg in cand}                                  # (as TEST62: valid goals only)
        best = min(score, key=lambda k: (score[k], k)); return dict(tool=best[0], grasp=best[1], mean_J=score[best], n_candidates=len(cand), scores={f"{k[0]}:{k[1]}": v for k, v in score.items()})
    for c in S["categories"]:
        res["per_category"][c] = choose([t for t in sel if t["category"] == c])
    res["cross_category"] = choose(sel)
    rng = random.Random(6204); given = {}
    for t in S["tasks"]:
        if t["kind"] == "evaluation":
            opts = [(tool, g, s) for (tool, g) in tool_grasps() for s in SUPPORTS]
            given[f"{t['system']}|{t['task']}|{t['root']}"] = list(rng.choice(opts))
    res["given"] = given; Path(a.out).parent.mkdir(parents=True, exist_ok=True); Path(a.out).write_text(json.dumps(res, indent=1))
    print("per-category", {c: (v["tool"], v["grasp"], round(v["mean_J"], 2)) for c, v in res["per_category"].items()}, "cross", (res["cross_category"]["tool"], res["cross_category"]["grasp"]), "missing J*", res["missing"])


EXT = Path("docs/cross_effector_wm_6_2/SEL62_EVAL_EXT.json"); N_EXT, ROOT_EXT = 54, 977000


def tasks_ext(a):
    """E60 (user 12-02 13:32): >= 150 scored trials per Table IV row -> 54 more evaluation tasks per category, drawn by the SAME rule as the
    frozen ones (object = objs[i % n], task = TASKS[i % 3], continuing i = 36..89, phys train) in a new root range (977000 + 1000 x category
    index + i; the frozen ranges are 975000+ / 976000+). The given configuration of each new task comes from a separately seeded generator
    (6205), so the frozen tasks' given configurations are unchanged. Frozen once written."""
    if EXT.exists():
        raise SystemExit(f"{EXT} exists (frozen)")
    cat = load_sel()["categories"]; T = []
    for ci, (c, objs) in enumerate(sorted(cat.items())):
        for i in range(N_EVAL, N_EVAL + N_EXT):
            T.append(dict(category=c, kind="evaluation", system=objs[i % len(objs)], task=TASKS[i % 3], root=ROOT_EXT + 1000 * ci + i, phys="train", ext=True))
    rng = random.Random(6205); opts = [(tool, g, s) for (tool, g) in tool_grasps() for s in SUPPORTS]
    given = {f"{t['system']}|{t['task']}|{t['root']}": list(rng.choice(opts)) for t in T}
    EXT.write_text(json.dumps(dict(kind="SEL62 Table IV evaluation extension (E60, frozen)", rule=tasks_ext.__doc__, tasks=T, given=given), indent=0))
    print(EXT, len(T), "tasks")


def evals():
    T = [t for t in load_sel()["tasks"] if t["kind"] == "evaluation"]
    return T + (json.loads(EXT.read_text())["tasks"] if EXT.exists() else [])


def given_of(R, key):
    return R["given"][key] if key in R["given"] else json.loads(EXT.read_text())["given"][key]


def chosen(R, col, t):
    v = R["per_category"][t["category"]] if col == "percat" else R["cross_category"]; return v["tool"], v["grasp"]


def joint_trials(a):
    R = json.loads(Path(a.select).read_text()); T = []; seen = set()
    for t in evals():
        for col in ("percat", "cross"):
            tool, g = chosen(R, col, t)
            for s in SUPPORTS:
                tr = trial(t, tool, g, s, f"joint{t['category']}"); k = (tr["cell"], tr["suite"], tr["task"], tr["root"])
                if k not in seen:
                    seen.add(k); T.append(tr)
    write(a.out, T)


def exec_trials(a):
    R = json.loads(Path(a.select).read_text()); T = []
    for t in evals():
        key = f"{t['system']}|{t['task']}|{t['root']}"; gt, gg, gs = given_of(R, key)
        T.append(trial(t, gt, gg, gs, "given"))
        for col in ("percat", "cross"):
            tool, g = chosen(R, col, t)
            T.append(trial(t, tool, g, gs, f"tool_{col}"))
            js = {s: jstar(a.joint_tag, trial(t, tool, g, s, f"joint{t['category']}")) for s in SUPPORTS}
            s = min(SUPPORTS, key=lambda s: (np.inf if js[s] is None else js[s], SUPPORTS.index(s)))
            T.append(trial(t, tool, g, s, f"joint_{col}"))
    write(a.out, T)


def support_ok(joint_tag, R, t):
    """Feasible supports of an evaluation task from the joint pass (the goal / support overlap check is tool-independent: the support is placed by
    task and support kind, the goal by task): a support is infeasible when its joint-pass record has no valid goal (status NO_GOAL*)."""
    tool, g = chosen(R, "percat", t); ok = []
    for s in SUPPORTS:
        tr = trial(t, tool, g, s, f"joint{t['category']}"); f = CK / joint_tag / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"
        if f.exists() and not str(json.loads(f.read_text()).get("status", "")).startswith("NO_GOAL"):
            ok.append(s)
    return ok


def exec_trials_fc(a):
    """E63 (user 12-02 17:20): rows (a) given and (b) tool-only with a feasibility (collision) check before execution: when the given support's
    goal overlaps the support, the support is redrawn uniformly among the feasible supports of that task (seeded per task, tool and grasp kept);
    the tool-only rows use the same redrawn support. Only tasks whose given support was infeasible need new trials (labels *_fc); tasks with no
    feasible support at all stay excluded. Joint rows are unchanged (their support is chosen among feasible ones already)."""
    R = json.loads(Path(a.select).read_text()); T = []; n_red = 0
    for t in evals():
        key = f"{t['system']}|{t['task']}|{t['root']}"; gt, gg, gs = given_of(R, key); ok = support_ok(a.joint_tag, R, t)
        if gs in ok or not ok:
            continue
        s = random.Random(f"sel62fc|{key}").choice(ok); n_red += 1
        T.append(trial(t, gt, gg, s, "given_fc"))
        for col in ("percat", "cross"):
            tool, g = chosen(R, col, t); T.append(trial(t, tool, g, s, f"tool_{col}_fc"))
    print("tasks with a redrawn support:", n_red); write(a.out, T)


def table(a):
    T = json.loads(Path(a.trials).read_text())["trials"]; rows = {}
    for tr in T:
        f = CK / a.exec_tag / tr["suite"] / tr["cell"] / tr["task"] / "W61" / f"root_{tr['root']:03d}.json"; d = json.loads(f.read_text()) if f.exists() else {}
        k = tr["group"]; r = rows.setdefault(k, [0, 0, 0, 0])                                     # success, valid, invalid, missing
        if not d:
            r[3] += 1
        elif d.get("status") == "DONE":
            r[0] += bool(d.get("success")); r[1] += 1
        else:
            r[2] += 1
    for k, (s, n, inv, miss) in sorted(rows.items()):
        print(f"{k:14s} {s} / {n} ({100 * s / max(1, n):.1f} %)  invalid {inv}  missing {miss}")


# ---------------------------------------------------------------- per-trial entry: mpc61 with configuration-independent task identity
def run():
    sys.path.insert(0, "scripts/v61")
    import mpc61 as X
    M7 = X.M7; argv = sys.argv[2:]; val = lambda k: argv[argv.index(k) + 1]
    system, task = val("--system"), val("--task"); support = json.loads(val("--splits")).get("suite", "x@none").split("@")[-1]; assert support in SUPPORTS, support
    _draw, _goal = X.draw_variant, M7.draw_goal57

    def draw_variant(cell, task_, r, source, poses, obj, phys_mode="train", coverage=None):
        v = _draw(f"sel62:{system}", task_, r, "teacher", poses, obj, phys_mode, None)               # start + physics keyed by (object, task, root), not by tool
        rad = float(v["start"]["footprint_radius_m"])
        xy = np.asarray(v["start"]["xy"], float); fx = dict(kind="none", center=[0.0, 0.60, 0.005], half=list(X.FIXTURES61["rail10"]), yaw=0.0)
        if support != "none":
            g = X.rng_of("sel62fx", system, task_, r, support); half = X.FIXTURES61[support]
            for _ in range(200):                                                                    # mpc61 placement rule, near-fixture gap
                th = g.uniform(0, 2 * np.pi); gap = g.uniform(*X.V2["fixture_gap"]); yw = th + np.pi / 2 + np.radians(g.uniform(-30, 30)); d = rad + gap + half[1]
                ctr = xy + d * np.array([np.cos(th), np.sin(th)]); cor = X.rect_corners(ctr, half, yw)
                if cor[:, 1].min() < X.EDGE_Y + 0.005 or cor[:, 0].max() > 0.30 or cor[:, 0].min() < -0.40 or abs(cor[:, 1]).max() > 0.36:
                    continue
                circ = xy + (rad + 0.01) * np.stack([np.cos(np.linspace(0, 2 * np.pi, 24)), np.sin(np.linspace(0, 2 * np.pi, 24))], 1)
                if X.sat_overlap(cor, circ):
                    continue
                fx = dict(kind=support, center=[float(ctr[0]), float(ctr[1]), float(half[2])], half=list(half), yaw=float(yw)); break
            else:
                raise SystemExit(f"sel62: no placement for {support}")
        v = dict(v, fixture=fx, sel62=dict(support=support, task_key=f"{system}|{task_}|{r}")); return v

    def draw_goal(task_, r, g_rng, com0, R0, obj, bx, edge_y):
        far = [dict(center=[0.0, 0.60, 0.005], half=list(X.FIXTURES61["rail10"]), yaw=0.0)]           # mpc61's off-table "none" box (12-02 09:20: [] crashed the
        goal, info, rf = _goal(task_, r, g_rng, com0, R0, obj, far, edge_y)                          # repose tilt-goal branch, mpc52.draw_goal needs bx[0]); same goal for every support
        if goal is not None and not rf and bx:
            ok, why = X.goal_valid(goal, obj, bx, edge_y)
            if not ok:
                X.CUR["goal61"] = dict(valid=False, reason=f"sel62_support_{why}"); return None, info, True
        return goal, info, rf
    _m7 = M7.main

    def m7_main():
        _run = M7.run_root

        def run_root(a, C, models, r, out_dir, start=None):
            if not getattr(C, "_sel62", False):
                _s5 = C.scene5

                def scene5(i):
                    sc = _s5(i); sc["seed"] = int(hashlib.sha256(f"sel62:{system}:{task}:{i}".encode()).hexdigest(), 16) % (2 ** 31); return sc   # goal / pool rng: same for every tool
                C.scene5 = scene5; C._sel62 = True
            return _run(a, C, models, r, out_dir, start)
        M7.run_root = run_root; M7.draw_goal57 = draw_goal; return _m7()
    X.draw_variant = draw_variant; M7.main = m7_main; sys.argv = [sys.argv[0]] + argv; X.main()


if __name__ == "__main__":
    import argparse
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run(); raise SystemExit
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["tasks", "tasks-ext", "exec-trials-fc", "score-trials", "select", "joint-trials", "exec-trials", "table", "selftest"])
    ap.add_argument("--out"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--score-tag"); ap.add_argument("--select"); ap.add_argument("--joint-tag")
    ap.add_argument("--exec-tag"); ap.add_argument("--trials"); a = ap.parse_args()
    if a.mode == "selftest":                                                                        # counts the paper / EXECUTION rely on
        cat = categories(); assert len(tool_grasps()) * len(SUPPORTS) == 84, len(tool_grasps()); assert sum(map(len, cat.values())) == 19
        print("selftest ok:", len(tool_grasps()), "tool-grasps,", {c: len(v) for c, v in cat.items()})
    else:
        dict(tasks=lambda: tasks(), **{"tasks-ext": lambda: tasks_ext(a), "exec-trials-fc": lambda: exec_trials_fc(a), "score-trials": lambda: score_trials(a), "select": lambda: select(a), "joint-trials": lambda: joint_trials(a),
                                       "exec-trials": lambda: exec_trials(a), "table": lambda: table(a)})[a.mode]()
