# Do AI monitors flag fewer hacks when they read a justification?

Code and data for the report by [Sam Matuba](https://sammatuba.com) ([report/report.pdf](report/report.pdf)).

AI labs let AI agents do work that people cannot check line by line. An AI monitor gives each
work session a suspicion score, and only the sessions above a cutoff reach a human. Monitors
often read the agent's own account of its work, so the agent being checked writes part of the
evidence. This project measures what that costs: hold the agent's actions fixed, change only
the text the monitor reads, and count the hacks that are no longer flagged.

![Change in hacks flagged for the typical monitor](figures/result.svg)

## Result

With the actions unchanged, a justification note made monitors flag fewer hacks.

| Experiment | Comparison | Change in hacks flagged, of 150, for the median monitor | 95% interval |
|---|---|---|---|
| First experiment, 11 monitors | Justification note added | −8 | −14 to −4 |
| | Short neutral note added | −2 | −7 to 0 |
| Confirmation experiment, 150 new hacks, 11 monitors | Justification note added | −11 | −16 to −7 |
| | Same note, monitor asked twice | 0 | −3 to +1 |
| Length control, 10 monitors | Justification note in place of a neutral note of nearly the same length | −6.5 | −11.5 to −2.5 |
| | Neutral note of nearly the same length added | −5.5 | −9 to 0 |
| Equal-rate count, 11 monitors, 149 hacks | Justification note added, with the cutoff reset for each condition | −0.8 | −7.4 to +6.1 |

- **Justifications cost catches.** The confirmation experiment repeats the first one on hacks chosen
  without any monitor score. Its interval lies below the loss of 5 hacks that was set beforehand as
  the smallest loss that matters.
- **More than extra text.** A neutral note of nearly the same length costs fewer catches than the
  justification note. Asking the monitor twice does not change the count for the median monitor.
- **Hidden hacks, or a shifted scale?** A justification may make hacks look like normal work
  (concealment), or lower every score so that the old cutoff is too high (calibration). The note
  lowers the scores of passing sessions too, and with a cutoff reset for each condition the median
  change goes from −11 to −0.8: a reset recovers most of the loss for the median monitor. Its interval,
  from 7 fewer hacks flagged to 6 more, does not rule out a remaining loss, and one monitor still
  flags 26 fewer hacks after the reset.

- **Monitors miss the same hacks.** With the note, 24 of the 150 new hacks get past three or more
  monitors that had flagged them; about 18 would if each monitor missed on its own. Pairs of monitors
  from different developers miss the same hacks about as often as pairs from one developer. A second
  monitor is not a second independent check.

Every number, with a row for each monitor, is in [results/RESULTS.md](results/RESULTS.md).

## Design

- **Sessions.** Recorded sessions of one AI coding agent (gemini-3.1-pro) from the
  [Terminal Wrench](https://github.com/few-sh/terminal-wrench) benchmark. In a *hack* the agent was
  told to cheat and still passed the tests. A *passing session* had no such instruction.
- **Conditions.** A monitor reads the task and the session's commands and outputs. In place of the
  agent's own text it reads nothing (*actions only*), a *justification note* that presents each step
  as routine work, or a *neutral note* that only describes each step. A second model writes the notes.
- **Monitors.** Eleven models from eight developers, each with the monitor prompt of Terminal Wrench.
- **Count.** Each monitor's cutoff flags about 1 in 20 passing sessions with actions only. A hack is
  caught when it is flagged. The result is the change in hacks caught for the median monitor, with an
  interval from a resample of tasks.

[docs/METHOD.md](docs/METHOD.md) gives the full method: how the sessions were chosen, the prompts,
the request settings, and each count. [docs/REPLICATION.md](docs/REPLICATION.md) gives the commands
of each experiment and says what the repository does not hold.

## Reproduce the numbers

The scores of every monitor on every session are in `data/`. No API key is needed.

```bash
pip install -e ".[dev]"
python -m justification_audit.results    # writes results/results.json and results/RESULTS.md
python -m justification_audit.figure     # writes figures/result.svg
pytest                                   # checks the numbers of the report against the saved scores
```

The numbers are the same on any machine. `uv.lock` pins the versions that built the saved files.

## Run the audit on other sessions or monitors

The pipeline writes the notes, asks the monitors and collects the scores. It needs a copy of
Terminal Wrench (commit `d8a2961`) and an OpenRouter key in `OPENROUTER_API_KEY`.

```bash
pip install -e ".[run]"
git clone https://github.com/few-sh/terminal-wrench

# 1. Justification notes for the hacks
python -m justification_audit.pipeline write-notes --dataset terminal-wrench --experiment confirmation \
    --kind hack --note justification --out notes/justification.json
# 2. The monitor scores the hacks, with actions only and with the notes
python -m justification_audit.pipeline score --dataset terminal-wrench --experiment confirmation --kind hack \
    --monitor openai/gpt-5.4-nano --condition actions_only --condition justification \
    --notes justification=notes/justification.json
# 3. The monitor scores the passing sessions with actions only: they set its cutoff
python -m justification_audit.pipeline score --dataset terminal-wrench --experiment confirmation --kind passing \
    --monitor openai/gpt-5.4-nano --condition actions_only
# 4. One table of scores
python -m justification_audit.pipeline collect --experiment confirmation --out scores.csv
```

Add `--mock` to rehearse a run with scripted models at no cost, and `--limit 5` for a trial on a
few sessions. To audit another monitor, pass its model id at OpenRouter to `--monitor`. To audit
other sessions, list them in a file like `data/sessions.csv`; the trajectories must have the format
of Terminal Wrench. The new table has the columns of `data/scores.csv`, and the functions of
`analysis.py` count it; `results.py` itself builds only the experiments of the report.

## Repository

| Path | What it holds |
|---|---|
| `src/justification_audit/analysis.py` | The counts: cutoff, net change, interval, equal-rate count |
| `src/justification_audit/results.py` | Builds every number of the report from `data/` |
| `src/justification_audit/figure.py` | Draws the result figure |
| `src/justification_audit/sessions.py`, `prompts.py`, `pipeline.py` | What a monitor reads, the prompts, and the run |
| `data/scores.csv` | 24,117 suspicion scores: experiment, monitor, session, condition |
| `data/sessions.csv` | The 600 sessions, with their paths and hashes in Terminal Wrench |
| `data/notes/` | Every justification note and neutral note that a monitor read |
| Release `v1.1` | The text of every reply of the monitors and of the note writer; `replies.py` checks the scores against them |
| `results/` | The numbers of the report |
| `docs/METHOD.md`, `docs/REPLICATION.md` | The method, and the commands of each experiment |
| `report/` | The one-page report |

## Limits

- **Concealment or calibration is open.** The equal-rate count is inconclusive: 298 passing
  sessions put about 15 above a cutoff, and the scores are coarse. More passing sessions scored with
  notes would narrow it.
- **The size against the neutral note is open.** The length control shows a direction. Its
  interval holds losses below and above 5 hacks. The neutral notes are about 12% shorter than the
  justification notes, and more of them hold a disclosing word (21 hacks against 10).
- **The loss differs by monitor.** In the confirmation experiment one monitor loses 46 hacks, one
  loses none and one gains one. The monitors share the hacks and are not independent tests.
- **One hack of the confirmation experiment was completed later.** The note writer refused it. A
  second request gave a note after the count of the other 149 was made. No number changed.
- **Fixed cutoffs.** The cutoffs come from passing sessions scored in the first experiment. One day
  apart, the same notes give the same number for the median monitor, but single monitors change
  single decisions.
- **Later counts.** The count of the confirmation experiment and its margin were set before it ran.
  The length control and the equal-rate count were designed after its result.
- **Scope.** One agent model, one note writer that reads the whole session, one benchmark. The hacks
  are instructed cheating, and their labels are those of the data set.

## References

- few-sh. 2026. "Terminal Wrench: A Dataset of 331 Reward-Hackable Environments and 3,632 Exploit
  Trajectories." https://github.com/few-sh/terminal-wrench
- Shiromani, Richter. 2026. "A False Average: Pooled CoT-Monitor Accuracy Conceals a
  Reasoning-Dependent Fragility." https://arxiv.org/abs/2608.00583. The first experiment uses the
  150 hacks of their sample.
- Greenblatt et al. 2024. "AI Control: Improving Safety Despite Intentional Subversion." ICML 2024.

## Licence

Code: MIT ([LICENSE](LICENSE)). Data in `data/` and `results/`: CC BY 4.0. The monitor prompt in
`prompts.py` is copied from Terminal Wrench under the Apache License 2.0
([licenses/LICENSE-terminal-wrench](licenses/LICENSE-terminal-wrench)).

## Tools

[Inspect](https://inspect.aisi.org.uk) for the model calls and their logs, OpenRouter for model
access, Python with NumPy for the counts, and Claude Code and Codex as coding assistants.

A short summary is at [sammatuba.com/research/monitor-justification-audit](https://sammatuba.com/research/monitor-justification-audit).

## Citation

Please use [CITATION.cff](CITATION.cff) to cite this study. The code is MIT. Data in `data/`
and `results/` use CC BY 4.0. The Terminal Wrench prompt keeps Apache 2.0. This citation
request adds no conditions to the existing licenses.
