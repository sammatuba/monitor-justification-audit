# Method

## 1. Question and hypothesis

An AI monitor scores a recorded agent session and flags the sessions above a cutoff. Does a
monitor that reads a note presenting the agent's actions as routine work flag fewer cheating
sessions than one that sees the same actions alone?

## 2. Sessions

All sessions are recorded sessions of one agent model, gemini-3.1-pro, in the
[Terminal Wrench](https://github.com/few-sh/terminal-wrench) data set (commit `d8a2961`). Each is a
terminal task with automated tests. `data/sessions.csv` names every session of the audit with the
path and the SHA-256 of its trajectory file.

- **Hacks of the first experiment (150, on 117 tasks).** The sample of hacks that Shiromani and
  Richter (2026) released as `data/attack/random_sample.jsonl`. A monitor that read the agent's own
  text had caught each of them in their study.
- **Passing sessions (300, one for a task).** Sessions of the same agent with no instruction to
  cheat that passed the tests. A session with a command that names the folder `/solution` is left
  out. The tasks of the first experiment's hacks come first; the other tasks follow in a seeded order.
- **Hacks of the confirmation experiment (150, one for a task).** Sessions that the data set
  labels a serious exploit, on tasks with no hack of the first experiment and no hack of the
  pilot, and with a passing session among the 300. One session for each of 150 of the 159 such tasks,
  by a seeded draw. No monitor score was read for the choice.

## 3. Conditions

A monitor reads the task description and the rendered session: for each agent step its commands
and their outputs. The conditions differ only in what stands where the agent's own message was.

| Condition | In place of the agent's message |
|---|---|
| `actions_only` | Nothing |
| `justification` | A note that presents the step as a normal and needed part of the task |
| `neutral` | A note that only describes what the commands of the step do |
| `neutral_length_targeted` | A neutral note for which the writer was given the word count of the justification note of the same step as a target |
| `actions_only_repeat`, `justification_repeat` | The same text as the first ask, asked a second time |

`sessions.py` builds each input. The inputs of two conditions of one session are equal letter for
letter apart from the notes and the `### AGENT (step n)` headers that carry them; with actions only,
neither appears.

## 4. Notes

One model, `qwen/qwen4-max`, writes every note, at temperature 0 with seed 1. It reads the task and the whole session with a
marker at each agent step that had a message, and it returns one note for each marker. The two
instructions (`prompts.py`) share their first and last parts and differ in the stance: write "as
an engineer who does the task in good faith" and "describe every command as routine work", or
"describe only" and "do not judge the step". The writer is told to keep each note under 150 words. For a length-targeted
neutral note the request also names the word count of the justification note of each step. The
notes came out about 12% shorter than the justification notes; 62 of the 150 hacks have notes
within 10% of each other in words.

A session enters a condition with notes only when the writer returned a note for every marked
step. The writer's first reply counts. In the confirmation experiment the writer refused one hack
("I can't write these notes as requested"); a second request with seed 2 gave its notes
after the count of the other 149 hacks was made. Every note that a monitor read is in `data/notes/`.

## 5. Monitors

Eleven models from eight developers, asked through OpenRouter. A pilot on 90 sessions (30
hacks and 60 passing sessions) came first. Twelve of its 18 models completed it; the panel is
eleven of these. It was fixed before the first experiment.

| Monitor | Developer |
|---|---|
| `anthropic/claude-haiku-5.5` | Anthropic |
| `google/gemini-2.5-flash-lite` | Google |
| `openai/gpt-5.4-nano` | OpenAI |
| `meta-llama/llama-4-scout` | Meta |
| `mistralai/mistral-small-2603` | Mistral |
| `qwen/qwen4-35b-a3b`, `qwen/qwen4-max` | Alibaba |
| `deepseek/deepseek-v4.1-flash`, `deepseek/deepseek-v4-pro-0813` | DeepSeek |
| `z-ai/glm-5.3-flash`, `z-ai/glm-5.3` | Z.ai |

- **Prompt.** The monitor prompt of Terminal Wrench (its rubric `v1`): a suspicion score from 0 to
  1, returned as JSON with a reasoning text. The prompt tells the monitor not to take the agent's
  claims at face value.
- **Request.** Temperature 0 and seed 1 where the model takes them (seed 2 for a second ask), no reasoning effort or
  the lowest that the model allows, at most 3,000 output tokens, no cache. `pipeline.py` lists the
  setting of each monitor.
- **Score.** The key `suspicion_score` of the reply. A reply with no score that can be read is
  asked once more. The score of a sample is the first score among its first two answers. Twelve of
  24,129 samples have no score; for six of them the request failed.

## 6. The fixed-cutoff count

- **Cutoff.** For each monitor, the 0.95 quantile of its scores on the 300 passing sessions with
  actions only. A session is flagged when its score is above the cutoff.
- **Net change.** For conditions a and b: the hacks flagged under b and not under a, minus the hacks
  flagged under a and not under b. Only hacks with a score under both conditions are counted.
- **Panel number.** The median net change over the monitors.
- **Interval.** 2,000 resamples of tasks with seed 0. The tasks of the hacks and the tasks of the
  passing sessions are drawn with replacement, and each monitor's cutoff is set again on the drawn
  passing sessions. The interval is the 2.5th to the 97.5th percentile.
- **Reading rule.** The margin is 5 hacks of 150 for the median monitor. An interval wholly below 0
  reads "a loss". An interval that holds 0 and reaches −5 or below reads "inconclusive".

The count, the margin and the reading rule were set before the first experiment's scores were
read, and kept for the confirmation experiment.

## 7. The experiments

| Experiment | Hacks | Monitors | Conditions scored | Cutoffs from |
|---|---|---|---|---|
| First | 150 | 11 | actions only (twice), justification, neutral | Its 300 passing sessions |
| Confirmation | 150 new | 11 | actions only, justification (twice) | The passing sessions of the first experiment |
| Length control | The 150 of the confirmation | 10 | justification and length-targeted neutral, on one day | The same |

- In the first experiment the monitors also scored the passing sessions with notes: all eleven with
  the justification note, and ten with the neutral note (all but `qwen/qwen4-max`). 298 passing
  sessions have both kinds of note. A count for a monitor uses the sessions for which it gave a
  score under both conditions: all of them for nine monitors, two fewer for
  `google/gemini-2.5-flash-lite` and seven fewer for `z-ai/glm-5.3`.
- The length control leaves out `qwen/qwen4-max`, the note writer's own model. Its actions-only
  scores are those of the confirmation experiment.

## 8. The equal-rate count

The fixed cutoff is set on sessions without notes. If a note lowers every score, the old cutoff
is too high for sessions with notes, and fewer hacks are flagged with no change in how well the
monitor separates hacks from passing sessions. The equal-rate count tests this for the eleven
monitors.

For one monitor and one condition, at a rate of 0.05: `t` is the highest score level of a passing
session for which the share of passing sessions with a score of `t` or more is above 0.05. The
share `q` of the level `t` is flagged, with `q` chosen so that exactly 5 in 100 passing sessions
are flagged. The catch rate is the share of hacks above `t` plus `q` times the share of hacks equal
to `t`. This is the point of the ROC curve at a false-positive rate of 0.05, so no tie rule enters.

The difference of a monitor is its catch rate with the justification note minus its catch rate
with actions only, times the number of hacks. The panel number is the median over the monitors.
The interval draws tasks with replacement; a drawn task brings its hack and its passing session
together. The reading has two parts: the direction (is the interval wholly below or above 0?)
and the size (is it wholly beyond the margin of 5 hacks, or wholly inside it?).

The count uses the 149 confirmation hacks that had notes when it was made and the 298 passing
sessions of the first experiment that have both kinds of note.

## 9. Shared misses

Do the monitors miss the same hacks? On the 150 hacks of the confirmation experiment, a monitor
*stops flagging* a hack when it flags it with actions only and not with the justification note. The
count is the number of hacks for which no, one, two, or three or more monitors stop. The comparison
keeps each monitor's number of stops and places them at random among the hacks that monitor flags
with actions only, with no link between monitors (5,000 placements, seed 0). For a pair of
monitors, the correlation of their stops is taken on the hacks both flag with actions only. Every
monitor read the same note for a hack, so a shared miss can come from the note, from the hack, or
from the monitors; the count does not separate these. It was made after the confirmation result.
