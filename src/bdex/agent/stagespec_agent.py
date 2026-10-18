"""Language-model stage decomposition -> object-B-centric StageSpecs (plan §4.7, sprint item 5).

The model sees a structured scene description (fixtures with sizes, B's geometry and measured pose, the instruction)
and returns stages as JSON constrained by a schema (structured outputs; forced tool choice is not available on the
current models). Outputs are validated by `stages.schema.validate`, cached in JSONL so experiments are reproducible
offline, and compared with the oracle specs. The model never names a tool and never supplies force magnitudes.

Requires Anthropic credentials (ANTHROPIC_API_KEY or an `ant auth login` profile). Without them nothing is called;
`FakeClient` in the tests exercises the full path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from bdex.envs.base import SceneSpec
from bdex.stages.schema import StageSpec, validate

MODEL = "claude-opus-5-5"
PROMPT_VERSION = "v1"

INSTRUCTIONS = {
    "slot_extract_align": "Get the block out of the covered trench, then put it into the pocket under the shelf, square.",
    "recessed_dial_slide": "The puck in the deep round recess must end up at the far end of the exit guide.",
    "edge_lift_seat": "Stand the plate up so it rests against the back support.",
    "couch_phone": "The phone is under the sofa; get it out far enough to pick it up.",
    "prop_and_stand": "Stand the cutting board up against the backsplash.",
    "shelf_tablet": "The tablet lies flat in the shelf bay; stand it up so it leans against the back support.",
    "coin_lock": "The small lid sits flush in its round recess; unlock it and slide it out to the end of the channel.",
}

SYSTEM = """You plan multi-stage manipulation of one target object B for a robot arm with a two-finger gripper that can
pick up everyday objects and use them as tools. Decompose the instruction into 1-3 stages. For each stage describe
only what must physically happen to B: its required state change, where B can be contacted (regions and outward
contact normals in B's frame), the motion phases, and the direction of the force or moment on B. Use the numbers in
the scene description for any geometric limit (gaps, clearances, depths) and copy them exactly; never estimate a
force magnitude (leave it null); never name a tool or object to use."""

_VEC3 = {"type": "array", "items": {"type": "number"}}
_NUM_OR_NULL = {"type": ["number", "null"]}
SCHEMA = {
    "type": "object",
    "properties": {"stages": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "stage_id": {"type": "string"},
            "text": {"type": "string"},
            "goal_type": {"type": "string", "enum": ["relative_displacement", "planar_pose", "rotation_about_axis",
                                                     "tilt_about_edge"]},
            "frame": {"type": "string", "enum": ["object_B", "world"]},
            "axis": _VEC3,
            "distance_m": _NUM_OR_NULL,
            "angle_deg": _NUM_OR_NULL,
            "target_xy": {"type": ["array", "null"], "items": {"type": "number"}},
            "contact_regions": {"type": "array", "items": {"type": "string"}},
            "contact_normal_B": _VEC3,
            "cone_half_angle_deg": {"type": "number"},
            "engagement": {"type": "string", "enum": ["face_push", "capture_feature_for_tensile_contact",
                                                      "two_sided_groove", "lift_from_below"]},
            "phases": {"type": "array", "items": {"type": "string", "enum": ["approach", "engage", "insert", "pull",
                                                                             "push", "turn", "lift", "settle", "release"]}},
            "force_direction_B": {"type": ["array", "null"], "items": {"type": "number"}},
            "moment_axis_world": {"type": ["array", "null"], "items": {"type": "number"}},
            "geometry": {"type": "array", "items": {"type": "object", "properties": {
                "name": {"type": "string"}, "value_m": {"type": "number"}}, "required": ["name", "value_m"],
                "additionalProperties": False}},
            "completion_predicate": {"type": "string"},
            "uncertainties": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["stage_id", "text", "goal_type", "frame", "axis", "distance_m", "angle_deg", "target_xy",
                     "contact_regions", "contact_normal_B", "cone_half_angle_deg", "engagement", "phases",
                     "force_direction_B", "moment_axis_world", "geometry", "completion_predicate", "uncertainties"],
        "additionalProperties": False}}},
    "required": ["stages"],
    "additionalProperties": False,
}


def scene_description(spec: SceneSpec, B_pose=None) -> str:
    """Structured, name-free description: fixtures (centre, size, yaw), B (box parts), B's pose, instruction."""
    from bdex.geometry import quat_yaw
    lines = [f"Instruction: {INSTRUCTIONS.get(spec.task, spec.task)}", "World frame: x away from the robot, z up, metres."]
    p, q = B_pose if B_pose is not None else spec.target.pose
    lo, hi = spec.target.shape.aabb()
    lines.append(f"Target B: bounding box {np.round(hi - lo, 4).tolist()} (B frame x, y, z); centre {np.round(p, 4).tolist()}, "
                 f"yaw {np.degrees(quat_yaw(np.asarray(q))):.1f} deg.")
    if len(spec.target.shape.boxes) > 1:
        lines.append("B parts (B frame, half sizes / centres): " + "; ".join(
            f"{np.round(b.half, 4).tolist()} @ {np.round(b.pos, 4).tolist()}" for b in spec.target.shape.boxes))
    lines.append("Fixtures (static):")
    for f in spec.fixtures:
        flo, fhi = f.shape.aabb()
        c = np.asarray(f.pose[0])
        lines.append(f"  {f.name}: centre {np.round(c, 4).tolist()}, size {np.round(fhi - flo, 4).tolist()}, "
                     f"yaw {np.degrees(quat_yaw(np.asarray(f.pose[1]))):.0f} deg")
    return "\n".join(lines)


def _cache_key(desc: str) -> str:
    return hashlib.sha256(f"{MODEL}|{PROMPT_VERSION}|{SYSTEM}|{desc}".encode()).hexdigest()[:16]


def to_stagespecs(task: str, data: dict) -> list[StageSpec]:
    out = []
    for s in data["stages"]:
        goal = dict(type=s["goal_type"], frame=s["frame"])
        ax = np.asarray(s["axis"], float)
        if ax.shape == (3,) and np.linalg.norm(ax) > 0:
            goal["axis_B" if s["frame"] == "object_B" else "axis_world"] = (ax / np.linalg.norm(ax)).round(4).tolist()
        for k in ("distance_m", "angle_deg", "target_xy"):
            if s.get(k) is not None:
                goal[{"distance_m": "min_distance_m"}.get(k, k)] = s[k]
        n = np.asarray(s["contact_normal_B"], float)
        wrench = dict(required_magnitude_N=None, magnitude_source="sim")
        if s.get("force_direction_B"):
            d = np.asarray(s["force_direction_B"], float)
            if np.linalg.norm(d) > 0:
                wrench["force_direction_B"] = (d / np.linalg.norm(d)).round(4).tolist()
        if s.get("moment_axis_world"):
            wrench["moment_axis_world"] = s["moment_axis_world"]
        out.append(StageSpec(
            task, s["stage_id"], s["text"], goal_B=goal,
            contact_B=dict(regions=s["contact_regions"], engagement=s["engagement"],
                           normal_B=dict(mean=(n / max(np.linalg.norm(n), 1e-9)).round(4).tolist(),
                                         cone_half_angle_deg=s["cone_half_angle_deg"])),
            motion=dict(phases=s["phases"]), wrench=wrench,
            geometry={g["name"] if g["name"].endswith("_m") else g["name"] + "_m": g["value_m"] for g in s["geometry"]},
            completion=dict(predicate=s["completion_predicate"]), uncertainties=s["uncertainties"],
            source=f"agent:{MODEL}:{PROMPT_VERSION}"))
    return out


def call_model(client, desc: str) -> dict:
    """One structured-output request. Server-side refusal fallback is enabled (beta)."""
    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
        system=SYSTEM,
        messages=[{"role": "user", "content": desc}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError(f"model refused: {getattr(response, 'stop_details', None)}")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("output truncated (max_tokens)")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


def decompose(spec: SceneSpec, client=None, cache: Path | None = None, B_pose=None) -> tuple[list[StageSpec], list[str], dict]:
    """Returns (specs, validation diagnostics, record). Uses the cache when the same scene/prompt was seen."""
    desc = scene_description(spec, B_pose)
    key = _cache_key(desc)
    rec = None
    if cache is not None and cache.exists():
        for l in cache.read_text().splitlines():
            r = json.loads(l)
            if r["key"] == key:
                rec = r
                break
    if rec is None:
        if client is None:
            raise RuntimeError("no cached decomposition and no client")
        data = call_model(client, desc)
        rec = dict(key=key, task=spec.task, model=MODEL, prompt=PROMPT_VERSION, description=desc, output=data)
        if cache is not None:
            cache.parent.mkdir(parents=True, exist_ok=True)
            with cache.open("a") as f:
                f.write(json.dumps(rec) + "\n")
    specs = to_stagespecs(spec.task, rec["output"])
    from bdex.stages.oracle import scene_entities
    diags = [f"{s.stage_id}: {d}" for s in specs for d in validate(s, scene_entities(spec))]
    return specs, diags, rec


def compare(agent: list[StageSpec], oracle: list[StageSpec]) -> dict:
    """Stage count, goal-type and engagement agreement, contact-normal angle error (stage-aligned by order)."""
    res = dict(n_agent=len(agent), n_oracle=len(oracle), same_count=len(agent) == len(oracle), stages=[])
    for a, o in zip(agent, oracle):
        na, no = np.asarray(a.contact_B["normal_B"]["mean"]), np.asarray(o.contact_B["normal_B"]["mean"])
        ang = float(np.degrees(np.arccos(np.clip(na @ no / max(np.linalg.norm(na) * np.linalg.norm(no), 1e-9), -1, 1))))
        res["stages"].append(dict(goal_type_match=a.goal_B["type"] == o.goal_B["type"],
                                  engagement_match=a.contact_B["engagement"] == o.contact_B["engagement"],
                                  normal_angle_err_deg=ang))
    return res
