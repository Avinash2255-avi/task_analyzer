from django.test import TestCase
from datetime import date, timedelta
from .scoring import analyze_tasks

class ScoringTests(TestCase):
    def test_overdue_task_gets_higher_score(self):
        today = date.today()
        tasks = [
            {
                "id": 1,
                "title": "Overdue",
                "due_date": (today - timedelta(days=1)).isoformat(),
                "importance": 5,
                "estimated_hours": 3,
                "dependencies": [],
            },
            {
                "id": 2,
                "title": "Future",
                "due_date": (today + timedelta(days=5)).isoformat(),
                "importance": 5,
                "estimated_hours": 3,
                "dependencies": [],
            },
        ]
        scored = analyze_tasks(tasks, strategy="deadline_driven")
        self.assertEqual(scored[0]["title"], "Overdue")

    def test_high_importance_beats_low_importance(self):
        today = date.today().isoformat()
        tasks = [
            {
                "id": 1,
                "title": "Low importance",
                "due_date": today,
                "importance": 3,
                "estimated_hours": 2,
                "dependencies": [],
            },
            {
                "id": 2,
                "title": "High importance",
                "due_date": today,
                "importance": 9,
                "estimated_hours": 2,
                "dependencies": [],
            },
        ]
        scored = analyze_tasks(tasks, strategy="high_impact")
        self.assertEqual(scored[0]["title"], "High importance")

    def test_fastest_wins_prefers_quick_task(self):
        today = date.today().isoformat()
        tasks = [
            {
                "id": 1,
                "title": "Long task",
                "due_date": today,
                "importance": 7,
                "estimated_hours": 8,
                "dependencies": [],
            },
            {
                "id": 2,
                "title": "Quick task",
                "due_date": today,
                "importance": 7,
                "estimated_hours": 1,
                "dependencies": [],
            },
        ]
        scored = analyze_tasks(tasks, strategy="fastest_wins")
        self.assertEqual(scored[0]["title"], "Quick task")
