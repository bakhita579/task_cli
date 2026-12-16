"""CLI-level tests: run main() with mock argv and check output, exit codes and data."""

import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch

import main as cli
from tests.helpers import BaseTestCase


class CliTestCase(BaseTestCase):
    def run_cli(self, *argv, data_file=None):
        """Run the CLI in-process; return (exit_code, stdout, stderr)."""
        out, err = io.StringIO(), io.StringIO()
        full_argv = ["--data-file", str(data_file or self.data_file), *argv]
        with patch.dict(os.environ, {"COLUMNS": "200"}), redirect_stdout(out), redirect_stderr(err):
            try:
                code = cli.main(full_argv)
            except SystemExit as exc:  # argparse exits on usage errors
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def seed(self):
        self.run_cli("add-user", "--name", "Alex")
        self.run_cli("add-project", "--user", "Alex", "--title", "CLI Tool")
        self.run_cli("add-task", "--project", "CLI Tool", "--title", "Implement add-task")


class TestHappyPaths(CliTestCase):
    def test_example_workflow_from_the_brief(self):
        code, out, _ = self.run_cli("add-user", "--name", "Alex")
        self.assertEqual(code, 0)
        self.assertIn("Added User #1: Alex", out)

        code, out, _ = self.run_cli("add-project", "--user", "Alex", "--title", "CLI Tool")
        self.assertEqual(code, 0)
        self.assertIn("Added Project #1: 'CLI Tool' (owner: Alex)", out)

        code, out, _ = self.run_cli("add-task", "--project", "CLI Tool", "--title", "Implement add-task")
        self.assertEqual(code, 0)
        self.assertIn("Added Task #1: 'Implement add-task' [todo]", out)

    def test_list_commands(self):
        self.seed()
        _, users, _ = self.run_cli("list-users")
        _, projects, _ = self.run_cli("list-projects")
        _, tasks, _ = self.run_cli("list-tasks")
        self.assertIn("Alex", users)
        self.assertIn("CLI Tool", projects)
        self.assertIn("Implement add-task", tasks)

    def test_complete_task_and_status_filter(self):
        self.seed()
        code, out, _ = self.run_cli("complete-task", "--id", "1")
        self.assertEqual(code, 0)
        self.assertIn("[done]", out)
        _, done, _ = self.run_cli("list-tasks", "--status", "done")
        _, todo, _ = self.run_cli("list-tasks", "--status", "todo")
        self.assertIn("Implement add-task", done)
        self.assertIn("No tasks found", todo)

    def test_update_commands(self):
        self.seed()
        code, out, _ = self.run_cli("update-user", "--name", "Alex", "--new-name", "Alexander", "--email", "a@example.com")
        self.assertEqual(code, 0)
        self.assertIn("Alexander <a@example.com>", out)

        code, _, _ = self.run_cli("update-project", "--title", "CLI Tool", "--due-date", "2031-02-03", "--description", "Docs")
        self.assertEqual(code, 0)
        _, detail, _ = self.run_cli("show-project", "--title", "CLI Tool")
        self.assertIn("2031-02-03", detail)
        self.assertIn("Docs", detail)

        code, out, _ = self.run_cli("update-task", "--id", "1", "--status", "in_progress", "--assigned-to", "Alexander")
        self.assertEqual(code, 0)
        self.assertIn("[in_progress], assigned to Alexander", out)

        code, out, _ = self.run_cli("update-task", "--id", "1", "--unassign")
        self.assertEqual(code, 0)
        self.assertNotIn("assigned to", out)

    def test_show_user_lists_their_projects(self):
        self.seed()
        code, out, _ = self.run_cli("show-user", "--name", "alex")
        self.assertEqual(code, 0)
        self.assertIn("CLI Tool", out)

    def test_data_is_persisted_between_runs(self):
        self.seed()
        saved = json.loads(self.data_file.read_text())
        self.assertEqual(len(saved["users"]), 1)
        self.assertEqual(saved["tasks"][0]["title"], "Implement add-task")

    def test_empty_lists_show_friendly_message(self):
        _, out, _ = self.run_cli("list-users")
        self.assertIn("No users found", out)

    def test_square_brackets_in_user_text_are_not_treated_as_markup(self):
        self.seed()
        self.run_cli("add-task", "--project", "CLI Tool", "--title", "Write [bold]docs[/bold]")
        _, out, _ = self.run_cli("list-tasks")
        self.assertIn("Write [bold]docs[/bold]", out)


class TestErrors(CliTestCase):
    def test_duplicate_user(self):
        self.seed()
        code, out, err = self.run_cli("add-user", "--name", "alex")
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)
        self.assertEqual(out, "")

    def test_unknown_references(self):
        self.seed()
        for argv, text in [
            (("add-project", "--user", "Nobody", "--title", "X"), "User 'Nobody' not found"),
            (("add-task", "--project", "Nope", "--title", "X"), "Project 'Nope' not found"),
            (("complete-task", "--id", "42"), "Task #42 not found"),
        ]:
            with self.subTest(argv=argv):
                code, _, err = self.run_cli(*argv)
                self.assertEqual(code, 1)
                self.assertIn(text, err)

    def test_invalid_values(self):
        self.seed()
        code, _, err = self.run_cli("add-project", "--user", "Alex", "--title", "P", "--due-date", "31-01-2030")
        self.assertEqual(code, 1)
        self.assertIn("YYYY-MM-DD", err)
        code, _, err = self.run_cli("add-user", "--name", "Sam", "--email", "nope")
        self.assertEqual(code, 1)
        self.assertIn("not a valid email", err)

    def test_update_without_fields(self):
        self.seed()
        code, _, err = self.run_cli("update-task", "--id", "1")
        self.assertEqual(code, 1)
        self.assertIn("Nothing to update", err)

    def test_corrupt_data_file_is_reported_not_crashed(self):
        self.data_file.write_text("{not json")
        code, _, err = self.run_cli("list-users")
        self.assertEqual(code, 1)
        self.assertIn("invalid JSON", err)
        self.assertEqual(self.data_file.read_text(), "{not json")  # left untouched

    def test_usage_errors_exit_with_code_2(self):
        for argv in [
            (),                                                    # no command
            ("add-user",),                                         # missing --name
            ("list-tasks", "--status", "finished"),                # bad choice
            ("complete-task", "--id", "abc"),                      # not an int
            ("update-task", "--id", "1", "--unassign", "--assigned-to", "Alex"),  # exclusive
            ("frobnicate",),                                       # unknown command
        ]:
            with self.subTest(argv=argv):
                code, _, err = self.run_cli(*argv)
                self.assertEqual(code, 2)
                self.assertIn("usage:", err)

    def test_unexpected_exceptions_are_caught(self):
        with patch("main.TaskManager", side_effect=RuntimeError("boom")):
            code, _, err = self.run_cli("list-users")
        self.assertEqual(code, 2)
        self.assertIn("Unexpected error: boom", err)


class TestHandlerWiring(CliTestCase):
    """Mock the manager and display to check that arguments are passed through correctly."""

    def test_add_task_passes_arguments_to_manager(self):
        with patch("main.TaskManager") as manager_cls, patch("main.display") as display:
            code = cli.main(["add-task", "--project", "P", "--title", "T", "--assigned-to", "Sam"])
        self.assertEqual(code, 0)
        manager_cls.return_value.add_task.assert_called_once_with("P", "T", assigned_to="Sam")
        display.print_success.assert_called_once()

    def test_list_tasks_passes_filters(self):
        manager = MagicMock()
        with patch("main.TaskManager", return_value=manager), patch("main.display") as display:
            cli.main(["list-tasks", "--project", "P", "--status", "done"])
        manager.list_tasks.assert_called_once_with("P", status="done", assigned_to=None)
        display.print_tasks.assert_called_once_with(manager.list_tasks.return_value)

    def test_default_data_file_is_used_when_flag_omitted(self):
        with patch("main.TaskManager") as manager_cls, patch("main.display"):
            cli.main(["list-users"])
        manager_cls.assert_called_once_with(cli.DEFAULT_DATA_FILE)

    def test_every_parser_command_has_a_handler(self):
        from utils.parser import build_parser
        subparsers = next(a for a in build_parser()._actions if a.dest == "command")
        self.assertEqual(set(subparsers.choices), set(cli.COMMANDS))
