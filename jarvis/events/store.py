"""Durable, bounded-query event timeline for JARVIS."""
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


class EventStore:
    def __init__(self, database_path: str = "data/jarvis.sqlite3"):
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS system_events (
                event_id TEXT PRIMARY KEY,
                event_type TEXT NOT NULL,
                source TEXT NOT NULL,
                occurred_at TEXT NOT NULL,
                payload_json TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_system_events_time ON system_events(occurred_at DESC)")

    def append(self, event_type: str, source: str, payload: dict) -> dict:
        if not isinstance(event_type, str) or not event_type or len(event_type) > 80:
            raise ValueError("A valid event type is required")
        if not isinstance(source, str) or not source or len(source) > 80:
            raise ValueError("A valid event source is required")
        if not isinstance(payload, dict):
            raise ValueError("Event payload must be an object")
        event = {
            "event_id": str(uuid4()),
            "event_type": event_type,
            "source": source,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }
        encoded = json.dumps(payload, separators=(",", ":"), ensure_ascii=True)
        if len(encoded) > 8192:
            raise ValueError("Event payload exceeds 8 KB")
        with sqlite3.connect(self.path) as db:
            db.execute(
                "INSERT INTO system_events(event_id,event_type,source,occurred_at,payload_json) VALUES (?,?,?,?,?)",
                (event["event_id"], event_type, source, event["occurred_at"], encoded),
            )
        return event

    def recent(self, limit: int = 50) -> list[dict]:
        bounded = max(1, min(int(limit), 200))
        with sqlite3.connect(self.path) as db:
            rows = db.execute(
                "SELECT event_id,event_type,source,occurred_at,payload_json "
                "FROM system_events ORDER BY occurred_at DESC, rowid DESC LIMIT ?",
                (bounded,),
            ).fetchall()
        return [
            {"event_id": row[0], "event_type": row[1], "source": row[2],
             "occurred_at": row[3], "payload": json.loads(row[4])}
            for row in rows
        ]
