"""StageSpec schema / validator / oracle-spec tests (no simulator)."""
from bdex.envs.tasks import TASKS
from bdex.stages.oracle import oracle_specs, scene_entities
from bdex.stages.schema import StageSpec, validate


def test_oracle_specs_valid_for_all_tasks_and_seeds():
    for task, (make, _) in TASKS.items():
        for seed in range(5):
            sp = make(seed)
            specs = oracle_specs(sp)
            assert len(specs) == (1 if task == "couch_phone" else 2)
            for s in specs:
                assert validate(s, scene_entities(sp)) == [], (task, seed, s.stage_id, validate(s, scene_entities(sp)))
                assert StageSpec.from_dict(__import__("json").loads(s.to_json())).stage_id == s.stage_id


def test_validator_rejects_invented_force_and_bad_refs():
    s = oracle_specs(TASKS["slot_extract_align"][0](0))[0]
    s.wrench["required_magnitude_N"] = 12.0
    s.wrench["magnitude_source"] = "language_model"
    s.geometry["entities"].append("hammer_stand")
    s.goal_B["axis_B"] = [1, 1, 0]
    errs = validate(s, scene_entities(TASKS["slot_extract_align"][0](0)))
    assert any("force magnitude" in e for e in errs)
    assert any("hammer_stand" in e for e in errs)
    assert any("unit 3-vector" in e for e in errs)
