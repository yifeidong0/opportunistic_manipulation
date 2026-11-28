"""Phase 5.8 Gate B geometry inputs (EXECUTION_58 Gate B G0-G3; DECISIONS_58 I15) and the outcome-model pools of the Gate B combinations.

Per combination (system, held tool, grasp; the same 10 mm rail):
  pool58_<combo>.pt     pc55b.build of the combination's records (G, X 705-d outcome-model features, Y terminal labels), the indices data58 used
                        (checked: X[D.pool] reproduces D.C exactly);
  geom58_<combo>.npz    G1  (6)        global vector of scripts/v57/geomvec57.py (hull extents / 0.1 m, mass / 1 kg, tool tip reach / 0.1 m, grasp
                                       width / 0.01 m);
                        obj (256, 6)   object surface points + outward normals from the convex decomposition used for collision, in the object
                                       body frame centred at the decomposition's centre of mass (uniform density = the simulator's mass model);
                        tool (256, 6)  held-tool + finger surface points + normals in the TCP frame (envs.physical_tool.PhysicalToolGeometry with
                                       the catalogue grasp T_GT; hull-only tool assets, no CoACD call);
                        fix (128, 6)   rail box surface points + normals in the box frame (half extents from the recorded scene);
                        patch (n_ep, 32, 6) per episode = per candidate (G3): 16 object points nearest the candidate's contact point s (offset from s,
                                       / 0.02 m) and 16 lowest object points at the decision pose (offset from the COM, / 0.1 m), with normals; all
                                       in the outcome model's interaction frame F (RF^T R_d);
                        nt (n_ep, 6)   surface normal at s and the push direction projected on the tangent plane, in F (zeros if the
                                       primitive has no contact point s).
Point counts, sampling seeds and normalisation are identical for every combination. Checks written to the npz meta: decomposition COM vs the
com_b of the recorded episodes (frame / scale check), sorted cloud extents vs ASSETS_57 extents.
  python scripts/v58/geom58.py a_B2_flat,c_FB_phillips,d_OD_marker,e_CP_wrench"""
import json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57")
from opportunistic_play.phase54.model54 import rot6d_inv

OUT = Path("results/phase_5_8/data"); N_OBJ, N_TOOL, N_FIX, K_PATCH = 256, 256, 128, 16
COMBOS = dict(c_FB_phillips=("FB", "ycb:043_phillips_screwdriver", "043_phillips_screwdriver:g0"), d_OD_marker=("OD", "ycb:040_large_marker", "040_large_marker:g0"),
              e_CP_wrench=("CP", "ycb:042_adjustable_wrench", "042_adjustable_wrench:g0"), a_B2_flat=("B2", "ycb:044_flat_screwdriver", "044_flat_screwdriver:g0"))
ASSETS = json.loads(Path("docs/cross_effector_wm_5_7/ASSETS_57.json").read_text()); CAT = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text())


def object_cloud(asset):
    import trimesh
    from opportunistic_play.objdecomp import object_parts
    parts = [p.convex_hull for p in trimesh.load(object_parts(asset)["path"], force="mesh", process=False).split(only_watertight=False) if len(p.vertices) >= 4]
    vol = np.array([p.volume for p in parts]); com = (vol[:, None] * np.stack([p.center_mass for p in parts])).sum(0) / vol.sum()
    m = trimesh.util.concatenate(parts); P, fi = trimesh.sample.sample_surface(m, 4 * N_OBJ, seed=0); N = np.asarray(m.face_normals)[fi]
    keep = np.random.default_rng(0).choice(len(P), N_OBJ, replace=False); return np.concatenate([P[keep] - com, N[keep]], 1).astype(np.float32), com, np.ptp(np.asarray(m.vertices), 0)


def tool_cloud(tool_id, grasp):
    from opportunistic_play.envs.effectors import EFFECTORS, ensure_registered
    from opportunistic_play.envs.physical_tool import PhysicalToolGeometry, tool_assets
    ensure_registered(tool_id); info = tool_assets(EFFECTORS[tool_id]["asset"], "hull"); g = PhysicalToolGeometry(tool_id, info, np.asarray(CAT["grasps"][grasp]["T_GT"], float), n_surface=N_TOOL, seed=0)
    return g.descriptor().astype(np.float32)


def box_cloud(half):
    rng = np.random.default_rng(0); h = np.asarray(half, float); area = np.array([h[1] * h[2], h[1] * h[2], h[0] * h[2], h[0] * h[2], h[0] * h[1], h[0] * h[1]]); f = rng.choice(6, N_FIX, p=area / area.sum())
    P = rng.uniform(-1, 1, (N_FIX, 3)) * h; N = np.zeros((N_FIX, 3))
    for k in range(6):
        ax, sg = k // 2, 1 - 2 * (k % 2); P[f == k, ax] = sg * h[ax]; N[f == k, ax] = sg
    return np.concatenate([P, N], 1).astype(np.float32)


def g1_vector(system, grasp):
    A = ASSETS["systems"][system]; G = CAT["grasps"][grasp]
    return np.array([x / 0.1 for x in A["extents_m"]] + [float(A["mass_kg"]), float(G["tip_reach_m"]) / 0.1, float(G["width"]) / 0.01], np.float32)


def patch_one(u, RF, Rd, obj_body, normals):
    """One candidate's local contact patch + support patch (32, 6) and contact normal / tangent (6) in frame F (G3); used for training data
    (patches) and at planning time (scripts/v58/predb58.py). Returns (patch, nt, has_contact_point)."""
    patch = np.zeros((2 * K_PATCH, 6), np.float32); nt = np.zeros(6, np.float32); RF = np.asarray(RF, float); Rd = np.asarray(Rd, float); A = RF.T @ Rd
    low = (Rd @ obj_body.T).T[:, 2]; il = np.argsort(low)[:K_PATCH]; patch[K_PATCH:, :3] = (A @ obj_body[il].T).T / 0.1; patch[K_PATCH:, 3:] = (A @ normals[il].T).T
    if "s" not in u:
        return patch, nt, False
    s = np.asarray(u["s"], float); ik = np.argsort(np.linalg.norm(obj_body - s, axis=1))[:K_PATCH]; patch[:K_PATCH, :3] = (A @ (obj_body[ik] - s).T).T / 0.02; patch[:K_PATCH, 3:] = (A @ normals[ik].T).T
    nrm = normals[ik[0]]; d = np.asarray(u.get("d", [0, 0, 0]), float); tg = d - (d @ nrm) * nrm; tg = tg / max(np.linalg.norm(tg), 1e-9); nt[:3] = A @ nrm; nt[3:] = A @ tg
    return patch, nt, True


def patches(D, Gr, Y, obj_body, normals):
    """Per-episode local contact patch + support patch (G3) in frame F."""
    n = len(D["pool"]); patch = np.zeros((n, 2 * K_PATCH, 6), np.float32); nt = np.zeros((n, 6), np.float32); no_s = 0
    for e in range(n):
        y = Y[int(D["pool"][e])]; u = Gr.groups[y["g"]]["cands"][y["j"]]; patch[e], nt[e], ok = patch_one(u, D["RF"][e], D["R0"][e], obj_body, normals); no_s += int(not ok)
    return patch, nt, no_s


def main(combos):
    import pc55b as PC
    for combo in combos:
        f = OUT / f"geom58_{combo}.npz"; fp = OUT / f"pool58_{combo}.pt"
        if f.exists() and fp.exists():
            print("exists", combo); continue
        t0 = time.time(); system, tool_id, grasp = COMBOS[combo]; D = torch.load(OUT / f"gb58_{combo}.pt", weights_only=False)
        G, X, Y = PC.build([f"results/phase_5_8/data/gb/{combo}"], "any")
        segs = np.concatenate([X[D["pool"]][:, a:b] for a, b in ((0, 304), (304, 313), (653, 705))], 1); c_err = float(np.abs(segs - D["C"]).max())
        assert c_err < 1e-5, f"{combo}: pool indices do not reproduce D.C ({c_err})"
        if not fp.exists():
            torch.save(dict(G=G, X=X, Y=Y), str(fp) + ".tmp"); os.replace(str(fp) + ".tmp", fp)
        asset = ASSETS["systems"][system]["asset"]; obj, com, ext = object_cloud(asset)
        com_b = np.asarray(json.loads((Path(G.groups[0]["file"]).parent / "manifest.json").read_text())["com_b"], float)
        fx = np.asarray(G.groups[0]["st"]["fix"])[0, 0]; fix = box_cloud(fx[4:7]); tool = tool_cloud(tool_id, grasp)
        obj_body = obj[:, :3] + com; patch, nt, no_s = patches(D, G, Y, obj_body.astype(float), obj[:, 3:].astype(float))
        meta = dict(combo=combo, system=system, asset=asset, tool=tool_id, grasp=grasp, n_episodes=int(len(D["pool"])), c_reproduce_err=c_err, com_decomp=com.tolist(), com_b_records=com_b.tolist(),
                    com_diff_mm=float(1000 * np.linalg.norm(com - com_b)), extents_sorted_cloud=sorted(ext.tolist()), extents_sorted_assets57=sorted(ASSETS["systems"][system]["extents_m"]), fixture=fx.tolist(),
                    no_contact_point=int(no_s), n_obj=N_OBJ, n_tool=N_TOOL, n_fix=N_FIX, k_patch=K_PATCH, wall_s=round(time.time() - t0, 1))
        tmp = OUT / f"geom58_{combo}.tmp.npz"; np.savez(tmp, G1=g1_vector(system, grasp), obj=obj, tool=tool, fix=fix, patch=patch, nt=nt, meta=json.dumps(meta)); os.replace(tmp, f); print(json.dumps(meta), flush=True)
    print("GEOM58_DONE")


if __name__ == "__main__":
    main(sys.argv[1].split(","))
