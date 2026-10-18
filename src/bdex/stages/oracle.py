"""Oracle StageSpecs computed from each scene's geometry (numbers are programmatic, never guessed), plus the
mapping StageSpec -> required B motion used by the planner (bdex.envs.tasks.stage_motion is the executable form)."""

from __future__ import annotations

from bdex.envs.base import SceneSpec
from bdex.stages.schema import StageSpec


def oracle_specs(spec: SceneSpec) -> list[StageSpec]:
    P, g, t = spec.params, spec.goal, spec.task
    ents = [f.name for f in spec.fixtures]
    if t == "slot_extract_align":
        return [
            StageSpec(t, "extract", "Pull the block out of the covered slot toward the robot.",
                      goal_B=dict(type="relative_displacement", frame="object_B", axis_B=[-1, 0, 0],
                                  min_distance_m=round(P["x_B"] - g["x_extract"], 4)),
                      contact_B=dict(regions=["back_face"], normal_B=dict(mean=[1, 0, 0], cone_half_angle_deg=20),
                                     engagement="capture_feature_for_tensile_contact"),
                      motion=dict(preferred_twist_B=[-0.1, 0, 0, 0, 0, 0], phases=["approach", "engage", "pull", "release"]),
                      wrench=dict(force_direction_B=[-1, 0, 0], required_magnitude_N=None,
                                  magnitude_source="must_be_calibrated_or_estimated_from_sim", suppress_lateral_force=True),
                      geometry=dict(max_tool_thickness_m=round(P["gap_top"], 4), behind_gap_m=round(P["gap_back"], 4),
                                    reach_beyond_mouth_m=round(P["L"] + P["gap_back"] / 2 + 0.005, 4),
                                    entities=["trench_roof", "trench_back", "trench_wall_l", "trench_wall_r"]),
                      completion=dict(predicate="B_clear_of_mouth", x_max=round(g["x_mouth"] - P["L"] / 2 - 0.004, 4)),
                      uncertainties=["B-table friction", "hook engagement depth"]),
            StageSpec(t, "align_dock", "Push the block sideways under the shelf into the narrow pocket, square.",
                      goal_B=dict(type="planar_pose", frame="world", target_xy=[round(v, 4) for v in g["dock"]], yaw_deg=0.0,
                                  tol_xy_m=round(g["dock_clear"] + 0.002, 4), tol_yaw_deg=5.0),
                      contact_B=dict(regions=["-y face"], normal_B=dict(mean=[0, -1, 0], cone_half_angle_deg=15), engagement="face_push"),
                      motion=dict(preferred_twist_B=[0, 0.1, 0, 0, 0, 0], phases=["approach", "engage", "push", "release"]),
                      wrench=dict(force_direction_B=[0, 1, 0], required_magnitude_N=None, magnitude_source="sim",
                                  suppress_moment_about_z=True),
                      geometry=dict(shelf_clearance_m=round(P["H"] + P["shelf_gap"], 4), pocket_clearance_m=round(P["dock_clear"], 4),
                                    push_under_shelf_m=round(P["dock_depth"], 4), contact_face_width_m=round(P["L"], 4),
                                    entities=["dock_shelf", "dock_wall_l", "dock_wall_r", "dock_stop"]),
                      completion=dict(predicate="B_in_dock", **{k: round(v, 4) if isinstance(v, float) else v for k, v in dict(yd=g["dock"][1]).items()}),
                      uncertainties=["yaw drift under narrow contact"]),
        ]
    if t in ("recessed_dial_slide", "coin_lock"):
        out = [
            StageSpec(t, "rotate", "Turn the puck in the recess until it lines up with the exit guide.",
                      goal_B=dict(type="rotation_about_axis", frame="world", axis_world=[0, 0, 1], angle_deg=0.0,
                                  tol_deg=3.0, about="B_center"),
                      contact_B=dict(regions=["top groove"], normal_B=dict(mean=[1, 0, 0], cone_half_angle_deg=10),
                                     engagement="two_sided_groove"),
                      motion=dict(preferred_twist_B=[0, 0, 0, 0, 0, -1], phases=["approach", "insert", "turn", "release"]),
                      wrench=dict(moment_axis_world=[0, 0, 1], required_magnitude_N=None, magnitude_source="sim",
                                  suppress_translation=True),
                      geometry=dict(groove_width_m=round(P["slot_w"], 4), groove_length_m=round(P["slot_len"], 4),
                                    groove_depth_m=round(P["slot_depth"], 4), recess_depth_m=round(P["wall_h"], 4),
                                    entities=["guide_l", "guide_r", "guide_end"]),
                      completion=dict(predicate="yaw_aligned", tol_deg=3.0),
                      uncertainties=["recess wall friction", "tool play in groove"]),
            StageSpec(t, "slide", "Push the puck along the guide into the end pocket.",
                      goal_B=dict(type="relative_displacement", frame="world", axis_B=[1, 0, 0],
                                  min_distance_m=round(g["end_x"] - g["center"][0], 4)),
                      contact_B=dict(regions=["-x face"], normal_B=dict(mean=[-1, 0, 0], cone_half_angle_deg=15), engagement="face_push"),
                      motion=dict(preferred_twist_B=[0.1, 0, 0, 0, 0, 0], phases=["approach", "engage", "push", "release"]),
                      wrench=dict(force_direction_B=[1, 0, 0], required_magnitude_N=None, magnitude_source="sim"),
                      geometry=dict(gap_behind_B_m=round(g["R"] - P["L"] / 2, 4), guide_clearance_m=round(P["guide_clear"], 4),
                                    recess_depth_m=round(P["wall_h"], 4), entities=["guide_end"]),
                      completion=dict(predicate="B_at_guide_end", x_min=round(g["end_x"] - 0.012, 4)),
                      uncertainties=["guide friction"]),
        ]
        if t == "coin_lock":       # flush lid: the -x face is not reachable from above; either the slot end or friction
            out[1].contact_B = dict(regions=["slot end (-x wall of the groove)", "top face"],
                                    normal_B=dict(mean=[-1, 0, 0], cone_half_angle_deg=20), engagement="face_push")
            out[1].wrench["alternatives"] = "friction drag on the top face if mu(tool,B) > mu(B,floor)"
        return out
    if t == "edge_lift_seat":
        return [
            StageSpec(t, "lift", "Get under the near edge of the plate and lift it.",
                      goal_B=dict(type="tilt_about_edge", frame="world", axis_world=[0, 1, 0], angle_deg=20.0, edge="far_bottom"),
                      contact_B=dict(regions=["underside near -x edge"], normal_B=dict(mean=[0, 0, -1], cone_half_angle_deg=15),
                                     engagement="lift_from_below"),
                      motion=dict(preferred_twist_B=[0, 0, 0.05, 0, -0.5, 0], phases=["approach", "insert", "lift"]),
                      wrench=dict(force_direction_B=[0, 0, 1], required_magnitude_N=None, magnitude_source="sim"),
                      geometry=dict(channel_height_m=round(P["plat"], 4), channel_width_m=round(P["overhang"], 4),
                                    entities=["platform", "front_lip"]),
                      completion=dict(predicate="tilt_ge", deg=20.0, measured="mid-motion (unstable state)"),
                      uncertainties=["intermediate state unstable: B falls back if released"]),
            StageSpec(t, "seat", "Keep turning the plate through vertical until it rests on the leaning support.",
                      goal_B=dict(type="tilt_about_edge", frame="world", axis_world=[0, 1, 0], angle_deg=100.0, edge="far_bottom"),
                      contact_B=dict(regions=["underside near -x edge"], normal_B=dict(mean=[0, 0, -1], cone_half_angle_deg=60),
                                     engagement="lift_from_below"),
                      motion=dict(preferred_twist_B=[0, 0, 0.05, 0, -0.5, 0], phases=["lift", "settle", "release"]),
                      wrench=dict(moment_axis_world=[0, -1, 0], required_magnitude_N=None, magnitude_source="sim"),
                      geometry=dict(support_lean_deg_is_not_length=True, support_height_m=round(P["back_h"], 4),
                                    entities=["back_support"]),
                      completion=dict(predicate="tilt_between", lo=95.0, hi=round(90 + P["lean_deg"] + 8, 1)),
                      uncertainties=["seating friction"]),
        ]
    if t == "couch_phone":
        return [StageSpec(t, "drag_out", "Get the phone out from under the sofa so its end sticks out.",
                          goal_B=dict(type="relative_displacement", frame="world", axis_B=[-1, 0, 0],
                                      min_distance_m=round(spec.target.pose[0][0] - g["x_out"], 4)),
                          contact_B=dict(regions=["far end face", "top face"], normal_B=dict(mean=[1, 0, 0], cone_half_angle_deg=20),
                                         engagement="face_push"),
                          motion=dict(preferred_twist_B=[-0.1, 0, 0, 0, 0, 0], phases=["approach", "engage", "pull", "release"]),
                          wrench=dict(force_direction_B=[-1, 0, 0], required_magnitude_N=None, magnitude_source="sim",
                                      alternatives="friction drag on the top face if mu(tool,B) > mu(B,floor)"),
                          geometry=dict(clearance_m=round(P["clearance"], 4), depth_m=round(P["depth_in"], 4),
                                        entities=["sofa_base", "floor_patch"]),
                          completion=dict(predicate="sticks_out", x_max=round(g["x_out"], 4)),
                          uncertainties=["floor friction (rug vs hardwood)"])]
    if t == "shelf_tablet":
        return [
            StageSpec(t, "drag_out", "Drag the tablet toward the robot until its near edge overhangs the shelf edge.",
                      goal_B=dict(type="relative_displacement", frame="world", axis_B=[-1, 0, 0],
                                  min_distance_m=round(spec.target.pose[0][0] - g["x_out"], 4)),
                      contact_B=dict(regions=["top face"], normal_B=dict(mean=[0, 0, 1], cone_half_angle_deg=10),
                                     engagement="face_push"),
                      motion=dict(preferred_twist_B=[-0.1, 0, 0, 0, 0, 0], phases=["approach", "engage", "pull", "release"]),
                      wrench=dict(force_direction_B=[-1, 0, 0], required_magnitude_N=None, magnitude_source="sim",
                                  mechanism="friction drag: needs mu(tool,B) > mu(B,shelf) and a normal press"),
                      geometry=dict(overhang_m=round(P["overhang"], 4), rail_height_m=round(P["plat"] + P["T"], 4),
                                    entities=["platform", "rail_l", "rail_r", "back_support"]),
                      completion=dict(predicate="overhangs", x_max=round(g["x_out"], 4)),
                      uncertainties=["shelf surface friction"]),
            StageSpec(t, "stand", "Get under the overhang, lift and turn the tablet through vertical onto the back support.",
                      goal_B=dict(type="tilt_about_edge", frame="world", axis_world=[0, 1, 0], angle_deg=100.0, edge="far_bottom"),
                      contact_B=dict(regions=["underside near -x edge"], normal_B=dict(mean=[0, 0, -1], cone_half_angle_deg=60),
                                     engagement="lift_from_below"),
                      motion=dict(preferred_twist_B=[0, 0, 0.05, 0, -0.5, 0], phases=["approach", "insert", "lift", "release"]),
                      wrench=dict(moment_axis_world=[0, -1, 0], required_magnitude_N=None, magnitude_source="sim"),
                      geometry=dict(channel_height_m=round(P["plat"], 4), overhang_m=round(P["overhang"], 4),
                                    entities=["platform", "back_support"]),
                      completion=dict(predicate="tilt_between", lo=95.0, hi=150.0),
                      uncertainties=["the underside exists only after stage 1"]),
        ]
    if t == "prop_and_stand":
        a, b = oracle_specs_edge(spec)
        a.stage_id, a.text = "lift_and_prop", "Lift the board's near edge and leave the lifting object under it as a prop."
        a.completion = dict(predicate="tilt_ge_after_release", deg=10.0)
        a.uncertainties = ["does the released object stay put"]
        b.stage_id = "stand"
        return [a, b]
    raise KeyError(t)


def oracle_specs_edge(spec: SceneSpec):
    import copy
    s2 = copy.deepcopy(spec)
    s2.task = "edge_lift_seat"
    out = oracle_specs(s2)
    for o in out:
        o.task = spec.task
    return out


def scene_entities(spec: SceneSpec) -> set[str]:
    return {f.name for f in spec.fixtures}
