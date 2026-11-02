"""Counts physically separate pieces in each target mesh. A mesh made of disconnected pieces is simulated as one rigid body, so pieces that would fall apart in the real world stay locked together. The rule reads geometry only."""
import json
from pathlib import Path
import numpy as np, trimesh
from opportunistic_play.objects import GSO_MODELS
from opportunistic_play.common import *  # noqa: F401,F403


def parts(p, floor=0.03):
    m = trimesh.load(p, force="mesh", process=False); m.merge_vertices(merge_tex=True, merge_norm=True); lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(m.faces)); a = np.bincount(lab, weights=m.area_faces); a = np.sort(a)[::-1] / a.sum(); return dict(n_big=int((a >= floor).sum()), largest=round(float(a[0]), 3), n_all=int(len(a)))


out = {}
for f in ("SPLIT_V2", "SPLIT_V2B"):
    S = json.load(open(f"docs/cross_object_2_8b/{f}.json"))
    for k in S["train"] + S["test"] + S["dev_exposed"]:
        if k in out: continue
        src = S["objects"][k]["source"]; d = GSO_MODELS / k if src == "gso" else Path.home() / ".maniskill/data/assets/mani_skill2_ycb/models" / k
        p = next((d / x for x in ("textured.obj", "meshes/model.obj", "collision.ply") if (d / x).exists()), None)
        out[k] = parts(p) if p else None; print(k, out[k], flush=True)
Path("docs/cross_object_2_8b/MESH_PARTS.json").write_text(json.dumps(out, indent=0)); print("done", flush=True)
