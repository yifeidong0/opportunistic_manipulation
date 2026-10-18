"""StageSpec agent: full path with a fake client (no API calls)."""
import json
from types import SimpleNamespace

from bdex.agent.stagespec_agent import SCHEMA, compare, decompose
from bdex.envs.tasks import TASKS
from bdex.stages.oracle import oracle_specs


def _oracle_as_output(spec):
    st = []
    for o in oracle_specs(spec):
        g = o.goal_B
        st.append(dict(stage_id=o.stage_id, text=o.text, goal_type=g["type"], frame=g["frame"],
                       axis=g.get("axis_B", g.get("axis_world", [0, 0, 1])), distance_m=g.get("min_distance_m"),
                       angle_deg=g.get("angle_deg"), target_xy=g.get("target_xy"),
                       contact_regions=o.contact_B["regions"], contact_normal_B=o.contact_B["normal_B"]["mean"],
                       cone_half_angle_deg=o.contact_B["normal_B"]["cone_half_angle_deg"], engagement=o.contact_B["engagement"],
                       phases=o.motion["phases"], force_direction_B=o.wrench.get("force_direction_B"),
                       moment_axis_world=o.wrench.get("moment_axis_world"),
                       geometry=[dict(name=k, value_m=v) for k, v in o.geometry.items() if k.endswith("_m")],
                       completion_predicate=o.completion["predicate"], uncertainties=o.uncertainties))
    return dict(stages=st)


class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.calls = 0
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        assert kw["output_config"]["format"]["schema"] is SCHEMA and "tool_choice" not in kw
        self.calls += 1
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=json.dumps(self.payload))])


def test_agent_roundtrip_validates_and_caches(tmp_path):
    spec = TASKS["slot_extract_align"][0](0)
    fc = FakeClient(_oracle_as_output(spec))
    cache = tmp_path / "agent.jsonl"
    specs, diags, rec = decompose(spec, fc, cache)
    assert diags == [] and len(specs) == 2 and fc.calls == 1
    specs2, _, _ = decompose(spec, None, cache)          # served from the cache, no client needed
    assert [s.stage_id for s in specs2] == [s.stage_id for s in specs]
    c = compare(specs, oracle_specs(spec))
    assert c["same_count"] and all(s["goal_type_match"] and s["normal_angle_err_deg"] < 1 for s in c["stages"])
