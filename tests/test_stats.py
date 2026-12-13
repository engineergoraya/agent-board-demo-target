"""Tests for board statistics computation."""
from __future__ import annotations

import json

import pytest

from boardtools.stats import (
    BoardStats,
    compute_assignee_counts,
    compute_avg_cycle_time,
    compute_stage_counts,
    compute_stats,
    format_json,
    format_table,
)
from boardtools.vault import Task, load_tasks


# Sample tasks for testing
SAMPLE_TASKS = [
    Task(
        id="TASK-001",
        title="Task A",
        status="spec",
        assignee="builder",
        history=[
            "2026-12-09T10:00:00 | new → spec | human",
            "2026-12-09T11:00:00 | spec → planning | builder",
        ],
    ),
    Task(
        id="TASK-002",
        title="Task B",
        status="review",
        assignee="reviewer",
        history=[
            "2026-12-09T10:00:00 | new → spec | human",
            "2026-12-09T12:00:00 | spec → planning | builder",
            "2026-12-09T13:00:00 | planning → building | builder",
            "2026-12-09T14:00:00 | building → review | builder",
            "2026-12-09T15:00:00 | review → human_review | reviewer",
        ],
    ),
    Task(
        id="TASK-003",
        title="Task C",
        status="done",
        assignee="human",
        history=[
            "2026-12-09T10:00:00 | new → spec | human",
            "2026-12-09T11:00:00 | spec → planning | builder",
            "2026-12-09T12:00:00 | planning → building | builder",
            "2026-12-09T13:00:00 | building → review | builder",
            "2026-12-09T14:00:00 | review → human_review | reviewer",
            "2026-12-09T15:00:00 | human_review → done | human",
        ],
    ),
    Task(
        id="TASK-004",
        title="Task D",
        status="building",
        assignee="builder",
        history=[],  # no history
    ),
    Task(
        id="TASK-005",
        title="Task E",
        status="planning",
        assignee="builder",
        history=[
            "2026-12-09T10:00:00 | new → spec | human",
            "2026-12-09T11:00:00 | spec → planning | builder",
            # never reached human_review
        ],
    ),
]


def test_compute_stage_counts():
    counts = compute_stage_counts(SAMPLE_TASKS)
    assert counts == {
        "spec": 1,
        "planning": 1,
        "questions": 0,
        "building": 1,
        "review": 1,
        "human_review": 0,
        "done": 1,
    }


def test_compute_assignee_counts():
    counts = compute_assignee_counts(SAMPLE_TASKS)
    assert counts == {"builder": 3, "reviewer": 1, "human": 1}


def test_compute_avg_cycle_time_populated():
    # TASK-002: first entry 10:00, reached human_review at 15:00 = 5 hours = 18000s
    # TASK-003: first entry 10:00, reached human_review at 14:00 = 4 hours = 14400s
    # Average = (18000 + 14400) / 2 = 16200s = 4.5 hours
    avg = compute_avg_cycle_time(SAMPLE_TASKS, until_stage="human_review")
    assert avg == pytest.approx(16200.0)


def test_compute_avg_cycle_time_empty_vault():
    assert compute_avg_cycle_time([], until_stage="human_review") is None


def test_compute_avg_cycle_time_no_history():
    # TASK-004 has no history, TASK-005 never reached human_review
    tasks = [SAMPLE_TASKS[3], SAMPLE_TASKS[4]]
    assert compute_avg_cycle_time(tasks, until_stage="human_review") is None


def test_compute_avg_cycle_time_until_done():
    # TASK-003 reached done at 15:00, first entry 10:00 = 5 hours = 18000s
    avg = compute_avg_cycle_time(SAMPLE_TASKS, until_stage="done")
    assert avg == pytest.approx(18000.0)


def test_compute_stats():
    stats = compute_stats(SAMPLE_TASKS, until_stage="human_review")
    assert isinstance(stats, BoardStats)
    assert stats.stage_counts["spec"] == 1
    assert stats.assignee_counts["builder"] == 3
    assert stats.avg_cycle_time_seconds == pytest.approx(16200.0)


def test_format_table():
    stats = compute_stats(SAMPLE_TASKS, until_stage="human_review")
    table = format_table(stats)
    assert "Tasks per stage:" in table
    assert "Tasks per agent:" in table
    assert "Average cycle time" in table
    assert "spec" in table
    assert "builder" in table
    assert "4.50 hours" in table


def test_format_json():
    stats = compute_stats(SAMPLE_TASKS, until_stage="human_review")
    json_str = format_json(stats)
    data = json.loads(json_str)
    assert data["tasks_per_stage"]["spec"] == 1
    assert data["tasks_per_agent"]["builder"] == 3
    assert data["average_cycle_time_seconds"] == pytest.approx(16200.0)


def test_format_table_empty():
    """Test table formatting with empty stats."""
    from boardtools.vault import STAGES

    empty_stats = BoardStats(
        stage_counts={s: 0 for s in STAGES},
        assignee_counts={"builder": 0, "reviewer": 0, "human": 0},
        avg_cycle_time_seconds=None,
    )
    table = format_table(empty_stats)
    assert "N/A (no completed tasks)" in table


def test_load_tasks_integration(make_vault):
    """Integration test using the vault fixture."""
    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder",
         "history": ["2026-12-09T10:00:00 | new → spec | human"]},
        {"id": "TASK-002", "title": "B", "status": "review", "assignee": "reviewer",
         "history": [
             "2026-12-09T10:00:00 | new → spec | human",
             "2026-12-09T15:00:00 | review → human_review | reviewer",
         ]},
    ])
    tasks = load_tasks(vault)
    stats = compute_stats(tasks, until_stage="human_review")
    assert stats.stage_counts["spec"] == 1
    assert stats.stage_counts["review"] == 1
    assert stats.avg_cycle_time_seconds == pytest.approx(18000.0)  # 5 hours


def test_board_stats_command(make_vault, capsys):
    """Test the CLI board-stats command."""
    from boardtools.cli import main

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    assert main(["board-stats", "--vault", str(vault)]) == 0
    out = capsys.readouterr().out
    assert "Tasks per stage:" in out
    assert "spec" in out


def test_board_stats_command_json(make_vault, capsys):
    """Test the CLI board-stats command with --json."""
    from boardtools.cli import main

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    assert main(["board-stats", "--vault", str(vault), "--json"]) == 0
    out = capsys.readouterr().out
    data = json.loads(out)
    assert "tasks_per_stage" in data
    assert "tasks_per_agent" in data
    assert "average_cycle_time_seconds" in data


def test_board_stats_empty_vault(tmp_path, capsys):
    """Test board-stats on an empty vault."""
    from boardtools.cli import main

    assert main(["board-stats", "--vault", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Tasks per stage:" in out
    assert "N/A (no completed tasks)" in out
