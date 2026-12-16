
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Optional

from utils.errors import InvalidInputError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_FORMAT = "%Y-%m-%d"


def normalize_key(text: str) -> str:
    """Return a case- and whitespace-insensitive key for comparing names/titles."""
    return text.strip().casefold()


def require_non_empty(value: Any, field: str) -> str:
    """Return ``value`` stripped, or raise if it is not a non-blank string.

    Args:
        value: The raw value to check.
        field: Field name used in the error message (e.g. ``"title"``).
    """
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(f"{field} must be a non-empty string")
    return value.strip()


def validate_email(value: Optional[str]) -> Optional[str]:
    """Validate an optional email address.

    ``None`` and blank strings both mean "no email" and return ``None``.
    Anything else must look like ``name@host.tld``.
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise InvalidInputError("email must be a string")
    value = value.strip()
    if not value:
        return None
    if not EMAIL_PATTERN.match(value):
        raise InvalidInputError(f"'{value}' is not a valid email address")
    return value


def parse_date(value: Any) -> Optional[date]:
    """Convert ``value`` into a ``date`` (or ``None``).

    Accepts ``None``/blank string (no date), ``date``/``datetime`` objects, and
    ``YYYY-MM-DD`` strings.
    """
    if value is None:
        return None
    if isinstance(value, datetime):  # datetime is a subclass of date, check it first
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.strptime(text, DATE_FORMAT).date()
        except ValueError:
            raise InvalidInputError(
                f"Invalid date '{text}'. Use the format YYYY-MM-DD (e.g. 2026-01-31)"
            ) from None
    raise InvalidInputError("date must be a YYYY-MM-DD string")
