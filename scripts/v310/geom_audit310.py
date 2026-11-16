"""Phase 3.10 Gate A.1 — corrected-geometry audit of every benchmark object, in the simulator's own collision geometry:
  * decomposition source / pieces / hull fill (objdecomp meta), explicit flag if an object would fall back to one hull;
  * multi-body scan rule (phase310.geom310.exclusion);
  * cavity probe: the object upright (asset frame) on the table, an 11 x 11 grid of downward PhysX raycasts over its footprint in the
    decomposition scene and in the legacy one-hull scene; cavity depth = hull hit height - decomposition hit height. A cavity is
    "physically open" when >= 3 % of the rays reach >= 5 mm below the hull surface;
  * mass under the Phase 3.9 rule (hull volume) and the Phase 3.10 rule (decomposition volume) at density 400 kg/m^3.
Output results/phase_3_10/audit/geom_audit310.json (atomic).
  OMP_NUM_THREADS=1 PYTHONPATH=src python scripts/v310/geom_audit310.py"""
import json, os, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.objdecomp import asset_dir, object_parts
from opportunistic_play.phase310.geom310 import GEOM310_VERSION, decomp_volume, scan_bodies


def probe(asset, mode, n=11, scale=1.0):
    import gymnasium as gym
    import sapien
    import trimesh
    import opportunistic_play.envs.cube_scene  # noqa: F401
    env = gym.make("OPlayCube-v0", object_spec=dict(kind="mesh", asset=asset, scale=scale, mass=0.1, mu=0.6, name=f"{asset}@probe"), object_collision=mode, num_envs=1, obs_mode="state", sim_backend="physx_cpu", render_mode=None)
    env.reset(seed=0); u = env.unwrapped
    try:
        hull = trimesh.load(asset_dir(asset) / "collision.ply", force="mesh").convex_hull; V = np.asarray(hull.vertices) * scale; zmin = V[:, 2].min(); lo, hi = V[:, :2].min(0), V[:, :2].max(0)
        p = np.array([0.15, 0.25, -zmin + 0.002]); u.cube.set_pose(sapien.Pose(p=p.tolist())); out = np.full((n, n), np.nan)
        for i, x in enumerate(np.linspace(lo[0], hi[0], n + 2)[1:-1]):
            for j, y in enumerate(np.linspace(lo[1], hi[1], n + 2)[1:-1]):
                hit = u.scene.px.raycast(np.array([p[0] + x, p[1] + y, 0.6], np.float32), np.array([0, 0, -1], np.float32), 1.0)
                if hit is not None and hit.shape is not None and hit.position[2] > 0.0005:
                    out[i, j] = float(hit.position[2])
        return out
    finally:
        env.close()


def main():
    M = json.load(open("docs/cross_effector_wm_3_9/MANIFEST_39_full.json")); assets = sorted({t["asset"] for t in M["trials"]}); rows = []; t0 = time.time()
    for a in assets:
        P = object_parts(a); fr, nb = scan_bodies(a); hd = probe(a, "hull"); dd = probe(a, "decomp"); both = np.isfinite(hd) & np.isfinite(dd); depth = np.where(both, hd - dd, 0.0); through = np.isfinite(hd) & ~np.isfinite(dd)
        open_frac = float(((depth >= 0.005) | through).sum() / max(np.isfinite(hd).sum(), 1)); vol_h = float(P["hull_volume"]); vol_d = decomp_volume(a)
        rows.append(dict(asset=a, method=P["method"], n_parts=int(P["n_parts"]), hull_fill=round(float(P["hull_fill"]), 3), one_hull_fallback=bool(P["n_parts"] <= 1 and P["hull_fill"] < 0.9), bodies=fr, n_bodies=nb, excluded=(f"multi_body_scan ({nb} bodies)" if nb >= 2 else None),
                         rays=int(np.isfinite(hd).sum()), cavity_open_frac=round(open_frac, 3), cavity_max_mm=round(1000 * float(np.max(depth)), 1), rays_through=int(through.sum()), cavity_open=bool(open_frac >= 0.03),
                         mass_hull_rule_kg=round(400 * vol_h, 4), mass_decomp_rule_kg=round(400 * vol_d, 4)))
        r = rows[-1]; print(f"{a[:40]:40s} {r['method']:17s} parts {r['n_parts']:2d} fill {r['hull_fill']:.2f} bodies {nb} open {r['cavity_open_frac']:.2f} max {r['cavity_max_mm']:5.1f} mm through {r['rays_through']:3d} mass {r['mass_hull_rule_kg']:.3f}->{r['mass_decomp_rule_kg']:.3f}", flush=True)
    summ = dict(objects=len(rows), excluded=[r["asset"] for r in rows if r["excluded"]], one_hull_fallback=[r["asset"] for r in rows if r["one_hull_fallback"]], cavity_open=[r["asset"] for r in rows if r["cavity_open"]], wall_s=round(time.time() - t0, 1), version=GEOM310_VERSION)
    out = Path("results/phase_3_10/audit/geom_audit310.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(summary=summ, rows=rows), indent=1)); os.replace(tmp, out); print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
