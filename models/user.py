"""User model: a Person with an id and a collection of Projects."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional

from models.base import Identifiable
from models.person import Person
from utils.errors import InvalidInputError
from utils.validators import normalize_key

if TYPE_CHECKING:  # avoid a runtime import cycle
    from models.project import Project


class User(Person, Identifiable):
    """A user who owns zero or more projects (one-to-many: User -> Projects)."""

    def __init__(
        self, name: str, email: Optional[str] = None, user_id: Optional[int] = None
    ) -> None:
        super().__init__(name, email)  # validate first so a bad call burns no id
        self._id = self._claim_id(user_id)
        self._projects: List["Project"] = []

    # ------------------------------------------------------------ relationships
    @property
    def projects(self) -> List["Project"]:
        """A *copy* of this user's projects (mutate via ``add_project``)."""
        return list(self._projects)

    def add_project(self, project: "Project") -> None:
        """Attach ``project`` to this user and set the back-reference.

        Raises:
            InvalidInputError: if the project already belongs to another user.
        """
        if project in self._projects:
            return
        if project.owner is not None and project.owner is not self:
            raise InvalidInputError(
                f"Project '{project.title}' already belongs to '{project.owner.name}'"
            )
        self._projects.append(project)
        project.owner = self

    # ------------------------------------------------------------ class methods
    @classmethod
    def find_by_name(cls, users: Iterable["User"], name: str) -> Optional["User"]:
        """Return the user called ``name`` (case-insensitive) from ``users``, or ``None``."""
        key = normalize_key(name)
        return next((u for u in users if normalize_key(u.name) == key), None)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """Build a User from its JSON dictionary."""
        return cls(name=data["name"], email=data.get("email"), user_id=data["id"])

    # ------------------------------------------------------------ serialisation
    def to_dict(self) -> Dict[str, Any]:
        """Return a JSON-serialisable dictionary (projects are stored separately)."""
        return {"id": self.id, "name": self.name, "email": self.email}

    def __str__(self) -> str:
        """e.g. ``User #1: Alex <alex@example.com>``."""
        return f"User #{self.id}: {super().__str__()}"

    def __repr__(self) -> str:
        return f"User(id={self.id}, name={self.name!r}, email={self.email!r})"
