"""Terminal output built on the ``rich`` package.

Every piece of user-supplied text is passed through ``escape`` so characters
like ``[`` are never mistaken for rich markup.
"""

from __future__ import annotations

from typing import Any, Iterable

from rich.console import Console
from rich.markup import escape
from rich.table import Table

from models import Project, Task, User

STATUS_STYLES = {Task.TODO: "yellow", Task.IN_PROGRESS: "cyan", Task.DONE: "green"}


def _console(stderr: bool = False) -> Console:
    """Create a console bound to the *current* stdout/stderr (keeps tests simple)."""
    return Console(stderr=stderr)


def _cell(value: Any) -> str:
    """Escape a value for use in a table cell; show ``-`` when empty."""
    if value is None or value == "":
        return "-"
    return escape(str(value))


def _due_cell(project: Project) -> str:
    """Format a project's due date, flagging overdue projects in red."""
    if project.due_date is None:
        return "-"
    text = project.due_date.isoformat()
    return f"[red]{text} (overdue)[/red]" if project.is_overdue() else text


# ------------------------------------------------------------------ messages
def print_success(message: str) -> None:
    """Print a green success message to stdout."""
    _console().print(f"[bold green]Success:[/bold green] {escape(message)}")


def print_info(message: str) -> None:
    """Print a neutral informational message to stdout."""
    _console().print(f"[yellow]{escape(message)}[/yellow]")


def print_error(message: str) -> None:
    """Print a red error message to stderr."""
    _console(stderr=True).print(f"[bold red]Error:[/bold red] {escape(message)}")


# ------------------------------------------------------------------ tables
def print_users(users: Iterable[User]) -> None:
    """Show users as a table (id, name, email, number of projects)."""
    users = list(users)
    if not users:
        print_info("No users found.")
        return
    table = Table(title="Users", header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Name")
    table.add_column("Email")
    table.add_column("Projects", justify="right")
    for user in users:
        table.add_row(str(user.id), _cell(user.name), _cell(user.email), str(len(user.projects)))
    _console().print(table)


def print_projects(projects: Iterable[Project], title: str = "Projects") -> None:
    """Show projects as a table (id, title, owner, due date, progress)."""
    projects = list(projects)
    if not projects:
        print_info("No projects found.")
        return
    table = Table(title=escape(title), header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Title")
    table.add_column("Owner")
    table.add_column("Due Date")
    table.add_column("Tasks Done", justify="right")
    for project in projects:
        owner = project.owner.name if project.owner else None
        table.add_row(
            str(project.id), _cell(project.title), _cell(owner), _due_cell(project), project.progress
        )
    _console().print(table)


def print_tasks(tasks: Iterable[Task], title: str = "Tasks") -> None:
    """Show tasks as a table (id, title, project, status, assignee)."""
    tasks = list(tasks)
    if not tasks:
        print_info("No tasks found.")
        return
    table = Table(title=escape(title), header_style="bold")
    table.add_column("ID", justify="right")
    table.add_column("Title")
    table.add_column("Project")
    table.add_column("Status")
    table.add_column("Assigned To")
    for task in tasks:
        project = task.project.title if task.project else None
        assignee = task.assigned_to.name if task.assigned_to else None
        style = STATUS_STYLES.get(task.status, "")
        table.add_row(
            str(task.id),
            _cell(task.title),
            _cell(project),
            f"[{style}]{task.status}[/{style}]" if style else task.status,
            _cell(assignee),
        )
    _console().print(table)


# ------------------------------------------------------------------ detail views
def print_user_detail(user: User) -> None:
    """Show one user and a table of their projects."""
    console = _console()
    console.print(f"[bold]User #{user.id}: {escape(user.name)}[/bold]")
    console.print(f"  Email: {_cell(user.email)}")
    console.print(f"  Projects: {len(user.projects)}")
    console.print()
    print_projects(user.projects, title=f"Projects owned by {user.name}")


def print_project_detail(project: Project) -> None:
    """Show one project's details and a table of its tasks."""
    console = _console()
    owner = project.owner.name if project.owner else None
    console.print(f"[bold]Project #{project.id}: {escape(project.title)}[/bold]")
    console.print(f"  Owner:       {_cell(owner)}")
    console.print(f"  Due date:    {_due_cell(project)}")
    console.print(f"  Progress:    {project.progress} tasks done")
    console.print(f"  Description: {_cell(project.description)}")
    console.print()
    print_tasks(project.tasks, title=f"Tasks in '{project.title}'")
