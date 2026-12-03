import hashlib
import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path


class Storage:
    def __init__(self, path: str = "app.db"):
        self.path = path
        self.local = threading.local()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def init_schema(self):
        with self.connect() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                response TEXT NOT NULL,
                expires_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS usage (
                day TEXT PRIMARY KEY,
                calls INTEGER NOT NULL DEFAULT 0,
                cost_usd REAL NOT NULL DEFAULT 0
            );
            """)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def cache_get(self, key: str):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT response, expires_at FROM cache WHERE key=?", (key,)
            ).fetchone()
        if row and row["expires_at"] >= time.time():
            return json.loads(row["response"])
        return None

    def cache_put(self, key: str, owner_id: str, response: dict, ttl: int = 3600):
        with self.connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO cache(key, owner_id, response, expires_at) VALUES (?, ?, ?, ?)",
                (key, owner_id, json.dumps(response, ensure_ascii=False), time.time() + ttl),
            )

    def cache_key(self, owner_id: str, model: str, prompt_version: str,
                  schema_version: str, question: str, documents: list[dict],
                  params: dict) -> str:
        payload = {
            "owner_id": owner_id,
            "model": model,
            "prompt_version": prompt_version,
            "schema_version": schema_version,
            "question": question,
            "documents": documents,
            "params": params,
        }
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def record_usage(self, day: str, cost: float = 0.0):
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO usage(day, calls, cost_usd) VALUES (?, 1, ?) "
                "ON CONFLICT(day) DO UPDATE SET calls=calls+1, cost_usd=cost_usd+excluded.cost_usd",
                (day, cost),
            )

    def get_usage(self, day: str):
        with self.connect() as conn:
            row = conn.execute(
                "SELECT calls, cost_usd FROM usage WHERE day=?", (day,)
            ).fetchone()
        return {"calls": row["calls"], "cost_usd": row["cost_usd"]} if row else {
            "calls": 0, "cost_usd": 0.0
        }
