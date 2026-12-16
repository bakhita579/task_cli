"""Shared building blocks for the model classes."""

from __future__ import annotations

from typing import Optional

from utils.errors import InvalidInputError


class Identifiable:
    """Mixin giving each subclass its own auto-incrementing integer id.

    ``_next_id`` is a *class attribute*. Because ``_claim_id`` assigns to
    ``cls._next_id``, ``User``, ``Project`` and ``Task`` each end up with an
    independent counter even though the logic lives here once.
    """

    _next_id: int = 1

    @classmethod
    def _claim_id(cls, explicit_id: Optional[int] = None) -> int:
        """Return a new id and advance the class counter.

        When loading from disk an ``explicit_id`` is passed; the counter is
        moved past it so newly created objects never reuse an existing id.
        """
        if explicit_id is None:
            new_id = cls._next_id
        else:
            if isinstance(explicit_id, bool) or not isinstance(explicit_id, int) or explicit_id < 1:
                raise InvalidInputError(f"id must be a positive integer, got {explicit_id!r}")
            new_id = explicit_id
        cls._next_id = max(cls._next_id, new_id + 1)
        return new_id

    @classmethod
    def reset_id_counter(cls) -> None:
        """Reset this class's id counter to 1 (used by tests)."""
        cls._next_id = 1

    @property
    def id(self) -> int:
        """Read-only unique identifier."""
        return self._id
