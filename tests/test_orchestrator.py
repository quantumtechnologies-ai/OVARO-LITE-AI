import unittest

from core.orchestrator import Orchestrator, OrchestratorConfig
from core.scheduler.session import SessionManager
from core.types import ActionStatus


class FakeClock:
    def __init__(self, value=0.0):
        self.value = value

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += seconds


class OrchestratorTests(unittest.TestCase):
    def make_orchestrator(self, timeout=300):
        self.clock = FakeClock()
        session = SessionManager(timeout=timeout, clock=self.clock)
        return Orchestrator(config=OrchestratorConfig(timeout_seconds=timeout), session=session)

    def test_wake_and_sleep(self):
        o = self.make_orchestrator()
        self.assertEqual(o.handle_text("hello").text, "")
        wake = o.handle_text("Hey Ovaro")
        self.assertTrue(wake.text)
        self.assertEqual(wake.intent, "wake")
        sleep = o.handle_text("sleep")
        self.assertIn("quiet", sleep.text.lower())
        self.assertTrue(sleep.asleep)

    def test_timeout_clears_pending_confirmation(self):
        o = self.make_orchestrator(timeout=10)
        o.handle_text("hey ovaro")
        first = o.handle_text("open settings")
        self.assertEqual(first.action.status, ActionStatus.NEEDS_CONFIRMATION)
        self.clock.advance(11)
        # timeout triggers on next input; pending should be cleared
        resp = o.handle_text("yes")
        # asleep after timeout, and should not execute the old action
        self.assertTrue(resp.asleep)
        self.assertIsNone(resp.action)
        self.assertIsNone(o.pending_action)

    def test_side_effect_action_requires_confirmation_then_cancel(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        prompt = o.handle_text("open settings")
        self.assertEqual(prompt.action.status, ActionStatus.NEEDS_CONFIRMATION)
        self.assertIn("yes/no", prompt.text.lower())
        cancelled = o.handle_text("no")
        self.assertEqual(cancelled.action.status, ActionStatus.CANCELLED)
        self.assertIn("cancel", cancelled.text.lower())
        self.assertIsNone(o.pending_action)

    def test_side_effect_action_confirmed_returns_honest_unsupported(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        o.handle_text("call mom")
        confirmed = o.handle_text("yes")
        self.assertEqual(confirmed.action.status, ActionStatus.UNSUPPORTED)
        self.assertIn("not implemented", confirmed.text.lower())
        self.assertNotIn("calling now", confirmed.text.lower())

    def test_ambiguous_reply_keeps_confirmation_pending(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        o.handle_text("search physics")
        ambiguous = o.handle_text("maybe later")
        self.assertEqual(ambiguous.action.status, ActionStatus.NEEDS_CONFIRMATION)
        self.assertIsNotNone(o.pending_action)
        # can still cancel explicitly
        cancelled = o.handle_text("no")
        self.assertEqual(cancelled.action.status, ActionStatus.CANCELLED)

    def test_get_time_is_safe_local_action(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        resp = o.handle_text("what time is it")
        self.assertEqual(resp.action.status, ActionStatus.OK)
        self.assertIn("current time", resp.text.lower())

    def test_unsupported_status_intents_are_honest(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        battery = o.handle_text("check battery")
        self.assertEqual(battery.action.status, ActionStatus.UNSUPPORTED)
        internet = o.handle_text("is my internet connected")
        self.assertEqual(internet.action.status, ActionStatus.UNSUPPORTED)

    def test_unknown_and_empty(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        unknown = o.handle_text("blorp zzz")
        self.assertEqual(unknown.intent, "unknown")
        self.assertTrue(unknown.text)
        empty = o.handle_text("   ")
        self.assertEqual(empty.intent, "empty")
        self.assertTrue(empty.text)

    def test_exit_sets_should_exit(self):
        o = self.make_orchestrator()
        o.handle_text("hey ovaro")
        resp = o.handle_text("exit")
        self.assertTrue(resp.should_exit)
        self.assertTrue(resp.asleep)


if __name__ == "__main__":
    unittest.main()
