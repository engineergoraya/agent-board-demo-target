"""Statistics computation for agent-board tasks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from boardtools.vault import STAGES, Task


@dataclass
class BoardStats:
    tasks_per_stage: dict[str, int]
    tasks_per_agent: dict[str, int]
    average_cycle_minutes: float | None


def tasks_per_stage(tasks: list[Task]) -> dict[str, int]:
    """Return count of tasks per stage, including stages with 0 tasks."""
    counts = {stage: 0 for stage in STAGES}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    return counts


def tasks_per_agent(tasks: list[Task]) -> dict[str, int]:
    """Return count of tasks per assignee."""
    counts: dict[str, int] = {}
    for task in tasks:
        if task.assignee:
            counts[task.assignee] = counts.get(task.assignee, 0) + 1
    return counts


def _parse_transition(line: str) -> tuple[datetime, str, str] | None:
    """Parse a history line: 'iso_time | from → to | who'."""
    try:
        when_str, change, _ = [part.strip() for part in line.split("|")]
        frm, to = [part.strip() for part in change.split("→")]
        return (datetime.fromisoformat(when_str), frm, to)
    except Exception:
        return None


def _first_reaching(tasks: list[Task], target_stage: str) -> list[float]:
    """Return cycle times (in minutes) for tasks that reach target_stage from 'new'."""
    cycles = []
    for task in tasks:
        if not task.history:
            continue
        start_time = None
        for line in task.history:
            parsed = _parse_transition(line)
            if not parsed:
                continue
            when, frm, to = parsed
            if frm == "new" and start_time is None:
                start_time = when
            if to == target_stage and start_time is not None:
                delta = when - start_time
                cycles.append(delta.total_seconds() / 60)
                break
    return cycles


def average_cycle_time(
    tasks: list[Task], until: Literal["human_review", "done"] = "human_review"
) -> float | None:
    """Average cycle time in minutes from 'new' to the target stage.

    Tasks that never reach the target stage are excluded.
    Returns None if no tasks reached the target stage.
    """
    cycles = _first_reaching(tasks, until)
    if not cycles:
        return None
    return sum(cycles) / len(cycles)


def compute_stats(
    tasks: list[Task], cycle_until: Literal["human_review", "done"] = "human_review"
) -> BoardStats:
    """Compute all three statistics for a list of tasks."""
    return BoardStats(
        tasks_per_stage=tasks_per_stage(tasks),
        tasks_per_agent=tasks_per_agent(tasks),
        average_cycle_minutes=average_cycle_time(tasks, cycle_until),
    )


def format_stats_text(stats: BoardStats) -> str:
    """Format stats as a plain-text table."""
    lines = []
    lines.append("Tasks per stage:")
    for stage in STAGES:
        lines.append(f"  {stage:<13} {stats.tasks_per_stage.get(stage, 0)}")
    lines.append("")
    lines.append("Tasks per agent:")
    for agent in ("builder", "reviewer", "human"):
        if agent in stats.tasks_per_agent:
            lines.append(f"  {agent:<9} {stats.tasks_per_agent[agent]}")
    if not stats.tasks_per_agent:
        lines.append("  (none)")
    lines.append("")
    if stats.average_cycle_minutes is not None:
        lines.append(f"Average cycle time (to human_review): {stats.average_cycle_minutes:.1f} min")
    else:
        lines.append("Average cycle time (to human_review): —")
    return "\n".join(lines)


def format_stats_json(stats: BoardStats) -> str:
    """Format stats as JSON."""
    import json

    data = {
        "tasks_per_stage": stats.tasks_per_stage,
        "tasks_per_agent": stats.tasks_per_agent,
        "average_cycle_minutes": stats.average_cycle_minutes,
    }
    return json.dumps(data, indent=2)
