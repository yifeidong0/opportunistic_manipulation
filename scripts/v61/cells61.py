"""Phase 6.1 cells and splits (EXECUTION_61 §3, DECISIONS_61 D1): training cells = (training tool, grasp, training object) minus the held-out
tool-object pairs; test definitions for the periodic MPC check.
Held-out pairs (unseen combination): training tool i (order of select61.TRAIN) is held out with training object (3 i + 1) mod 10, so every tool
has exactly one held-out partner and every object one or two; all grasps of a held-out pair are excluded from training.
Test sets: unseen combination = the held-out pairs (grasp g61_0); OOD tools = each test tool (grasp g61_0) with two training objects;
OOD objects = each test object with two training tools (grasp g61_0); held-out physics = in-domain cells with physics drawn from the held-out
region. Cell id = <tool asset prefix>g<k>_<object system id>, e.g. 013g0_T01.
  python3 scripts/v61/cells61.py -> docs/cross_effector_wm_6_1/CELLS_61.json"""
import hashlib, json, os, sys, time
from pathlib import Path

sys.path.insert(0, "scripts/v61")
from select61 import TEST, TRAIN

G = json.loads(Path("docs/cross_effector_wm_6_1/GRASPS_61.json").read_text()); A = json.loads(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_text())
OBJ_TR = [f"T{i:02d}" for i in range(1, 11)]; OBJ_TE = [f"X{i:02d}" for i in range(1, 9)]
short = lambda asset: asset.split("_")[0]


def main():
    held = {(TRAIN[i], OBJ_TR[(3 * i + 1) % 10]) for i in range(len(TRAIN))}; cells = {}; test = dict(unseen_combination=[], ood_tool=[], ood_object=[], heldout_physics=[])
    for t in TRAIN:
        gids = G["tools"][f"ycb:{t}"]["grasp_ids"]
        for o in OBJ_TR:
            for gid in gids:
                k = int(gid.split("g61_")[1]); cid = f"{short(t)}g{k}_{o}"
                if (t, o) in held:
                    if k == 0:
                        test["unseen_combination"].append(dict(cell=cid, tool=t, grasp=gid, system=o))
                    continue
                cells[cid] = dict(tool=t, grasp=gid, system=o, object=A["systems"][o]["asset"], splits=dict(tool="train", object="train", pair="seen"), active=True)
    for i, t in enumerate(TEST):
        gid = G["tools"][f"ycb:{t}"]["grasp_ids"][0]
        for o in (OBJ_TR[(2 * i) % 10], OBJ_TR[(2 * i + 5) % 10]):
            test["ood_tool"].append(dict(cell=f"{short(t)}g0_{o}", tool=t, grasp=gid, system=o))
    for i, o in enumerate(OBJ_TE):
        for t in (TRAIN[(2 * i) % len(TRAIN)], TRAIN[(2 * i + 7) % len(TRAIN)]):
            gid = G["tools"][f"ycb:{t}"]["grasp_ids"][0]; test["ood_object"].append(dict(cell=f"{short(t)}g0_{o}", tool=t, grasp=gid, system=o))
    ind = sorted(c for c in cells if c.split("_")[0].endswith("g0"))
    test["in_domain"] = [dict(cell=c, **{k: cells[c][k] for k in ("tool", "grasp", "system")}) for c in ind[::max(1, len(ind) // 12)][:12]]
    test["heldout_physics"] = [dict(x, phys="heldout") for x in test["in_domain"][:6]]
    body = dict(kind="phase61_cells", created=time.strftime("%Y-%m-%d %H:%M %Z"), rule=__doc__.split("\n")[1:8], held_out_pairs=sorted([list(p) for p in held]), n_cells=len(cells), cells=cells, test=test,
                grasps_sha=G["sha256"][:16], assets_sha=hashlib.sha256(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_bytes()).hexdigest()[:16])
    p = Path("docs/cross_effector_wm_6_1/CELLS_61.json"); t_ = p.with_suffix(".tmp"); t_.write_text(json.dumps(body, indent=1)); os.replace(t_, p)
    print(len(cells), "training cells;", {k: len(v) for k, v in test.items()}, "held-out pairs", sorted(held))


def add_new(prefix="N", n=9):
    """DW8 (11-30): append the cells of the 9 added training objects N01-N09 (ASSETS_61.json) -- every training tool x grasp x new object, no
    held-out pairs (the unseen-combination test set stays on T01-T10) -- marked batch "new9"; existing cells and test sets are unchanged."""
    p = Path("docs/cross_effector_wm_6_1/CELLS_61.json"); C = json.loads(p.read_text()); new = [f"{prefix}{i:02d}" for i in range(1, n + 1)]; k_add = 0
    for t in TRAIN:
        for o in new:
            for gid in G["tools"][f"ycb:{t}"]["grasp_ids"]:
                cid = f"{short(t)}g{int(gid.split('g61_')[1])}_{o}"
                if cid not in C["cells"]:
                    C["cells"][cid] = dict(tool=t, grasp=gid, system=o, object=A["systems"][o]["asset"], splits=dict(tool="train", object="train", pair="seen"), active=True, batch="new9"); k_add += 1
    C["n_cells"] = len(C["cells"]); C["new9"] = dict(added=time.strftime("%Y-%m-%d %H:%M %Z"), systems=new, cells=sum(1 for v in C["cells"].values() if v.get("batch") == "new9"), assets_sha=hashlib.sha256(Path("docs/cross_effector_wm_6_1/ASSETS_61.json").read_bytes()).hexdigest()[:16])
    t_ = p.with_suffix(".tmp"); t_.write_text(json.dumps(C, indent=1)); os.replace(t_, p); print("added", k_add, "cells; total", C["n_cells"], C["new9"])


if __name__ == "__main__":
    add_new() if "--add-new" in sys.argv else main()
