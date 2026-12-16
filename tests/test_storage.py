"""Unit tests for JSON persistence."""

import json
from unittest.mock import patch

from tests.helpers import BaseTestCase
from utils.errors import StorageError
from utils.storage import empty_data, load_json, save_json


class TestLoadJson(BaseTestCase):
    def test_missing_file_gives_empty_data(self):
        self.assertEqual(load_json(self.data_file), empty_data())

    def test_empty_file_gives_empty_data(self):
        self.data_file.write_text("  \n")
        self.assertEqual(load_json(self.data_file), empty_data())

    def test_malformed_json_raises_storage_error(self):
        self.data_file.write_text("{not valid json")
        with self.assertRaisesRegex(StorageError, "invalid JSON"):
            load_json(self.data_file)

    def test_wrong_top_level_type_raises(self):
        self.data_file.write_text("[1, 2, 3]")
        with self.assertRaisesRegex(StorageError, "JSON object"):
            load_json(self.data_file)

    def test_collection_must_be_a_list(self):
        self.data_file.write_text('{"users": "oops"}')
        with self.assertRaisesRegex(StorageError, "'users' must be a list"):
            load_json(self.data_file)

    def test_missing_collections_are_filled_in(self):
        self.data_file.write_text('{"users": [{"id": 1}]}')
        data = load_json(self.data_file)
        self.assertEqual(data["projects"], [])
        self.assertEqual(data["tasks"], [])

    def test_unreadable_path_raises_storage_error(self):
        with self.assertRaises(StorageError):
            load_json(self.tmp_dir)  # a directory, not a file


class TestSaveJson(BaseTestCase):
    def test_round_trip(self):
        data = {"users": [{"id": 1, "name": "Zoë"}], "projects": [], "tasks": []}
        save_json(self.data_file, data)
        self.assertEqual(load_json(self.data_file), data)

    def test_creates_missing_parent_directories(self):
        nested = self.tmp_dir / "a" / "b" / "data.json"
        save_json(nested, empty_data())
        self.assertTrue(nested.exists())

    def test_leaves_no_temp_file_behind(self):
        save_json(self.data_file, empty_data())
        self.assertEqual([p.name for p in self.tmp_dir.iterdir()], ["data.json"])

    def test_failed_write_keeps_old_data_and_cleans_up(self):
        save_json(self.data_file, {"users": [{"id": 1}], "projects": [], "tasks": []})
        with patch("utils.storage.os.replace", side_effect=OSError("disk full")):
            with self.assertRaisesRegex(StorageError, "disk full"):
                save_json(self.data_file, empty_data())
        self.assertEqual(json.loads(self.data_file.read_text())["users"], [{"id": 1}])
        self.assertEqual([p.name for p in self.tmp_dir.iterdir()], ["data.json"])

    def test_unserialisable_data_raises_storage_error(self):
        with self.assertRaises(StorageError):
            save_json(self.data_file, {"users": {1, 2}})  # sets are not JSON
        self.assertEqual(list(self.tmp_dir.iterdir()), [])
