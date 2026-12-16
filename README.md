# Task Manager CLI

A command-line tool for admins to manage **users**, their **projects**, and each project's **tasks**. Data is stored in a local JSON file, output is formatted with [`rich`](https://github.com/Textualize/rich), and the CLI is built with `argparse`.

```
User  1 ──── * Project  1 ──── * Task
                                 └── assigned_to → User (optional)
```

## Setup

Requires **Python 3.9+**.

```bash
git clone <your-repo-url> task-manager-cli
cd task-manager-cli

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## Running commands

```bash
python main.py --help             # list all commands
python main.py <command> --help   # help for one command
```

### Quick tour

```bash
python main.py add-user --name "Alex" --email alex@example.com
python main.py add-project --user "Alex" --title "CLI Tool" --description "Build the thing" --due-date 2026-01-31
python main.py add-task --project "CLI Tool" --title "Implement add-task"
python main.py add-task --project "CLI Tool" --title "Write README" --assigned-to "Alex"

python main.py list-tasks
python main.py update-task --id 1 --status in_progress --assigned-to "Alex"
python main.py complete-task --id 1
python main.py show-project --title "CLI Tool"
```

### Command reference

| Command | Required options | Optional options |
|---|---|---|
| `add-user` | `--name` | `--email` |
| `list-users` | | |
| `show-user` | `--name` | |
| `update-user` | `--name` | `--new-name`, `--email` (`""` clears it) |
| `add-project` | `--user`, `--title` | `--description`, `--due-date YYYY-MM-DD` |
| `list-projects` | | `--user` |
| `show-project` | `--title` | |
| `update-project` | `--title` | `--new-title`, `--description`, `--due-date` (`""` clears it) |
| `add-task` | `--project`, `--title` | `--assigned-to` |
| `list-tasks` | | `--project`, `--status`, `--assigned-to` |
| `update-task` | `--id` | `--title`, `--status`, `--assigned-to` **or** `--unassign` |
| `complete-task` | `--id` | |

**Global options** (put them *before* the command): `--data-file PATH` to use a different JSON file, and `-v/--verbose` to print debug logging to stderr.

Task statuses are `todo` (default), `in_progress` and `done`.

Names and titles are matched case-insensitively. Tasks are identified by their numeric ID (shown in `list-tasks`), because task titles can repeat.

**Exit codes:** `0` success · `1` expected error (bad input, not found, corrupt data file) · `2` usage error or unexpected failure.

## Features

- Add, list, view and update users, projects and tasks; `complete-task` as a shortcut.
- One-to-many relationships: a user has many projects, a project has many tasks.
- Tasks can be assigned to any user; filter tasks by project, status or assignee.
- Validation: required fields, email format, `YYYY-MM-DD` dates, allowed statuses, unique user names / emails / project titles.
- Overdue projects (past due date, not all tasks done) are highlighted in red.
- Safe persistence: every change is saved immediately using an atomic write (temp file + `os.replace`).
- Missing data file → starts empty. Corrupt or inconsistent file → clear error message, file left untouched.
- 105 unit tests using mock data in temporary files.

## Project layout

```
main.py                CLI entry point: command handlers + dispatch
models/
  base.py              Identifiable mixin (class-level ID counters)
  person.py            Person  (name, email with validated properties)
  user.py              User(Person)      -> owns Projects
  project.py           Project           -> owns Tasks
  task.py              Task              -> optional assignee (User)
utils/
  parser.py            argparse definition of every sub-command
  manager.py           TaskManager: business rules + load/save orchestration
  storage.py           JSON file IO (missing/malformed handling, atomic writes)
  validators.py        email / date / non-empty helpers
  display.py           rich tables and messages
  errors.py            custom exception hierarchy
data/                  data.json is created here at runtime (git-ignored)
tests/                 unittest suites
requirements.txt       rich
```

### OOP notes

- **Inheritance:** `Person → User`.
- **Properties with validating setters:** `name`, `email`, `title`, `status`, `due_date`, `assigned_to`. `id` is read-only.
- **Class attributes:** each model has a `_next_id` counter (from the `Identifiable` mixin). Loading from disk advances the counter past the highest stored ID.
- **Class methods:** `from_dict` (create objects), `find_by_name` / `find_by_title` / `find_by_id` / `filter_by` (retrieve from a collection).
- **Relationships:** `User.add_project()` and `Project.add_task()` maintain both directions (`project.owner`, `task.project`). The `projects` and `tasks` properties return copies, so the only way to link objects is through these methods.
- **`__str__` / `__repr__`** on every model.

### Data format

`data/data.json` holds three flat lists linked by IDs:

```json
{
  "users":    [{"id": 1, "name": "Alex", "email": "alex@example.com"}],
  "projects": [{"id": 1, "user_id": 1, "title": "CLI Tool", "description": "", "due_date": "2026-01-31"}],
  "tasks":    [{"id": 1, "project_id": 1, "title": "Implement add-task", "status": "todo", "assigned_to": 1}]
}
```

## Running the tests

```bash
python -m unittest discover -v     # standard library only
# or, if you have pytest installed:
python -m pytest
```

## Known issues and limitations

- **No authentication or roles.** The CLI *is* the admin interface: anyone who can run it and write to the data file can manage everything.
- **No delete commands** (users, projects, tasks). Only add / view / update.
- **Project titles are unique across all users**, because `add-task --project "<title>"` identifies a project by title alone. Two users cannot each have a project called "Website".
- **No file locking.** If two commands write at the same moment, the last write wins. Fine for a single admin; not for concurrent use.
- The whole file is rewritten on each change, which is fine for small data sets but won't scale to very large ones.
- Due dates are plain dates (no time or timezone). "Overdue" is judged against the local date.
- Table output assumes a Unicode-capable terminal.

## Ideas for next steps

Delete/archive commands, roles with per-command permissions, CSV/JSON export, task due dates and priorities, a SQLite backend.

## Pushing to GitHub

```bash
git init
git add .
git commit -m "Initial commit: task manager CLI"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```
`data/data.json` is listed in `.gitignore`, so your personal data is never committed; `data/.gitkeep` keeps the folder in the repo.
