"""Unit tests for the model classes."""

from datetime import date, timedelta

from models import Person, Project, Task, User
from tests.helpers import BaseTestCase
from utils.errors import InvalidInputError


class TestUser(BaseTestCase):
    def test_name_is_trimmed_and_required(self):
        self.assertEqual(User("  Alex ").name, "Alex")
        with self.assertRaises(InvalidInputError):
            User("   ")

    def test_email_validation(self):
        self.assertEqual(User("A", "a@example.com").email, "a@example.com")
        self.assertIsNone(User("B", "").email)  # blank means "no email"
        with self.assertRaises(InvalidInputError):
            User("C", "not-an-email")

    def test_setters_validate(self):
        user = User("Alex")
        with self.assertRaises(InvalidInputError):
            user.name = ""
        with self.assertRaises(InvalidInputError):
            user.email = "nope"
        self.assertEqual(user.name, "Alex")  # unchanged after failed set

    def test_user_inherits_from_person(self):
        self.assertIsInstance(User("Alex"), Person)

    def test_ids_auto_increment(self):
        self.assertEqual([User("A").id, User("B").id], [1, 2])

    def test_explicit_id_moves_counter_forward(self):
        User("A", user_id=10)
        self.assertEqual(User("B").id, 11)

    def test_failed_construction_does_not_consume_an_id(self):
        with self.assertRaises(InvalidInputError):
            User("")
        self.assertEqual(User("A").id, 1)

    def test_counters_are_independent_per_class(self):
        User("A"), User("B")
        self.assertEqual(Project("P").id, 1)

    def test_id_is_read_only(self):
        with self.assertRaises(AttributeError):
            User("A").id = 5

    def test_add_project_links_both_ways(self):
        user, project = User("Alex"), Project("CLI")
        user.add_project(project)
        self.assertEqual(user.projects, [project])
        self.assertIs(project.owner, user)

    def test_add_project_twice_is_ignored(self):
        user, project = User("Alex"), Project("CLI")
        user.add_project(project)
        user.add_project(project)
        self.assertEqual(len(user.projects), 1)

    def test_projects_property_returns_a_copy(self):
        user = User("Alex")
        user.projects.append(Project("Sneaky"))
        self.assertEqual(user.projects, [])

    def test_project_cannot_have_two_owners(self):
        project = Project("CLI")
        User("Alex").add_project(project)
        with self.assertRaises(InvalidInputError):
            User("Sam").add_project(project)

    def test_find_by_name_is_case_insensitive(self):
        users = [User("Alex"), User("Sam")]
        self.assertIs(User.find_by_name(users, "  sAm "), users[1])
        self.assertIsNone(User.find_by_name(users, "Kim"))

    def test_str_and_repr(self):
        user = User("Alex", "a@example.com")
        self.assertEqual(str(user), "User #1: Alex <a@example.com>")
        self.assertEqual(str(User("Sam")), "User #2: Sam")
        self.assertEqual(repr(user), "User(id=1, name='Alex', email='a@example.com')")

    def test_dict_round_trip(self):
        user = User("Alex", "a@example.com")
        clone = User.from_dict(user.to_dict())
        self.assertEqual((clone.id, clone.name, clone.email), (1, "Alex", "a@example.com"))


class TestProject(BaseTestCase):
    def test_title_required_description_optional(self):
        with self.assertRaises(InvalidInputError):
            Project("  ")
        self.assertEqual(Project("P").description, "")
        self.assertEqual(Project("P", description=None).description, "")

    def test_due_date_parsing(self):
        self.assertEqual(Project("P", due_date="2030-01-31").due_date, date(2030, 1, 31))
        self.assertEqual(Project("P", due_date=date(2030, 2, 1)).due_date, date(2030, 2, 1))
        self.assertIsNone(Project("P").due_date)

    def test_invalid_due_date_rejected(self):
        for bad in ("31/01/2030", "2030-13-01", "tomorrow", 20300131):
            with self.subTest(bad=bad), self.assertRaises(InvalidInputError):
                Project("P", due_date=bad)

    def test_due_date_can_be_cleared(self):
        project = Project("P", due_date="2030-01-31")
        project.due_date = ""
        self.assertIsNone(project.due_date)

    def test_add_task_links_both_ways(self):
        project, task = Project("P"), Task("T")
        project.add_task(task)
        self.assertEqual(project.tasks, [task])
        self.assertIs(task.project, project)

    def test_task_cannot_be_in_two_projects(self):
        task = Task("T")
        Project("A").add_task(task)
        with self.assertRaises(InvalidInputError):
            Project("B").add_task(task)

    def test_tasks_property_returns_a_copy(self):
        project = Project("P")
        project.tasks.append(Task("T"))
        self.assertEqual(project.tasks, [])

    def test_progress(self):
        project = Project("P")
        self.assertEqual(project.progress, "0/0")
        first, second = Task("1"), Task("2")
        project.add_task(first)
        project.add_task(second)
        first.complete()
        self.assertEqual(project.progress, "1/2")
        self.assertFalse(project.is_complete)
        second.complete()
        self.assertTrue(project.is_complete)

    def test_is_overdue(self):
        yesterday = date.today() - timedelta(days=1)
        tomorrow = date.today() + timedelta(days=1)
        self.assertTrue(Project("Late", due_date=yesterday).is_overdue())
        self.assertFalse(Project("Soon", due_date=tomorrow).is_overdue())
        self.assertFalse(Project("No date").is_overdue())
        finished = Project("Done", due_date=yesterday)
        task = Task("T")
        finished.add_task(task)
        task.complete()
        self.assertFalse(finished.is_overdue())

    def test_find_by_title(self):
        projects = [Project("CLI Tool"), Project("Website")]
        self.assertIs(Project.find_by_title(projects, "cli tool"), projects[0])
        self.assertIsNone(Project.find_by_title(projects, "Missing"))

    def test_dict_round_trip(self):
        user, project = User("Alex"), Project("CLI", "desc", "2030-01-31")
        user.add_project(project)
        data = project.to_dict()
        self.assertEqual(data["user_id"], 1)
        self.assertEqual(data["due_date"], "2030-01-31")
        clone = Project.from_dict(data)
        self.assertEqual((clone.id, clone.title, clone.description), (1, "CLI", "desc"))
        self.assertEqual(clone.due_date, date(2030, 1, 31))

    def test_str_and_repr(self):
        project = Project("CLI")
        self.assertEqual(str(project), "Project #1: 'CLI' (owner: no owner)")
        User("Alex").add_project(project)
        self.assertEqual(str(project), "Project #1: 'CLI' (owner: Alex)")
        self.assertEqual(repr(project), "Project(id=1, title='CLI', tasks=0)")


class TestTask(BaseTestCase):
    def test_defaults(self):
        task = Task("Write code")
        self.assertEqual(task.status, "todo")
        self.assertIsNone(task.assigned_to)
        self.assertFalse(task.is_done)

    def test_title_required(self):
        with self.assertRaises(InvalidInputError):
            Task("")

    def test_status_is_normalised(self):
        self.assertEqual(Task("T", status="In-Progress").status, "in_progress")
        self.assertEqual(Task("T", status=" DONE ").status, "done")

    def test_invalid_status_rejected(self):
        task = Task("T")
        with self.assertRaises(InvalidInputError):
            task.status = "finished"
        self.assertEqual(task.status, "todo")

    def test_complete(self):
        task = Task("T")
        task.complete()
        self.assertEqual(task.status, "done")
        self.assertTrue(task.is_done)

    def test_assigned_to_must_be_a_user(self):
        user = User("Alex")
        task = Task("T", assigned_to=user)
        self.assertIs(task.assigned_to, user)
        with self.assertRaises(InvalidInputError):
            task.assigned_to = "Alex"
        task.assigned_to = None
        self.assertIsNone(task.assigned_to)

    def test_find_by_id(self):
        tasks = [Task("A"), Task("B")]
        self.assertIs(Task.find_by_id(tasks, 2), tasks[1])
        self.assertIsNone(Task.find_by_id(tasks, 99))

    def test_filter_by_status_and_assignee(self):
        alex, sam = User("Alex"), User("Sam")
        a, b, c = Task("A", assigned_to=alex), Task("B", assigned_to=sam), Task("C", assigned_to=alex)
        c.complete()
        tasks = [a, b, c]
        self.assertEqual(Task.filter_by(tasks), tasks)
        self.assertEqual(Task.filter_by(tasks, status="done"), [c])
        self.assertEqual(Task.filter_by(tasks, assigned_to=alex), [a, c])
        self.assertEqual(Task.filter_by(tasks, status="todo", assigned_to=alex), [a])
        with self.assertRaises(InvalidInputError):
            Task.filter_by(tasks, status="bogus")

    def test_str_and_repr(self):
        task = Task("Implement add-task")
        self.assertEqual(str(task), "Task #1: 'Implement add-task' [todo]")
        task.assigned_to = User("Alex")
        self.assertEqual(str(task), "Task #1: 'Implement add-task' [todo], assigned to Alex")
        self.assertEqual(repr(task), "Task(id=1, title='Implement add-task', status='todo')")

    def test_dict_round_trip(self):
        alex, project = User("Alex"), Project("CLI")
        task = Task("T", assigned_to=alex)
        project.add_task(task)
        data = task.to_dict()
        self.assertEqual(data, {"id": 1, "project_id": 1, "title": "T", "status": "todo", "assigned_to": 1})
        clone = Task.from_dict(data, assignee=alex)
        self.assertEqual((clone.id, clone.title, clone.status), (1, "T", "todo"))
        self.assertIs(clone.assigned_to, alex)
