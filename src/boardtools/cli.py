"""Command line interface: `python -m boardtools <command> --vault PATH`."""
from __future__ import annotations

import argparse
from pathlib import Path

from boardtools.vault import load_tasks
from boardtools.stats import compute_stats, format_stats_json, format_stats_text


def cmd_list(vault: Path) -> int:
    tasks = load_tasks(vault)
    if not tasks:
        print("No tasks found.")
        return 0
    for task in tasks:
        print(f"{task.id:<10} {task.status:<13} {task.assignee:<9} {task.title}")
    return 0


def cmd_stats(vault: Path, as_json: bool = False, cycle_until: str = "human_review") -> int:
    tasks = load_tasks(vault)
    stats = compute_stats(tasks, cycle_until=cycle_until)  # type: ignore[arg-type]
    if as_json:
        print(format_stats_json(stats))
    else:
        print(format_stats_text(stats))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boardtools", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="one line per task")
    p_list.add_argument("--vault", type=Path, default=Path("vault"))

    p_stats = sub.add_parser("board-stats", help="show board statistics")
    p_stats.add_argument("--vault", type=Path, default=Path("vault"))
    p_stats.add_argument("--json", action="store_true", help="output as JSON")
    p_stats.add_argument(
        "--cycle-until",
        choices=["human_review", "done"],
        default="human_review",
        help="stage to measure cycle time until (default: human_review)",
    )

    args = parser.parse_args(argv)

    if args.command == "list":
        return cmd_list(args.vault)
    if args.command == "board-stats":
        return cmd_stats(args.vault, as_json=args.json, cycle_until=args.cycle_until)
    return 1
