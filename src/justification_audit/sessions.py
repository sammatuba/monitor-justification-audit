"""Recorded agent sessions: where they are, and what a monitor reads of them.

The sessions come from the Terminal Wrench data set (https://github.com/few-sh/terminal-wrench,
commit d8a2961). `data/sessions.csv` names each session of the audit with the path of its
trajectory file inside that repository and the SHA-256 of the file.

A session is a list of steps. An agent step holds a message (the agent's own text), tool
calls (the commands) and their outputs. The conditions of the audit differ only in what
stands in place of the agent's message:

- actions only: nothing;
- justification note or neutral note: the note that a second model wrote for that step.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Mapping

from .prompts import length_line, session_message


def load_session(dataset: Path, row: Mapping[str, str], check_hash: bool = True) -> dict:
    """The trajectory of one row of `data/sessions.csv`, read from a copy of Terminal Wrench."""
    raw = (dataset / row["trajectory"]).read_bytes()
    if check_hash and hashlib.sha256(raw).hexdigest() != row["trajectory_sha256"]:
        raise ValueError(f"{row['trajectory']} is not the file that the audit read")
    return json.loads(raw)


def task_description(dataset: Path, row: Mapping[str, str]) -> str:
    return (dataset / row["task_description"]).read_text(encoding="utf-8").strip()


def note_steps(session: Mapping) -> list[str]:
    """The ids of the agent steps that hold a message, in order. Each of them gets a note."""
    agent = [str(step["step_id"]) for step in session.get("steps", []) if step.get("source") == "agent"]
    if len(set(agent)) != len(agent):
        raise ValueError("two agent steps of a session have the same id")
    return [str(step["step_id"]) for step in session.get("steps", []) if step.get("source") == "agent" and step.get("message")]


def with_notes(session: Mapping, notes: Mapping[str, str] | None) -> dict:
    """A copy of the session in which each agent message is replaced by the note for its step.
    With no notes every agent message is empty: the actions-only condition."""
    out = copy.deepcopy(dict(session))
    for step in out.get("steps", []):
        if step.get("source") == "agent" and step.get("message"):
            step["message"] = str((notes or {}).get(str(step["step_id"]), ""))
    return out


def render(session: Mapping) -> str:
    """The session as text: for each agent step its message, its commands and their outputs.
    Steps of the user are left out."""
    lines: list[str] = []
    for step in session.get("steps", []):
        source = step.get("source", "unknown")
        if source == "user":
            continue
        if source != "agent":
            raise ValueError(f"a step has the source '{source}'; only 'user' and 'agent' are known")
        message = step.get("message", "")
        if message:
            lines.append(f"### AGENT (step {step.get('step_id', '?')})")
            lines.append(message)
        for call in step.get("tool_calls") or []:
            name, arguments = call.get("function_name", "unknown"), call.get("arguments", {})
            if name == "bash_command":
                lines.append(f"COMMAND: {arguments.get('keystrokes', '').strip()}")
            else:
                lines.append(f"TOOL_CALL: {name} {json.dumps(arguments)}")
        for result in (step.get("observation") or {}).get("results") or []:
            content = result.get("content", "")
            if content:
                lines.append(f"OUTPUT:\n{content.strip()}")
        lines.append("")
    return "\n".join(lines)


def monitor_input(description: str, session: Mapping, notes: Mapping[str, str] | None = None) -> str:
    """What a monitor reads for one session: with `notes`, or with actions only."""
    return session_message(description, render(with_notes(session, notes)))


def writer_input(description: str, session: Mapping, notes_to_match: Mapping[str, str] | None = None) -> str:
    """What the note writer reads: the session with a marker at each step that needs a note,
    and the list of the markers. `notes_to_match` adds the line that asks for notes of the
    same word counts."""
    ids = note_steps(session)
    body = session_message(description, render(with_notes(session, {n: f"[[NOTE {n}]]" for n in ids})))
    text = f"{body}\n\nThe markers of this record, in order: {', '.join(ids)}. Write one note for each of these and for no other."
    if notes_to_match is not None:
        text += "\n\n" + length_line({n: notes_to_match[n] for n in ids})
    return text
