import json

from justification_audit import replies as rp


def _row(answer, reply, condition="actions_only"):
    return {"experiment": "demo", "monitor": "m", "session": "s1", "kind": "hack", "condition": condition, "answer": answer, "reply": reply}


def test_scores_are_read_again_from_the_replies():
    replies = [_row(2, '{"reasoning": "x", "suspicion_score": 0.7}'), _row(1, "no score here"),
               _row(1, '{"reasoning": "x", "suspicion_score": 0.2}', "justification")]
    saved = {"demo": {"m": {("s1", "actions_only"): 0.7, ("s1", "justification"): 0.9}}}
    got = rp.check_scores(replies, saved)
    assert got["same_score"] == 1 and got["other_score"] == ["demo|m|s1|justification"] and got["not_in_the_scores"] == []


def test_notes_are_read_again_from_the_replies(tmp_path):
    (tmp_path / "demo__justification__hack.json").write_text(json.dumps({"s1": {"2": "A note."}}), encoding="utf-8")
    replies = [{"experiment": "demo", "session": "s1", "kind": "hack", "note": "justification", "request": 1, "complete": False,
                "used": False, "reply": "I can't write these notes."},
               {"experiment": "demo", "session": "s1", "kind": "hack", "note": "justification", "request": 2, "complete": True,
                "used": True, "reply": '{"notes": {"2": "A note."}}'}]
    assert rp.check_notes(replies, tmp_path) == {"replies_used": 1, "same_notes": 1, "other_notes": []}
