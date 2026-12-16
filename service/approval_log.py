"""approval_log.py: the approval log, an append-only SQLite table whose rows are chained by hashes.

Each row stores the hash of the row before it, so changing or deleting a stored row breaks the chain and verify() says where.
What it can't catch: someone who rewrites the whole file and works out every hash again. Keep a copy of the last hash
elsewhere if that matters. There is no function here to change or delete a row.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DECISION_TIME = "2026-03-01T23:59:00Z"  # the replay clock starts here
ZEROS = "0" * 64
FIELDS = ("replay_time", "card_id", "card_version", "model_version", "input_hash", "message_id", "draft_hash",
          "approver", "role", "decision", "edit_text", "channel", "send_result", "ack")
COLUMNS = ("seq", "utc_time", *FIELDS, "prev_hash", "row_hash")
SCHEMA = f"""
CREATE TABLE IF NOT EXISTS approvals (
  seq INTEGER PRIMARY KEY AUTOINCREMENT, utc_time TEXT NOT NULL,
  {", ".join(f + (" INTEGER" if f == "card_version" else " TEXT") for f in FIELDS)},
  prev_hash TEXT NOT NULL, row_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS clock (id INTEGER PRIMARY KEY CHECK (id = 1), replay_time TEXT NOT NULL);
"""


class Refused(Exception):
    """A rule says no. The text tells the person why."""


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def row_hash(row: dict) -> str:
    """SHA-256 of the previous row's hash plus this row's other fields as sorted-key JSON."""
    fields = {k: row[k] for k in COLUMNS if k not in ("prev_hash", "row_hash")}
    return sha256(row["prev_hash"] + json.dumps(fields, sort_keys=True, ensure_ascii=False))


def lapsed(rows: list[dict], card_id: str, version: int) -> bool:
    """True if this card version was superseded, or a later version is already in the log."""
    return any((r["card_version"] or 0) > version or (r["decision"] == "superseded" and (r["card_id"], r["card_version"]) == (card_id, version)) for r in rows)


class ApprovalLog:
    def __init__(self, path: Path | str):
        self.path = str(path)
        with self.transaction():
            pass  # creates the file and its tables

    @contextmanager
    def transaction(self):
        """One writer at a time, so nothing can change between checking a rule and storing the row. Undone on any error."""
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        try:
            for statement in SCHEMA.split(";"):
                conn.execute(statement)
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")
        finally:
            conn.close()

    def rows(self, conn: sqlite3.Connection | None = None) -> list[dict]:
        if conn is None:
            with self.transaction() as own:
                return self.rows(own)
        return [dict(r) for r in conn.execute(f"SELECT {', '.join(COLUMNS)} FROM approvals ORDER BY seq")]

    def append(self, conn: sqlite3.Connection, **fields) -> dict:
        """Adds one row inside a transaction and returns it as stored."""
        unknown = set(fields) - set(FIELDS)
        if unknown:
            raise ValueError(f"unknown log fields: {sorted(unknown)}")
        last = conn.execute("SELECT seq, row_hash FROM approvals ORDER BY seq DESC LIMIT 1").fetchone()
        used = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'approvals'").fetchone()
        row = {f: fields.get(f) for f in FIELDS}
        row["seq"] = max(last["seq"] if last else 0, used["seq"] if used else 0) + 1
        row["utc_time"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        row["replay_time"] = row["replay_time"] or self.clock(conn)
        row["prev_hash"] = last["row_hash"] if last else ZEROS
        row["row_hash"] = row_hash(row)
        conn.execute(f"INSERT INTO approvals ({', '.join(COLUMNS)}) VALUES ({', '.join('?' * len(COLUMNS))})", [row[c] for c in COLUMNS])
        return {c: row[c] for c in COLUMNS}

    def verify(self, conn: sqlite3.Connection | None = None) -> dict:
        """Walks the chain. {"ok": True, "rows": n}, or {"ok": False, "broken_at": the first row that is wrong or missing}."""
        if conn is None:
            with self.transaction() as own:
                return self.verify(own)
        prev, rows = ZEROS, self.rows(conn)
        for expected, row in enumerate(rows, start=1):
            if row["seq"] != expected:
                return {"ok": False, "broken_at": expected}
            try:
                good = row["prev_hash"] == prev and row_hash(row) == row["row_hash"]
            except TypeError:  # a value of a kind the log never writes
                good = False
            if not good:
                return {"ok": False, "broken_at": expected}
            prev = row["row_hash"]
        used = conn.execute("SELECT seq FROM sqlite_sequence WHERE name = 'approvals'").fetchone()
        if used and used["seq"] > len(rows):  # rows cut off the end leave the chain whole, but the counter remembers them
            return {"ok": False, "broken_at": len(rows) + 1}
        return {"ok": True, "rows": len(rows)}

    # ---------- replay clock ----------
    def clock(self, conn: sqlite3.Connection | None = None) -> str:
        """The replay time: never earlier than the decision time or the last logged action."""
        if conn is None:
            with self.transaction() as own:
                return self.clock(own)
        stored = conn.execute("SELECT replay_time FROM clock").fetchone()
        logged = conn.execute("SELECT MAX(replay_time) AS t FROM approvals").fetchone()
        return max(DECISION_TIME, stored["replay_time"] if stored else "", logged["t"] or "")

    def set_clock(self, conn: sqlite3.Connection, replay_time: str) -> str:
        """Moves the clock forward. Raises ValueError for a bad time or a step back."""
        try:
            time = datetime.strptime(replay_time, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y-%m-%dT%H:%M:%SZ")
        except (TypeError, ValueError):
            raise ValueError("replay_time must look like 2026-03-02T01:59:00Z") from None
        now = self.clock(conn)
        if time < now:
            raise ValueError(f"the replay clock only moves forward; it is at {now}")
        conn.execute("INSERT INTO clock (id, replay_time) VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET replay_time = excluded.replay_time", [time])
        return time

    def note_missed_deadline(self, conn: sqlite3.Connection, card: dict) -> dict | None:
        """Logs, once per card version, that its deadline passed before the voyage instruction was released."""
        now, rows = self.clock(conn), [r for r in self.rows(conn) if (r["card_id"], r["card_version"]) == (card["card_id"], card["version"])]
        if f"{now[:10]} {now[11:16]} UTC" < card["timeline"]["decision_deadline"]:
            return None
        if any(r["decision"] == "missed_deadline" or (r["message_id"], r["decision"]) == ("master", "sent") for r in rows):
            return None
        return self.append(conn, card_id=card["card_id"], card_version=card["version"], model_version=card["model_version"], input_hash=card["input_hash"],
                           message_id="master", approver="replay clock", role="system", decision="missed_deadline",
                           send_result="CSO alert shown on the page (MVP sends nothing)")
