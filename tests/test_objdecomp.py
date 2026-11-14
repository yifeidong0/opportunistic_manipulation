"""Target-object collision geometry (2026-11-14 fix): mesh objects collide as their convex decomposition, the textured scan is rendered at
the simulated scale, and the legacy one-hull mode stays available. Run: PYTHONPATH=src OMP_NUM_THREADS=1 python -m pytest -q tests/test_objdecomp.py"""
import numpy as np
import pytest
import trimesh

from opportunistic_play.objdecomp import asset_dir, object_parts, parts_mass_properties

POT = "Ecoforms_Plant_Container_QP_Turquoise"          # open-topped plant pot: hull fill 0.28
BLOCK = "036_wood_block"                               # YCB cuboid: nearly convex


def _env(asset, mode, scale=1.1, mass=0.12):
    import gymnasium as gym
    import opportunistic_play.envs.cube_scene  # noqa: F401  (registers OPlayCube-v0)
    env = gym.make("OPlayCube-v0", object_spec=dict(kind="mesh", asset=asset, scale=scale, mass=mass, mu=0.6, name=f"{asset}@t{scale}"),
                   object_collision=mode, num_envs=1, obs_mode="state", sim_backend="physx_cpu", render_mode=None)
    env.reset(seed=0); return env


def _drop_ray(env, asset, scale):
    """Place the object upright (asset frame) away from the robot and cast a ray straight down through its hull centre; returns the hit
    height above the object's lowest point, and the hull height."""
    import sapien
    u = env.unwrapped; hull = trimesh.load(asset_dir(asset) / "collision.ply", force="mesh").convex_hull; hull.apply_scale(scale)
    V = np.asarray(hull.vertices); zmin, zmax = V[:, 2].min(), V[:, 2].max(); c = hull.centroid
    p = np.array([0.15, 0.25, -zmin + 0.002]); u.cube.set_pose(sapien.Pose(p=p.tolist()))      # test-time placement (no stepping)
    hit = u.scene.px.raycast(np.array([p[0] + c[0], p[1] + c[1], 0.6], np.float32), np.array([0, 0, -1], np.float32), 1.0)
    assert hit is not None
    return float(hit.position[2] - (p[2] + zmin)), float(zmax - zmin)


def test_decomposition_cached_and_concave():
    m = object_parts(POT)
    assert m["method"] == "coacd" and m["n_parts"] > 4 and m["hull_fill"] < 0.6
    b = object_parts(BLOCK)
    assert b["method"] == "ycb_collision_ply" and b["hull_fill"] > 0.85


def test_mass_properties_scale_with_scale():
    P = object_parts(POT)["path"]; a = parts_mass_properties(P, 1.0, 0.1); b = parts_mass_properties(P, 1.2, 0.1)
    assert b["volume"] == pytest.approx(a["volume"] * 1.2 ** 3, rel=1e-6)
    assert np.allclose(b["com"], a["com"] * 1.2, atol=1e-9)
    assert np.allclose(b["inertia"], a["inertia"] * 1.2 ** 2, rtol=1e-6)                 # same mass, lengths x 1.2


def test_pieces_match_scan_extent():
    """Collision pieces and the rendered scan occupy the same box (frames agree; scale is applied to both)."""
    for asset in (POT, BLOCK):
        parts = trimesh.load(object_parts(asset)["path"], force="mesh"); scan = trimesh.load(asset_dir(asset) / "textured.obj", force="mesh")
        assert np.allclose(parts.bounds, scan.bounds, atol=0.006), asset


def test_ray_enters_the_pot_only_with_decomposition():
    """The pot's cavity is open in decomp mode (a downward ray through the centre reaches near the inner floor) and closed in the legacy hull
    mode (the ray stops on the hull's top)."""
    s = 1.1
    e = _env(POT, "decomp", s); h_dec, H = _drop_ray(e, POT, s); e.close()
    e = _env(POT, "hull", s); h_hull, _ = _drop_ray(e, POT, s); e.close()
    assert h_hull > H - 0.004
    assert h_dec < 0.5 * H


def test_mass_set_and_pieces_loaded():
    e = _env(POT, "decomp", 0.9, 0.2); u = e.unwrapped
    body = u.cube._bodies[0]
    assert body.mass == pytest.approx(0.2, rel=1e-5)
    assert len(body.get_collision_shapes()) >= 8
    assert u.object_parts["n_parts"] >= 8
    e.close()
    e = _env(POT, "hull", 0.9, 0.2); assert len(e.unwrapped.cube._bodies[0].get_collision_shapes()) == 1; e.close()


def test_scan_thumbnail_matches_hull_thumbnail_frame():
    """Sidebar thumbnails: the textured-scan view of a near-convex object covers the same pixels as the old hull view at any orientation
    (same view, centring and size rule)."""
    from scipy.spatial.transform import Rotation as Rot
    from opportunistic_play.reporting.mosaic import Thumb
    from opportunistic_play.reporting.scanthumb import ScanThumb
    bg = np.array([245, 245, 242])
    hull = trimesh.load(asset_dir("003_cracker_box") / "textured.obj", force="mesh").convex_hull; hull.apply_scale(1.1)
    A, B = ScanThumb("003_cracker_box", 1.1, 90), Thumb(hull, 90)
    for Rm in Rot.random(5, random_state=0).as_matrix():
        a = np.abs(np.asarray(A.draw(Rm), int) - bg).sum(2) > 30; b = np.abs(np.asarray(B.draw(Rm), int) - bg).sum(2) > 30
        assert (a & b).sum() / (a | b).sum() > 0.85
