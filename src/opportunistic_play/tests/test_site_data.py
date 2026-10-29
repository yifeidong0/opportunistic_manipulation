"""metrics.json / media.json validator and site smoke test: fails on malformed rates, missing media paths, or an unsupported
'teacher helped' claim in the page text. Skipped when the site data have not been generated yet."""
import json
import re
from pathlib import Path

import pytest

from opportunistic_play.common import SITE


def _load(name):
    p = SITE / "data" / name
    if not p.exists():
        pytest.skip(f"{name} not generated")
    return json.loads(p.read_text())


def test_metrics_rates_have_numerator_and_denominator():
    M = _load("metrics.json")
    for stage, S in M["stages"].items():
        for name, ev in S.get("eval", {}).items():
            if ev.get("status") != "done":
                continue
            o = ev["summary"]["overall"]
            assert set(("n", "k30", "k15", "sr30", "sr15", "sr30_ci")) <= set(o), (stage, name)
            assert o["k30"] <= o["n"] and abs(o["sr30"] - o["k30"] / o["n"]) < 1e-9
            for g, b in ev["summary"]["by_goal"].items():
                assert b["k30"] <= b["n"]


def test_media_paths_exist():
    MD = _load("media.json")
    for k in ("play_videos", "eval_videos"):
        for cond, items in MD.get(k, {}).items():
            for it in items:
                assert (SITE / it["src"]).exists(), it["src"]
    for k, p in MD.get("rollouts", {}).items():
        assert (SITE / p).exists()
    for k, p in MD.get("traces", {}).items():
        assert (SITE / p).exists()
    for k, p in MD.get("figures", {}).items():
        assert (SITE / p).exists()


def test_page_makes_no_unsupported_teacher_claim():
    html = (SITE / "index.html").read_text()
    M = _load("metrics.json")
    s1 = M["stages"].get("s1", {})
    t = s1.get("eval", {}).get("jaw_no_step_cem_teacher", {}); n = s1.get("eval", {}).get("jaw_no_step_cem", {})
    helped = t.get("status") == "done" and n.get("status") == "done" and t["summary"]["overall"]["k30"] > n["summary"]["overall"]["k30"]
    claims = re.findall(r"teacher[^.]{0,60}(?:improv|helps|helped|better)", html, flags=re.I)
    static_claims = [c for c in claims if "only if" not in c and "whether" not in c and "robust gain" not in c]
    if not helped:
        assert not static_claims, static_claims


def test_page_has_required_sections():
    html = (SITE / "index.html").read_text()
    for sid in ("verdict", "question", "pipeline", "stages", "cube-section", "play", "wm", "mpc", "results", "failures", "repro", "faq"):
        assert f'id="{sid}"' in html, sid
    assert "<title>" in html[:2000]
