"""Phase 3.4 executor: one end-to-end episode per (task, configuration) with the frozen inner controller (default a1 = Phase 3.2 W32 + primitive MPC +
Phase 3.3 arc_tip fix) through the unchanged Phase 3.3 trial procedure (scripts/v33/eval33.run_pair: physical acquisition of the configuration's
grasp from the nest with <= 2 attempts, transport, settle, saved post-transport state, controller <= 600 actions, success = 30 deg / 3 cm held 3
settled ticks AND tool retained). The configuration's fixture (if any) is installed before the episode (external setup). An episode is identified by
exec id = <task>__<tool>-<grasp>-<fixture>; every selector that picks this configuration for this task shares the record (the procedure is
deterministic given task and configuration). Records -> results/phase_3_4/eval/<set>/physical/<exec id>.json (atomic; existing skipped).
  PYTHONPATH=src python scripts/v34/eval34.py --set dev --ids <exec ids>"""
import argparse, json, os, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v33")
import eval33 as E

D4 = Path("docs/cross_effector_wm_3_4"); CAT = json.load(open(D4 / "CATALOG_34.json")); CFG = {c["id"].replace("|", "-"): c for c in CAT["configs"]}


def tasks():
    out = {t["id"]: t for t in json.load(open(D4 / "MANIFEST_34.json"))["tasks"]}
    if (D4 / "XFER_34.json").exists():
        out.update({t["id"]: t for t in json.load(open(D4 / "XFER_34.json"))["tasks"]})
    if (D4 / "CONFIRM_34.json").exists():
        out.update({t["id"]: t for t in json.load(open(D4 / "CONFIRM_34.json"))["tasks"]})
    if (D4 / "XFER2_34.json").exists():
        out.update({t["id"]: t for t in json.load(open(D4 / "XFER2_34.json"))["tasks"]})
    return out


def trial(task, cfg_key):
    c = CFG[cfg_key]; fo = task["fixture_options"][c["fixture"]]
    assert fo["ok"], f"inadmissible fixture {c['fixture']} for {task['id']}"
    g = E.BANK["grasps"][c["grasp_id"]]; boxes = fo["boxes"]
    return dict(task, id=f"{task['id']}__{cfg_key}", pair_id=task["id"], tool=c["tool"], grasp_id=c["grasp_id"], grasp_split=g["split"], grasp_family=g["family"], boxes=boxes, n_fix=len(boxes or []), constraint=c["fixture"], seed=0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", required=True); ap.add_argument("--ids", nargs="+", required=True); ap.add_argument("--ctrl", default="a1"); ap.add_argument("--max-actions", type=int, default=600); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    T = tasks(); spec = dict(E.C31[a.ctrl], name=a.ctrl); wm = None
    if spec.get("wm"):
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(spec["wm"])
    out = Path("results/phase_3_4/eval") / (a.set if a.ctrl == "a1" and a.seed == 0 else f"{a.set}_{a.ctrl}_s{a.seed}"); (out / "physical").mkdir(parents=True, exist_ok=True)
    for x in a.ids:
        if (out / "physical" / f"{x}.json").exists():
            continue
        tid, ck = x.split("__"); E.run_pair(trial(T[tid], ck), spec, wm, ["physical"], a.max_actions, a.seed, out)


if __name__ == "__main__":
    main()
