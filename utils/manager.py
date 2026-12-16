"""TaskManager: the application service that ties models and storage together.

The CLI never touches the JSON file or the model constructors directly; it
asks the manager to do things. The manager enforces the business rules
(uniqueness, existence of referenced objects) and saves after every change.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Union

from models import Project, Task, User
from utils.errors import (
    DuplicateError,
    InvalidInputError,
    NotFoundError,
    StorageError,
)
from utils.storage import load_json, save_json
from utils.validators import normalize_key, parse_date, require_non_empty, validate_email

logger = logging.getLogger(__name__)


def _index_by_id(items: Iterable[Any], label: str) -> Dict[int, Any]:
    """Map id -> object, raising ``ValueError`` if two objects share an id."""
    index: Dict[int, Any] = {}
    for item in items:
        if item.id in index:
            raise ValueError(f"duplicate {label} id {item.id}")
        index[item.id] = item
    return index


class TaskManager:
    """Loads, queries, mutates and saves users, projects and tasks."""

    def __init__(self, data_file: Union[str, Path]) -> None:
        """Create a manager backed by ``data_file`` and load its contents."""
        self.data_file = Path(data_file)
        self.users: List[User] = []
        self.load()

    # ================================================================ persistence
    def load(self) -> None:
        """Read the JSON file and rebuild the object graph.

        Raises:
            StorageError: if the file is unreadable, invalid JSON, or its
                contents are structurally wrong (missing keys, dangling ids...).
        """
        raw = load_json(self.data_file)
        try:
            self.users = self._build_objects(raw)
        except (KeyError, TypeError, ValueError, InvalidInputError) as exc:
            raise StorageError(
                f"Data file {self.data_file} is malformed ({type(exc).__name__}: {exc})"
            ) from exc
        logger.debug(
            "Loaded %d users, %d projects, %d tasks",
            len(self.users), len(self.projects), len(self.tasks),
        )

    @staticmethod
    def _build_objects(raw: Dict[str, Any]) -> List[User]:
        """Turn the flat JSON lists into linked User/Project/Task objects."""
        users = [User.from_dict(d) for d in raw["users"]]
        users_by_id = _index_by_id(users, "user")

        projects: List[Project] = []
        for data in raw["projects"]:
            owner = users_by_id.get(data["user_id"])
            if owner is None:
                raise ValueError(f"project {data['id']} references unknown user id {data['user_id']}")
            project = Project.from_dict(data)
            owner.add_project(project)
            projects.append(project)
        projects_by_id = _index_by_id(projects, "project")

        tasks: List[Task] = []
        for data in raw["tasks"]:
            project = projects_by_id.get(data["project_id"])
            if project is None:
                raise ValueError(f"task {data['id']} references unknown project id {data['project_id']}")
            assignee = None
            if data.get("assigned_to") is not None:
                assignee = users_by_id.get(data["assigned_to"])
                if assignee is None:
                    raise ValueError(f"task {data['id']} is assigned to unknown user id {data['assigned_to']}")
            task = Task.from_dict(data, assignee=assignee)
            project.add_task(task)
            tasks.append(task)
        _index_by_id(tasks, "task")
        return users

    def to_dict(self) -> Dict[str, List[Dict[str, Any]]]:
        """Serialise everything into the flat structure stored on disk."""
        return {
            "users": [u.to_dict() for u in self.users],
            "projects": [p.to_dict() for p in self.projects],
            "tasks": [t.to_dict() for t in self.tasks],
        }

    def save(self) -> None:
        """Write the current state to disk."""
        save_json(self.data_file, self.to_dict())

    # ================================================================ lookups
    @property
    def projects(self) -> List[Project]:
        """Every project across all users."""
        return [p for u in self.users for p in u.projects]

    @property
    def tasks(self) -> List[Task]:
        """Every task across all projects."""
        return [t for p in self.projects for t in p.tasks]

    def get_user(self, name: str) -> User:
        """Return the user called ``name`` or raise ``NotFoundError``."""
        user = User.find_by_name(self.users, name)
        if user is None:
            raise NotFoundError(f"User '{name}' not found")
        return user

    def get_project(self, title: str) -> Project:
        """Return the project titled ``title`` or raise ``NotFoundError``."""
        project = Project.find_by_title(self.projects, title)
        if project is None:
            raise NotFoundError(f"Project '{title}' not found")
        return project

    def get_task(self, task_id: int) -> Task:
        """Return the task with ``task_id`` or raise ``NotFoundError``."""
        task = Task.find_by_id(self.tasks, task_id)
        if task is None:
            raise NotFoundError(f"Task #{task_id} not found")
        return task

    # ================================================================ users
    def _assert_user_unique(
        self, name: Optional[str], email: Optional[str], exclude: Optional[User] = None
    ) -> None:
        """Raise ``DuplicateError`` if another user already has this name or email."""
        for user in self.users:
            if user is exclude:
                continue
            if name and normalize_key(user.name) == normalize_key(name):
                raise DuplicateError(f"A user named '{user.name}' already exists")
            if email and user.email and user.email.casefold() == email.casefold():
                raise DuplicateError(f"Email '{email}' is already used by user '{user.name}'")

    def add_user(self, name: str, email: Optional[str] = None) -> User:
        """Create and save a new user."""
        clean_name = require_non_empty(name, "name")
        clean_email = validate_email(email)
        self._assert_user_unique(clean_name, clean_email)
        user = User(clean_name, clean_email)
        self.users.append(user)
        self.save()
        logger.debug("Added %r", user)
        return user

    def update_user(
        self, name: str, new_name: Optional[str] = None, email: Optional[str] = None
    ) -> User:
        """Rename a user and/or change their email (an empty email clears it)."""
        user = self.get_user(name)
        if new_name is None and email is None:
            raise InvalidInputError("Nothing to update: provide at least one field to change")
        clean_name = require_non_empty(new_name, "name") if new_name is not None else None
        clean_email = validate_email(email) if email is not None else None
        self._assert_user_unique(clean_name, clean_email, exclude=user)
        if clean_name is not None:
            user.name = clean_name
        if email is not None:
            user.email = clean_email
        self.save()
        logger.debug("Updated %r", user)
        return user

    # ================================================================ projects
    def add_project(
        self,
        user_name: str,
        title: str,
        description: Optional[str] = "",
        due_date: Optional[str] = None,
    ) -> Project:
        """Create a project owned by ``user_name``. Titles are unique across all users."""
        owner = self.get_user(user_name)
        clean_title = require_non_empty(title, "title")
        if Project.find_by_title(self.projects, clean_title) is not None:
            raise DuplicateError(f"A project titled '{clean_title}' already exists")
        project = Project(clean_title, description, due_date)
        owner.add_project(project)
        self.save()
        logger.debug("Added %r for %r", project, owner)
        return project

    def update_project(
        self,
        title: str,
        new_title: Optional[str] = None,
        description: Optional[str] = None,
        due_date: Optional[str] = None,
    ) -> Project:
        """Change a project's title, description and/or due date (blank clears the date)."""
        project = self.get_project(title)
        if new_title is None and description is None and due_date is None:
            raise InvalidInputError("Nothing to update: provide at least one field to change")

        clean_title = None
        if new_title is not None:
            clean_title = require_non_empty(new_title, "title")
            existing = Project.find_by_title(self.projects, clean_title)
            if existing is not None and existing is not project:
                raise DuplicateError(f"A project titled '{clean_title}' already exists")
        parsed_due = parse_date(due_date) if due_date is not None else None  # validate up front

        if clean_title is not None:
            project.title = clean_title
        if description is not None:
            project.description = description
        if due_date is not None:
            project.due_date = parsed_due
        self.save()
        logger.debug("Updated %r", project)
        return project

    def list_projects(self, user_name: Optional[str] = None) -> List[Project]:
        """All projects, or only those owned by ``user_name``."""
        if user_name is not None:
            return self.get_user(user_name).projects
        return self.projects

    # ================================================================ tasks
    def add_task(
        self, project_title: str, title: str, assigned_to: Optional[str] = None
    ) -> Task:
        """Create a task in ``project_title``, optionally assigned to a user."""
        project = self.get_project(project_title)
        assignee = self.get_user(assigned_to) if assigned_to is not None else None
        task = Task(title, assigned_to=assignee)
        project.add_task(task)
        self.save()
        logger.debug("Added %r to %r", task, project)
        return task

    def update_task(
        self,
        task_id: int,
        title: Optional[str] = None,
        status: Optional[str] = None,
        assigned_to: Optional[str] = None,
        unassign: bool = False,
    ) -> Task:
        """Change a task's title, status and/or assignee."""
        task = self.get_task(task_id)
        if assigned_to is not None and unassign:
            raise InvalidInputError("Choose either an assignee or 'unassign', not both")
        if title is None and status is None and assigned_to is None and not unassign:
            raise InvalidInputError("Nothing to update: provide at least one field to change")

        clean_title = require_non_empty(title, "title") if title is not None else None
        new_status = Task.normalize_status(status) if status is not None else None
        assignee = self.get_user(assigned_to) if assigned_to is not None else None

        if clean_title is not None:
            task.title = clean_title
        if new_status is not None:
            task.status = new_status
        if assignee is not None:
            task.assigned_to = assignee
        elif unassign:
            task.assigned_to = None
        self.save()
        logger.debug("Updated %r", task)
        return task

    def complete_task(self, task_id: int) -> Task:
        """Mark a task as done (safe to repeat)."""
        task = self.get_task(task_id)
        task.complete()
        self.save()
        logger.debug("Completed %r", task)
        return task

    def list_tasks(
        self,
        project_title: Optional[str] = None,
        status: Optional[str] = None,
        assigned_to: Optional[str] = None,
    ) -> List[Task]:
        """Tasks, optionally filtered by project, status and/or assignee."""
        tasks = self.get_project(project_title).tasks if project_title is not None else self.tasks
        assignee = self.get_user(assigned_to) if assigned_to is not None else None
        return Task.filter_by(tasks, status=status, assigned_to=assignee)
