"""Command line interface: `python -m boardtools <command> --vault PATH`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from boardtools.stats import BoardStats, compute_stats, format_json, format_table
from boardtools.vault import load_tasks


def cmd_list(vault: Path) -> int:
    tasks = load_tasks(vault)
    if not tasks:
        print("No tasks found.")
        return 0
    for task in tasks:
        print(f"{task.id:<10} {task.status:<13} {task.assignee:<9} {task.title}")
    return 0


def cmd_stats(vault: Path, json_output: bool = False) -> int:
    tasks = load_tasks(vault)
    stats: BoardStats = compute_stats(tasks, until_stage="human_review")

    if json_output:
        print(format_json(stats))
    else:
        print(format_table(stats))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boardtools", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="one line per task")
    p_list.add_argument("--vault", type=Path, default=Path("vault"))

    p_stats = sub.add_parser("board-stats", help="board statistics")
    p_stats.add_argument("--vault", type=Path, default=Path("vault"))
    p_stats.add_argument("--json", action="store_true", help="output JSON instead of table")

    args = parser.parse_args(argv)

    if args.command == "list":
        return cmd_list(args.vault)
    if args.command == "board-stats":
        return cmd_stats(args.vault, json_output=args.json)
    return 1


if __name__ == "__main__":
    sys.exit(main())
