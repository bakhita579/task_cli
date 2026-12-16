from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

from utils import display
from utils.errors import TaskManagerError
from utils.manager import TaskManager
from utils.parser import build_parser

logger = logging.getLogger(__name__)

DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "data" / "data.json"


# ====================================================================== handlers
# Each handler receives the TaskManager and the parsed argparse namespace.
def cmd_add_user(manager: TaskManager, args: argparse.Namespace) -> None:
    """add-user: create a user."""
    user = manager.add_user(args.name, args.email)
    display.print_success(f"Added {user}")


def cmd_list_users(manager: TaskManager, args: argparse.Namespace) -> None:
    """list-users: show every user."""
    display.print_users(manager.users)


def cmd_show_user(manager: TaskManager, args: argparse.Namespace) -> None:
    """show-user: show one user and their projects."""
    display.print_user_detail(manager.get_user(args.name))


def cmd_update_user(manager: TaskManager, args: argparse.Namespace) -> None:
    """update-user: rename a user and/or change their email."""
    user = manager.update_user(args.name, new_name=args.new_name, email=args.email)
    display.print_success(f"Updated {user}")


def cmd_add_project(manager: TaskManager, args: argparse.Namespace) -> None:
    """add-project: create a project for a user."""
    project = manager.add_project(args.user, args.title, args.description, args.due_date)
    display.print_success(f"Added {project}")


def cmd_list_projects(manager: TaskManager, args: argparse.Namespace) -> None:
    """list-projects: show all projects, or one user's."""
    title = f"Projects owned by {args.user}" if args.user else "Projects"
    display.print_projects(manager.list_projects(args.user), title=title)


def cmd_show_project(manager: TaskManager, args: argparse.Namespace) -> None:
    """show-project: show one project and its tasks."""
    display.print_project_detail(manager.get_project(args.title))


def cmd_update_project(manager: TaskManager, args: argparse.Namespace) -> None:
    """update-project: change title, description and/or due date."""
    project = manager.update_project(
        args.title,
        new_title=args.new_title,
        description=args.description,
        due_date=args.due_date,
    )
    display.print_success(f"Updated {project}")


def cmd_add_task(manager: TaskManager, args: argparse.Namespace) -> None:
    """add-task: create a task in a project."""
    task = manager.add_task(args.project, args.title, assigned_to=args.assigned_to)
    display.print_success(f"Added {task}")


def cmd_list_tasks(manager: TaskManager, args: argparse.Namespace) -> None:
    """list-tasks: show tasks, optionally filtered."""
    tasks = manager.list_tasks(args.project, status=args.status, assigned_to=args.assigned_to)
    display.print_tasks(tasks)


def cmd_update_task(manager: TaskManager, args: argparse.Namespace) -> None:
    """update-task: change title, status and/or assignee."""
    task = manager.update_task(
        args.id,
        title=args.title,
        status=args.status,
        assigned_to=args.assigned_to,
        unassign=args.unassign,
    )
    display.print_success(f"Updated {task}")


def cmd_complete_task(manager: TaskManager, args: argparse.Namespace) -> None:
    """complete-task: mark a task as done."""
    task = manager.complete_task(args.id)
    display.print_success(f"Completed {task}")


COMMANDS: Dict[str, Callable[[TaskManager, argparse.Namespace], None]] = {
    "add-user": cmd_add_user,
    "list-users": cmd_list_users,
    "show-user": cmd_show_user,
    "update-user": cmd_update_user,
    "add-project": cmd_add_project,
    "list-projects": cmd_list_projects,
    "show-project": cmd_show_project,
    "update-project": cmd_update_project,
    "add-task": cmd_add_task,
    "list-tasks": cmd_list_tasks,
    "update-task": cmd_update_task,
    "complete-task": cmd_complete_task,
}


# ====================================================================== plumbing
def configure_logging(verbose: bool) -> None:
    """Send logs to stderr: DEBUG with ``--verbose``, otherwise only warnings."""
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(format="%(levelname)s %(name)s: %(message)s")
    root.setLevel(logging.DEBUG if verbose else logging.WARNING)


def main(argv: Optional[List[str]] = None) -> int:
    """Run the CLI and return the process exit code.

    Args:
        argv: Argument list (without the program name). Defaults to ``sys.argv[1:]``.

    Returns:
        0 on success, 1 for an expected error (bad input, not found, bad data
        file), 2 for an unexpected error. argparse exits with 2 on usage errors.
    """
    args = build_parser().parse_args(argv)
    configure_logging(args.verbose)
    data_file = Path(args.data_file) if args.data_file else DEFAULT_DATA_FILE
    logger.debug("Command %r using data file %s", args.command, data_file)

    try:
        manager = TaskManager(data_file)
        COMMANDS[args.command](manager, args)
    except TaskManagerError as exc:
        display.print_error(str(exc))
        return 1
    except Exception as exc:  # last-resort safety net; traceback shown with --verbose
        logger.debug("Unhandled exception", exc_info=True)
        display.print_error(f"Unexpected error: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
