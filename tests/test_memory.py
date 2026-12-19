import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.memory.store import MemoryConfig, MemoryStore


class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "memory.db"
        self.store = MemoryStore(MemoryConfig(db_path=self.db, retention_days=60))

    def tearDown(self):
        self.tmp.cleanup()

    def test_permanent_requires_approval(self):
        with self.assertRaises(PermissionError):
            self.store.approve_and_store_permanent("name", "Adrian", approved=False)

    def test_permanent_store_list_delete(self):
        self.store.approve_and_store_permanent("name", "Adrian", category="profile", approved=True)
        item = self.store.get_permanent("name")
        self.assertIsNotNone(item)
        self.assertEqual(item["value"], "Adrian")
        items = self.store.list_permanent()
        self.assertEqual(len(items), 1)
        deleted = self.store.delete_permanent("name")
        self.assertEqual(deleted, 1)
        self.assertIsNone(self.store.get_permanent("name"))

    def test_temporary_add_list_and_duplicate(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        a = self.store.add_temporary("note", "likes tea", now=now)
        b = self.store.add_temporary("note", "likes tea", now=now)
        self.assertFalse(a["duplicate"])
        self.assertTrue(b["duplicate"])
        items = self.store.list_temporary(now=now)
        self.assertEqual(len(items), 1)

    def test_temporary_expiration_and_cleanup(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.store.add_temporary("note", "old", now=now)
        # not expired at +59 days
        items = self.store.list_temporary(now=now + timedelta(days=59))
        self.assertEqual(len(items), 1)
        # expired at +61 days
        items2 = self.store.list_temporary(now=now + timedelta(days=61))
        self.assertEqual(len(items2), 0)
        removed = self.store.cleanup_expired_temporary(now=now + timedelta(days=61))
        self.assertEqual(removed, 1)

    def test_cleanup_never_deletes_permanent(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.store.approve_and_store_permanent("city", "Kochi", approved=True)
        self.store.add_temporary("note", "temp", now=now)
        removed = self.store.cleanup_expired_temporary(now=now + timedelta(days=61))
        self.assertEqual(removed, 1)
        self.assertIsNotNone(self.store.get_permanent("city"))

    def test_forget_and_clear_temporary(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.store.add_temporary("note", "remember my tea", now=now)
        self.store.add_temporary("note", "remember my coffee", now=now)
        removed = self.store.forget_temporary(contains="tea")
        self.assertEqual(removed, 1)
        remaining = self.store.list_temporary(now=now)
        self.assertEqual(len(remaining), 1)
        cleared = self.store.clear_temporary()
        self.assertEqual(cleared, 1)

    def test_sensitive_guard(self):
        with self.assertRaises(ValueError):
            self.store.add_temporary("note", "my password is 1234")
        with self.assertRaises(ValueError):
            self.store.approve_and_store_permanent("secret", "api_key=abc", approved=True)

    def test_export_contains_both_namespaces(self):
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.store.approve_and_store_permanent("name", "Adrian", approved=True)
        self.store.add_temporary("note", "temp", now=now)
        data = self.store.export_all(now=now)
        self.assertIn("permanent_memory", data)
        self.assertIn("temporary_memory", data)
        self.assertEqual(len(data["permanent_memory"]), 1)
        self.assertEqual(len(data["temporary_memory"]), 1)


if __name__ == "__main__":
    unittest.main()
