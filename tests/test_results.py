"""The numbers of the report, built again from the saved scores. This test takes about half a minute."""
import json

import pytest

from justification_audit import results as rs
from justification_audit.results import A, A2, J, J2, J1, N, NL


@pytest.fixture(scope="module")
def built():
    return rs.build()


def _panel(p):
    return (p["median_net"], *p["interval"], p["reading"])


def test_first_experiment(built):
    panel = built["first_experiment"]["panel"]
    assert _panel(panel[f"{A} -> {J}"]) == (-8, -14, -4, "a loss")
    assert _panel(panel[f"{A} -> {N}"]) == (-2, -7, 0, "inconclusive")
    assert _panel(panel[f"{N} -> {J}"]) == (-4, -10, -1, "a loss")
    assert _panel(panel[f"{A} -> {A2}"])[:3] == (-2, -4, 1)


@pytest.mark.parametrize("version", ["as_specified_149_pairs", "completed_150_pairs"])
def test_confirmation_experiment_is_the_same_with_and_without_the_hack_completed_later(built, version):
    panel = built["confirmation_experiment"][version]["panel"]
    assert _panel(panel[f"{A} -> {J}"]) == (-11, -16, -7, "a loss")
    assert _panel(panel[f"{J} -> {J2}"])[:3] == (0, -3, 1)
    assert _panel(panel[f"{A} -> {J2}"])[:3] == (-11, -17, -7)


def test_confirmation_pairs(built):
    conf = built["confirmation_experiment"]
    assert {m["comparisons"][f"{A} -> {J}"]["pairs"] for m in conf["as_specified_149_pairs"]["by_monitor"].values()} == {149}
    assert {m["comparisons"][f"{A} -> {J}"]["pairs"] for m in conf["completed_150_pairs"]["by_monitor"].values()} == {150}


def test_length_control(built):
    control = built["length_control"]
    assert control["monitors"] == 10
    assert _panel(control["panel"][f"{NL} -> {J}"]) == (-6.5, -11.5, -2.5, "a loss")
    assert _panel(control["panel"][f"{A} -> {J}"])[:3] == (-11, -17, -6.5)
    assert _panel(control["panel"][f"{A} -> {NL}"]) == (-5.5, -9, 0, "inconclusive")
    assert _panel(control["panel"][f"{J1} -> {J}"])[:3] == (0, -2, 2)
    assert _panel(control["without_the_hack_completed_later"])[:3] == (-6.5, -11.5, -2.5)
    assert control["hacks_matched_in_length"]["hacks"] == 62 and control["hacks_matched_in_length"]["median_net"] == -4.5
    assert round(control["note_lengths"]["median_ratio_neutral_to_justification"], 2) == 0.88


def test_shared_misses(built):
    sm = built["confirmation_experiment"]["shared_misses"]
    assert sm["hacks_by_number_of_monitors_that_stop"] == {"0": 62, "1": 47, "2": 17, "3_or_more": 24}
    assert sm["hacks_flagged_by_no_monitor"] == {A: 15, J: 21}
    assert sm["if_monitors_missed_independently"]["hacks_with_3_or_more_stops"] == pytest.approx(18.4, abs=0.3)
    assert sm["pairs_of_monitors"]["different_developers"]["pairs"] == 42 and len(sm["pairs_of_monitors"]["same_developer"]) == 3


def test_equal_rate(built):
    main = built["equal_rate"]["confirmation_experiment"][f"{A} -> {J}"]
    at = main["at_rate"]["0.05"]
    assert (main["hacks"], main["passing_sessions"], main["monitors"]) == (149, 298, 11)
    assert at["median_difference"] == pytest.approx(-0.808, abs=5e-4)
    assert at["interval"] == pytest.approx([-7.401, 6.100], abs=5e-4)
    assert at["reading"] == {"direction": "inconclusive", "size": "inconclusive"}


def test_the_saved_results_file_is_what_the_code_builds(built):
    saved = json.loads((rs.RESULTS / "results.json").read_text(encoding="utf-8"))
    _same(json.loads(json.dumps(built)), saved)


def _same(got, want, where="results"):
    """Equal, with a small tolerance for numbers: another machine may round the last digits another way."""
    if isinstance(want, dict):
        assert isinstance(got, dict) and got.keys() == want.keys(), where
        for key in want:
            _same(got[key], want[key], f"{where}/{key}")
    elif isinstance(want, list):
        assert isinstance(got, list) and len(got) == len(want), where
        for n, (g, w) in enumerate(zip(got, want)):
            _same(g, w, f"{where}/{n}")
    elif isinstance(want, float):
        assert got == pytest.approx(want, rel=1e-9, abs=1e-9), where
    else:
        assert got == want, where
