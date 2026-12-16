"""Person: base class for anything with a name and an optional email."""

from __future__ import annotations

from typing import Optional

from utils.validators import require_non_empty, validate_email


class Person:
    """A named individual. ``User`` extends this (inheritance: Person -> User)."""

    def __init__(self, name: str, email: Optional[str] = None) -> None:
        # Assigning through the properties below runs the validation.
        self.name = name
        self.email = email

    @property
    def name(self) -> str:
        """The person's name (required, whitespace is trimmed)."""
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._name = require_non_empty(value, "name")

    @property
    def email(self) -> Optional[str]:
        """The person's email address, or ``None`` if not set."""
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        self._email = validate_email(value)

    def __str__(self) -> str:
        """Human-friendly form: ``Name <email>`` or just ``Name``."""
        return f"{self.name} <{self.email}>" if self.email else self.name

    def __repr__(self) -> str:
        """Unambiguous form for debugging."""
        return f"{type(self).__name__}(name={self.name!r}, email={self.email!r})"
