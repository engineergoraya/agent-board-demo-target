"""Read task notes from an agent-board vault.

A task note is `vault/tasks/TASK-001.md` and starts with YAML frontmatter:

    ---
    id: TASK-001
    title: Add board-stats
    status: review   # spec | planning | questions | building | review | human_review | done
    assignee: reviewer        # builder | reviewer | human
    history:                  # one line per stage change: "<iso time> | <from> → <to> | <who>"
      - 2026-12-09T10:00:00 | new → spec | human
    ---
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import yaml

STAGES = ["spec", "planning", "questions", "building", "review", "human_review", "done"]


@dataclass
class Task:
    id: str
    title: str
    status: str
    assignee: str
    history: list[str] = field(default_factory=list)

    def transitions(self) -> list[tuple[datetime, str, str, str]]:
        """Parsed history: (when, from_stage, to_stage, who)."""
        rows = []
        for line in self.history:
            when, change, who = [part.strip() for part in line.split("|")]
            frm, to = [part.strip() for part in change.split("→")]
            rows.append((datetime.fromisoformat(when), frm, to, who))
        return rows


def load_tasks(vault: Path) -> list[Task]:
    """Every task note in `vault/tasks`, sorted by id. Notes without frontmatter are skipped."""
    tasks = []
    for path in sorted((Path(vault) / "tasks").glob("TASK-*.md")):
        match = re.match(r"^---\n(.*?)\n---\n", path.read_text(), re.DOTALL)
        if not match:
            continue
        meta = yaml.safe_load(match.group(1)) or {}
        tasks.append(Task(
            id=meta.get("id", path.stem),
            title=meta.get("title", ""),
            status=meta.get("status", "spec"),
            assignee=meta.get("assignee", ""),
            history=meta.get("history") or [],
        ))
    return tasks
