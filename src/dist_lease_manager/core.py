"""SQLite-backed distributed leases with fencing tokens."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class LeaseManager:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS leases ("
            " name TEXT PRIMARY KEY, owner TEXT NOT NULL, token INTEGER NOT NULL,"
            " expires_at REAL NOT NULL, updated_at REAL NOT NULL)"
        )
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS fencing ("
            " name TEXT PRIMARY KEY, next_token INTEGER NOT NULL)"
        )
        self.conn.commit()

    def close(self):
        self.conn.close()

    def _next_token(self, name):
        row = self.conn.execute("SELECT next_token FROM fencing WHERE name = ?", (name,)).fetchone()
        token = (row["next_token"] if row else 0) + 1
        self.conn.execute(
            "INSERT INTO fencing(name, next_token) VALUES(?, ?) "
            "ON CONFLICT(name) DO UPDATE SET next_token = excluded.next_token",
            (name, token),
        )
        return token

    def acquire(self, name, owner, ttl_seconds=30, now=None):
        now = time.time() if now is None else float(now)
        row = self.conn.execute("SELECT * FROM leases WHERE name = ?", (name,)).fetchone()
        if row and row["expires_at"] > now and row["owner"] != owner:
            return None
        token = self._next_token(name)
        expires = now + float(ttl_seconds)
        self.conn.execute(
            "INSERT INTO leases(name, owner, token, expires_at, updated_at) "
            "VALUES(?, ?, ?, ?, ?) ON CONFLICT(name) DO UPDATE SET "
            "owner = excluded.owner, token = excluded.token, "
            "expires_at = excluded.expires_at, updated_at = excluded.updated_at",
            (name, owner, token, expires, now),
        )
        self.conn.commit()
        return {"name": name, "owner": owner, "token": token, "expires_at": expires}

    def renew(self, name, owner, token, ttl_seconds=30, now=None):
        now = time.time() if now is None else float(now)
        row = self.conn.execute("SELECT * FROM leases WHERE name = ?", (name,)).fetchone()
        if not row or row["owner"] != owner or row["token"] != token:
            return False
        if row["expires_at"] <= now:
            return False
        self.conn.execute(
            "UPDATE leases SET expires_at = ?, updated_at = ? WHERE name = ?",
            (now + float(ttl_seconds), now, name),
        )
        self.conn.commit()
        return True

    def release(self, name, owner, token):
        cursor = self.conn.execute(
            "DELETE FROM leases WHERE name = ? AND owner = ? AND token = ?", (name, owner, token)
        )
        self.conn.commit()
        return cursor.rowcount > 0

    def validate(self, name, token, now=None):
        now = time.time() if now is None else float(now)
        row = self.conn.execute("SELECT * FROM leases WHERE name = ?", (name,)).fetchone()
        return bool(row and row["token"] == token and row["expires_at"] > now)

    def current(self, name, now=None):
        now = time.time() if now is None else float(now)
        row = self.conn.execute("SELECT * FROM leases WHERE name = ?", (name,)).fetchone()
        if not row or row["expires_at"] <= now:
            return None
        return {
            "name": row["name"],
            "owner": row["owner"],
            "token": row["token"],
            "expires_at": row["expires_at"],
        }
