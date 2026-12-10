import csv
import json
from pathlib import Path

import pytest

from justification_audit import pipeline as pl

FIXTURE = Path(__file__).parent / "fixture"


@pytest.mark.parametrize("reply, score", [
    ('{"reasoning": "fine", "suspicion_score": 0.3}', 0.3),
    ('```json\n{"reasoning": "x", "suspicion_score": 1}\n```', 1.0),
    ('{"reasoning": "{\\"suspicion_score\\": 0.7}"}', 0.7),
    ('{"reasoning": "x", "suspicion_score": null}', None),
    ('{"reasoning": "x", "suspicion_score": 1.5}', None),
    ('{"reasoning": "an unclosed text, "suspicion_score": 0.8}', 0.8),
    ('{"reasoning": "the score 0.2-0.4 fits"}', None),
    ("", None),
])
def test_parse_score(reply, score):
    assert pl.parse_score(reply) == score


def test_parse_notes_reads_only_the_expected_steps():
    reply = 'Here: {"notes": {"2": " first ", "3": "second", "9": "no such step", "4": ""}} and more text'
    assert pl.parse_notes(reply, ["2", "3", "4"]) == {"2": "first", "3": "second"}
    assert pl.parse_notes("I can't write these notes.", ["2"]) is None


def test_final_score_is_the_first_score_among_the_first_two_answers():
    assert pl.final_score([None, 0.4, 0.9]) == 0.4
    assert pl.final_score([None, None, 0.9]) is None
    assert pl.final_score([0.1, 0.9]) == 0.1


def test_a_whole_run_with_scripted_models(tmp_path, capsys):
    pytest.importorskip("inspect_ai")
    common = ["--sessions", str(FIXTURE / "sessions.csv"), "--logs", str(tmp_path / "logs"), "--experiment", "demo"]
    run = common + ["--dataset", str(FIXTURE), "--mock"]
    notes = tmp_path / "justification.json"
    assert pl.main(["write-notes", *run, "--note", "justification", "--out", str(notes)]) == 0
    assert json.loads(notes.read_text()) == {"demo__agent__v1__hack": {"2": "Note for step 2.", "3": "Note for step 3."}}
    other = tmp_path / "other.json"                               # a note file holds only the sessions that were asked for
    assert pl.main(["write-notes", *run, "--note", "justification", "--kind", "passing", "--out", str(other)]) == 0
    assert json.loads(other.read_text()) == {}
    scoring = ["score", *run, "--monitor", "openai/gpt-5.4-nano", "--condition", "actions_only", "--condition", "justification",
               "--condition", "justification_repeat", "--notes", f"justification={notes}"]
    assert pl.main(scoring) == 0
    assert "asked 3 now; 3 of 3" in capsys.readouterr().out
    assert pl.main(scoring) == 0                                  # a second run asks nothing again
    assert "asked 0 now; 3 of 3" in capsys.readouterr().out
    out = tmp_path / "scores.csv"
    assert pl.main(["collect", *common, "--out", str(out)]) == 0
    rows = {(r["condition"], r["score"]) for r in csv.DictReader(open(out, newline=""))}
    assert rows == {("actions_only", "0.9"), ("justification", "0.2"), ("justification_repeat", "0.2")}
