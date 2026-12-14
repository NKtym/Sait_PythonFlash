import unittest
from datetime import date

from project_plan import PROJECT_TASKS, PROJECT_RESOURCES, calculate_project_summary, task_duration


class ProjectPlanTests(unittest.TestCase):
    def test_initial_plan_contains_all_work_stages(self):
        summary = calculate_project_summary(today=date(2026, 12, 14))
        self.assertEqual(summary["task_count"], 12)
        self.assertEqual(summary["completed_count"], 8)
        self.assertEqual(summary["doing_count"], 1)
        self.assertEqual(summary["todo_count"], 3)

    def test_task_duration_is_inclusive(self):
        self.assertEqual(task_duration(PROJECT_TASKS[0]), 3)

    def test_all_tasks_have_resource_and_valid_dates(self):
        names = {resource["name"] for resource in PROJECT_RESOURCES}
        for task in PROJECT_TASKS:
            self.assertIn(task["owner"], names)
            self.assertGreaterEqual(task_duration(task), 1)
            self.assertGreaterEqual(task["progress"], 0)
            self.assertLessEqual(task["progress"], 100)

    def test_progress_uses_effort_weighting(self):
        tasks = [
            {"id": 1, "start": "2026-01-01", "end": "2026-01-01", "effort": 10, "progress": 100, "status": "done", "owner": "X"},
            {"id": 2, "start": "2026-01-01", "end": "2026-01-01", "effort": 30, "progress": 0, "status": "todo", "owner": "X"},
        ]
        resources = [{"name": "X", "capacity": 1.0, "role": "Test"}]
        summary = calculate_project_summary(tasks, resources, date(2026, 1, 1))
        self.assertEqual(summary["progress"], 25.0)

    def test_resource_overload_is_detected(self):
        tasks = [
            {"id": 1, "start": "2026-01-01", "end": "2026-01-01", "effort": 10, "progress": 0, "status": "todo", "owner": "X"},
        ]
        resources = [{"name": "X", "capacity": 0.5, "role": "Test"}]
        summary = calculate_project_summary(tasks, resources, date(2026, 1, 1))
        self.assertTrue(summary["resource_loads"]["X"]["overloaded"])

    def test_overdue_tasks_are_counted(self):
        tasks = [
            {"id": 1, "start": "2026-12-01", "end": "2026-12-02", "effort": 8, "progress": 50, "status": "doing", "owner": "X"},
            {"id": 2, "start": "2026-12-01", "end": "2026-12-02", "effort": 8, "progress": 100, "status": "done", "owner": "X"},
        ]
        resources = [{"name": "X", "capacity": 1.0, "role": "Test"}]
        summary = calculate_project_summary(tasks, resources, date(2026, 12, 5))
        self.assertEqual(summary["overdue_count"], 1)


if __name__ == "__main__":
    unittest.main()
