"""Phase 3.9 physics probe (diagnosis, DEV39 only): 8 DEV39 trials (hash order sha256(id + ':39probe'), 2 per stratum face / yaw / reposition /
face-with-fixture) x 3 physics settings with start, goal, grasp and object scale unchanged: light-slippery (density 150, friction object 0.35,
table 0.40, tool 0.40, fixture 0.35), nominal (Phase 3.8 values: density 300, all 0.6), heavy-grippy (density 1000, 0.90 / 0.80 / 0.90 / 0.90).
Writes docs/cross_effector_wm_3_9/MANIFEST_39_drprobe.json (ids <trial>@<setting>) and DRPROBE39_ids.txt.
  PYTHONPATH=src python scripts/v39/drprobe39.py"""
import copy, hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "src")
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = Path("docs/cross_effector_wm_3_9"); SET = {"light": (150.0, 0.35, 0.40, 0.40, 0.35), "nominal": (300.0, 0.60, 0.60, 0.60, 0.60), "heavy": (1000.0, 0.90, 0.80, 0.90, 0.90)}


def main():
    M = json.loads((D / "MANIFEST_39_full.json").read_text()); T = {t["id"]: t for t in M["trials"]}; dev = [l.strip() for l in open(D / "DEV39_ids.txt") if l.strip()]
    dev.sort(key=lambda i: hashlib.sha256((i + ":39probe").encode()).hexdigest()); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); pick = []
    want = [("face", False), ("face", False), ("yaw", False), ("yaw", False), ("reposition", False), ("reposition", False), ("face", True), ("face", True)]
    for kind, fx in want:
        for i in dev:
            t = T[i]; k = "reposition" if t["family"] == "reposition" else t.get("stratum")
            if i not in pick and k == kind and bool(t.get("boxes")) == fx and not t.get("excluded"):
                pick.append(i); break
    out = []
    for i in pick:
        t = T[i]; vol = float(ObjectModel.from_spec(dict(object_spec(TB, t["asset"]), scale=t["phys"]["obj"]["scale"])).hull.volume)
        for name, (dens, mo, mt, mtool, mf) in SET.items():
            u = copy.deepcopy(t); ph = u["phys"]; ph["obj"].update(density=dens, mu=mo, mass=round(dens * vol, 5)); ph.update(table_mu=mt, tool_mu=mtool, fixture_mu=mf, probe=name)
            if u.get("boxes"):
                u["boxes"] = [dict(b, mu=mf) for b in u["boxes"]]
            u.update(id=f"{i}@{name}", pair_id=i, probe=name); out.append(u)
    body = dict(kind="manifest", version="3.9", set="drprobe", base=pick, settings=SET, trials=out); f = D / "MANIFEST_39_drprobe.json"; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(body)); tmp.replace(f)
    (D / "DRPROBE39_ids.txt").write_text("\n".join(t["id"] for t in out) + "\n"); print(len(out), "probe trials from", pick)


if __name__ == "__main__":
    main()
