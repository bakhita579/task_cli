"""Unit tests for TaskManager using throw-away mock data files."""

import json

from models import Project, Task, User
from tests.helpers import BaseTestCase, reset_id_counters
from utils.errors import DuplicateError, InvalidInputError, NotFoundError, StorageError
from utils.manager import TaskManager


class ManagerTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.manager = TaskManager(self.data_file)

    def seed(self):
        """Alex owns 'CLI Tool' (2 tasks); Sam owns 'Website'."""
        m = self.manager
        m.add_user("Alex", "alex@example.com")
        m.add_user("Sam")
        m.add_project("Alex", "CLI Tool", "Build it", "2030-01-31")
        m.add_project("Sam", "Website")
        m.add_task("CLI Tool", "Implement add-task", assigned_to="Sam")
        m.add_task("CLI Tool", "Write README")
        return m


class TestUsers(ManagerTestCase):
    def test_add_user(self):
        user = self.manager.add_user("Alex", "alex@example.com")
        self.assertEqual((user.id, user.name), (1, "Alex"))
        self.assertEqual(self.manager.users, [user])

    def test_duplicate_name_rejected_case_insensitively(self):
        self.manager.add_user("Alex")
        with self.assertRaises(DuplicateError):
            self.manager.add_user(" alex ")
        self.assertEqual(len(self.manager.users), 1)

    def test_duplicate_email_rejected(self):
        self.manager.add_user("Alex", "a@example.com")
        with self.assertRaises(DuplicateError):
            self.manager.add_user("Sam", "A@example.com")

    def test_rejected_add_does_not_consume_an_id(self):
        self.manager.add_user("Alex")
        with self.assertRaises(DuplicateError):
            self.manager.add_user("Alex")
        self.assertEqual(self.manager.add_user("Sam").id, 2)

    def test_invalid_input_rejected(self):
        with self.assertRaises(InvalidInputError):
            self.manager.add_user("")
        with self.assertRaises(InvalidInputError):
            self.manager.add_user("Alex", "bad-email")

    def test_get_unknown_user(self):
        with self.assertRaisesRegex(NotFoundError, "Kim"):
            self.manager.get_user("Kim")

    def test_update_user(self):
        self.seed()
        user = self.manager.update_user("alex", new_name="Alexander", email="new@example.com")
        self.assertEqual((user.name, user.email), ("Alexander", "new@example.com"))
        self.assertIs(self.manager.get_user("Alexander"), user)

    def test_update_user_can_clear_email(self):
        self.seed()
        self.assertIsNone(self.manager.update_user("Alex", email="").email)

    def test_update_user_rejects_taken_name_and_empty_update(self):
        self.seed()
        with self.assertRaises(DuplicateError):
            self.manager.update_user("Alex", new_name="Sam")
        with self.assertRaises(InvalidInputError):
            self.manager.update_user("Alex")

    def test_renaming_to_own_name_in_different_case_is_allowed(self):
        self.seed()
        self.assertEqual(self.manager.update_user("Alex", new_name="ALEX").name, "ALEX")


class TestProjects(ManagerTestCase):
    def test_add_project_for_user(self):
        self.manager.add_user("Alex")
        project = self.manager.add_project("Alex", "CLI Tool", "desc", "2030-01-31")
        self.assertEqual(project.owner.name, "Alex")
        self.assertEqual(self.manager.projects, [project])

    def test_add_project_unknown_user(self):
        with self.assertRaises(NotFoundError):
            self.manager.add_project("Nobody", "CLI Tool")

    def test_project_titles_are_unique_across_users(self):
        self.seed()
        with self.assertRaises(DuplicateError):
            self.manager.add_project("Sam", "cli tool")

    def test_invalid_due_date_does_not_create_project(self):
        self.manager.add_user("Alex")
        with self.assertRaises(InvalidInputError):
            self.manager.add_project("Alex", "P", due_date="soon")
        self.assertEqual(self.manager.projects, [])

    def test_user_can_have_many_projects(self):
        self.manager.add_user("Alex")
        self.manager.add_project("Alex", "One")
        self.manager.add_project("Alex", "Two")
        self.assertEqual([p.title for p in self.manager.list_projects("Alex")], ["One", "Two"])

    def test_list_projects_filtered_by_user(self):
        self.seed()
        self.assertEqual([p.title for p in self.manager.list_projects("Sam")], ["Website"])
        self.assertEqual(len(self.manager.list_projects()), 2)

    def test_update_project(self):
        self.seed()
        project = self.manager.update_project(
            "CLI Tool", new_title="CLI", description="New", due_date="2031-05-05"
        )
        self.assertEqual((project.title, project.description), ("CLI", "New"))
        self.assertEqual(project.due_date.isoformat(), "2031-05-05")

    def test_update_project_can_clear_due_date(self):
        self.seed()
        self.assertIsNone(self.manager.update_project("CLI Tool", due_date="").due_date)

    def test_update_project_validates_before_changing_anything(self):
        self.seed()
        with self.assertRaises(InvalidInputError):
            self.manager.update_project("CLI Tool", new_title="Renamed", due_date="bad")
        self.assertEqual(self.manager.get_project("CLI Tool").title, "CLI Tool")

    def test_update_project_rejects_duplicate_title_and_empty_update(self):
        self.seed()
        with self.assertRaises(DuplicateError):
            self.manager.update_project("CLI Tool", new_title="Website")
        with self.assertRaises(InvalidInputError):
            self.manager.update_project("CLI Tool")


class TestTasks(ManagerTestCase):
    def test_add_task(self):
        m = self.seed()
        task = m.get_task(1)
        self.assertEqual(task.title, "Implement add-task")
        self.assertEqual(task.project.title, "CLI Tool")
        self.assertEqual(task.assigned_to.name, "Sam")
        self.assertIsNone(m.get_task(2).assigned_to)

    def test_add_task_unknown_project_or_assignee(self):
        m = self.seed()
        with self.assertRaises(NotFoundError):
            m.add_task("Missing", "T")
        with self.assertRaises(NotFoundError):
            m.add_task("CLI Tool", "T", assigned_to="Nobody")
        self.assertEqual(len(m.tasks), 2)

    def test_task_ids_are_global_across_projects(self):
        m = self.seed()
        self.assertEqual(m.add_task("Website", "Design").id, 3)

    def test_update_task(self):
        m = self.seed()
        task = m.update_task(2, title="Write docs", status="in-progress", assigned_to="alex")
        self.assertEqual((task.title, task.status, task.assigned_to.name), ("Write docs", "in_progress", "Alex"))

    def test_unassign(self):
        m = self.seed()
        self.assertIsNone(m.update_task(1, unassign=True).assigned_to)

    def test_update_task_error_cases(self):
        m = self.seed()
        with self.assertRaises(NotFoundError):
            m.update_task(99, status="done")
        with self.assertRaises(InvalidInputError):
            m.update_task(1)  # nothing to update
        with self.assertRaises(InvalidInputError):
            m.update_task(1, assigned_to="Alex", unassign=True)
        with self.assertRaises(InvalidInputError):
            m.update_task(1, status="finished")
        self.assertEqual(m.get_task(1).status, "todo")

    def test_complete_task_is_idempotent(self):
        m = self.seed()
        m.complete_task(1)
        self.assertEqual(m.complete_task(1).status, "done")
        self.assertEqual(m.get_project("CLI Tool").progress, "1/2")

    def test_list_tasks_filters(self):
        m = self.seed()
        m.complete_task(1)
        self.assertEqual(len(m.list_tasks()), 2)
        self.assertEqual([t.id for t in m.list_tasks("CLI Tool", status="done")], [1])
        self.assertEqual([t.id for t in m.list_tasks(assigned_to="Sam")], [1])
        self.assertEqual(m.list_tasks("Website"), [])
        with self.assertRaises(NotFoundError):
            m.list_tasks("Missing")


class TestPersistence(ManagerTestCase):
    def reopen(self):
        """Simulate a fresh process: counters reset, state read back from disk."""
        reset_id_counters()
        return TaskManager(self.data_file)

    def test_state_survives_reload(self):
        self.seed()
        self.manager.complete_task(2)
        again = self.reopen()
        self.assertEqual([u.name for u in again.users], ["Alex", "Sam"])
        self.assertEqual([p.title for p in again.projects], ["CLI Tool", "Website"])
        self.assertEqual(again.get_task(1).assigned_to.name, "Sam")
        self.assertEqual(again.get_task(2).status, "done")
        self.assertEqual(again.get_project("CLI Tool").owner.name, "Alex")
        self.assertEqual(again.get_project("CLI Tool").due_date.isoformat(), "2030-01-31")

    def test_ids_continue_after_reload(self):
        self.seed()
        again = self.reopen()
        self.assertEqual(again.add_user("Kim").id, 3)
        self.assertEqual(again.add_project("Kim", "New").id, 3)
        self.assertEqual(again.add_task("New", "T").id, 3)

    def test_rename_is_reflected_in_assignments(self):
        self.seed()
        self.manager.update_user("Sam", new_name="Samuel")
        self.assertEqual(self.reopen().get_task(1).assigned_to.name, "Samuel")

    def test_every_change_is_written_to_disk(self):
        self.manager.add_user("Alex")
        saved = json.loads(self.data_file.read_text())
        self.assertEqual(saved["users"][0]["name"], "Alex")

    def write_raw(self, payload):
        self.data_file.write_text(json.dumps(payload))

    def test_malformed_json_is_reported(self):
        self.data_file.write_text("{oops")
        with self.assertRaises(StorageError):
            TaskManager(self.data_file)

    def test_missing_required_key_is_reported(self):
        self.write_raw({"users": [{"id": 1}], "projects": [], "tasks": []})  # no name
        with self.assertRaisesRegex(StorageError, "malformed"):
            TaskManager(self.data_file)

    def test_dangling_references_are_reported(self):
        user = {"id": 1, "name": "Alex", "email": None}
        project = {"id": 1, "user_id": 1, "title": "P", "description": "", "due_date": None}
        cases = {
            "project -> missing user": {"users": [user], "projects": [{**project, "user_id": 9}], "tasks": []},
            "task -> missing project": {"users": [user], "projects": [project], "tasks": [
                {"id": 1, "project_id": 9, "title": "T", "status": "todo", "assigned_to": None}]},
            "task -> missing assignee": {"users": [user], "projects": [project], "tasks": [
                {"id": 1, "project_id": 1, "title": "T", "status": "todo", "assigned_to": 9}]},
        }
        for label, payload in cases.items():
            with self.subTest(label):
                self.write_raw(payload)
                with self.assertRaisesRegex(StorageError, "unknown"):
                    TaskManager(self.data_file)

    def test_duplicate_ids_and_bad_values_are_reported(self):
        user = {"id": 1, "name": "Alex", "email": None}
        cases = {
            "duplicate user id": {"users": [user, {**user, "name": "Sam"}], "projects": [], "tasks": []},
            "bad status": {"users": [user], "projects": [
                {"id": 1, "user_id": 1, "title": "P", "description": "", "due_date": None}], "tasks": [
                {"id": 1, "project_id": 1, "title": "T", "status": "weird", "assigned_to": None}]},
            "non-int id": {"users": [{**user, "id": "one"}], "projects": [], "tasks": []},
            "entry not an object": {"users": ["Alex"], "projects": [], "tasks": []},
        }
        for label, payload in cases.items():
            with self.subTest(label):
                self.write_raw(payload)
                with self.assertRaises(StorageError):
                    TaskManager(self.data_file)
