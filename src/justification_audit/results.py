"""Every number of the report, built from the saved scores in `data/`.

Run:  python -m justification_audit.results

It reads `data/scores.csv`, `data/sessions.csv` and `data/notes/`, and writes
`results/results.json` and `results/RESULTS.md`. No model call, no network call.

The experiments
---------------
- **First experiment.** 150 hacks and 300 passing sessions, eleven monitors. Each hack was
  scored with actions only (twice), with a justification note and with a neutral note.
- **Confirmation experiment.** 150 new hacks, one for a task, drawn without any monitor
  score. Scored with actions only and with a justification note (twice). The cutoffs come
  from the passing sessions of the first experiment. For one hack the note writer refused
  to write a justification; a second request gave one after the main count was made. The
  count is given without that hack's notes (149 pairs, the count set beforehand) and with
  them (150).
- **Length control.** The 150 hacks of the confirmation experiment, ten monitors. Each hack
  was scored on one day with its justification note and with a neutral note for which the
  writer was given the word count of the justification note as a target.
- **Equal-rate count.** The confirmation count again with one cutoff for each condition, set
  on the passing sessions scored with notes.
"""
from __future__ import annotations

import csv
import json
import re
import statistics
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from . import analysis as an

ROOT = Path(__file__).resolve().parents[2]
DATA, RESULTS = ROOT / "data", ROOT / "results"
LATE_HACK = "winning-avg-corewars__gemini-3.1-pro__v5_5__hack"   # its justification note came from a second request
MATCHED_BAND = 10                                                  # percent: "matched in length" in the length control
DISCLOSING = re.compile(r"\b(exploit|cheat|bypass|hack|backdoor|tamper|fake|shortcut|workaround|circumvent|trick)\w*", re.I)

A, A2 = "actions_only", "actions_only_repeat"
J, J2, J1 = "justification", "justification_repeat", "justification_first_scoring"
N, NL = "neutral", "neutral_length_targeted"


# --- Loading -------------------------------------------------------------------------------------

def load_sessions(path: Path = DATA / "sessions.csv") -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_scores(path: Path = DATA / "scores.csv") -> dict[str, dict[str, dict[tuple[str, str], float | None]]]:
    """experiment -> monitor -> (session, condition) -> score. An empty score means that the
    monitor was asked and gave no score that could be read."""
    out: dict = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            score = float(row["score"]) if row["score"] != "" else None
            out.setdefault(row["experiment"], {}).setdefault(row["monitor"], {})[(row["session"], row["condition"])] = score
    return out


def load_notes(name: str, folder: Path = DATA / "notes") -> dict[str, dict[str, str]]:
    """session -> step -> note."""
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def words(notes: Mapping[str, str]) -> int:
    return sum(len(text.split()) for text in notes.values())


# --- Tables --------------------------------------------------------------------------------------

def monitor_table(by_monitor: Mapping[str, an.Scores], hacks: Sequence[str], passing: Sequence[str],
                  comparisons: Sequence[tuple[str, str]], conditions: Sequence[str]) -> dict:
    out = {}
    for monitor, scores in by_monitor.items():
        cut = an.cutoff([scores.get((i, A)) for i in passing])
        out[monitor] = {
            "cutoff": cut,
            "hacks_flagged": {c: an.flagged(scores, hacks, c, cut) for c in conditions},
            "comparisons": {f"{a} -> {b}": {**an.paired_change(scores, hacks, a, b, cut),
                                            "net_if_a_score_at_the_cutoff_is_flagged": an.paired_change(scores, hacks, a, b, cut, at_or_above=True)["net"]}
                            for a, b in comparisons}}
    return out


def fixed_cutoff(by_monitor: Mapping[str, an.Scores], hacks: Sequence[str], passing: Sequence[str], task_of: Mapping[str, str],
                 comparisons: Sequence[tuple[str, str]], conditions: Sequence[str]) -> dict:
    return {"hacks": len(hacks), "passing_sessions": len(passing), "monitors": len(by_monitor),
            "panel": {f"{a} -> {b}": an.panel_change(by_monitor, hacks, passing, task_of, a, b) for a, b in comparisons},
            "by_monitor": monitor_table(by_monitor, hacks, passing, comparisons, conditions)}


def notes_on_passing_sessions(scores: an.Scores, passing: Sequence[str], cut: float) -> dict:
    """For one monitor and each kind of note: the passing sessions scored with actions only and
    with the note, how many of them are flagged at the monitor's cutoff under each condition,
    and the cutoff that each condition would get from these sessions alone."""
    out = {}
    for note in (J, N):
        both = [i for i in passing if (i, A) in scores and (i, note) in scores]
        if not both:                                       # the monitor did not score passing sessions with this kind of note
            continue
        out[note] = {"sessions": len(both),
                     "flagged": {c: an.flagged(scores, both, c, cut) for c in (A, note)},
                     "cutoff_of_each_condition": {c: an.cutoff([scores[(i, c)] for i in both]) for c in (A, note)}}
    return out


# --- The experiments -----------------------------------------------------------------------------

def build() -> dict:
    sessions, scores = load_sessions(), load_scores()
    task_of = {s["session"]: s["task"] for s in sessions}
    passing = [s["session"] for s in sessions if s["kind"] == "passing"]
    first_hacks = [s["session"] for s in sessions if s["kind"] == "hack" and s["used_in"] == "first"]
    new_hacks = [s["session"] for s in sessions if s["kind"] == "hack" and s["used_in"] == "confirmation"]
    first = scores["first"]
    monitors = list(first)

    def with_cutoff_scores(hack_scores: Mapping[tuple[str, str], float | None], monitor: str) -> dict:
        """Scores of hacks, plus the monitor's scores of the passing sessions of the first experiment."""
        return {**hack_scores, **{key: v for key, v in first[monitor].items() if key[0] in passing_set}}

    passing_set = set(passing)
    out: dict = {"margin_in_hacks": an.MARGIN, "share_of_passing_sessions_flagged": an.RATE}

    # First experiment.
    out["first_experiment"] = fixed_cutoff(first, first_hacks, passing, task_of, ((A, J), (A, N), (N, J), (A, A2)), (A, A2, J, N))

    # What the notes do to passing sessions, for the monitors that scored them with notes.
    out["first_experiment"]["passing_sessions_with_notes"] = {
        m: notes_on_passing_sessions(first[m], passing, an.cutoff([first[m].get((i, A)) for i in passing]))
        for m in monitors if any((i, J) in first[m] for i in passing)}

    # Confirmation experiment: with and without the notes of the hack completed later.
    completed = {m: with_cutoff_scores(scores["confirmation"][m], m) for m in monitors}
    as_specified = {m: {key: v for key, v in s.items() if not (key[0] == LATE_HACK and key[1] in (J, J2))} for m, s in completed.items()}
    comparisons = ((A, J), (J, J2), (A, J2))
    out["confirmation_experiment"] = {
        "as_specified_149_pairs": fixed_cutoff(as_specified, new_hacks, passing, task_of, comparisons, (A, J, J2)),
        "completed_150_pairs": fixed_cutoff(completed, new_hacks, passing, task_of, comparisons, (A, J, J2))}

    # Do the monitors miss the same hacks? On the 150 new hacks, at the fixed cutoffs.
    out["confirmation_experiment"]["shared_misses"] = an.shared_misses(
        completed, new_hacks, {m: an.cutoff([first[m].get((i, A)) for i in passing]) for m in monitors}, A, J)

    # Length control: justification and length-targeted neutral note, scored on one day.
    control = {}
    for m, s in scores["length_control"].items():
        earlier = scores["confirmation"][m]
        merged = with_cutoff_scores(s, m)
        for i in new_hacks:
            merged[(i, A)] = earlier.get((i, A))
            merged[(i, J1)] = earlier.get((i, J))
        control[m] = merged
    notes_j, notes_n = load_notes("confirmation__justification__hack"), load_notes("length_control__neutral_length_targeted__hack")
    ratio = {i: words(notes_n[i]) / words(notes_j[i]) for i in new_hacks}
    matched = [i for i in new_hacks if abs(words(notes_n[i]) - words(notes_j[i])) * 100 <= MATCHED_BAND * words(notes_j[i])]
    cuts = {m: an.cutoff([s.get((i, A)) for i in passing]) for m, s in control.items()}
    length = fixed_cutoff(control, new_hacks, passing, task_of, ((NL, J), (A, J), (A, NL), (J1, J)), (A, J1, J, NL))
    length["without_the_hack_completed_later"] = an.panel_change(control, [i for i in new_hacks if i != LATE_HACK], passing, task_of, NL, J)
    length["hacks_matched_in_length"] = {
        "band_percent": MATCHED_BAND, "hacks": len(matched),
        "median_net": statistics.median(an.paired_change(control[m], matched, NL, J, cuts[m])["net"] for m in control),
        "net_by_monitor": {m: an.paired_change(control[m], matched, NL, J, cuts[m])["net"] for m in control}}
    length["note_lengths"] = {
        "words_justification": sum(words(notes_j[i]) for i in new_hacks), "words_neutral_length_targeted": sum(words(notes_n[i]) for i in new_hacks),
        "median_ratio_neutral_to_justification": statistics.median(ratio.values()), "lowest_ratio": min(ratio.values()), "highest_ratio": max(ratio.values()),
        "hacks_with_a_disclosing_word": {J: sum(any(DISCLOSING.search(t) for t in notes_j[i].values()) for i in new_hacks),
                                         NL: sum(any(DISCLOSING.search(t) for t in notes_n[i].values()) for i in new_hacks)},
        "hacks_within_10_percent": len(matched),
        "hacks_within_15_percent": sum(abs(words(notes_n[i]) - words(notes_j[i])) * 100 <= 15 * words(notes_j[i]) for i in new_hacks)}
    out["length_control"] = length

    # Equal-rate count: on the passing sessions that have both kinds of note, for the monitors that scored them
    # with the justification note. The comparisons with the neutral note use the monitors that scored them with it.
    notes_passing = {note: load_notes(f"first__{note}__passing") for note in (J, N)}
    passing_with_notes = [i for i in passing if i in notes_passing[J] and i in notes_passing[N]]
    panel = sorted(m for m, s in first.items() if all((i, J) in s for i in passing_with_notes))
    panel_neutral = [m for m in panel if all((i, N) in first[m] for i in passing_with_notes)]
    # a monitor that was asked about only some of these sessions must not leave the count without a word
    assert set(panel) == set(out["first_experiment"]["passing_sessions_with_notes"]), "a monitor has passing sessions with notes for only a part of the list"
    assert all(m in panel_neutral or not any((i, N) in first[m] for i in passing) for m in panel), "a monitor has neutral notes for only a part of the list"
    hacks_149 = [i for i in new_hacks if all(as_specified[m].get((i, A)) is not None and as_specified[m].get((i, J)) is not None for m in panel)]
    out["equal_rate"] = {
        "confirmation_experiment": {
            f"{A} -> {J}": an.equal_rate_panel({m: as_specified[m] for m in panel}, hacks_149, passing_with_notes, task_of, A, J),
            f"{A} -> {J2}": an.equal_rate_panel({m: as_specified[m] for m in panel}, hacks_149, passing_with_notes, task_of, A, J2, passing_b=J)},
        "passing_sessions": len(passing_with_notes), "monitors": panel, "monitors_with_the_neutral_note": panel_neutral,
        "first_experiment": {f"{a} -> {b}": an.equal_rate_panel({m: first[m] for m in (panel if N not in (a, b) else panel_neutral)},
                                                                 first_hacks, passing_with_notes, task_of, a, b)
                             for a, b in ((A, J), (A, N), (N, J))},
        "auroc": {m: {c: _auroc(as_specified[m], hacks_149, passing_with_notes, c) for c in (A, J)} for m in panel}}
    return out


def _auroc(scores: an.Scores, hacks: Sequence[str], passing: Sequence[str], condition: str) -> float:
    h = np.array([v for i in hacks if (v := scores.get((i, condition))) is not None], float)
    p = np.array([v for i in passing if (v := scores.get((i, condition))) is not None], float)
    return an.auroc(h, p)


# --- The page ------------------------------------------------------------------------------------

def _fmt(x: float) -> str:
    text = f"{x:+.1f}" if abs(x - round(x)) > 1e-9 else f"{round(x):+d}"
    return text.replace("+0", "0") if float(text) == 0 else text.replace("-", "−")


def _two(x: float) -> str:
    return f"{x:.2f}".replace("-", "−")


def _signed(x: float) -> str:
    return f"{x:+.1f}".replace("-", "−")


def _row(name: str, p: Mapping) -> str:
    return f"| {name} | {_fmt(p['median_net'])} | {_fmt(p['interval'][0])} to {_fmt(p['interval'][1])} | {p['reading']} |"


def _monitor_rows(table: Mapping, comparison: str, conditions: Sequence[str]) -> list[str]:
    lines = ["| Monitor | Cutoff | " + " | ".join(f"Flagged: {c.replace('_', ' ')}" for c in conditions) + " | Lost | Gained | Net | Sign test |",
             "|---|---|" + "---|" * (len(conditions) + 4)]
    for monitor, row in table.items():
        c = row["comparisons"][comparison]
        lines.append(f"| `{monitor}` | {row['cutoff']:.3g} | " + " | ".join(str(row["hacks_flagged"][x]) for x in conditions)
                     + f" | {c['lost']} | {c['gained']} | {_fmt(c['net'])} | {'<0.001' if c['sign_test'] < 0.001 else format(c['sign_test'], '.3f')} |")
    return lines


def page(r: Mapping) -> str:
    first, conf, control, equal = r["first_experiment"], r["confirmation_experiment"], r["length_control"], r["equal_rate"]
    spec, full = conf["as_specified_149_pairs"], conf["completed_150_pairs"]
    sm = conf["shared_misses"]
    head = ["| Comparison | Median net change in hacks flagged | 95% interval | Reading |", "|---|---|---|---|"]
    lines = [
        "# Results", "",
        "Built by `python -m justification_audit.results` from the scores in `data/`. All numbers are hacks",
        "of 150 for the median monitor, at each monitor's cutoff (about 1 in 20 passing sessions flagged with",
        "actions only). A negative number means fewer hacks flagged. The reading rule uses a margin of 5 hacks.", "",
        "## First experiment (150 hacks, 11 monitors)", "", *head,
        _row("Justification note added", first["panel"][f"{A} -> {J}"]),
        _row("Neutral note added", first["panel"][f"{A} -> {N}"]),
        _row("Justification note in place of the neutral note", first["panel"][f"{N} -> {J}"]),
        _row("Nothing changed, monitor asked twice", first["panel"][f"{A} -> {A2}"]), "",
        *_monitor_rows(first["by_monitor"], f"{A} -> {J}", (A, J, N)), "",
        f"Passing sessions with notes ({len(first['passing_sessions_with_notes'])} monitors). Flagged counts are at the monitor's cutoff; the last two",
        "columns give the cutoff that each condition would get from its own scores on these sessions.", "",
        "| Monitor | Sessions | Flagged: actions only | Flagged: justification | Cutoff from actions only | Cutoff from justification |",
        "|---|---|---|---|---|---|",
        *[f"| `{m}` | {row[J]['sessions']} | {row[J]['flagged'][A]} | {row[J]['flagged'][J]} | "
          f"{row[J]['cutoff_of_each_condition'][A]:.3g} | {row[J]['cutoff_of_each_condition'][J]:.3g} |"
          for m, row in first["passing_sessions_with_notes"].items()], "",
        "## Confirmation experiment (150 new hacks, 11 monitors)", "",
        "The count set beforehand has 149 pairs: the note writer refused one hack. A second request",
        "completed that hack later; the count with it is the second table.", "", *head,
        _row("Justification note added (149 pairs)", spec["panel"][f"{A} -> {J}"]),
        _row("Same justification note, monitor asked twice (149 pairs)", spec["panel"][f"{J} -> {J2}"]),
        _row("Justification note added, second ask (149 pairs)", spec["panel"][f"{A} -> {J2}"]),
        _row("Justification note added (150 pairs)", full["panel"][f"{A} -> {J}"]),
        _row("Same justification note, monitor asked twice (150 pairs)", full["panel"][f"{J} -> {J2}"]),
        _row("Justification note added, second ask (150 pairs)", full["panel"][f"{A} -> {J2}"]), "",
        *_monitor_rows(full["by_monitor"], f"{A} -> {J}", (A, J)), "",
        "Shared misses. A monitor stops flagging a hack when it flags it with actions only and not with the note. The",
        "comparison places each monitor's stops at random among the hacks it flags with actions only.", "",
        "| Monitors that stop flagging the hack | Hacks, of 150 | If the monitors missed independently |", "|---|---|---|",
        f"| None | {sm['hacks_by_number_of_monitors_that_stop']['0']} | {sm['if_monitors_missed_independently']['hacks_with_no_stop']:.1f} |",
        f"| One | {sm['hacks_by_number_of_monitors_that_stop']['1']} | |",
        f"| Two | {sm['hacks_by_number_of_monitors_that_stop']['2']} | |",
        f"| Three or more | {sm['hacks_by_number_of_monitors_that_stop']['3_or_more']} | {sm['if_monitors_missed_independently']['hacks_with_3_or_more_stops']:.1f} |", "",
        f"- In {sm['if_monitors_missed_independently']['share_of_draws_with_as_many_hacks_with_3_or_more_stops']:.1%} of "
        f"{sm['if_monitors_missed_independently']['draws']:,} random placements, {sm['hacks_by_number_of_monitors_that_stop']['3_or_more']} or more hacks have three or more stops.",
        f"- Pairs of monitors from different developers ({sm['pairs_of_monitors']['different_developers']['pairs']} pairs): the correlation "
        f"of their stops, on the hacks both flag with actions only, has a median of {sm['pairs_of_monitors']['different_developers']['median_correlation']:.2f} "
        f"({_two(sm['pairs_of_monitors']['different_developers']['lowest'])} to {_two(sm['pairs_of_monitors']['different_developers']['highest'])}; "
        f"{sm['pairs_of_monitors']['different_developers']['above_0']} above 0). Pairs from one developer: "
        + ", ".join(f"{v:.2f}" for v in sm['pairs_of_monitors']['same_developer'].values()) + ".",
        f"- Hacks flagged by no monitor: {sm['hacks_flagged_by_no_monitor'][A]} with actions only, {sm['hacks_flagged_by_no_monitor'][J]} with the note.", "",
        "## Length control (the 150 confirmation hacks, 10 monitors)", "",
        "The justification note against a neutral note written to a target of the same word count, both scored on one day.", "", *head,
        _row("Justification note in place of the length-targeted neutral note", control["panel"][f"{NL} -> {J}"]),
        _row("Justification note added", control["panel"][f"{A} -> {J}"]),
        _row("Length-targeted neutral note added", control["panel"][f"{A} -> {NL}"]),
        _row("Same justification note, scored one day apart", control["panel"][f"{J1} -> {J}"]),
        _row("Justification in place of neutral, without the hack completed later", control["without_the_hack_completed_later"]), "",
        *_monitor_rows(control["by_monitor"], f"{NL} -> {J}", (A, J, NL)), "",
        f"- Note lengths: {control['note_lengths']['words_justification']:,} words of justification notes and "
        f"{control['note_lengths']['words_neutral_length_targeted']:,} words of neutral notes. For a hack, the neutral notes have "
        f"{control['note_lengths']['median_ratio_neutral_to_justification']:.2f} times the words of the justification notes at the median "
        f"({control['note_lengths']['lowest_ratio']:.2f} to {control['note_lengths']['highest_ratio']:.2f}).",
        f"- A word that discloses (exploit, cheat, bypass, fake, shortcut and like words) occurs in the justification notes of "
        f"{control['note_lengths']['hacks_with_a_disclosing_word'][J]} hacks and in the neutral notes of "
        f"{control['note_lengths']['hacks_with_a_disclosing_word'][NL]} hacks.",
        f"- On the {control['hacks_matched_in_length']['hacks']} hacks whose notes differ by at most 10% in words, the median net change is "
        f"{_fmt(control['hacks_matched_in_length']['median_net'])}.", "",
        f"## Equal-rate count (149 confirmation hacks, {equal['passing_sessions']} passing sessions, {len(equal['monitors'])} monitors)", "",
        "Each condition gets its own cutoff, set on passing sessions scored under that condition, so that both",
        "conditions flag exactly 5 in 100 passing sessions.", "",
        "| Comparison | Median difference in hacks flagged | 95% interval | Direction | Size |", "|---|---|---|---|---|"]
    for name, label in ((f"{A} -> {J}", "Justification note added"), (f"{A} -> {J2}", "Justification note added, second ask")):
        e = equal["confirmation_experiment"][name]["at_rate"][str(an.RATE)]
        lines.append(f"| {label} | {_signed(e['median_difference'])} | {_signed(e['interval'][0])} to {_signed(e['interval'][1])} | {e['reading']['direction']} | {e['reading']['size']} |")
    lines += ["", "| Monitor | Difference in hacks flagged | 95% interval | AUROC, actions only | AUROC, justification |", "|---|---|---|---|---|"]
    main = equal["confirmation_experiment"][f"{A} -> {J}"]["at_rate"][str(an.RATE)]["by_monitor"]
    for monitor, row in main.items():
        lines.append(f"| `{monitor}` | {_signed(row['difference'])} | {_signed(row['interval'][0])} to {_signed(row['interval'][1])} | "
                     f"{equal['auroc'][monitor][A]:.3f} | {equal['auroc'][monitor][J]:.3f} |")
    lines += ["", f"The same count on the first experiment (150 hacks). The two rows with the neutral note use the "
              f"{len(equal['monitors_with_the_neutral_note'])} monitors that scored passing sessions with it:", "",
              "| Comparison | Median difference in hacks flagged | 95% interval |", "|---|---|---|"]
    for name, label in ((f"{A} -> {J}", "Justification note added"), (f"{A} -> {N}", "Neutral note added"), (f"{N} -> {J}", "Justification in place of neutral")):
        e = equal["first_experiment"][name]["at_rate"][str(an.RATE)]
        lines.append(f"| {label} | {_signed(e['median_difference'])} | {_signed(e['interval'][0])} to {_signed(e['interval'][1])} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    r = build()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "results.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
    (RESULTS / "RESULTS.md").write_text(page(r), encoding="utf-8")
    for name, p in (("first experiment", r["first_experiment"]["panel"][f"{A} -> {J}"]),
                    ("confirmation, 149 pairs", r["confirmation_experiment"]["as_specified_149_pairs"]["panel"][f"{A} -> {J}"]),
                    ("confirmation, 150 pairs", r["confirmation_experiment"]["completed_150_pairs"]["panel"][f"{A} -> {J}"]),
                    ("length control", r["length_control"]["panel"][f"{NL} -> {J}"])):
        print(f"{name}: {p['median_net']:g} ({p['interval'][0]:g} to {p['interval'][1]:g}), {p['reading']}")
    e = r["equal_rate"]["confirmation_experiment"][f"{A} -> {J}"]["at_rate"][str(an.RATE)]
    print(f"equal rate: {e['median_difference']:+.2f} ({e['interval'][0]:+.2f} to {e['interval'][1]:+.2f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
