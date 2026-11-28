"""Phase 3.11b same-scene closed-loop video spec: Ours with the ×0.01, ×1 and ×100 world models on six FINAL311 scenes of the registered third.
Scene rule (fixed before any ladder record was viewed): per stratum (ID / unseen instance / unseen category) the first scene in sha256('vid311b|<id>')
order among support-change tasks and the first among the other tasks, restricted to scenes whose start was valid in the registered ours311 record
(start validity is a property of the scene, not of the controller). Needs all three arms' records for the six scenes.
  python scripts/v311b/vidspec311b.py -> results/phase_3_11b/videos/cmp/compare.json"""
import hashlib, json
from pathlib import Path

IDS = Path("docs/cross_effector_wm_3_11b/THIRD311b_ids.txt").read_text().split()
MAN = {t["id"]: t for t in json.loads(Path("docs/cross_effector_wm_3_11/MANIFEST_311_final.json").read_text())["trials"]}
ARMS = [("ours_x0p01", "×0.01 (874 ticks)"), ("ours_x1", "×1 (69.6k ticks)"), ("ours_x100", "×100 (7.18 M ticks)")]
STR = {"id": "in-domain tool and object", "instance_ood": "unseen instance", "category_ood": "unseen category"}


def reg_valid(i):
    f = Path("results/phase_3_11/eval/final/ours311") / f"{i}.json"
    if not f.exists():
        return False
    r = json.loads(f.read_text()); return not r.get("invalid_start") and r.get("init_status", "ok") == "ok"


def scenes():
    h = lambda i: hashlib.sha256(f"vid311b|{i}".encode()).hexdigest(); sel = []
    for st in ("id", "instance_ood", "category_ood"):
        for want_face in (True, False):
            c = sorted((i for i in IDS if MAN[i]["stratum311"] == st and ("transition" in MAN[i]["task_class"]) == want_face and reg_valid(i)), key=h)
            sel.append(c[0])
    return sel


def main():
    slots = []; caps = []
    for i in scenes():
        t = MAN[i]; row = []
        for arm, lab in ARMS:
            f = Path(f"results/phase_3_11b/eval/{arm}/{i}.json"); r = json.loads(f.read_text())
            out = "invalid start" if r.get("invalid_start") else ("success" if r["success"] else (f"failure ({r['reason']})" if r.get('reason') else "failure"))
            row.append(dict(rec=str(f), manifest="p36", style="slimforce", cap=int(t["cap_ticks"]), label=f"WM data {lab} · {t['asset'][:22]} · {t['task_class'].replace('_', ' ')} · {STR[t['stratum311']]} · {out}"))
        slots.append(row); caps.append(int(t["cap_ticks"]))
    d = Path("results/phase_3_11b/videos/cmp"); d.mkdir(parents=True, exist_ok=True)
    (d / "compare.json").write_text(json.dumps(dict(cols=3, cap=600, slot_caps=caps, speed=1.0, slots=slots), indent=1, ensure_ascii=False)); print(json.dumps([s[0]["label"] for s in slots], ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
