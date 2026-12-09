import pytest


@pytest.fixture
def make_vault(tmp_path):
    """make_vault([{"id": "TASK-001", "status": "review", ...}, ...]) → path to a fake vault."""
    import yaml

    def _make(tasks):
        (tmp_path / "tasks").mkdir(exist_ok=True)
        for meta in tasks:
            front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True)
            (tmp_path / "tasks" / f"{meta['id']}.md").write_text(f"---\n{front}---\n\n# body\n")
        return tmp_path

    return _make
