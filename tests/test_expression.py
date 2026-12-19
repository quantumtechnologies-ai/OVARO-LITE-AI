import re
import unittest

from core.conversation.expression import (Category, ExpressionConfig,
                                           ExpressionEngine, Tone, detect_tone)
from core.conversation.expression.library import (LIBRARY, REQUIRED_MINIMUMS,
                                                  SAFE_CATEGORIES)

SLANG = re.compile(r"\b(bro|bruh|yo+|ayy|lmao|hell|nah|crazy|wild|lol|say less)\b", re.I)
ACTION_CLAIMS = re.compile(
    r"\b(done|finished|completed|opened|sent|turned|installed|saved|deleted|launched)\b", re.I)
RISKY = (Category.HUMOR, Category.SURPRISE, Category.CASUAL, Category.ACK, Category.POSITIVE)


class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t


class LibraryTests(unittest.TestCase):
    def test_required_minimums(self):
        for cat, need in REQUIRED_MINIMUMS.items():
            self.assertGreaterEqual(LIBRARY[cat].combinations, need, cat)
        self.assertGreaterEqual(
            sum(LIBRARY[c].combinations for c in REQUIRED_MINIMUMS), 10000)

    def test_safe_pools_have_no_slang(self):
        for cat in SAFE_CATEGORIES:
            for slot in LIBRARY[cat].slots:
                for frag in slot:
                    self.assertIsNone(SLANG.search(frag), frag)

    def test_no_action_completion_claims(self):
        for pool in LIBRARY.values():
            for slot in pool.slots:
                for frag in slot:
                    self.assertIsNone(ACTION_CLAIMS.search(frag), frag)

    def test_no_duplicate_fragments_in_slot(self):
        for pool in LIBRARY.values():
            for slot in pool.slots:
                self.assertEqual(len(slot), len(set(slot)))


class EngineTests(unittest.TestCase):
    def test_seed_is_deterministic(self):
        a, b = ExpressionEngine(seed=7), ExpressionEngine(seed=7)
        self.assertEqual([a.wake_greeting() for _ in range(20)],
                         [b.wake_greeting() for _ in range(20)])

    def test_no_repeat_within_combo_window(self):
        e = ExpressionEngine(seed=1)
        for _ in range(200):
            e.wake_greeting()
        idxs = [i for c, i in e._log if c == "wake"]
        self.assertEqual(len(idxs), len(set(idxs)))

    def test_slot_fragments_not_reused_in_window(self):
        e = ExpressionEngine(seed=2)
        for _ in range(60):
            e.wake_greeting()
        seq = [i[0] for c, i in e._log if c == "wake"]
        for n in range(len(seq)):
            window = seq[max(0, n - 6):n]
            self.assertNotIn(seq[n], window)

    def test_no_consecutive_same_first_word(self):
        e = ExpressionEngine(seed=3)
        prev = None
        for _ in range(300):
            first = e.wake_greeting().split()[0].lower().strip(".,!?")
            self.assertNotEqual(first, prev)
            prev = first

    def test_serious_tones_never_get_slang_or_jokes(self):
        e = ExpressionEngine(user_name="Adrian", seed=4)
        for tone in (Tone.SERIOUS, Tone.FRUSTRATED, Tone.CONFUSED, Tone.TECHNICAL):
            for cat in RISKY:
                for _ in range(100):
                    r = e.express(cat, tone)
                    self.assertIn(r.category, SAFE_CATEGORIES)
                    self.assertIsNone(SLANG.search(r.text), r.text)

    def test_exhausted_pool_falls_back_gracefully(self):
        e = ExpressionEngine(seed=5)
        for _ in range(3000):                      # CALM has only 150 combos
            self.assertTrue(e.express(Category.CALM).text)

    def test_tiny_config_never_crashes(self):
        cfg = ExpressionConfig(slot_memory=0, combo_memory=0, max_retries=1)
        e = ExpressionEngine(config=cfg, seed=6)
        for cat in Category:
            self.assertTrue(e.express(cat).text)

    def test_name_is_rationed_and_never_logged(self):
        e = ExpressionEngine(user_name="Adrian", seed=8)
        named = [("Adrian" in e.wake_greeting()) for _ in range(300)]
        for i, v in enumerate(named):
            if v:
                self.assertFalse(any(named[i + 1:i + 1 + e.config.name_gap]))
        self.assertNotIn("Adrian", str(e._log))
        self.assertNotIn("{name}", e.wake_greeting())

    def test_reset_session_clears_history_and_gate(self):
        e = ExpressionEngine(seed=9)
        e.wake_greeting()
        e.ask_confirmation("x", "Want me to?")
        e.reset_session()
        self.assertEqual(len(e._log), 0)
        self.assertIsNone(e.interpret_reply("yes"))


class ConfirmationTests(unittest.TestCase):
    def test_yes_no_ignored_without_question(self):
        e = ExpressionEngine()
        self.assertIsNone(e.interpret_reply("yes"))
        self.assertIsNone(e.interpret_reply("no"))

    def test_yes_and_no_after_question(self):
        e = ExpressionEngine()
        e.ask_confirmation("call_mom", "Call Mom?")
        self.assertEqual(e.interpret_reply("Yeah!"), ("call_mom", True))
        self.assertIsNone(e.interpret_reply("yes"))   # consumed
        e.ask_confirmation("call_mom", "Call Mom?")
        self.assertEqual(e.interpret_reply("nope."), ("call_mom", False))

    def test_ambiguous_stays_pending_then_times_out(self):
        clock = Clock()
        e = ExpressionEngine(clock=clock)
        e.ask_confirmation("t", "Sure?")
        self.assertIsNone(e.interpret_reply("what time is it"))
        self.assertTrue(e.gate.pending)
        clock.t = 31
        self.assertIsNone(e.interpret_reply("yes"))
        self.assertFalse(e.gate.pending)


class ToneTests(unittest.TestCase):
    def test_detection(self):
        cases = {
            "lol that's funny": Tone.PLAYFUL,
            "this is not working again": Tone.FRUSTRATED,
            "I don't understand": Tone.CONFUSED,
            "I passed my exam": Tone.HAPPY,
            "pip install gives an error": Tone.TECHNICAL,
            "I'm really worried about this": Tone.SERIOUS,
            "what time is it": Tone.NEUTRAL,
        }
        for text, tone in cases.items():
            self.assertEqual(detect_tone(text), tone, text)

    def test_user_text_drives_resolution(self):
        e = ExpressionEngine(seed=10)
        self.assertEqual(e.express(Category.HUMOR, user_text="ugh, not working").category,
                         Category.CALM)


if __name__ == "__main__":
    unittest.main()
