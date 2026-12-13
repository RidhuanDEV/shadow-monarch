import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from compare_action import assess


class ActionTests(unittest.TestCase):
    def setUp(self):
        self.expected = dict(route="/login", role="guest", action="reject invalid credentials",
                             httpStatus=401, visibleState="error alert", sessionPresent=False)
        self.capture = dict(self.expected, environment="reachable", uncaughtPageErrors=[], consoleErrors=[])

    def test_health_and_injection(self):
        capture = dict(self.expected, environment="reachable")
        self.assertEqual(assess(self.expected, capture)["status"], "ACTION_ONLY")
        capture["uncaughtPageErrors"] = ["error"]
        self.assertEqual(assess(self.expected, capture)["status"], "FAIL")
        self.capture.update(faultInjection=True, hitCount=0)
        self.assertEqual(assess(self.expected, self.capture)["status"], "INSUFFICIENT_EVIDENCE")

    def test_unreachable_injection_and_shared_state(self):
        expected = dict(self.expected, faultInjection=True)
        self.assertEqual(assess(expected, self.capture)["status"], "INSUFFICIENT_EVIDENCE")
        self.capture.update(faultInjection=True, hitCount=1, fixtureIsolated=False)
        self.assertEqual(assess(expected, self.capture)["status"], "BLOCKED_FIXTURE_ISOLATION")
        self.capture.update(fixtureIsolated=True)
        self.assertEqual(assess(expected, self.capture)["status"], "PASS")

    def test_expected_rejection(self):
        self.assertEqual(assess(self.expected, self.capture)["status"], "PASS")

    def test_blank_ui_and_wrong_session_type(self):
        self.capture.update(visibleState="blank", sessionPresent=0)
        self.assertEqual(assess(self.expected, self.capture)["failed"], ["sessionPresent", "visibleState"])

    def test_incomplete_capture(self):
        del self.capture["httpStatus"]
        self.assertEqual(assess(self.expected, self.capture)["status"], "BLOCKED")

    def test_wrong_target(self):
        self.capture.update(route="/other")
        self.assertEqual(assess(self.expected, self.capture)["status"], "BLOCKED")

    def test_environment_failure(self):
        self.capture.update(environment="unreachable")
        self.assertEqual(assess(self.expected, self.capture)["status"], "BLOCKED")

    def test_invalid_oracle(self):
        with self.assertRaises(ValueError):
            assess(dict(self.expected, sessionPresent="false"), self.capture)
