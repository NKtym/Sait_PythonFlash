import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Lab8IntegrationContractTests(unittest.TestCase):
    def test_planning_route_is_registered(self):
        app_text = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('@app.route("/planning")', app_text)
        self.assertIn('render_template(\n        "planning.html"', app_text)

    def test_previous_routes_remain(self):
        app_text = (ROOT / "app.py").read_text(encoding="utf-8")
        for route in ["/register", "/admin", "/classifier", "/nlp", "/agile", "/modernization", "/forecast", "/dss", "/health"]:
            self.assertIn(f'@app.route("{route}"', app_text)

    def test_home_page_links_to_planning(self):
        index_text = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/planning"', index_text)

    def test_gantt_is_generated_from_task_dates(self):
        page_text = (ROOT / "templates" / "planning.html").read_text(encoding="utf-8")
        self.assertIn("function renderGantt()", page_text)
        self.assertIn("dayDiff(task.start, task.end)", page_text)
        self.assertIn("localStorage.setItem(storageKey", page_text)

    def test_plan_can_be_adjusted_and_saved(self):
        page_text = (ROOT / "templates" / "planning.html").read_text(encoding="utf-8")
        self.assertIn("id=\"addTask\"", page_text)
        self.assertIn("id=\"addChange\"", page_text)
        self.assertIn("id=\"savePlan\"", page_text)


if __name__ == "__main__":
    unittest.main()
