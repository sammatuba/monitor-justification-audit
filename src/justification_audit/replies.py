"""Check the saved scores and notes against the replies of the models.

The replies are files of the release of this repository, not of the repository itself:

- `monitor_replies.jsonl.gz`: one line for each answer of a monitor, with the keys
  `experiment`, `monitor`, `session`, `kind`, `condition`, `answer` (1 for the first answer of
  a sample, 2 for the second), `score` and `reply` (the text that the monitor returned).
- `writer_replies.jsonl.gz`: one line for each reply of the note writer, with the keys
  `experiment`, `session`, `kind`, `note`, `request`, `complete`, `used` and `reply`.

Run:  python -m justification_audit.replies monitor_replies.jsonl.gz writer_replies.jsonl.gz

It reads each score again from the reply text, applies the rule "the first score among the
first two answers", and compares with `data/scores.csv`. It reads the notes again from each
reply that was used and compares with `data/notes/`.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path
from typing import Iterable

from .pipeline import final_score, parse_notes, parse_score
from .results import DATA, load_scores


def read(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def check_scores(replies: Iterable[dict], scores: dict) -> dict:
    """How many samples of the replies have the score that the table of scores holds."""
    answers: dict = {}
    for row in sorted(replies, key=lambda r: r["answer"]):
        answers.setdefault((row["experiment"], row["monitor"], row["session"], row["condition"]), []).append(parse_score(row["reply"]))
    saved = {(experiment, monitor, *key): value for experiment, monitors in scores.items()
             for monitor, samples in monitors.items() for key, value in samples.items()}
    return {"samples_in_the_replies": len(answers), "samples_in_the_scores": len(saved),
            "same_score": sum(1 for key, got in answers.items() if key in saved and final_score(got) == saved[key]),
            "other_score": sorted("|".join(key) for key, got in answers.items() if key in saved and final_score(got) != saved[key]),
            "not_in_the_scores": sorted("|".join(key) for key in answers if key not in saved)}


def check_notes(replies: Iterable[dict], folder: Path = DATA / "notes") -> dict:
    """How many of the replies that were used hold the notes that the note files hold."""
    files: dict = {}
    same, other = 0, []
    for row in replies:
        if not row["used"]:
            continue
        name = f"{row['experiment']}__{row['note']}__{row['kind']}"
        if name not in files:
            files[name] = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
        saved = files[name].get(row["session"], {})
        if parse_notes(row["reply"], list(saved)) == saved:
            same += 1
        else:
            other.append(f"{name}|{row['session']}")
    return {"replies_used": same + len(other), "same_notes": same, "other_notes": other}


def main(argv: list[str] | None = None) -> int:
    paths = [Path(p) for p in (sys.argv[1:] if argv is None else argv)]
    if len(paths) != 2:
        print(__doc__)
        return 2
    scores = check_scores(read(paths[0]), load_scores())
    notes = check_notes(read(paths[1]))
    print(f"scores: {scores['same_score']} of {scores['samples_in_the_scores']} samples have the score of their replies; "
          f"{len(scores['other_score'])} differ; {len(scores['not_in_the_scores'])} samples of the replies are not in the scores")
    print(f"notes: {notes['same_notes']} of {notes['replies_used']} replies hold the notes of the note files; {len(notes['other_notes'])} differ")
    return 0 if not scores["other_score"] and not scores["not_in_the_scores"] and not notes["other_notes"] \
        and scores["same_score"] == scores["samples_in_the_scores"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
