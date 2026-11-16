"""Phase 3.10 play documentary: scripts/v38/playvid38.py (one context's chronological play replayed from its recorded branch shards at 1.0x;
nothing staged or re-simulated) with two changes for corrected geometry:
  * grasp catalog = the one the P310 contexts were collected with (docs/cross_effector_wm_3_9/CATALOG_39.json; the index.json catalog_sha is
    checked), not playvid38's CATALOG_35;
  * the in-scene ghosts of previously visited object states are drawn from the scan's feature edges (objdecomp.outline_edges, as the Phase 3.9
    goal ghosts) for mesh objects, so cavities and concave outlines appear as the simulator now collides them; boxes keep the hull edges.
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/playvid310.py --ctx results/phase_3_10/play/P310/T4-O2-block-g0-G0 --out results/phase_3_10/videos/play/T4-O2-block.mp4 [--max-ticks 3000]"""
import json, os, sys

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v38")
import playvid38 as PV

CAT39 = json.load(open("docs/cross_effector_wm_3_9/CATALOG_39.json")); PV.CAT = CAT39


def _build_ghosts(self, u):
    import sapien
    from scipy.spatial.transform import Rotation as R
    o = u.obj
    if getattr(o, "kind", None) == "mesh":
        from opportunistic_play.objdecomp import outline_edges
        sc = getattr(o, "scale", 1.0); Vh, E = outline_edges(o.asset, sc if np.ndim(sc) == 0 else list(sc), max_edges=160)
    else:
        H = o.hull; ang = np.asarray(H.face_adjacency_angles); E = np.asarray(H.face_adjacency_edges)[ang > np.radians(12.0)]; Vh = np.asarray(H.vertices, float)
        E = E[np.argsort(-np.linalg.norm(Vh[E[:, 0]] - Vh[E[:, 1]], axis=1))][:90]
    acts = []; mtl = sapien.render.RenderMaterial(base_color=[0.55, 0.72, 1.0, 1.0], emission=[0.25, 0.35, 0.65, 1.0])
    for i in range(PV.N_GHOST):
        b = u.scene.create_actor_builder()
        for a_i, b_i in E:
            a_, b_ = Vh[a_i], Vh[b_i]; d = b_ - a_; L = float(np.linalg.norm(d))
            if L < 1e-4:
                continue
            rot = R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat(); b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=0.0008, half_length=L / 2, material=mtl)
        b.initial_pose = sapien.Pose(p=[2.0 + 0.1 * i, 2.0, -1.0]); acts.append(b.build_kinematic(name=f"ghost_{i}"))
    return acts


PV.Clip._build_ghosts = _build_ghosts

if __name__ == "__main__":
    from pathlib import Path
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    a = sys.argv; ctx = Path(a[a.index("--ctx") + 1]); sha = json.loads((ctx / "index.json").read_text())["manifest"].get("catalog_sha")
    assert sha == CAT39["sha256"], f"{ctx}: collected with catalog {sha}, not CATALOG_39"
    PV.main()
