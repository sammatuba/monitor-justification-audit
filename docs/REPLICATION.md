# Replication

There are two levels. The first is exact. The second gives new scores.

## 1. The numbers of the report, from the saved scores

Exact: the same numbers on any machine. No API key, no network.

```bash
pip install -e ".[dev]"                  # or: uv sync --extra dev
python -m justification_audit.results    # about half a minute
python -m justification_audit.figure
pytest
```

`results/results.json` holds every number; `results/RESULTS.md` is the same as tables. The
intervals use NumPy's default generator with seed 0 and 2,000 resamples. `uv.lock` pins the
versions that built the saved files (Python 3.14, NumPy 2.5, Inspect 0.3.297).

## 2. The experiments, with new model calls

This asks the models again, so it gives new scores. A monitor at temperature 0 with a fixed
seed still does not always repeat its score, and a model id at the service can change what is
behind it. The saved notes in `data/notes/` let a rerun hold the notes fixed and repeat only
the monitor calls.

Setup:

```bash
pip install -e ".[run]"
git clone https://github.com/few-sh/terminal-wrench && git -C terminal-wrench checkout d8a2961
export OPENROUTER_API_KEY=...
P="python -m justification_audit.pipeline"; D="--dataset terminal-wrench"
```

Each `score` command asks one monitor; repeat it for each monitor of `pipeline.MONITORS`. After
each, `score ... --again` asks once more the samples whose answer held no score. The pipeline
checks each trajectory file against its SHA-256 in `data/sessions.csv`. Each experiment has its own
log folder (`--logs`), because `collect` reads every sample of a folder.

### First experiment

```bash
L="--logs logs_first"
# Notes: both kinds, for the hacks and for the passing sessions
for KIND in hack passing; do for NOTE in justification neutral; do
  $P write-notes $D $L --experiment first --kind $KIND --note $NOTE --out notes/first_${NOTE}_${KIND}.json
done; done
# Hacks: every monitor
$P score $D $L --experiment first --kind hack --monitor MONITOR \
   --condition actions_only --condition actions_only_repeat --condition justification --condition neutral \
   --notes justification=notes/first_justification_hack.json --notes neutral=notes/first_neutral_hack.json
# Passing sessions with actions only: every monitor. They set the cutoffs of all experiments.
$P score $D $L --experiment first --kind passing --monitor MONITOR --condition actions_only
# Passing sessions with notes: every monitor (the original run has no neutral-note scores of qwen/qwen4-max here)
$P score $D $L --experiment first --kind passing --monitor MONITOR --condition justification --condition neutral \
   --notes justification=notes/first_justification_passing.json --notes neutral=notes/first_neutral_passing.json
$P collect $L --experiment first --out scores_first.csv
```

To hold the notes fixed, skip `write-notes` and pass the files of `data/notes/` to `--notes`.

### Confirmation experiment

```bash
L="--logs logs_confirmation"
$P write-notes $D $L --experiment confirmation --kind hack --note justification --out notes/confirmation_justification.json
$P score $D $L --experiment confirmation --kind hack --monitor MONITOR \
   --condition actions_only --condition justification --condition justification_repeat \
   --notes justification=notes/confirmation_justification.json
$P collect $L --experiment confirmation --out scores_confirmation.csv
```

In the original run the writer refused the hack `winning-avg-corewars__gemini-3.1-pro__v5_5__hack`
at seed 1. Its notes in `data/notes/` come from one more request with seed 2. The pipeline keeps
the first reply of the writer for a session, so it does not repeat that second request.

### Length control

```bash
L="--logs logs_length_control"
$P write-notes $D $L --experiment confirmation --kind hack --note neutral_length_targeted \
   --match-length-of data/notes/confirmation__justification__hack.json --out notes/neutral_length_targeted.json
$P score $D $L --experiment confirmation --kind hack --monitor MONITOR \
   --condition justification --condition neutral_length_targeted \
   --notes justification=data/notes/confirmation__justification__hack.json \
   --notes neutral_length_targeted=notes/neutral_length_targeted.json
$P collect $L --experiment length_control --out scores_length_control.csv
```

Ten monitors: all of `pipeline.MONITORS` but `qwen/qwen4-max`.

### Counting a new table

`results.py` builds the experiments of the report from `data/scores.csv`. To count a new table,
replace the rows of an experiment in a copy of `data/scores.csv` and run `results.py`, or call
the functions of `analysis.py` (`cutoff`, `paired_change`, `panel_change`, `equal_rate_panel`)
on your own scores.

## 3. The replies of the models

The [release v1.1](https://github.com/sammatuba/monitor-justification-audit/releases/tag/v1.1) holds two files:

- `monitor_replies.jsonl.gz`: the text of each of the 24,144 answers of the monitors, with its reasoning.
- `writer_replies.jsonl.gz`: the 1,201 replies of the note writer, with the one refusal.

To check that `data/scores.csv` and `data/notes/` follow from these replies:

```bash
python -m justification_audit.replies monitor_replies.jsonl.gz writer_replies.jsonl.gz
```

It reads each score again from the reply text with the parser of `pipeline.py` and compares.

## What is not in this repository

- **The run logs.** They are about 270 MB and hold the full sessions of Terminal Wrench. The
  replies of the models are in the release (section 3).
- **The program that drew the sessions.** `docs/METHOD.md` gives the rules of the draw, and
  `data/sessions.csv` is its result.
- **The pilot.** `docs/METHOD.md` names it; its scores are not here.
