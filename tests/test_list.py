from boardtools.cli import main
from boardtools.vault import load_tasks


def test_load_tasks_sorted_and_parsed(make_vault):
    vault = make_vault([
        {"id": "TASK-002", "title": "B", "status": "review", "assignee": "reviewer",
         "history": ["2026-12-09T10:00:00 | new → spec | human"]},
        {"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"},
    ])
    tasks = load_tasks(vault)
    assert [t.id for t in tasks] == ["TASK-001", "TASK-002"]
    assert tasks[1].transitions()[0][1:] == ("new", "spec", "human")


def test_list_command(make_vault, capsys):
    vault = make_vault([{"id": "TASK-001", "title": "A", "status": "spec", "assignee": "builder"}])
    assert main(["list", "--vault", str(vault)]) == 0
    assert "TASK-001" in capsys.readouterr().out


def test_list_empty_vault(tmp_path, capsys):
    assert main(["list", "--vault", str(tmp_path)]) == 0
    assert "No tasks" in capsys.readouterr().out
