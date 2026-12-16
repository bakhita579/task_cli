"""Project model: owned by a User, contains Tasks."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from models.base import Identifiable
from utils.errors import InvalidInputError
from utils.validators import normalize_key, parse_date, require_non_empty

if TYPE_CHECKING:  # avoid a runtime import cycle
    from models.task import Task
    from models.user import User


class Project(Identifiable):
    """A piece of work with a title, optional description/due date, and tasks."""

    def __init__(
        self,
        title: str,
        description: Optional[str] = "",
        due_date: Any = None,
        project_id: Optional[int] = None,
    ) -> None:
        self.title = title
        self.description = description
        self.due_date = due_date
        self._owner: Optional["User"] = None
        self._tasks: List["Task"] = []
        self._id = self._claim_id(project_id)  # claimed last: failed validation burns no id

    # ------------------------------------------------------------ properties
    @property
    def title(self) -> str:
        """Project title (required)."""
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = require_non_empty(value, "title")

    @property
    def description(self) -> str:
        """Free-text description (may be empty)."""
        return self._description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        if value is None:
            value = ""
        if not isinstance(value, str):
            raise InvalidInputError("description must be a string")
        self._description = value.strip()

    @property
    def due_date(self) -> Optional[date]:
        """Due date as a ``date`` or ``None``. Setter accepts ``YYYY-MM-DD`` text."""
        return self._due_date

    @due_date.setter
    def due_date(self, value: Any) -> None:
        self._due_date = parse_date(value)

    @property
    def owner(self) -> Optional["User"]:
        """The owning user (set by ``User.add_project``)."""
        return self._owner

    @owner.setter
    def owner(self, user: Optional["User"]) -> None:
        self._owner = user

    # ------------------------------------------------------------ relationships
    @property
    def tasks(self) -> List["Task"]:
        """A *copy* of this project's tasks (mutate via ``add_task``)."""
        return list(self._tasks)

    def add_task(self, task: "Task") -> None:
        """Attach ``task`` to this project and set the back-reference.

        Raises:
            InvalidInputError: if the task already belongs to another project.
        """
        if task in self._tasks:
            return
        if task.project is not None and task.project is not self:
            raise InvalidInputError(
                f"Task #{task.id} already belongs to project '{task.project.title}'"
            )
        self._tasks.append(task)
        task.project = self

    # ------------------------------------------------------------ derived info
    @property
    def completed_tasks(self) -> int:
        """Number of tasks whose status is ``done``."""
        return sum(1 for task in self._tasks if task.is_done)

    @property
    def progress(self) -> str:
        """Progress as ``done/total``, e.g. ``"2/5"``."""
        return f"{self.completed_tasks}/{len(self._tasks)}"

    @property
    def is_complete(self) -> bool:
        """True when the project has tasks and all of them are done."""
        return bool(self._tasks) and self.completed_tasks == len(self._tasks)

    def is_overdue(self) -> bool:
        """True when the due date has passed and the project is not complete."""
        return self._due_date is not None and self._due_date < date.today() and not self.is_complete

    # ------------------------------------------------------------ class methods
    @classmethod
    def find_by_title(cls, projects: Iterable["Project"], title: str) -> Optional["Project"]:
        """Return the project called ``title`` (case-insensitive) from ``projects``, or ``None``."""
        key = normalize_key(title)
        return next((p for p in projects if normalize_key(p.title) == key), None)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Project":
        """Build a Project from its JSON dictionary (the owner is linked by the caller)."""
        return cls(
            title=data["title"],
            description=data.get("description"),
            due_date=data.get("due_date"),
            project_id=data["id"],
        )

    # ------------------------------------------------------------ serialisation
    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dictionary (``user_id`` is the foreign key)."""
        return {
            "id": self.id,
            "user_id": self._owner.id if self._owner else None,
            "title": self.title,
            "description": self.description,
            "due_date": self._due_date.isoformat() if self._due_date else None,
        }

    def __str__(self) -> str:
        """e.g. ``Project #1: 'CLI Tool' (owner: Alex)``."""
        owner = self._owner.name if self._owner else "no owner"
        return f"Project #{self.id}: '{self.title}' (owner: {owner})"

    def __repr__(self) -> str:
        return f"Project(id={self.id}, title={self.title!r}, tasks={len(self._tasks)})"
