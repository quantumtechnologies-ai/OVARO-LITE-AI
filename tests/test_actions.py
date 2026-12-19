import unittest

from core.actions import ActionExecutor, ActionRegistry
from core.actions.builtin import register_builtin_actions
from core.types import ActionRequest, ActionResult, ActionStatus


class ActionExecutorTests(unittest.TestCase):
    def setUp(self):
        self.registry = ActionRegistry()
        register_builtin_actions(self.registry)
        self.executor = ActionExecutor(self.registry)

    def test_unregistered_action_is_unsupported(self):
        result = self.executor.execute(ActionRequest(intent="do_magic", target="now"), confirmed=True)
        self.assertEqual(result.status, ActionStatus.UNSUPPORTED)
        self.assertEqual(result.intent, "do_magic")

    def test_get_time_executes_without_confirmation(self):
        req = self.executor.build_request("get_time")
        self.assertFalse(req.requires_confirmation)
        result = self.executor.execute(req, confirmed=False)
        self.assertEqual(result.status, ActionStatus.OK)
        self.assertIn("current time", result.message.lower())
        self.assertIn("iso_time", result.data)

    def test_side_effect_action_requires_confirmation(self):
        req = self.executor.build_request("open_app", "Settings")
        self.assertTrue(req.requires_confirmation)
        result = self.executor.execute(req, confirmed=False)
        self.assertEqual(result.status, ActionStatus.NEEDS_CONFIRMATION)

    def test_confirmed_side_effect_action_is_honest_unsupported(self):
        req = self.executor.build_request("open_app", "Settings")
        result = self.executor.execute(req, confirmed=True)
        self.assertEqual(result.status, ActionStatus.UNSUPPORTED)
        self.assertIn("not implemented", result.message.lower())
        self.assertNotEqual(result.status, ActionStatus.OK)

    def test_call_and_search_are_not_faked(self):
        for intent, target in [("call_contact", "Mom"), ("web_search", "physics")]:
            req = self.executor.build_request(intent, target)
            self.assertTrue(req.requires_confirmation)
            result = self.executor.execute(req, confirmed=True)
            self.assertEqual(result.status, ActionStatus.UNSUPPORTED)
            self.assertFalse(result.ok)

    def test_battery_and_internet_are_honest_unsupported(self):
        for intent in ("get_battery", "check_internet"):
            req = self.executor.build_request(intent)
            self.assertFalse(req.requires_confirmation)
            result = self.executor.execute(req, confirmed=False)
            self.assertEqual(result.status, ActionStatus.UNSUPPORTED)
            self.assertIn("not", result.message.lower())

    def test_handler_exception_is_caught_safely(self):
        registry = ActionRegistry()

        def boom(request):
            raise RuntimeError("boom")

        registry.register("explode", boom, requires_confirmation=False)
        executor = ActionExecutor(registry)
        result = executor.execute(ActionRequest(intent="explode"), confirmed=False)
        self.assertEqual(result.status, ActionStatus.ERROR)
        self.assertIn("safely", result.message.lower())

    def test_invalid_handler_result_is_error(self):
        registry = ActionRegistry()
        registry.register("bad", lambda request: "not-a-result", requires_confirmation=False)
        executor = ActionExecutor(registry)
        result = executor.execute(ActionRequest(intent="bad"), confirmed=False)
        self.assertEqual(result.status, ActionStatus.ERROR)


if __name__ == "__main__":
    unittest.main()
