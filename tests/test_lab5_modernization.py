import unittest
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]
APP_SOURCE = (PROJECT_DIR / "app.py").read_text(encoding="utf-8")
NLP_SOURCE = (PROJECT_DIR / "nlp_service.py").read_text(encoding="utf-8")
HOME_SOURCE = (PROJECT_DIR / "templates" / "index.html").read_text(encoding="utf-8")


class ModernizationStructureTests(unittest.TestCase):
    def test_database_connections_are_closed(self):
        self.assertIn("def database_connection()", APP_SOURCE)
        self.assertIn("connection.close()", APP_SOURCE)

    def test_table_creation_is_cached(self):
        self.assertIn("@lru_cache(maxsize=1)\ndef ensure_users_table", APP_SOURCE)

    def test_nlp_cache_is_limited_to_128_results(self):
        self.assertIn("@lru_cache(maxsize=128)", NLP_SOURCE)
        self.assertIn("def get_analysis_cache_info()", NLP_SOURCE)

    def test_http_session_is_reused(self):
        self.assertIn("http_session = requests.Session()", NLP_SOURCE)
        self.assertIn("http_session.mount(\"https://\", http_adapter)", NLP_SOURCE)

    def test_modernization_page_is_connected(self):
        self.assertIn('@app.route("/modernization")', APP_SOURCE)
        self.assertIn('href="/modernization"', HOME_SOURCE)
        self.assertTrue((PROJECT_DIR / "templates" / "modernization.html").exists())

    def test_previous_routes_are_preserved(self):
        for route in ["/", "/register", "/admin", "/classifier", "/nlp", "/agile", "/health"]:
            self.assertIn(f'@app.route("{route}"', APP_SOURCE)

    def test_request_limit_and_security_headers_are_configured(self):
        self.assertIn('app.config["MAX_CONTENT_LENGTH"] = 64 * 1024', APP_SOURCE)
        self.assertIn('"X-Content-Type-Options", "nosniff"', APP_SOURCE)
        self.assertIn('"X-Frame-Options", "DENY"', APP_SOURCE)


try:
    import app as application
except ModuleNotFoundError:
    application = None


@unittest.skipIf(application is None, "Flask and psycopg2 must be installed for integration tests")
class ModernizationIntegrationTests(unittest.TestCase):
    def setUp(self):
        application.ensure_users_table.cache_clear()
        application.app.config["TESTING"] = True
        self.client = application.app.test_client()

    def tearDown(self):
        application.ensure_users_table.cache_clear()
        application.app.config["TESTING"] = False

    def test_modernization_and_previous_pages_are_available(self):
        for route in ["/", "/classifier", "/nlp", "/agile", "/modernization"]:
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200, route)

    def test_security_headers_are_added(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(response.headers["Referrer-Policy"], "same-origin")


if __name__ == "__main__":
    unittest.main()
