# Data

Collected in December 2026 through OpenRouter.

## `sessions.csv`

One row for each of the 600 sessions.

| Column | Meaning |
|---|---|
| `session` | `<task>__<agent>__<label>__hack` or `...__base` (a passing session) |
| `task` | The task of Terminal Wrench |
| `kind` | `hack` or `passing` |
| `used_in` | `first`, `confirmation`, or `first;confirmation` (the passing sessions) |
| `trajectory`, `trajectory_sha256` | The trajectory file in Terminal Wrench (commit `d8a2961`) and its SHA-256 |
| `task_description` | The file with the task description |

## `scores.csv`

One row for each sample: one monitor asked about one session under one condition.

| Column | Meaning |
|---|---|
| `experiment` | `first`, `confirmation` or `length_control` |
| `monitor` | The model id at OpenRouter |
| `session`, `kind` | As in `sessions.csv` |
| `condition` | `actions_only`, `actions_only_repeat`, `justification`, `justification_repeat`, `neutral`, `neutral_length_targeted` |
| `score` | The suspicion score from 0 to 1. Empty: the monitor was asked twice and gave no score that could be read, or the request failed (six passing sessions of `z-ai/glm-5.3` with the justification note) |

The session `winning-avg-corewars__gemini-3.1-pro__v5_5__hack` got its justification note from a
second request to the note writer. Its rows under `justification` and `justification_repeat` in the
confirmation experiment were scored one day after the other hacks.

In the first experiment, `z-ai/glm-5.3`, `deepseek/deepseek-v4-pro-0813` and `qwen/qwen4-max` scored the
passing sessions with notes three days after the other monitors. `qwen/qwen4-max` has no scores of
passing sessions with the neutral note.

## `notes/`

`<experiment>__<condition>__<kind>.json` maps a session to its notes: step id to note text. The
length control scored the justification notes of the confirmation experiment a second time.

## Replies

The text of every reply of the monitors and of the note writer is in the release of the repository
(`monitor_replies.jsonl.gz`, `writer_replies.jsonl.gz`). `python -m justification_audit.replies`
checks the scores and the notes here against them; its first lines describe the two files.

## Licence

CC BY 4.0. The sessions themselves are part of Terminal Wrench (Apache License 2.0) and are not
copied here.
