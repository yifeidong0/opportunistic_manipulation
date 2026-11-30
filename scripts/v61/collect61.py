"""Phase 6.1 collection orchestrator (EXECUTION_61 §3, §4, §8). One long-running process (systemd unit bdex-p61_orch, Restart=always) that
  * rebuilds all counts from disk at start (branch-store index.json of every job directory; the ledger is advisory only);
  * keeps the collection layered: the current layer L is the smallest milestone (100, 200, 500, 1000, 1500, 2000 transitions per cell) that
    some active cell has not reached; only cells below L get jobs, fewest transitions first; a cell that reached L waits for the others;
  * launches one worker unit per job (scripts/guard/launch.sh, 3 GB cap, one CPU thread): mpc61.py with the privileged teacher, --rank-all,
    --branch-out, at most 4 decisions, ROOTS_PER_JOB roots (control.json roots_per_job overrides; laptop D32: 1 for tighter layer balance), source drawn from the current source mix;
  * gates on memory (bdex.slice anonymous memory: no launch >= 12.5 GB, the youngest worker is stopped >= 14.5 GB), free disk (>= 30 GB),
    a worker target (default 16, file results/phase_6_1/control.json can change it live) and a pause flag (results/phase_6_1/.pause);
  * writes results/phase_6_1/state.json (counts per cell, layer, composition, throughput, running jobs) every loop and a milestone snapshot
    results/phase_6_1/snapshots/L<milestone>.json (every job directory and root then complete) when a layer completes.
A killed worker loses at most its unfinished root; its roots are re-issued to a new job directory (mpc61 skips finished roots).
  python scripts/v61/collect61.py   (run via scripts/v61/orch61.sh)"""
import hashlib, json, os, random, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; os.chdir(ROOT)
R61 = Path("results/phase_6_1"); DATA = R61 / "data"; LEDGER = R61 / "ledger.jsonl"; STATE = R61 / "state.json"; CTRL = R61 / "control.json"; SNAP = R61 / "snapshots"
MILESTONES = list(range(100, 4001, 100)); ROOTS_PER_JOB = 1; MAX_DEC = 5
# Multi-machine collection without communication (DECISIONS_61 D22): every machine runs all cells with a DISJOINT root range
# (P61_ROOT_BASE: 10000 on the first machine, 50000 on the second, ...) up to P61_MAX_LAYER transitions per cell; datasets are merged afterwards.
ROOT_BASE = int(os.environ.get("P61_ROOT_BASE", "10000")); MAX_LAYER = int(os.environ.get("P61_MAX_LAYER", "4000")); MILESTONES = [m for m in MILESTONES if m <= MAX_LAYER]
ASSETS = "docs/cross_effector_wm_6_1/ASSETS_61.json"; GRASPS = "docs/cross_effector_wm_6_1/GRASPS_61.json"; CELLS = "docs/cross_effector_wm_6_1/CELLS_61.json"
TEACH = "--pool-rare --contact3 --arm sim --pool full --pool-mult 2 --kin-check --refine-multi --sel-cost hinge --stop-rot 12 --stop-pos 2.4 --rank-all --record --perturb 0 --tag T61"
SOURCES0 = dict(teacher=0.15, fixture=0.30, edge=0.30, coverage=0.25); LOW = dict(roots=12, min_transitions=30); TASKS = ("reorient", "reposition", "repose")
F = f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/bdex.slice/memory.stat"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def atomic(p, obj):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, p)


def anon_gb():
    try:
        return int(next(l.split()[1] for l in open(F) if l.startswith("anon "))) / 1e9
    except Exception:
        return 0.0


def free_gb():
    s = os.statvfs("."); return s.f_bavail * s.f_frsize / 1e9


def running_units(prefix="bdex-p61_w_"):
    out = subprocess.run(["systemctl", "--user", "list-units", "--plain", "--no-legend", f"{prefix}*"], capture_output=True, text=True).stdout
    return {l.split()[0][len("bdex-"):].replace(".service", "") for l in out.splitlines() if " running" in l or " activating" in l}


def control():
    c = dict(workers=16, pause=False, sources=SOURCES0, anon_launch_gb=12.5, anon_stop_gb=14.5)
    try:
        c.update(json.loads(CTRL.read_text()))
    except Exception:
        pass
    c["pause"] = c["pause"] or (R61 / ".pause").exists(); return c


def count_job(jdir):
    """(transitions, completed roots) of one branch-store job directory (index.json is written atomically after every root)."""
    n = 0; roots = []
    for ix in Path(jdir).glob("*/index.json") if not (Path(jdir) / "index.json").exists() else [Path(jdir) / "index.json"]:
        try:
            I = json.loads(ix.read_text()); n += len(I["episodes"]); roots += [int(r) for r in I["roots"]]
        except Exception:
            pass
    return n, roots


def scan(cells):
    """Counts per cell and the set of completed (task, root) per cell, from disk only."""
    cnt = {c: 0 for c in cells}; done = {c: set() for c in cells}; jobs = {}
    for c in cells:
        for jd in sorted((DATA / "br" / c).glob("*/j*")):
            n, roots = count_job(jd); cnt[c] += n; t = jd.parent.name; done[c] |= {(t, r) for r in roots}; jobs[str(jd)] = n
    return cnt, done, jobs


def main():
    cells = json.loads(Path(CELLS).read_text())["cells"]; active = {k: v for k, v in cells.items() if v.get("active", True)}
    sysp = tuple(x for x in os.environ.get("P61_SYSTEMS", "").split(",") if x)                      # DW8: collect only cells whose object system id starts with one of these (e.g. "N" = the 9 new objects)
    if sysp:
        active = {k: v for k, v in active.items() if v["system"].startswith(sysp)}; log("P61_SYSTEMS", sysp, "->", len(active), "cells")
    # low-yield rule (DW5): a cell with >= 12 roots issued since this start and < 30 transitions gained since this start is deactivated (results/phase_6_1/inactive.json)
    cnt, done, jobs = scan(active); issued = {}; t0 = time.time(); hist = []
    for l in (LEDGER.read_text().splitlines() if LEDGER.exists() else []):
        try:
            j = json.loads(l); issued[j["cell"]] = max(issued.get(j["cell"], ROOT_BASE - 1), max(j["roots"]))
        except Exception:
            pass
    log("start", len(active), "active cells,", sum(cnt.values()), "transitions on disk,", len(jobs), "job dirs")
    meta = {}                                                                                          # unit -> job record
    for l in (LEDGER.read_text().splitlines() if LEDGER.exists() else []):
        try:
            j = json.loads(l); meta[j["unit"]] = j
        except Exception:
            pass
    rng = random.Random(int(time.time())); last_scan = time.time(); rd = {}; fails = []; last_jid = 0
    inact = json.loads((R61 / "inactive.json").read_text()) if (R61 / "inactive.json").exists() else {}
    for c in inact:
        active.pop(c, None)
    run0 = running_units()
    cnt0 = dict(cnt)                                                                                   # DW5: the low-yield rule judges the current policy only (roots issued and transitions gained since this start)
    for u, j in meta.items():
        if u not in run0:
            j["counted"] = True
    while True:
        C = control(); run = running_units(); a = anon_gb(); fr = free_gb()
        # finished units: recount their job dirs
        for u, j in list(meta.items()):
            if u not in run and not j.get("counted"):
                n, roots = count_job(j["jdir"]); cnt[j["cell"]] = cnt.get(j["cell"], 0) - jobs.get(j["jdir"], 0) + n; jobs[j["jdir"]] = n
                done.setdefault(j["cell"], set()).update((j["task"], r) for r in roots); j["counted"] = True; j["n"] = n   # setdefault: jobs of cells outside P61_SYSTEMS (DW8) may still finish
                try:
                    failed = "FAILED" in open(f"results/logs/{u}.log", errors="ignore").read()
                except Exception:
                    failed = False
                fails.append(failed); fails[:] = fails[-20:]
                if len(fails) >= 20 and sum(fails) >= 15:
                    (R61 / ".pause").touch(); log("FAILURE STORM: 15 of the last 20 jobs FAILED -> paused (results/phase_6_1/.pause)")
                hist.append((time.time(), n)); log("finished", u, j["cell"], j["task"], "roots", j["roots"], "->", n, "transitions", "" if roots else "(no completed root)")
                if j["cell"] in active and rd.get(j["cell"], 0) >= LOW["roots"] and cnt[j["cell"]] - cnt0.get(j["cell"], 0) < LOW["min_transitions"]:
                    inact[j["cell"]] = dict(roots_since_start=rd[j["cell"]], transitions_since_start=cnt[j["cell"]] - cnt0.get(j["cell"], 0), transitions=cnt[j["cell"]], time=time.strftime("%Y-%m-%d %H:%M:%S"), rule=LOW); active.pop(j["cell"]); atomic(R61 / "inactive.json", inact)
                    log("LOW-YIELD cell deactivated", j["cell"], inact[j["cell"]])
        if time.time() - last_scan > 3600:                                                               # hourly full rescan (self-healing)
            cnt, done, jobs = scan(active); last_scan = time.time()
        busy = {j["cell"] for u, j in meta.items() if u in run}
        L = next((m for m in MILESTONES if any(cnt[c] < m for c in active)), None)
        if L is None:
            log("all cells reached", MILESTONES[-1]); break
        # snapshot of completed layers
        for m in MILESTONES:
            sp = SNAP / f"L{m}.json"
            if all(cnt[c] >= m for c in active) and not sp.exists():
                atomic(sp, dict(milestone=m, time=time.strftime("%Y-%m-%d %H:%M:%S"), counts=cnt, job_dirs={k: v for k, v in jobs.items() if v > 0})); log("SNAPSHOT", m)
        # stop the youngest worker if memory is critical
        if a >= float(C["anon_stop_gb"]) and run:
            young = sorted((j["t"], u) for u, j in meta.items() if u in run)[-1][1]; subprocess.run(["systemctl", "--user", "stop", f"bdex-{young}.service"]); log("MEMORY", round(a, 1), "GB: stopped", young)
        launched = 0
        if not C["pause"] and fr > float(C.get("min_free_gb", 30)) and a < float(C["anon_launch_gb"]):          # DW11: disk stop threshold in control.json (default 30 GB)
            need = sorted([c for c in active if cnt[c] < L and c not in busy], key=lambda c: (cnt[c], rng.random()))
            if len(need) < int(C["workers"]) - len(run):                                                # DW3: layer tail -> also serve the next layer (cells differ by <= 2 layers; no idle workers)
                L2 = next((m for m in MILESTONES if m > L), L); need += sorted([c for c in active if L <= cnt[c] < L2 and c not in busy], key=lambda c: (cnt[c], rng.random()))
            if len(need) < int(C["workers"]) - len(run):                                                # DW6: few cells behind -> up to 3 concurrent jobs per lagging cell (distinct roots), never for cells ahead
                bc = {}
                for u, j in meta.items():
                    if u in run:
                        bc[j["cell"]] = bc.get(j["cell"], 0) + 1
                L2 = next((m for m in MILESTONES if m > L), L); lag = sorted([c for c in active if cnt[c] < L2 and c in busy], key=lambda c: (cnt[c], rng.random()))
                for k in (2, 3):
                    need += [c for c in lag if bc.get(c, 0) < k]
            while len(run) + launched < int(C["workers"]) and need and launched < 6:
                c = need.pop(0); cd = active[c]; tc = {t: sum(1 for j_ in meta.values() if j_["cell"] == c and j_["task"] == t) for t in TASKS}; tw = C.get("task_w", {}); task = min(TASKS, key=lambda t: (tc[t] / float(tw.get(t, 1.0)), rng.random()))   # DW12: tasks balanced by jobs issued (a task whose goals keep failing is not chosen forever)
                src = rng.choices(list(C["sources"]), weights=list(C["sources"].values()))[0]; r0 = issued.get(c, ROOT_BASE - 1) + 1   # sources: DW1 (v2; size rules in mpc61.draw_variant)
                face = task != "reposition" and rng.random() < float(C.get("p_face", 0.7))
                rpj = max(1, int(C.get("roots_per_job", ROOTS_PER_JOB))); roots = [r0 + (r0 % 2 == 0) + 2 * k for k in range(rpj)] if face else list(range(r0, r0 + rpj)); issued[c] = roots[-1]
                last_jid = max(int(time.time() * 10) % 10 ** 9, last_jid + 1); jid = f"{last_jid}"; jdir = DATA / "br" / c / task / f"j{jid}"; unit = f"p61_w_{c}_{jid}"   # job id strictly increasing (DW6: several jobs of one cell per loop)
                cov = R61 / "coverage" / f"{c}.json"
                cmd = ["bash", "scripts/guard/launch.sh", unit, "3G", "--env", "opman", "--", "bash", "scripts/v61/q61.sh", "--cell", c, "--source", src, "--phys", "train", "--splits", json.dumps(cd.get("splits", {})),
                       "--coverage", str(cov), "--task", task, "--roots", ",".join(map(str, roots)), "--system", cd["system"], "--assets", ASSETS, "--grasp", cd["grasp"], "--max-decisions", str(MAX_DEC)] + TEACH.split() + \
                      ["--out", str(DATA / "rec" / c), "--branch-out", str(jdir)]
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode != 0:
                    log("launch failed", unit, r.stderr[-300:]); break
                j = dict(unit=unit, cell=c, task=task, roots=roots, source=src, face_goals=face, jdir=str(jdir), t=time.time(), time=time.strftime("%Y-%m-%d %H:%M:%S")); meta[unit] = j
                with open(LEDGER, "a") as fh:
                    fh.write(json.dumps(j) + "\n")
                launched += 1; busy.add(c); rd[c] = rd.get(c, 0) + len(roots)
        now = time.time(); rate = sum(n for t, n in hist if now - t < 3600)
        atomic(STATE, dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), layer=L, cells=len(active), total=sum(cnt.values()), min_cell=min((cnt[c] for c in active), default=0), cells_at_layer=sum(cnt[c] >= L for c in active),
                           transitions_last_hour=rate, running=len(run), failed_last20=int(sum(fails)), anon_gb=round(a, 2), free_gb=round(fr, 1), pause=C["pause"], workers_target=C["workers"], sources=C["sources"], counts=cnt))
        time.sleep(10 if launched else 20)


if __name__ == "__main__":
    main()
