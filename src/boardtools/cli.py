"""Command line interface: `python -m boardtools <command> --vault PATH`."""
from __future__ import annotations

import argparse
from pathlib import Path

from boardtools.vault import load_tasks


def cmd_list(vault: Path) -> int:
    tasks = load_tasks(vault)
    if not tasks:
        print("No tasks found.")
        return 0
    for task in tasks:
        print(f"{task.id:<10} {task.status:<13} {task.assignee:<9} {task.title}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boardtools", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list", help="one line per task")
    p_list.add_argument("--vault", type=Path, default=Path("vault"))
    args = parser.parse_args(argv)

    if args.command == "list":
        return cmd_list(args.vault)
    return 1
