import unittest

from forecast_model import (
    FORECAST_MONTHS,
    HOLDOUT_MONTHS,
    forecast_and_evaluate,
    get_forecast_cache_info,
    load_energy_data,
)


class ForecastModelTests(unittest.TestCase):
    def setUp(self):
        forecast_and_evaluate.cache_clear()

    def tearDown(self):
        forecast_and_evaluate.cache_clear()

    def test_dataset_has_119_consecutive_months(self):
        dates, values = load_energy_data()
        self.assertEqual(len(dates), 119)
        self.assertEqual(len(values), 119)
        self.assertEqual(dates[0].strftime("%Y-%m"), "2017-01")
        self.assertEqual(dates[-1].strftime("%Y-%m"), "2026-11")

    def test_training_and_test_sizes_are_chronological(self):
        result = forecast_and_evaluate()
        self.assertEqual(result["train_size"], 107)
        self.assertEqual(result["test_size"], HOLDOUT_MONTHS)
        self.assertEqual(result["test_start"], "12.2025")
        self.assertEqual(result["test_end"], "11.2026")
        self.assertEqual(len(result["test_rows"]), HOLDOUT_MONTHS)

    def test_metrics_are_calculated(self):
        result = forecast_and_evaluate()
        self.assertGreater(result["mae"], 0)
        self.assertGreater(result["rmse"], 0)
        self.assertLess(result["mae"], result["rmse"])
        self.assertAlmostEqual(result["mae"], 13.68, delta=0.1)
        self.assertAlmostEqual(result["rmse"], 17.13, delta=0.1)

    def test_forecast_contains_next_twelve_months(self):
        result = forecast_and_evaluate()
        self.assertEqual(len(result["future_rows"]), FORECAST_MONTHS)
        self.assertEqual(result["future_rows"][0]["month"], "12.2026")
        self.assertEqual(result["future_rows"][-1]["month"], "11.2027")
        self.assertTrue(all(row["predicted"] > 0 for row in result["future_rows"]))

    def test_chart_is_generated(self):
        result = forecast_and_evaluate()
        self.assertIn("<svg", result["chart_svg"])
        self.assertIn("Факт", result["chart_svg"])
        self.assertIn("Будущее", result["chart_svg"])
        self.assertEqual(len(result["parameter_rows"]), 6)

    def test_calculated_result_is_cached(self):
        first = forecast_and_evaluate()
        second = forecast_and_evaluate()
        info = get_forecast_cache_info()
        self.assertIs(first, second)
        self.assertEqual(info["misses"], 1)
        self.assertEqual(info["hits"], 1)


if __name__ == "__main__":
    unittest.main()
