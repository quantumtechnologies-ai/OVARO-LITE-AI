import unittest

from core.conversation.expression import (
    Category, ExpressionConfig, ExpressionEngine, Tone
)
from core.conversation.expression.library import LIBRARY


class Clock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


class ConfigurationTests(unittest.TestCase):
    def test_default_configuration(self):
        config = ExpressionConfig()
        self.assertGreater(config.slot_memory, 0)
        self.assertGreater(config.combo_memory, 0)
        self.assertGreater(config.max_retries, 0)
        self.assertGreaterEqual(config.name_gap, 0)
        self.assertGreater(config.session_log, 0)
        self.assertGreater(config.confirm_timeout_s, 0)

    def test_zero_memory_configuration_does_not_crash(self):
        engine = ExpressionEngine(
            config=ExpressionConfig(
                slot_memory=0,
                combo_memory=0,
                max_retries=1
            ),
            seed=10
        )
        for category in Category:
            self.assertTrue(engine.express(category).text)


class InputTests(unittest.TestCase):
    def test_empty_user_text_uses_neutral_tone(self):
        engine = ExpressionEngine(seed=11)
        result = engine.express(
            Category.ACK,
            user_text=""
        )
        self.assertEqual(result.tone, Tone.NEUTRAL)

    def test_explicit_tone_overrides_text_detection(self):
        engine = ExpressionEngine(seed=12)
        result = engine.express(
            Category.HUMOR,
            tone=Tone.SERIOUS,
            user_text="lol, that's funny"
        )
        self.assertEqual(result.tone, Tone.SERIOUS)
        self.assertEqual(result.category, Category.THOUGHTFUL)


class ConfirmationBoundaryTests(unittest.TestCase):
    def test_confirmation_valid_at_exact_timeout_boundary(self):
        clock = Clock()
        engine = ExpressionEngine(
            clock=clock,
            config=ExpressionConfig(confirm_timeout_s=30)
        )
        engine.ask_confirmation("test", "Continue?")
        clock.value = 30
        self.assertEqual(
            engine.interpret_reply("yes"),
            ("test", True)
        )

    def test_confirmation_expires_after_timeout(self):
        clock = Clock()
        engine = ExpressionEngine(clock=clock)
        engine.ask_confirmation("test", "Continue?")
        clock.value = 30.01
        self.assertIsNone(engine.interpret_reply("yes"))

    def test_rearming_replaces_old_token(self):
        engine = ExpressionEngine()
        engine.ask_confirmation("first", "First?")
        engine.ask_confirmation("second", "Second?")
        self.assertEqual(
            engine.interpret_reply("yes"),
            ("second", True)
        )


class LibraryIntegrityTests(unittest.TestCase):
    def test_all_categories_have_nonempty_pools(self):
        self.assertEqual(set(LIBRARY), set(Category))
        for category, pool in LIBRARY.items():
            self.assertTrue(pool.slots, category)
            for slot in pool.slots:
                self.assertTrue(slot, category)
                for fragment in slot:
                    self.assertIsInstance(fragment, str)
                    self.assertTrue(fragment.strip())

    def test_all_combinations_are_positive(self):
        for category, pool in LIBRARY.items():
            self.assertGreater(pool.combinations, 0, category)


class SessionTests(unittest.TestCase):
    def test_reset_clears_last_expression(self):
        engine = ExpressionEngine(seed=13)
        engine.wake_greeting()
        self.assertIsNotNone(engine.last)
        engine.reset_session()
        self.assertIsNone(engine.last)

    def test_exhausted_categories_continue_producing_text(self):
        engine = ExpressionEngine(seed=14)
        for _ in range(500):
            result = engine.express(Category.CALM)
            self.assertIsInstance(result.text, str)
            self.assertTrue(result.text.strip())


if __name__ == "__main__":
    unittest.main()
