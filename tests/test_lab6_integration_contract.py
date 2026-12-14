import unittest
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]
APP_SOURCE = (PROJECT_DIR / "app.py").read_text(encoding="utf-8")
HOME_SOURCE = (PROJECT_DIR / "templates" / "index.html").read_text(encoding="utf-8")


class ForecastIntegrationContractTests(unittest.TestCase):
    def test_forecast_route_is_registered(self):
        self.assertIn('@app.route("/forecast")', APP_SOURCE)
        self.assertIn("forecast_and_evaluate()", APP_SOURCE)

    def test_forecast_page_is_linked_from_home(self):
        self.assertIn('href="/forecast"', HOME_SOURCE)
        self.assertTrue((PROJECT_DIR / "templates" / "forecast.html").exists())

    def test_previous_routes_remain_in_application(self):
        routes = ["/", "/register", "/admin", "/classifier", "/nlp", "/agile", "/modernization", "/health"]
        for route in routes:
            self.assertIn(f'@app.route("{route}"', APP_SOURCE)

    def test_dataset_is_included_in_project(self):
        dataset = PROJECT_DIR / "data" / "monthly_energy.csv"
        self.assertTrue(dataset.exists())
        self.assertGreater(len(dataset.read_text(encoding="utf-8").splitlines()), 100)


if __name__ == "__main__":
    unittest.main()
