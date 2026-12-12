import unittest
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

from agile_data import SPRINTS, TEAM_ROLES, STATUS_LABELS

PROJECT_DIR = Path(__file__).resolve().parents[1]


class AgileBoardTests(unittest.TestCase):
    def test_project_has_two_sprints(self):
        self.assertEqual(len(SPRINTS), 2)
        self.assertEqual([item["number"] for item in SPRINTS], [1, 2])

    def test_sprint_tasks_have_required_fields(self):
        required = {"id", "title", "description", "owner", "priority", "estimate", "status"}
        tasks = [task for sprint in SPRINTS for task in sprint["tasks"]]
        self.assertEqual(len(tasks), 9)
        for task in tasks:
            self.assertTrue(required.issubset(task))
            self.assertIn(task["status"], STATUS_LABELS)

    def test_scrum_roles_are_present(self):
        role_names = {role["name"] for role in TEAM_ROLES}
        self.assertTrue({"Product Owner", "Scrum Master", "Разработчик", "Тестировщик"}.issubset(role_names))

    def test_agile_template_renders_all_tasks_and_statuses(self):
        env = Environment(loader=FileSystemLoader(str(PROJECT_DIR / "templates")))
        template = env.get_template("agile.html")
        html = template.render(sprints=SPRINTS, team_roles=TEAM_ROLES, status_labels=STATUS_LABELS)
        self.assertEqual(html.count('class="task"'), 9)
        self.assertIn("localStorage", html)
        self.assertIn("Сбросить статусы", html)

    def test_flask_route_and_homepage_link_exist(self):
        app_source = (PROJECT_DIR / "app.py").read_text(encoding="utf-8")
        home_source = (PROJECT_DIR / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn('@app.route("/agile")', app_source)
        self.assertIn('render_template(\n        "agile.html"', app_source)
        self.assertIn('href="/agile"', home_source)


if __name__ == "__main__":
    unittest.main()
