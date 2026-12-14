import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
APP_SOURCE = (PROJECT_DIR / "app.py").read_text(encoding="utf-8")
HOME_SOURCE = (PROJECT_DIR / "templates" / "index.html").read_text(encoding="utf-8")


class DssIntegrationContractTests(unittest.TestCase):
    def test_dss_route_is_registered(self):
        self.assertIn('@app.route("/dss", methods=["GET", "POST"])', APP_SOURCE)
        self.assertIn("calculate_dss(values)", APP_SOURCE)

    def test_dss_page_is_linked_from_home(self):
        self.assertIn('href="/dss"', HOME_SOURCE)
        self.assertTrue((PROJECT_DIR / "templates" / "dss.html").exists())

    def test_previous_routes_remain_in_application(self):
        routes = ["/", "/register", "/admin", "/classifier", "/nlp", "/agile", "/modernization", "/forecast", "/health"]
        for route in routes:
            self.assertIn(f'@app.route("{route}"', APP_SOURCE)

    def test_dss_uses_calculated_svg_result(self):
        template = (PROJECT_DIR / "templates" / "dss.html").read_text(encoding="utf-8")
        self.assertIn("result.simulation.chart_svg", template)
        self.assertIn("Рассчитать решение", template)


if __name__ == "__main__":
    unittest.main()
