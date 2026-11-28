"""Phase 3.12 same-scene closed-loop video spec (PLAN_312 §9.2): Anchor-MPC / DiT-MPC on six quarter scenes (DiT-Plan dropped with the
scope decision of 2026-11-23 18:36; its column can be restored by adding the arm to ARMS).
Scene rule (fixed before any Phase 3.12 closed-loop record was viewed): per stratum (ID / unseen instance / unseen category) the first scene in
sha256('vid312|<id>') order among support-change tasks and the first among the other tasks, restricted to scenes whose start was valid in the
anchor's FINAL311 record (start validity is a property of the scene). Needs every listed arm's record for the six scenes.
  python3 scripts/v312/vidspec312.py -> results/phase_3_12/videos/cmp/compare.json; render with scripts/v311b/video311b.py grid/concat"""
import hashlib, json
from pathlib import Path

IDS = Path("docs/cross_effector_wm_3_12/QUARTER312_ids.txt").read_text().split()
MAN = {t["id"]: t for t in json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())["trials"]}
ARMS = [("anchor311", "results/phase_3_11/eval/final/anchor311", "Anchor-MPC"), ("ditmpc312", "results/phase_3_12/eval/quarter/ditmpc312", "DiT-MPC (ours)")]
STR = {"id": "in-domain tool and object", "instance_ood": "unseen instance", "category_ood": "unseen category"}


def anchor_valid(i):
    f = Path(ARMS[0][1]) / f"{i}.json"
    if not f.exists():
        return False
    r = json.loads(f.read_text()); return not r.get("invalid_start") and r.get("init_status", "ok") == "ok"


def scenes():
    h = lambda i: hashlib.sha256(f"vid312|{i}".encode()).hexdigest(); sel = []
    for st in ("id", "instance_ood", "category_ood"):
        for want_face in (True, False):
            c = sorted((i for i in IDS if MAN[i]["stratum311"] == st and ("transition" in MAN[i]["task_class"]) == want_face and anchor_valid(i)), key=h)
            sel.append(c[0])
    return sel


def main():
    slots = []; caps = []; missing = []
    for i in scenes():
        t = MAN[i]; row = []
        for arm, d, lab in ARMS:
            f = Path(d) / f"{i}.json"
            if not f.exists():
                missing.append((arm, i)); continue
            r = json.loads(f.read_text()); out = "invalid start" if r.get("invalid_start") else ("success" if r["success"] else (f"failure ({r['reason']})" if r.get("reason") else "failure"))
            row.append(dict(rec=str(f), manifest="p36", style="slimforce", cap=int(t["cap_ticks"]), label=f"{lab} · {t['asset'][:22]} · {t['task_class'].replace('_', ' ')} · {STR[t['stratum311']]} · {out}"))
        slots.append(row); caps.append(int(t["cap_ticks"]))
    if missing:
        print("missing records:", missing); return
    d = Path("results/phase_3_12/videos/cmp"); d.mkdir(parents=True, exist_ok=True)
    (d / "compare.json").write_text(json.dumps(dict(cols=len(ARMS), cap=max(caps), slot_caps=caps, speed=1.0, slots=slots, rule="per stratum first support-change and first other task in sha256('vid312|id') order among quarter scenes with a valid anchor start", ids=scenes()), indent=1)); print("spec written for", scenes())


if __name__ == "__main__":
    main()
