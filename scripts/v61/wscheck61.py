"""Phase 6.1 one-off model check on the workstation (user request 2026-11-28 20:00; not the bdex-p61_check loop): the fixed MPC test route of
check61 (same trials, roots 900000+, same controller settings) for
  wm  : Ours -- outcome DiT + PointNet geometry (train61 default model) + MPC   (spec g61:<model>, as check61.CTL)
  sim : Baseline -- privileged simulator rollouts + the same MPC (ceiling)      (--arm sim, selection cost hinge, no model)
Each trial writes results/phase_6_1/checks/<tag>/<suite>/<cell>/<task>/W61/root_<r>.json atomically; finished trials are skipped, so rerunning
the same command resumes. Collection workers are set to --collect while the route runs and restored to --restore at the end.
  python scripts/v61/wscheck61.py --method sim --tag W61_SIM --units 8 --collect 21
  python scripts/v61/wscheck61.py --method sim --tag W61_SIM_D48 --subset W61_SIM --decisions 48     (rerun the failures with a larger budget)
  python scripts/v61/wscheck61.py --method wm --tag W61_L500 --model results/phase_6_1/models/W61_L500 --units 8 --collect 21"""
import hashlib, argparse, json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v61")
import check61 as K

SIM = "--arm sim --pool full --max-decisions 24 --stop-rot 12 --stop-pos 2.4 --kin-check --refine-multi --sel-cost hinge --pool-mult 2"


def route(tag, method, model, units, subset=None, decisions=None, trials=None, contact3=False, extra=""):
    T = json.loads(Path(trials).read_text())["trials"] if trials else K.trials()
    if subset:                                                                                     # only the trials that ran with a valid goal and failed in <subset>
        F = {(x["suite"], x["cell"], x["task"], x["root"]) for x in json.loads((K.CK / subset / "summary.json").read_text())["rows"] if x.get("valid") and x.get("status") == "DONE" and not x["success"]}
        T = [e for e in T if (e["suite"], e["cell"], e["task"], e["root"]) in F]
    out = K.CK / tag; pend = list(T); live = {}
    while pend or live:
        for u in [u for u in live if not K.unit_active(u)]:
            live.pop(u)
        while pend and len(live) < units:
            e = pend.pop(0); u = f"p61_t_{tag}_{e['suite'][:4]}{('_' + hashlib.sha1(e['suite'].encode()).hexdigest()[:6]) if '@' in e['suite'] else ''}_{e['cell']}_{dict(reorient='reori', reposition='repos', repose='rpose')[e['task']]}_{e['root']}".replace(".", "")
            f = out / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json"
            if f.exists() or K.unit_active(u):
                continue
            ctl = (K.CTL.split() + ["--model", f"g61:{model}|{e['system']}|{e['grasp']}"]) if method == "wm" else SIM.split()
            if contact3:                                                                               # v3 candidate generator (DW4)
                ctl = ctl + ["--contact3"]
            if extra:                                                                                  # Phase 6.2 planner variants (e.g. --risk spread), appended to the controller flags
                ctl = ctl + extra.split()
            if decisions:
                ctl[ctl.index("--max-decisions") + 1] = str(decisions); ctl += ["--tick-scale", str(decisions / 24)]   # tick cap scaled with the budget
            cmd = ["bash", "scripts/v61/q61.sh", "--cell", e["cell"], "--source", "teacher", "--phys", e["phys"], "--splits", json.dumps(dict(suite=e["suite"])),
                   "--task", e["task"], "--roots", str(e["root"]), "--system", e["system"], "--assets", K.ASSETS, "--grasp", e["grasp"]] + ctl + \
                  ["--tag", "W61", "--log", "--out", str(out / e["suite"] / e["cell"])]
            subprocess.run(["bash", "scripts/guard/launch.sh", u, "4G", "--env", "opman", "--"] + cmd); live[u] = e; time.sleep(3)
        done = sum((out / e["suite"] / e["cell"] / e["task"] / "W61" / f"root_{e['root']:03d}.json").exists() for e in T)
        K.log(tag, "done", done, "/", len(T), "live", len(live), "pending", len(pend)); time.sleep(60)
    return T


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--method", choices=["wm", "sim"], required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--model", default=None); ap.add_argument("--units", type=int, default=8); ap.add_argument("--collect", type=int, default=21); ap.add_argument("--restore", type=int, default=29)
    ap.add_argument("--subset", default=None); ap.add_argument("--decisions", type=int, default=None); ap.add_argument("--trials", default=None); ap.add_argument("--contact3", action="store_true"); ap.add_argument("--extra", default="", help="extra controller flags, e.g. \"--risk spread\"")
    a = ap.parse_args(); assert a.method == "sim" or (a.model and (Path(a.model) / "model.pt").exists()), "wm needs a trained model"
    started = time.strftime("%Y-%m-%d %H:%M:%S"); K.set_workers(a.collect)
    try:
        T = route(a.tag, a.method, a.model, a.units, a.subset, a.decisions, a.trials, a.contact3, a.extra)
    finally:
        K.set_workers(a.restore)
    K.summarize(a.tag, T, started)
