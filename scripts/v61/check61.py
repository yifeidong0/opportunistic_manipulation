"""Phase 6.1 periodic model check (EXECUTION_61 §7): long-running loop (unit bdex-p61_check, Restart=always) that, when a check is due,
  1. rebuilds the dataset shards (scripts/v61/shard61.py),
  2. trains the default model (outcome DiT + PointNet, scripts/v61/train61.py) on the GPU (temperature gate 80 deg C): on all data for a
     periodic check (tag D61_c<k>), or on the milestone snapshot when a new layer completed (tag D61_L<m>, data-size ablation),
  3. runs the fixed MPC test route with the Ours 5.6 controller (spec g61:, inference on CPU: the simulator env has CPU torch; training runs in opman_gpu) on the CELLS_61 test sets with fixed
     roots (900000+): in-domain 12 cells x 3 tasks, unseen combination 14, OOD tool 16, OOD object 16 (when the test objects are in
     ASSETS_61), held-out physics 6 x 2 tasks; collection workers are reduced to 12 while the route runs,
  4. tabulates success per suite and task, losses, invalid goals, latency -> results/phase_6_1/checks/<tag>/summary.json and appends a row
     to results/phase_6_1/checks/checks.md.
Due: a new milestone snapshot (results/phase_6_1/snapshots/L<m>.json) without a model, or 3.5 h since the last periodic check started
(the first one 3.5 h after collection started). State is rebuilt from disk (models / summaries present).
  python scripts/v61/check61.py   (via scripts/v61/check61.sh start)"""
import glob, json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
R61 = Path("results/phase_6_1"); CK = R61 / "checks"; MD = R61 / "models"; SNAP = R61 / "snapshots"; CTRL = R61 / "control.json"
CTL = "--arm wm --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --wm-sel hinge --pool-mult 2"
PERIOD_H = 3.5; TEST_UNITS = 8; TASKS = ("reorient", "reposition", "repose"); ASSETS = "docs/cross_effector_wm_6_1/ASSETS_61.json"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def atomic(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, p)


def unit_active(u):
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", f"bdex-{u}.service"]).returncode == 0


def guard(name, mem, cmd, wait=True, env="opman"):
    if unit_active(name):
        while unit_active(name):
            time.sleep(30)
        return
    subprocess.run(["bash", "scripts/guard/launch.sh", name, mem, "--env", env] + (["--wait"] if wait else []) + ["--"] + cmd)


def gpu_temp():
    try:
        return int(subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip())
    except Exception:
        return 0


def set_workers(n):
    c = json.loads(CTRL.read_text()) if CTRL.exists() else {}
    c["workers"] = n; atomic(CTRL, c)


def trials():
    C = json.loads(Path("docs/cross_effector_wm_6_1/CELLS_61.json").read_text())["test"]; systems = set(json.loads(Path(ASSETS).read_text())["systems"]); out = []
    for i, e in enumerate(C["in_domain"]):
        out += [dict(suite="in_domain", task=t, root=900000 + i, phys="train", **e) for t in TASKS]
    for suite in ("unseen_combination", "ood_tool", "ood_object"):
        out += [dict(suite=suite, task=TASKS[i % 3], root=900000 + i, phys="train", **e) for i, e in enumerate(C[suite]) if e["system"] in systems]
    for i, e in enumerate(C["heldout_physics"]):
        out += [dict(suite="heldout_physics", task=t, root=900100 + i, **dict(e, phys="heldout")) for t in TASKS[:2]]
    return out


def run_route(tag):
    """Launch every test trial (one unit per trial, at most TEST_UNITS at a time) and wait."""
    model = MD / tag; T = trials(); out = CK / tag; pend = list(T); live = {}
    while pend or live:
        for u in [u for u in live if not unit_active(u)]:
            live.pop(u)
        while pend and len(live) < TEST_UNITS:
            e = pend.pop(0); u = f"p61_t_{tag}_{e['suite'][:4]}_{e['cell']}_{dict(reorient='reori', reposition='repos', repose='rpose')[e['task']]}_{e['root']}".replace(".", "")
            f = out / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
            if f.exists() or unit_active(u):
                continue
            cmd = ["bash", "scripts/v61/q61.sh", "--cell", e["cell"], "--source", "teacher", "--phys", e["phys"], "--splits", json.dumps(dict(suite=e["suite"])),
                   "--task", e["task"], "--roots", str(e["root"]), "--system", e["system"], "--assets", ASSETS, "--grasp", e["grasp"]] + CTL.split() + \
                  ["--model", f"g61:{model}|{e['system']}|{e['grasp']}", "--tag", "W61", "--log", "--out", str(out / e["suite"] / e["cell"])]
            subprocess.run(["bash", "scripts/guard/launch.sh", u, "4G", "--env", "opman", "--"] + cmd); live[u] = e; time.sleep(3)
        time.sleep(20)
    return T


def summarize(tag, T, started):
    rows = []; out = CK / tag
    for e in T:
        f = out / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
        if not f.exists():
            rows.append(dict(e, status="MISSING")); continue
        r = json.loads(f.read_text()); gv = (r.get("phase61") or {}).get("goal_validity") or {}
        rows.append(dict(suite=e["suite"], task=e["task"], cell=e["cell"], root=e["root"], status=r.get("status"), valid=bool(gv.get("valid", r.get("status") == "DONE")), success=bool(r.get("success")), lost=bool(r.get("lost")),
                         decisions=r.get("n_decisions"), latency=(r.get("latency_s") or {}).get("mean")))
    S = {}
    for suite in sorted({x["suite"] for x in rows}):
        R = [x for x in rows if x["suite"] == suite and x.get("valid") and x.get("status") == "DONE"]
        S[suite] = dict(success=sum(x["success"] for x in R), n=len(R), lost=sum(x["lost"] for x in R), invalid=sum(1 for x in rows if x["suite"] == suite and not x.get("valid")), missing=sum(1 for x in rows if x["suite"] == suite and x.get("status") == "MISSING"),
                        by_task={t: f"{sum(x['success'] for x in R if x['task'] == t)}/{sum(1 for x in R if x['task'] == t)}" for t in TASKS})
    st = json.loads((R61 / "state.json").read_text()) if (R61 / "state.json").exists() else {}
    summ = dict(tag=tag, started=started, finished=time.strftime("%Y-%m-%d %H:%M:%S"), data_total=st.get("total"), layer=st.get("layer"), suites=S, rows=rows); atomic(out / "summary.json", summ)
    line = f"| {tag} | {started} | {st.get('total')} | " + " | ".join(f"{S[s]['success']}/{S[s]['n']} (lost {S[s]['lost']}, invalid {S[s]['invalid']})" if s in S else "-" for s in ("in_domain", "unseen_combination", "ood_tool", "ood_object", "heldout_physics")) + " |\n"
    md = CK / "checks.md"
    if not md.exists():
        md.write_text("| Model | Check started | Transitions | In-domain | Unseen combination | OOD tool | OOD object | Held-out physics |\n|---|---|---|---|---|---|---|---|\n")
    with open(md, "a") as fh:
        fh.write(line)
    log("SUMMARY", tag, json.dumps(S))


def do_check(tag, milestone=None):
    started = time.strftime("%Y-%m-%d %H:%M:%S"); log("CHECK", tag, "milestone", milestone)
    guard(f"p61_shard_{tag}", "10G", ["env", "P39_CTX=p55", "P39_SCALE=1.0", "OPLAY_OBJ_COLLISION=decomp", "OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json", "python", "scripts/v61/shard61.py"])
    while gpu_temp() >= 80:
        time.sleep(60)
    if not (MD / tag / "model.pt").exists():
        guard(f"p61_train_{tag}", "12G", ["env", "OPLAY_DEVICE=cuda", "python", "scripts/v61/train61.py", "--tag", tag] + (["--milestone", str(milestone)] if milestone else []), env="opman_gpu")
    if not (MD / tag / "model.pt").exists():
        log("training failed", tag); return False
    set_workers(12); T = run_route(tag); set_workers(18); summarize(tag, T, started); return True


def main():
    t_start = json.loads((R61 / "check_state.json").read_text()).get("collection_start") if (R61 / "check_state.json").exists() else time.time()
    atomic(R61 / "check_state.json", dict(collection_start=t_start))
    while True:
        for sp in sorted(SNAP.glob("L*.json"), key=lambda p: int(p.stem[1:])):
            m = int(sp.stem[1:]); tag = f"D61_L{m}"
            if not (CK / tag / "summary.json").exists():
                do_check(tag, m)
        done = sorted(glob.glob(str(CK / "D61_c*" / "summary.json"))); k = len(done)
        last = max([os.path.getmtime(f) for f in glob.glob(str(CK / "*" / "summary.json"))] + [t_start])
        if time.time() - last >= PERIOD_H * 3600:
            do_check(f"D61_c{k}")
        time.sleep(120)


if __name__ == "__main__":
    main()
