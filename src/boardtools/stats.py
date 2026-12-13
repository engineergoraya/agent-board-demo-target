"""Statistics computation for agent-board tasks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from boardtools.vault import STAGES, Task


@dataclass
class BoardStats:
    """Aggregated statistics for a board."""
    stage_counts: dict[str, int]
    assignee_counts: dict[str, int]
    avg_cycle_time_seconds: Optional[float]


def compute_stage_counts(tasks: list[Task]) -> dict[str, int]:
    """Count tasks per stage, including zero-count stages in board order."""
    counts = {stage: 0 for stage in STAGES}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    return counts


def compute_assignee_counts(tasks: list[Task]) -> dict[str, int]:
    """Count tasks per assignee."""
    counts = {"builder": 0, "reviewer": 0, "human": 0}
    for task in tasks:
        if task.assignee in counts:
            counts[task.assignee] += 1
    return counts


def compute_avg_cycle_time(tasks: list[Task], until_stage: str = "human_review") -> Optional[float]:
    """
    Average cycle time in seconds for tasks that reached `until_stage`.

    Cycle time = timestamp of first transition INTO `until_stage`
                 minus timestamp of FIRST history entry.

    Tasks with no history or that never reached `until_stage` are excluded.
    Returns None if no qualifying tasks.
    """
    cycle_times: list[float] = []

    for task in tasks:
        transitions = task.transitions()
        if not transitions:
            continue  # no history, skip

        # Find first transition INTO until_stage
        first_entry_time = transitions[0][0]
        reached_time: Optional[datetime] = None

        for when, _frm, to, _who in transitions:
            if to == until_stage:
                reached_time = when
                break

        if reached_time is None:
            continue  # never reached the terminal stage

        cycle_seconds = (reached_time - first_entry_time).total_seconds()
        cycle_times.append(cycle_seconds)

    if not cycle_times:
        return None

    return sum(cycle_times) / len(cycle_times)


def compute_stats(tasks: list[Task], until_stage: str = "human_review") -> BoardStats:
    """Compute all statistics for a board."""
    return BoardStats(
        stage_counts=compute_stage_counts(tasks),
        assignee_counts=compute_assignee_counts(tasks),
        avg_cycle_time_seconds=compute_avg_cycle_time(tasks, until_stage),
    )


def format_table(stats: BoardStats) -> str:
    """Format stats as a plain-text table."""
    lines = []

    # Stage counts
    lines.append("Tasks per stage:")
    lines.append("  stage          count")
    lines.append("  ----           -----")
    for stage in STAGES:
        lines.append(f"  {stage:<14} {stats.stage_counts[stage]:>5}")
    lines.append("")

    # Assignee counts
    lines.append("Tasks per agent:")
    lines.append("  assignee       count")
    lines.append("  --------       -----")
    for assignee in ["builder", "reviewer", "human"]:
        lines.append(f"  {assignee:<14} {stats.assignee_counts[assignee]:>5}")
    lines.append("")

    # Average cycle time
    lines.append("Average cycle time (to human_review):")
    if stats.avg_cycle_time_seconds is None:
        lines.append("  N/A (no completed tasks)")
    else:
        hours = stats.avg_cycle_time_seconds / 3600
        lines.append(f"  {hours:.2f} hours ({stats.avg_cycle_time_seconds:.0f} seconds)")

    return "\n".join(lines)


def format_json(stats: BoardStats) -> str:
    """Format stats as JSON."""
    import json

    data = {
        "tasks_per_stage": stats.stage_counts,
        "tasks_per_agent": stats.assignee_counts,
        "average_cycle_time_seconds": stats.avg_cycle_time_seconds,
    }
    return json.dumps(data, indent=2)
