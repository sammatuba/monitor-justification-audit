"""The result figure, drawn from `results/results.json`.

Run:  python -m justification_audit.figure

It writes `figures/result.svg`: the change in hacks flagged for the median monitor when a
justification note is added, beside three checks.
"""
from __future__ import annotations

import json
from pathlib import Path

from .results import ROOT, RESULTS, A, J, J2, N, NL

WIDTH, LEFT, ZERO, PER_HACK = 720, 330, 573.3, 12.86      # pixels; ZERO is the x of "no change"
BLUE, ORANGE, INK, GREY, LIGHT = "#257de0", "#f47230", "#191919", "#666666", "#d9d9d9"


def _x(hacks: float) -> float:
    return ZERO + PER_HACK * hacks


def _number(x: float) -> str:
    text = f"{x:g}"
    return ("−" + text[1:]) if text.startswith("-") else text


def rows(results: dict) -> list[tuple[str, dict, bool]]:
    """Label, panel result and whether it is the main row."""
    confirmation = results["confirmation_experiment"]["completed_150_pairs"]["panel"]
    return [("Justification note added", confirmation[f"{A} -> {J}"], True),
            ("Check 1: nothing changed, monitor asked twice", confirmation[f"{J} -> {J2}"], False),
            ("Check 2 (first experiment): short neutral note added", results["first_experiment"]["panel"][f"{A} -> {N}"], False),
            ("Check 3 (later run, 10 monitors): longer neutral note", results["length_control"]["panel"][f"{A} -> {NL}"], False)]


def svg(results: dict) -> str:
    table = rows(results)
    top, step = 44, 14
    bottom = top + step * (len(table) - 1) + 7
    height = bottom + 30
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" '
           'font-family="Arial, Liberation Sans, Helvetica, sans-serif">', f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
           f'<text x="10" y="15" font-size="13" font-weight="bold" fill="{INK}">Change in cheating sessions flagged, out of 150, for the typical AI monitor</text>',
           f'<text x="10" y="30" font-size="11.5" fill="{GREY}">Typical = the middle one of 11 monitors. Line = range of likely values (95%).</text>']
    for tick in (-15, -10):
        out.append(f'<line x1="{_x(tick):.1f}" y1="35" x2="{_x(tick):.1f}" y2="{bottom}" stroke="{LIGHT}" stroke-width="1"/>')
    out.append(f'<line x1="{_x(0):.1f}" y1="35" x2="{_x(0):.1f}" y2="{bottom}" stroke="{INK}" stroke-width="1.2"/>')
    out.append(f'<line x1="{_x(-5):.1f}" y1="35" x2="{_x(-5):.1f}" y2="{bottom}" stroke="{GREY}" stroke-width="1.2" stroke-dasharray="4 3"/>')
    for k, (label, panel, main) in enumerate(table):
        y = top + step * k
        low, high = panel["interval"]
        colour = BLUE if main else ORANGE
        weight = ' font-weight="bold"' if main else ""
        out.append(f'<text x="{LEFT}" y="{y + 4}" font-size="11.5"{weight} fill="{INK}" text-anchor="end">{label}</text>')
        out.append(f'<line x1="{_x(low):.1f}" y1="{y}" x2="{_x(high):.1f}" y2="{y}" stroke="{colour}" stroke-width="2" stroke-linecap="round"/>')
        if main:
            out.append(f'<circle cx="{_x(panel["median_net"]):.1f}" cy="{y}" r="5" fill="{colour}" stroke="#ffffff" stroke-width="2"/>')
        else:
            out.append(f'<rect x="{_x(panel["median_net"]) - 4.5:.1f}" y="{y - 4.5}" width="9" height="9" fill="{colour}" stroke="#ffffff" stroke-width="2"/>')
        high_text = ("+" if high > 0 else "") + _number(high)
        out.append(f'<text x="622" y="{y + 4}" font-size="11.5" fill="{INK}"><tspan font-weight="bold">{_number(panel["median_net"])}</tspan> '
                   f'({_number(low)} to {high_text})</text>')
    for tick in (-15, -10, -5, 0):
        out.append(f'<text x="{_x(tick):.1f}" y="{bottom + 11}" font-size="11" fill="{GREY}" text-anchor="middle">{_number(tick)}</text>')
    out.append(f'<text x="10" y="{bottom + 24}" font-size="11" fill="{GREY}">← fewer cheating sessions flagged  |  0 = no change  |  '
               'dashed line at −5: the smallest loss we counted as important, set beforehand</text>')
    return "\n".join(out) + "</svg>\n"


def main() -> int:
    results = json.loads((RESULTS / "results.json").read_text(encoding="utf-8"))
    target = ROOT / "figures" / "result.svg"
    target.parent.mkdir(exist_ok=True)
    target.write_text(svg(results), encoding="utf-8")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
