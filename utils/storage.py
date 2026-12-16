"""JSON persistence helpers with defensive error handling.

The whole application state lives in one JSON file shaped like::

    {"users": [...], "projects": [...], "tasks": [...]}
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Union

from utils.errors import StorageError

logger = logging.getLogger(__name__)

COLLECTIONS = ("users", "projects", "tasks")


def empty_data() -> Dict[str, list]:
    """Return a fresh, empty data structure."""
    return {name: [] for name in COLLECTIONS}


def load_json(path: Union[str, Path]) -> Dict[str, Any]:
    """Load the data file and return it as a dict.

    * A missing or completely empty file is treated as "no data yet".
    * Unreadable files, invalid JSON, or the wrong top-level shape raise
      ``StorageError`` with a message that says what to do next.
    """
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.debug("Data file %s not found; starting with empty data", path)
        return empty_data()
    except (OSError, UnicodeDecodeError) as exc:
        raise StorageError(f"Could not read data file {path}: {exc}") from exc

    if not text.strip():
        logger.debug("Data file %s is empty; starting with empty data", path)
        return empty_data()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise StorageError(
            f"Data file {path} contains invalid JSON "
            f"(line {exc.lineno}, column {exc.colno}: {exc.msg}). "
            "Fix or remove the file and try again."
        ) from exc

    if not isinstance(data, dict):
        raise StorageError(f"Data file {path} must contain a JSON object at the top level")
    for name in COLLECTIONS:
        if not isinstance(data.setdefault(name, []), list):
            raise StorageError(f"Data file {path}: '{name}' must be a list")

    logger.debug("Loaded %s", path)
    return data


def save_json(path: Union[str, Path], data: Dict[str, Any]) -> None:
    """Write ``data`` to ``path`` atomically.

    The JSON is written to a temporary sibling file first and then moved into
    place with ``os.replace``, so a crash mid-write can never leave a
    half-written data file behind.
    """
    path = Path(path)
    tmp_path = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_path, path)
    except (OSError, TypeError, ValueError) as exc:
        tmp_path.unlink(missing_ok=True)
        raise StorageError(f"Could not write data file {path}: {exc}") from exc
    logger.debug("Saved %s", path)
