"""Command-line structure, defined with argparse.

Only *describes* the CLI; ``main.py`` decides what each command does.
"""

from __future__ import annotations

import argparse

from models import Task

EXAMPLES = """\
examples:
  python main.py add-user --name "Alex" --email alex@example.com
  python main.py add-project --user "Alex" --title "CLI Tool" --due-date 2026-01-31
  python main.py add-task --project "CLI Tool" --title "Implement add-task"
  python main.py list-tasks --project "CLI Tool"
  python main.py update-task --id 1 --status in_progress --assigned-to "Alex"
  python main.py complete-task --id 1
"""


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level parser with all sub-commands attached."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Manage users, projects and tasks from the command line.",
        epilog=EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--data-file", metavar="PATH", default=None,
        help="JSON file to store data in (default: data/data.json next to main.py)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="print debug logging to stderr",
    )
    sub = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    # ------------------------------------------------------------ users
    p = sub.add_parser("add-user", help="create a user")
    p.add_argument("--name", required=True, help="unique user name")
    p.add_argument("--email", help="optional email address")

    sub.add_parser("list-users", help="list all users")

    p = sub.add_parser("show-user", help="show one user and their projects")
    p.add_argument("--name", required=True, help="user name")

    p = sub.add_parser("update-user", help="rename a user or change their email")
    p.add_argument("--name", required=True, help="current user name")
    p.add_argument("--new-name", help="new name")
    p.add_argument("--email", help="new email (use '' to clear)")

    # ------------------------------------------------------------ projects
    p = sub.add_parser("add-project", help="create a project for a user")
    p.add_argument("--user", required=True, help="name of the owning user")
    p.add_argument("--title", required=True, help="unique project title")
    p.add_argument("--description", default="", help="optional description")
    p.add_argument("--due-date", metavar="YYYY-MM-DD", help="optional due date")

    p = sub.add_parser("list-projects", help="list projects (optionally for one user)")
    p.add_argument("--user", help="only show this user's projects")

    p = sub.add_parser("show-project", help="show one project and its tasks")
    p.add_argument("--title", required=True, help="project title")

    p = sub.add_parser("update-project", help="change a project's title, description or due date")
    p.add_argument("--title", required=True, help="current project title")
    p.add_argument("--new-title", help="new title")
    p.add_argument("--description", help="new description (use '' to clear)")
    p.add_argument("--due-date", metavar="YYYY-MM-DD", help="new due date (use '' to clear)")

    # ------------------------------------------------------------ tasks
    p = sub.add_parser("add-task", help="create a task in a project")
    p.add_argument("--project", required=True, help="project title")
    p.add_argument("--title", required=True, help="task title")
    p.add_argument("--assigned-to", metavar="USER", help="optional assignee name")

    p = sub.add_parser("list-tasks", help="list tasks, optionally filtered")
    p.add_argument("--project", help="only tasks in this project")
    p.add_argument("--status", choices=Task.VALID_STATUSES, help="only tasks with this status")
    p.add_argument("--assigned-to", metavar="USER", help="only tasks assigned to this user")

    p = sub.add_parser("update-task", help="change a task's title, status or assignee")
    p.add_argument("--id", type=int, required=True, help="task id")
    p.add_argument("--title", help="new title")
    p.add_argument("--status", choices=Task.VALID_STATUSES, help="new status")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--assigned-to", metavar="USER", help="assign to this user")
    group.add_argument("--unassign", action="store_true", help="remove the assignee")

    p = sub.add_parser("complete-task", help="mark a task as done")
    p.add_argument("--id", type=int, required=True, help="task id")

    return parser
