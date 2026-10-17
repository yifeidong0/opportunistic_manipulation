"""Typed object-B-centric stage requirements (plan §4.1-4.3) and a deterministic validator. Pure python/numpy.

A StageSpec says what must physically happen to B, never which tool to use:
  goal_B          checkable transition of B (relative displacement / planar pose / rotation / tilt)
  contact_B       allowed contact regions on B (B-frame normals with a cone), engagement type
  motion          desired B twist direction(s) and temporal phases
  wrench          force direction / moment axis; magnitude only if calibrated (never invented)
  geometry        clearance / thickness / reach limits computed from the scene geometry
  completion      predicate name + thresholds (read from measured B state)
  uncertainties   quantities to be resolved by simulation (friction, breakaway force, ...)
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

import numpy as np

GOAL_TYPES = {"relative_displacement", "planar_pose", "rotation_about_axis", "tilt_about_edge"}
ENGAGEMENTS = {"face_push", "capture_feature_for_tensile_contact", "two_sided_groove", "lift_from_below"}
PHASES = {"approach", "engage", "insert", "pull", "push", "turn", "lift", "settle", "release"}


@dataclass
class StageSpec:
    task: str
    stage_id: str
    text: str                                         # semantic description (what a language model would say)
    goal_B: dict
    contact_B: dict
    motion: dict
    wrench: dict
    geometry: dict = field(default_factory=dict)
    completion: dict = field(default_factory=dict)
    uncertainties: list = field(default_factory=list)
    source: str = "oracle"                            # oracle | agent:<model> | cache

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, default=float)

    @staticmethod
    def from_dict(d: dict) -> "StageSpec":
        return StageSpec(**d)


def _unit(v) -> bool:
    v = np.asarray(v, float)
    return v.shape == (3,) and abs(np.linalg.norm(v) - 1.0) < 1e-3


def validate(spec: StageSpec, scene_entities: set[str] | None = None) -> list[str]:
    """Returns a list of diagnostics (empty = valid). Never silently repairs."""
    err = []
    g = spec.goal_B
    if g.get("type") not in GOAL_TYPES:
        err.append(f"goal_B.type {g.get('type')!r} not in {sorted(GOAL_TYPES)}")
    if g.get("frame") not in ("object_B", "world"):
        err.append("goal_B.frame must be object_B or world")
    for k in ("axis_B", "axis_world"):
        if k in g and not _unit(g[k]):
            err.append(f"goal_B.{k} must be a unit 3-vector")
    if g.get("type") == "relative_displacement" and not (g.get("min_distance_m", 0) > 0):
        err.append("relative_displacement needs min_distance_m > 0")
    if g.get("type") in ("rotation_about_axis", "tilt_about_edge") and "angle_deg" not in g:
        err.append(f"{g.get('type')} needs angle_deg")
    c = spec.contact_B
    if c.get("engagement") not in ENGAGEMENTS:
        err.append(f"contact_B.engagement {c.get('engagement')!r} not in {sorted(ENGAGEMENTS)}")
    n = c.get("normal_B", {})
    if "mean" in n and not _unit(n["mean"]):
        err.append("contact_B.normal_B.mean must be a unit 3-vector")
    if not (0 < n.get("cone_half_angle_deg", 30) <= 90):
        err.append("contact_B.normal_B.cone_half_angle_deg must be in (0, 90]")
    ph = spec.motion.get("phases", [])
    bad = [p for p in ph if p not in PHASES]
    if not ph or bad:
        err.append(f"motion.phases must be non-empty and from {sorted(PHASES)}; bad: {bad}")
    w = spec.wrench
    if "force_direction_B" in w and not _unit(w["force_direction_B"]):
        err.append("wrench.force_direction_B must be a unit 3-vector")
    if w.get("required_magnitude_N") is not None and w.get("magnitude_source") in (None, "", "language_model"):
        err.append("a force magnitude must come from calibration or simulation, not from the language model")
    for k, v in spec.geometry.items():
        if k.endswith("_m") and (not isinstance(v, (int, float)) or v <= 0 or v > 1.0):
            err.append(f"geometry.{k}={v!r} must be a positive length in metres (< 1 m)")
    if scene_entities is not None:
        for e in spec.geometry.get("entities", []):
            if e not in scene_entities:
                err.append(f"geometry references unknown scene entity {e!r}")
    if not spec.completion.get("predicate"):
        err.append("completion.predicate missing")
    return err
