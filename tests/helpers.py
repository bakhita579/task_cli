"""Shared test fixtures."""

import tempfile
import unittest
from pathlib import Path

from models import Project, Task, User


def reset_id_counters() -> None:
    """Reset every model's class-level id counter so tests are order-independent."""
    for cls in (User, Project, Task):
        cls.reset_id_counter()


class BaseTestCase(unittest.TestCase):
    """Gives each test fresh id counters and a throw-away data file path."""

    def setUp(self) -> None:
        super().setUp()
        reset_id_counters()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = Path(tmp.name)
        self.data_file = self.tmp_dir / "data.json"
