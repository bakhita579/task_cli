"""Custom exceptions used across the task manager.

All *expected* failures derive from ``TaskManagerError`` so the CLI can catch
one base class and show a friendly message instead of a traceback.
"""


class TaskManagerError(Exception):
    """Base class for all expected, user-facing errors."""


class InvalidInputError(TaskManagerError):
    """Raised when a value supplied by the user fails validation."""


class NotFoundError(TaskManagerError):
    """Raised when a user, project or task cannot be found."""


class DuplicateError(TaskManagerError):
    """Raised when creating or renaming would produce a duplicate."""


class StorageError(TaskManagerError):
    """Raised when the JSON data file cannot be read, parsed or written."""
