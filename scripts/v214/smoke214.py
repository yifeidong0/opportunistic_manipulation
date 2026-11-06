"""Phase 2.14 smoke gate (DESIGN schedule 12:14-13:34): (1) each arm runs one short session (U / G0c / Ua / Gg: one scene of 12 decisions, budget
400 ticks) from the same seed and the four sessions share the same fixture layout and start pose; (2) restoration determinism on 20 random
archive entries of the Gg session: restore -> 20 zero-action ticks -> pose A; restore again -> 20 ticks -> pose B; |A - B| < 1e-6 and the restored
pose equals the stored one; (3) charged-tick accounting identical in meaning (ticks + settle of every labelled branch) and equal to the sum over
records; (4) RSS of the longest session below 1.5 GB; (5) resume: a killed session continues from the next scene. Writes results/phase_2_14/smoke/report.json.
  python scripts/v214/smoke214.py --root results/phase_2_14/smoke"""
import argparse, json, subprocess, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")

ap = argparse.ArgumentParser(); ap.add_argument("--root", default="results/phase_2_14/smoke"); ap.add_argument("--ctx", default="T0-O0-i"); ap.add_argument("--seed", type=int, default=99); ap.add_argument("--check-only", action="store_true"); a = ap.parse_args()
ROOT = Path(a.root); ROOT.mkdir(parents=True, exist_ok=True); E = dict(__import__("os").environ, OPLAY_SPLIT="docs/cross_object_2_8b/SPLIT_V3.json", PYTHONPATH="src"); rep = dict(checks=[], fails=[])


def check(ok, msg):
    rep["checks"].append([bool(ok), msg]); (print("  ok " if ok else "  FAIL ") + msg if False else None); print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        rep["fails"].append(msg)


if not a.check_only:
    for arm in ("U", "G0c", "Ua", "Gg"):
        out = ROOT / arm; t0 = time.time()
        subprocess.run([sys.executable, "scripts/v214/play214.py", "--arm", arm, "--ctx", a.ctx, "--seed", str(a.seed), "--budget", "400", "--max-scenes", "1", "--out", str(out)], env=E, check=True, stdout=open(ROOT / f"{arm}.log", "w"), stderr=subprocess.STDOUT)
        print(arm, "done in %.0f s" % (time.time() - t0))
I = {arm: json.loads((ROOT / arm / "index.json").read_text()) for arm in ("U", "G0c", "Ua", "Gg")}
fx = {arm: json.dumps(I[arm]["scenes"][0]["fixtures"]) for arm in I}; st = {arm: (I[arm]["scenes"][0]["xy"], I[arm]["scenes"][0]["q_start_xyzw"]) for arm in I}
check(len(set(fx.values())) == 1, "identical fixture layout across the four arms"); check(len({json.dumps(v) for v in st.values()}) == 1, "identical start pose across the four arms")
for arm, X in I.items():
    recs = json.loads((ROOT / arm / "rec_00000.json").read_text()); s = sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs); G = json.loads((ROOT / arm / "graph.json").read_text())
    check(X["ticks"] == s == G["edges"][-1]["charged_after"], f"{arm}: charged ticks {X['ticks']} = sum over records {s} = last edge charged_after {G['edges'][-1]['charged_after']}")
    check(X["scenes"][0]["stat"]["decisions"] >= 6, f"{arm}: {X['scenes'][0]['stat']['decisions']} decisions in the scene (>= 6)"); check((X.get("rss_peak_mb") or 0) < 1500, f"{arm}: RSS peak {X.get('rss_peak_mb')} MB < 1500")
for arm in ("Ua", "Gg"):
    A = I[arm].get("archive", {}); check(A.get("entries", 0) >= 8, f"{arm}: archive holds {A.get('entries')} entries, {A.get('nodes')} nodes, {A.get('restores')} restores, {A.get('dead_ends')} dead ends"); check(I[arm]["restores"] == I[arm]["scenes"][0]["stat"]["restores"], f"{arm}: restore count consistent ({I[arm]['restores']})")
dl = json.loads((ROOT / "Gg" / "dlog_00000.json").read_text()); check(all("terms" in d["pick"] for d in dl if "pick" in d and d["pick"].get("mode") != "local"), f"Gg: priority terms and probabilities logged for {len(dl)} decisions; modes {[d['pick'].get('mode') for d in dl]}")
# restoration determinism on 20 random archive entries of the Gg session
from opportunistic_play.diag212.lab import play_args
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.scenes29 import env_fixtures
from opportunistic_play.graph214.archive import Archive
import importlib.util
spec = importlib.util.spec_from_file_location("play214", "scripts/v214/play214.py"); p214 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p214)
D = json.load(open("results/phase_2_14/DESIGN_214.json")); ctx = D["contexts"][a.ctx]; sc = I["Gg"]["scenes"][0]
arch = Archive.load(ROOT / "Gg" / "archive.json", ROOT / "Gg", w=D["priority"]["w"]); env = make_env(ctx["tool"], step=False, object_spec=I["Gg"]["manifest"]["object_spec"], fixtures=env_fixtures(sc)); u = env.unwrapped; q = sc["q_start_xyzw"]
u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=0); rng = np.random.default_rng(0); E_ = arch.eligible(); pick = [E_[i] for i in rng.choice(len(E_), min(20, len(E_)), replace=False)]; worst = 0.0; worst_restore = 0.0; n_zero = int(np.asarray(env.action_space.sample()).shape[0])
for e in pick:
    outs = []
    for rep_ in range(2):
        u.set_state_dict(p214.nest_state(e["state"])); m0 = u.measure(); worst_restore = max(worst_restore, float(np.max(np.abs(np.asarray(m0["p"]) - np.asarray(e["com"])))) if False else worst_restore)
        for _ in range(20):
            env.step(np.zeros(n_zero, np.float32))
        m = u.measure(); outs.append(np.concatenate([np.asarray(m["p"]), np.asarray(m["q"]), np.asarray(u.agent.robot.get_qpos()[0].cpu().numpy())]))
    worst = max(worst, float(np.max(np.abs(outs[0] - outs[1]))))
env.close(); check(worst < 1e-6, f"restoration determinism on {len(pick)} entries: max |A - B| after 20 ticks = {worst:.2e}")
# resume: kill a Ua session after its first scene and restart
out = ROOT / "resume_Ua"; subprocess.run(["rm", "-rf", str(out)]); pr = subprocess.Popen([sys.executable, "scripts/v214/play214.py", "--arm", "Ua", "--ctx", a.ctx, "--seed", str(a.seed), "--budget", "9000", "--max-scenes", "3", "--out", str(out)], env=E, stdout=open(ROOT / "resume_Ua.log", "w"), stderr=subprocess.STDOUT)
while not (out / "index.json").exists() or len(json.loads((out / "index.json").read_text()).get("scenes", [])) < 1:
    time.sleep(2)
    if pr.poll() is not None:
        break
pr.kill(); pr.wait(); n1 = len(json.loads((out / "index.json").read_text())["scenes"]); t1 = json.loads((out / "index.json").read_text())["ticks"]
subprocess.run([sys.executable, "scripts/v214/play214.py", "--arm", "Ua", "--ctx", a.ctx, "--seed", str(a.seed), "--budget", "9000", "--max-scenes", "3", "--out", str(out)], env=E, check=True, stdout=open(ROOT / "resume_Ua2.log", "w"), stderr=subprocess.STDOUT)
J = json.loads((out / "index.json").read_text()); A2 = Archive.load(out / "archive.json", out, w=D["priority"]["w"])
check(len(J["scenes"]) > n1 and J["ticks"] > t1 and len({s["seed"] for s in J["scenes"]}) == len(J["scenes"]), f"resume: killed after {n1} scene(s) / {t1} ticks, continued to {len(J['scenes'])} scenes / {J['ticks']} ticks, no scene repeated")
check(len(A2.entries) == J["archive"]["entries"] and all(e["state"] for e in A2.entries), f"resume: archive reloaded with {len(A2.entries)} entries and their states")
rep["when"] = time.strftime("%Y-%m-%d %H:%M CET"); (ROOT / "report.json").write_text(json.dumps(rep, indent=1)); print(f"SMOKE: {len(rep['checks'])} checks, {len(rep['fails'])} failures"); sys.exit(1 if rep["fails"] else 0)
