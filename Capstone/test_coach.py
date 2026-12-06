import random
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from coach import Coach, calculate


class CoachTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "progress.json"
        self.coach = Coach(self.path, random.Random(7))

    def grade(self, offset=0):
        _, a, b = self.coach.exercise
        return self.coach.respond(str(int(calculate(self.coach.topic, a, b)) + offset))

    def test_promotion_and_wrong_answer_reward(self):
        for _ in range(2):
            self.assertIn("Level 1", self.coach.respond("next"))
            self.grade()
        self.assertIn("Level 2", self.coach.respond("next"))
        self.assertIn("Reward -1", self.grade(1))
        self.assertEqual(self.coach.memory["addition"][1], -1)

    def test_hinted_success_has_zero_reward(self):
        self.coach.respond("Let me practice multiplication")
        self.assertIn("equal groups", self.coach.respond("hint"))
        self.assertIn("Reward +0", self.grade())

    def test_progress_survives_restart(self):
        self.coach.respond("next")
        self.grade()
        reopened = Coach(self.path, random.Random(7))
        self.assertEqual(reopened.memory["addition"], [1, 0, 0])

    def test_invalid_requests_preserve_exercise(self):
        self.coach.respond("practice subtraction")
        before = self.coach.exercise
        for request in ("run arbitrary code", "open external websites", "1234567", "x"*121):
            self.assertIn("arithmetic practice only", self.coach.respond(request))
            self.assertEqual(before, self.coach.exercise)

    def test_missing_hint_falls_back(self):
        self.coach.hints = self.path.with_name("missing.sql")
        self.coach.respond("next")
        self.assertIn("number line", self.coach.respond("hint"))
        self.assertIn("Correct", self.grade())

    def test_calculator_failure_keeps_question(self):
        def unavailable(*args):
            raise OSError("unavailable")
        self.coach.calculator = unavailable
        self.coach.respond("next")
        before = self.coach.exercise
        self.assertIn("Retry", self.grade())
        self.assertEqual(before, self.coach.exercise)
        self.assertEqual(self.coach.memory["addition"], [0, 0, 0])

    def test_bad_profile_starts_fresh(self):
        self.path.write_text("null", encoding="utf-8")
        self.assertIn("fresh profile", Coach(self.path, random.Random(7)).notice)

    def test_save_failure_keeps_session_score(self):
        self.coach.path = self.path.parent / "missing" / "progress.json"
        self.coach.respond("next")
        self.assertIn("could not be saved", self.grade())
        self.assertEqual(self.coach.memory["addition"], [1, 0, 0])

    def test_calculator_all_topics(self):
        self.assertEqual([calculate(t, 8, 3) for t in
                          ("addition", "subtraction", "multiplication")], [11, 5, 24])

    def test_grading_requires_active_problem(self):
        self.assertIn("Start an exercise first", self.coach.respond("my answer is 14"))
        self.coach.respond("practice addition")
        self.grade()
        self.assertIn("Start an exercise first", self.coach.respond("14"))


if __name__ == "__main__":
    unittest.main()


