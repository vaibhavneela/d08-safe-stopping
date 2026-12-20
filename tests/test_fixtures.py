"""Saved test inputs (tests/fixtures/scenarios.json) vs hand-derived expected results."""
import json
import os
import pytest
from d08sim.run_fixtures import observe

HERE = os.path.dirname(__file__)
EXPECTED = json.load(open(os.path.join(HERE, "fixtures", "expected_results.json")))
OBSERVED = observe(EXPECTED["T_fixed_timeout"])
CASES = [(sid, rule) for sid, d in EXPECTED.items() if sid != "T_fixed_timeout"
         for rule in d if rule not in ("why", "unavoidable_initial")]


@pytest.mark.parametrize("sid,rule", CASES)
def test_fixture_matches_expected(sid, rule):
    for key, want in EXPECTED[sid][rule].items():
        assert OBSERVED[sid][rule][key] == want, f"{sid}/{rule}: {key}"


def test_unavoidable_flag():
    for sid, d in EXPECTED.items():
        if sid != "T_fixed_timeout" and "unavoidable_initial" in d:
            assert OBSERVED[sid]["stopping_margin"]["unavoidable_initial"] == d["unavoidable_initial"], sid
