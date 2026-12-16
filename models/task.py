"""Task model: belongs to a Project and may be assigned to a User."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from models.base import Identifiable
from models.user import User
from utils.errors import InvalidInputError
from utils.validators import require_non_empty

if TYPE_CHECKING:  # avoid a runtime import cycle
    from models.project import Project


class Task(Identifiable):
    """A unit of work with a title, a status and an optional assignee."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    VALID_STATUSES = (TODO, IN_PROGRESS, DONE)

    def __init__(
        self,
        title: str,
        status: str = TODO,
        assigned_to: Optional[User] = None,
        task_id: Optional[int] = None,
    ) -> None:
        self.title = title
        self.status = status
        self.assigned_to = assigned_to
        self._project: Optional["Project"] = None
        self._id = self._claim_id(task_id)  # claimed last: failed validation burns no id

    # ------------------------------------------------------------ properties
    @property
    def title(self) -> str:
        """Task title (required)."""
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._title = require_non_empty(value, "title")

    @staticmethod
    def normalize_status(value: Any) -> str:
        """Return a canonical status (``todo``/``in_progress``/``done``) or raise.

        Lenient about case and separators, so ``"In-Progress"`` works.
        """
        if isinstance(value, str):
            cleaned = value.strip().lower().replace("-", "_").replace(" ", "_")
            if cleaned in Task.VALID_STATUSES:
                return cleaned
        raise InvalidInputError(
            f"Invalid status {value!r}. Choose one of: {', '.join(Task.VALID_STATUSES)}"
        )

    @property
    def status(self) -> str:
        """Current status; always one of ``VALID_STATUSES``."""
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = self.normalize_status(value)

    @property
    def assigned_to(self) -> Optional[User]:
        """The assigned ``User`` or ``None``."""
        return self._assigned_to

    @assigned_to.setter
    def assigned_to(self, user: Optional[User]) -> None:
        if user is not None and not isinstance(user, User):
            raise InvalidInputError("assigned_to must be a User or None")
        self._assigned_to = user

    @property
    def project(self) -> Optional["Project"]:
        """The owning project (set by ``Project.add_task``)."""
        return self._project

    @project.setter
    def project(self, project: Optional["Project"]) -> None:
        self._project = project

    @property
    def is_done(self) -> bool:
        """True when the status is ``done``."""
        return self._status == self.DONE

    # ------------------------------------------------------------ behaviour
    def complete(self) -> None:
        """Mark the task as done."""
        self.status = self.DONE

    # ------------------------------------------------------------ class methods
    @classmethod
    def find_by_id(cls, tasks: Iterable["Task"], task_id: int) -> Optional["Task"]:
        """Return the task with ``task_id`` from ``tasks``, or ``None``."""
        return next((t for t in tasks if t.id == task_id), None)

    @classmethod
    def filter_by(
        cls,
        tasks: Iterable["Task"],
        status: Optional[str] = None,
        assigned_to: Optional[User] = None,
    ) -> List["Task"]:
        """Return the tasks matching the given status and/or assignee."""
        wanted = cls.normalize_status(status) if status is not None else None
        return [
            t
            for t in tasks
            if (wanted is None or t.status == wanted)
            and (assigned_to is None or t.assigned_to is assigned_to)
        ]

    @classmethod
    def from_dict(cls, data: Dict[str, Any], assignee: Optional[User] = None) -> "Task":
        """Build a Task from its JSON dictionary.

        The caller resolves ``assigned_to`` (an id in the file) into a ``User``
        and links the task to its project.
        """
        return cls(
            title=data["title"],
            status=data.get("status", cls.TODO),
            assigned_to=assignee,
            task_id=data["id"],
        )

    # ------------------------------------------------------------ serialisation
    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dictionary (``project_id``/``assigned_to`` are foreign keys)."""
        return {
            "id": self.id,
            "project_id": self._project.id if self._project else None,
            "title": self.title,
            "status": self.status,
            "assigned_to": self._assigned_to.id if self._assigned_to else None,
        }

    def __str__(self) -> str:
        """e.g. ``Task #3: 'Implement add-task' [todo]`` (plus ``, assigned to Alex`` if set)."""
        text = f"Task #{self.id}: '{self.title}' [{self.status}]"
        if self._assigned_to:
            text += f", assigned to {self._assigned_to.name}"
        return text

    def __repr__(self) -> str:
        return f"Task(id={self.id}, title={self.title!r}, status={self.status!r})"
