import tempfile
import unittest
from pathlib import Path

from core.memory.store import MemoryConfig, MemoryStore
from core.orchestrator import Orchestrator, OrchestratorConfig
from core.scheduler.session import SessionManager


class FakeClock:
    def __init__(self, value=0.0):
        self.value = value
    def __call__(self):
        return self.value
    def advance(self, s):
        self.value += s


class MemoryIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db = Path(self.tmp.name) / "mem.db"
        self.clock = FakeClock()
        session = SessionManager(timeout=300, clock=self.clock)
        mem = MemoryStore(MemoryConfig(db_path=db, retention_days=60))
        self.o = Orchestrator(config=OrchestratorConfig(), session=session, memory=mem)
        self.o.handle_text("hey ovaro")

    def tearDown(self):
        self.tmp.cleanup()

    def test_remember_and_show_temporary_memory(self):
        r = self.o.handle_text("remember this: my favorite color is blue")
        self.assertIn("temporarily", r.text.lower())
        s = self.o.handle_text("what do you remember?")
        self.assertIn("temporary memory items: 1", s.text.lower())

    def test_clear_temporary_requires_confirmation(self):
        self.o.handle_text("remember this: temp note")
        p = self.o.handle_text("clear temporary memory")
        self.assertIn("yes/no", p.text.lower())
        c = self.o.handle_text("yes")
        self.assertIn("cleared 1", c.text.lower())
        s = self.o.handle_text("what do you remember?")
        self.assertIn("temporary memory items: 0", s.text.lower())

    def test_delete_permanent_requires_confirmation(self):
        # store permanent directly (approved) then delete via command
        self.o.memory.approve_and_store_permanent("name", "Adrian", approved=True)
        p = self.o.handle_text("delete my permanent profile")
        self.assertIn("cannot be undone", p.text.lower())
        r = self.o.handle_text("yes")
        self.assertIn("deleted 1", r.text.lower())
        self.assertIsNone(self.o.memory.get_permanent("name"))

    def test_memory_failure_does_not_crash(self):
        self.o.memory = None
        r = self.o.handle_text("what do you remember?")
        self.assertIn("unavailable", r.text.lower())


if __name__ == "__main__":
    unittest.main()
