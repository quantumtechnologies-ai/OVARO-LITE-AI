import unittest

from core.intent.engine import understand
from core.scheduler.session import SessionManager

class FakeClock:
    def __init__(self):
        self.value = 0

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


class OvaroCoreTests(unittest.TestCase):
    def test_open_app(self):
        result = understand("Open Instagram")
        self.assertEqual(result["intent"], "open_app")
        self.assertEqual(result["target"], "instagram")

    def test_call_contact(self):
        result = understand("Call Mom")
        self.assertEqual(result["intent"], "call_contact")
        self.assertEqual(result["target"], "mom")

    def test_web_search(self):
        result = understand("Search physics")
        self.assertEqual(result["intent"], "web_search")

    def test_session_timeout(self):
        clock = FakeClock()
        session = SessionManager(timeout=300, clock=clock)

        session.wake()
        self.assertTrue(session.active)

        clock.advance(299)
        self.assertFalse(session.check_timeout())

        clock.advance(1)
        self.assertTrue(session.check_timeout())
        self.assertFalse(session.active)

    def test_activity_resets_timeout(self):
        clock = FakeClock()
        session = SessionManager(timeout=300, clock=clock)

        session.wake()
        clock.advance(200)
        session.touch()
        clock.advance(200)

        self.assertFalse(session.check_timeout())

        clock.advance(100)
        self.assertTrue(session.check_timeout())


if __name__ == "__main__":
    unittest.main()
