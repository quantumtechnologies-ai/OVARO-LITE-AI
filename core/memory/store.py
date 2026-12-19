"""Local-first memory store for OVARO LITE AI.

- Permanent memory: user-approved essential info only, survives temp cleanup.
- Temporary memory: SQLite-persisted context with 60-day retention.
- No secrets/passwords/tokens/API keys should be stored.
- Sensitive values are not logged by this module.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from contextlib import contextmanager


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _utc_now_iso() -> str:
    return _utc_now().isoformat(timespec="seconds")


def _parse_iso(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


@dataclass
class MemoryConfig:
    db_path: Path
    retention_days: int = 60
    max_temp_items: int = 500


class MemoryStore:
    def __init__(self, config: MemoryConfig):
        self.config = config
        self.config.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(str(self.config.db_path), timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA journal_mode=WAL")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS permanent_memory (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'profile',
                    approved INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS temporary_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    content TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_temp_expires ON temporary_memory(expires_at)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_temp_created ON temporary_memory(created_at)"
            )

    def close(self) -> None:
        # Connections are short-lived; method exists for lifecycle compatibility.
        return None

    # -------------------- Permanent memory --------------------
    def approve_and_store_permanent(self, key: str, value: str, category: str = "profile",
                                    approved: bool = False) -> Dict[str, Any]:
        if not approved:
            raise PermissionError("Permanent memory requires explicit user approval.")
        key = (key or "").strip()
        value = (value or "").strip()
        if not key or not value:
            raise ValueError("Permanent memory key and value are required.")
        self._guard_sensitive(value)
        now = _utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO permanent_memory(key, value, category, approved, created_at, updated_at)
                VALUES (?, ?, ?, 1, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value=excluded.value,
                    category=excluded.category,
                    approved=1,
                    updated_at=excluded.updated_at
                """,
                (key, value, category, now, now),
            )
        return {"key": key, "category": category, "approved": True, "updated_at": now}

    def get_permanent(self, key: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT key, value, category, approved, created_at, updated_at FROM permanent_memory WHERE key=?",
                (key,),
            ).fetchone()
        return dict(row) if row else None

    def list_permanent(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT key, value, category, approved, created_at, updated_at FROM permanent_memory ORDER BY key"
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_permanent(self, key: Optional[str] = None, delete_all: bool = False) -> int:
        with self._connect() as conn:
            if delete_all:
                cur = conn.execute("DELETE FROM permanent_memory")
                return cur.rowcount or 0
            if not key:
                raise ValueError("key is required unless delete_all=True")
            cur = conn.execute("DELETE FROM permanent_memory WHERE key=?", (key,))
            return cur.rowcount or 0

    # -------------------- Temporary memory --------------------
    def add_temporary(self, kind: str, content: str, metadata: Optional[Dict[str, Any]] = None,
                      now: Optional[datetime] = None) -> Dict[str, Any]:
        content = (content or "").strip()
        kind = (kind or "note").strip()
        if not content:
            raise ValueError("Temporary memory content is required.")
        self._guard_sensitive(content)
        now_dt = now.astimezone(timezone.utc) if now else _utc_now()
        expires = now_dt + timedelta(days=self.config.retention_days)
        meta_json = json.dumps(metadata or {}, ensure_ascii=False, sort_keys=True)
        with self._connect() as conn:
            # simple duplicate detection: same kind+content not expired
            existing = conn.execute(
                """
                SELECT id FROM temporary_memory
                WHERE kind=? AND content=? AND expires_at > ?
                LIMIT 1
                """,
                (kind, content, now_dt.isoformat(timespec="seconds")),
            ).fetchone()
            if existing:
                return {"id": int(existing["id"]), "duplicate": True, "expires_at": expires.isoformat(timespec="seconds")}

            cur = conn.execute(
                """
                INSERT INTO temporary_memory(kind, content, metadata, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (kind, content, meta_json, now_dt.isoformat(timespec="seconds"), expires.isoformat(timespec="seconds")),
            )
            # enforce max items (delete oldest expired-first then oldest)
            self._enforce_temp_limit(conn)
            return {"id": int(cur.lastrowid), "duplicate": False, "expires_at": expires.isoformat(timespec="seconds")}

    def list_temporary(self, include_expired: bool = False, now: Optional[datetime] = None) -> List[Dict[str, Any]]:
        now_dt = now.astimezone(timezone.utc) if now else _utc_now()
        now_iso = now_dt.isoformat(timespec="seconds")
        query = "SELECT id, kind, content, metadata, created_at, expires_at FROM temporary_memory"
        params: tuple = ()
        if not include_expired:
            query += " WHERE expires_at > ?"
            params = (now_iso,)
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        items = []
        for r in rows:
            item = dict(r)
            try:
                item["metadata"] = json.loads(item.get("metadata") or "{}")
            except Exception:
                item["metadata"] = {}
            items.append(item)
        return items

    def cleanup_expired_temporary(self, now: Optional[datetime] = None) -> int:
        now_dt = now.astimezone(timezone.utc) if now else _utc_now()
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM temporary_memory WHERE expires_at <= ?",
                (now_dt.isoformat(timespec="seconds"),),
            )
            return cur.rowcount or 0

    def clear_temporary(self) -> int:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM temporary_memory")
            return cur.rowcount or 0

    def forget_temporary(self, memory_id: Optional[int] = None, contains: Optional[str] = None) -> int:
        with self._connect() as conn:
            if memory_id is not None:
                cur = conn.execute("DELETE FROM temporary_memory WHERE id=?", (int(memory_id),))
                return cur.rowcount or 0
            if contains:
                needle = f"%{contains.strip()}%"
                cur = conn.execute("DELETE FROM temporary_memory WHERE content LIKE ?", (needle,))
                return cur.rowcount or 0
            raise ValueError("memory_id or contains is required")

    def get_relevant_temporary(self, query: str, limit: int = 5, now: Optional[datetime] = None) -> List[Dict[str, Any]]:
        q = (query or "").strip().lower()
        if not q:
            return self.list_temporary(now=now)[:limit]
        terms = [t for t in q.replace("?", " ").replace(".", " ").split() if len(t) > 2]
        items = self.list_temporary(now=now)
        scored = []
        for item in items:
            content = (item.get("content") or "").lower()
            score = sum(1 for t in terms if t in content)
            if score > 0:
                scored.append((score, item))
        scored.sort(key=lambda x: (x[0], x[1].get("created_at", "")), reverse=True)
        return [item for _, item in scored[:limit]]

    def export_all(self, now: Optional[datetime] = None) -> Dict[str, Any]:
        return {
            "exported_at": (now.astimezone(timezone.utc) if now else _utc_now()).isoformat(timespec="seconds"),
            "retention_days": self.config.retention_days,
            "permanent_memory": self.list_permanent(),
            "temporary_memory": self.list_temporary(include_expired=False, now=now),
        }

    def status(self, now: Optional[datetime] = None) -> Dict[str, Any]:
        now_dt = now.astimezone(timezone.utc) if now else _utc_now()
        with self._connect() as conn:
            perm = conn.execute("SELECT COUNT(*) AS c FROM permanent_memory").fetchone()["c"]
            temp = conn.execute("SELECT COUNT(*) AS c FROM temporary_memory WHERE expires_at > ?",
                                (now_dt.isoformat(timespec="seconds"),)).fetchone()["c"]
            expired = conn.execute("SELECT COUNT(*) AS c FROM temporary_memory WHERE expires_at <= ?",
                                   (now_dt.isoformat(timespec="seconds"),)).fetchone()["c"]
        return {
            "permanent_count": int(perm),
            "temporary_count": int(temp),
            "expired_temporary_count": int(expired),
            "retention_days": self.config.retention_days,
            "db_path": str(self.config.db_path),
        }

    def _enforce_temp_limit(self, conn: sqlite3.Connection) -> None:
        row = conn.execute("SELECT COUNT(*) AS c FROM temporary_memory").fetchone()
        count = int(row["c"]) if row else 0
        over = count - self.config.max_temp_items
        if over <= 0:
            return
        conn.execute(
            """
            DELETE FROM temporary_memory WHERE id IN (
                SELECT id FROM temporary_memory ORDER BY expires_at ASC, created_at ASC LIMIT ?
            )
            """,
            (over,),
        )

    @staticmethod
    def _guard_sensitive(text: str) -> None:
        lowered = (text or "").lower()
        # Basic guardrail: refuse obvious secrets. This is not perfect.
        forbidden_markers = ["api_key", "apikey", "password", "passwd", "secret", "token", "otp", "private key"]
        for marker in forbidden_markers:
            if marker in lowered:
                raise ValueError("Refusing to store potential secret/sensitive credential material.")
