"""Offline unit tests for the three project tools; no Gemini key is required."""

import unittest

from tools import calculate_schedule, draft_study_plan, lookup_topic


class ToolTests(unittest.TestCase):
    def test_lookup_sliding_window(self):
        result = lookup_topic.invoke({"topic": "sliding window"})
        self.assertIn("Sliding Window", result)
        self.assertIn("estimated study hours: 8", result)

    def test_lookup_unknown_topic_is_honest(self):
        result = lookup_topic.invoke({"topic": "quantum sorting"})
        self.assertIn("No roadmap entry found", result)

    def test_lookup_rejects_empty_input(self):
        result = lookup_topic.invoke({"topic": "   "})
        self.assertIn("Invalid topic", result)

    def test_schedule_feasible(self):
        result = calculate_schedule.invoke({"estimated_hours": 8, "hours_per_day": 2, "target_days": 5})
        self.assertIn("result=feasible", result)
        self.assertIn("buffer=2.0 hours", result)

    def test_schedule_reports_shortfall(self):
        result = calculate_schedule.invoke({"estimated_hours": 8, "hours_per_day": 1, "target_days": 5})
        self.assertIn("not feasible", result)
        self.assertIn("shortfall=3.0 hours", result)

    def test_schedule_rejects_bad_hours(self):
        result = calculate_schedule.invoke({"estimated_hours": 8, "hours_per_day": 0, "target_days": 5})
        self.assertIn("Invalid hours_per_day", result)

    def test_draft_plan_has_each_day(self):
        result = draft_study_plan.invoke({
            "topic": "Sliding Window",
            "key_patterns": "fixed-size windows;variable-size windows;frequency tracking",
            "estimated_hours": 8,
            "hours_per_day": 2,
            "target_days": 5,
        })
        for day in range(1, 6):
            self.assertIn(f"Day {day} (", result)
        self.assertIn("Draft plan for Sliding Window", result)

    def test_draft_plan_flags_infeasible_window(self):
        result = draft_study_plan.invoke({
            "topic": "Sliding Window",
            "key_patterns": "fixed-size windows",
            "estimated_hours": 8,
            "hours_per_day": 1,
            "target_days": 5,
        })
        self.assertIn("Scope warning", result)
        self.assertIn("short by 3.0 hours", result)


if __name__ == "__main__":
    unittest.main()
