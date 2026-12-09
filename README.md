# agent-board-demo-target

The **sandbox repo the agents work in** for [agent-project-board](https://github.com/engineergoraya/agent-project-board).
The Builder agent opens PRs here; the Reviewer agent reviews them. Humans merge.

`boardtools` is a tiny CLI that reads an Obsidian agent-board vault (`vault/tasks/TASK-*.md`,
each with YAML frontmatter such as `status`, `assignee`, `history`).

```bash
python -m boardtools list --vault path/to/vault     # one line per task
python -m pytest -q                                  # run the tests
```

## Layout
- `src/boardtools/vault.py` — load task notes (frontmatter → `Task` objects)
- `src/boardtools/cli.py` — the command line (`list`, …)
- `tests/` — pytest tests (use `tests/conftest.py` to build a fake vault)
