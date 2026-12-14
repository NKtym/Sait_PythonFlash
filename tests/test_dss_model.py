import unittest

from dss_model import DSS_DEFAULTS, calculate_dss, normalize_inputs


class DssModelTests(unittest.TestCase):
    def test_default_case_calculates_inventory_policy(self):
        result = calculate_dss(DSS_DEFAULTS)
        self.assertAlmostEqual(result["annual_demand"], 8760.0)
        self.assertGreater(result["eoq"], 0)
        self.assertGreater(result["reorder_point"], result["safety_stock"])
        self.assertGreater(result["annual_relevant_cost"], 0)

    def test_low_inventory_triggers_order_recommendation(self):
        values = dict(DSS_DEFAULTS)
        values["current_stock"] = 20
        values["on_order_units"] = 0
        result = calculate_dss(values)
        self.assertTrue(result["order_now"])
        self.assertGreater(result["order_quantity"], 0)
        self.assertEqual(result["risk_class"], "danger")

    def test_high_inventory_does_not_trigger_immediate_order(self):
        values = dict(DSS_DEFAULTS)
        values["current_stock"] = 10000
        result = calculate_dss(values)
        self.assertFalse(result["order_now"])
        self.assertEqual(result["order_quantity"], 0)

    def test_simulation_is_deterministic_for_same_inputs(self):
        first = calculate_dss(DSS_DEFAULTS)
        second = calculate_dss(DSS_DEFAULTS)
        self.assertEqual(first["simulation"]["stock_history"], second["simulation"]["stock_history"])
        self.assertEqual(first["simulation"]["order_records"], second["simulation"]["order_records"])

    def test_simulation_uses_requested_horizon(self):
        values = dict(DSS_DEFAULTS)
        values["horizon_days"] = 30
        result = calculate_dss(values)
        self.assertEqual(len(result["simulation"]["stock_history"]), 30)
        self.assertEqual(len(result["simulation"]["demand_history"]), 30)

    def test_chart_is_built_from_simulated_stock(self):
        result = calculate_dss(DSS_DEFAULTS)
        chart = result["simulation"]["chart_svg"]
        self.assertIn("Изменение складского остатка", chart)
        self.assertIn("<polyline", chart)
        self.assertIn("Точка заказа", chart)
        self.assertGreater(len(chart), 1000)

    def test_changing_demand_changes_calculated_values(self):
        first = calculate_dss(DSS_DEFAULTS)
        values = dict(DSS_DEFAULTS)
        values["avg_daily_demand"] = 40
        second = calculate_dss(values)
        self.assertGreater(second["annual_demand"], first["annual_demand"])
        self.assertGreater(second["reorder_point"], first["reorder_point"])

    def test_service_level_changes_safety_stock(self):
        values_90 = dict(DSS_DEFAULTS)
        values_99 = dict(DSS_DEFAULTS)
        values_90["service_level"] = 90
        values_99["service_level"] = 99
        self.assertGreater(calculate_dss(values_99)["safety_stock"], calculate_dss(values_90)["safety_stock"])

    def test_chart_changes_when_simulation_inputs_change(self):
        first = calculate_dss(DSS_DEFAULTS)
        values = dict(DSS_DEFAULTS)
        values["current_stock"] = 80
        second = calculate_dss(values)
        self.assertNotEqual(first["simulation"]["chart_svg"], second["simulation"]["chart_svg"])

    def test_invalid_values_are_rejected(self):
        values = dict(DSS_DEFAULTS)
        values["lead_time_days"] = 0
        with self.assertRaises(ValueError):
            normalize_inputs(values)

    def test_invalid_service_level_is_rejected(self):
        values = dict(DSS_DEFAULTS)
        values["service_level"] = 93
        with self.assertRaises(ValueError):
            normalize_inputs(values)


if __name__ == "__main__":
    unittest.main()
