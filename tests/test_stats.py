"""Tests for board-stats command and stats module."""

from boardtools.cli import main
from boardtools.stats import (
    average_cycle_time,
    compute_stats,
    format_stats_json,
    format_stats_text,
    tasks_per_agent,
    tasks_per_stage,
)


def test_tasks_per_stage_includes_all_stages(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
        {"id": "TASK-002", "title": "B", "status": "review", "assignee": "reviewer"},
        {"id": "TASK-003", "title": "C", "status": "done", "assignee": "human"},
    ])
    tasks = load_tasks(vault)
    counts = tasks_per_stage(tasks)

    # All stages present
    for stage in ["spec", "planning", "questions", "building", "review", "human_review", "done"]:
        assert stage in counts
    assert counts["spec"] == 1
    assert counts["review"] == 1
    assert counts["done"] == 1
    assert counts["planning"] == 0


def test_tasks_per_agent(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
        {"id": "TASK-002", "title": "B", "status": "review", "assignee": "reviewer"},
        {"id": "TASK-003", "title": "C", "status": "done", "assignee": "human"},
        {"id": "TASK-004", "title": "D", "status": "spec", "assignee": "builder"},
    ])
    tasks = load_tasks(vault)
    counts = tasks_per_agent(tasks)

    assert counts["builder"] == 2
    assert counts["reviewer"] == 1
    assert counts["human"] == 1


def test_average_cycle_time_to_human_review(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "human_review",
            "assignee": "builder",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T10:30:00 | spec → planning | builder",
                "2026-12-09T11:00:00 | planning → human_review | builder",
            ],
        },
        {
            "id": "TASK-002",
            "title": "B",
            "status": "human_review",
            "assignee": "builder",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T12:00:00 | spec → human_review | builder",
            ],
        },
    ])
    tasks = load_tasks(vault)
    avg = average_cycle_time(tasks, "human_review")

    # Task 1: 60 min, Task 2: 120 min → avg = 90
    assert avg == 90.0


def test_average_cycle_time_excludes_tasks_without_history(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "human_review",
            "assignee": "builder",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T11:00:00 | spec → human_review | builder",
            ],
        },
        {
            "id": "TASK-002",
            "title": "B",
            "status": "human_review",
            "assignee": "builder",
            "history": [],  # No history
        },
    ])
    tasks = load_tasks(vault)
    avg = average_cycle_time(tasks, "human_review")

    # Only TASK-001 counts: 60 min
    assert avg == 60.0


def test_average_cycle_time_excludes_tasks_never_reaching_target(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "human_review",
            "assignee": "builder",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T11:00:00 | spec → human_review | builder",
            ],
        },
        {
            "id": "TASK-002",
            "title": "B",
            "status": "review",  # Never reaches human_review
            "assignee": "reviewer",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T10:30:00 | spec → review | reviewer",
            ],
        },
    ])
    tasks = load_tasks(vault)
    avg = average_cycle_time(tasks, "human_review")

    # Only TASK-001 counts: 60 min
    assert avg == 60.0


def test_average_cycle_time_none_when_no_tasks_reach_target(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "review",
            "assignee": "reviewer",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
            ],
        },
    ])
    tasks = load_tasks(vault)
    avg = average_cycle_time(tasks, "human_review")

    assert avg is None


def test_compute_stats_empty_vault(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([])
    tasks = load_tasks(vault)
    stats = compute_stats(tasks)

    assert all(v == 0 for v in stats.tasks_per_stage.values())
    assert stats.tasks_per_agent == {}
    assert stats.average_cycle_minutes is None


def test_compute_stats_full(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "human_review",
            "assignee": "builder",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T11:00:00 | spec → human_review | builder",
            ],
        },
        {
            "id": "TASK-002",
            "title": "B",
            "status": "review",
            "assignee": "reviewer",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
            ],
        },
    ])
    tasks = load_tasks(vault)
    stats = compute_stats(tasks)

    assert stats.tasks_per_stage["spec"] == 0
    assert stats.tasks_per_stage["human_review"] == 1
    assert stats.tasks_per_stage["review"] == 1
    assert stats.tasks_per_agent["builder"] == 1
    assert stats.tasks_per_agent["reviewer"] == 1
    assert stats.average_cycle_minutes == 60.0


def test_format_stats_text(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    tasks = load_tasks(vault)
    stats = compute_stats(tasks)
    text = format_stats_text(stats)

    assert "Tasks per stage:" in text
    assert "spec" in text
    assert "Tasks per agent:" in text
    assert "builder" in text
    assert "Average cycle time" in text


def test_format_stats_json(make_vault):
    from boardtools.vault import load_tasks

    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    tasks = load_tasks(vault)
    stats = compute_stats(tasks)
    json_str = format_stats_json(stats)

    import json
    data = json.loads(json_str)
    assert "tasks_per_stage" in data
    assert "tasks_per_agent" in data
    assert "average_cycle_minutes" in data
    assert data["average_cycle_minutes"] is None


def test_board_stats_command_text_output(make_vault, capsys):
    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
        {"id": "TASK-002", "title": "B", "status": "review", "assignee": "reviewer"},
    ])
    assert main(["board-stats", "--vault", str(vault)]) == 0
    out = capsys.readouterr().out
    assert "Tasks per stage:" in out
    assert "Tasks per agent:" in out
    assert "Average cycle time" in out


def test_board_stats_command_json_output(make_vault, capsys):
    vault = make_vault([
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    assert main(["board-stats", "--vault", str(vault), "--json"]) == 0
    out = capsys.readouterr().out
    import json
    data = json.loads(out)
    assert "tasks_per_stage" in data
    assert "tasks_per_agent" in data


def test_board_stats_command_empty_vault(tmp_path, capsys):
    assert main(["board-stats", "--vault", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Tasks per stage:" in out
    assert "Average cycle time" in out


def test_board_stats_cycle_until_done(make_vault, capsys):
    vault = make_vault([
        {
            "id": "TASK-001",
            "title": "A",
            "status": "done",
            "assignee": "human",
            "history": [
                "2026-12-09T10:00:00 | new → spec | human",
                "2026-12-09T11:00:00 | spec → human_review | builder",
                "2026-12-09T12:00:00 | human_review → done | human",
            ],
        },
    ])
    assert main(["board-stats", "--vault", str(vault), "--cycle-until", "done"]) == 0
    out = capsys.readouterr().out
    assert "120.0 min" in out or "120 min" in out

