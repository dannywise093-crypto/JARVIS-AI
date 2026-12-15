"""Persistent task lifecycle storage using SQLite."""
import json
import sqlite3
from pathlib import Path
from uuid import uuid4


class TaskStore:
    VALID_STATUSES = {"planned", "running", "completed", "blocked", "failed"}

    def __init__(self, database_path: str = "data/jarvis.sqlite3") -> None:
        self.path = Path(database_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                plan_json TEXT NOT NULL,
                result_json TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")

    def _connect(self):
        return sqlite3.connect(self.path)

    def create(self, goal: str, plan: dict) -> dict:
        task_id = str(uuid4())
        with self._connect() as db:
            db.execute(
                "INSERT INTO tasks(id, goal, status, plan_json) VALUES (?, ?, ?, ?)",
                (task_id, goal, "planned", json.dumps(plan)),
            )
        return self.get(task_id)

    def get(self, task_id: str) -> dict | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT id, goal, status, plan_json, result_json, created_at, updated_at "
                "FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        if row is None:
            return None
        return {"id": row[0], "goal": row[1], "status": row[2],
                "plan": json.loads(row[3]),
                "result": json.loads(row[4]) if row[4] else None,
                "created_at": row[5], "updated_at": row[6]}

    def list_recent(self, limit: int = 20) -> list[dict]:
        """Return recent task summaries, bounded to avoid unbounded responses."""
        bounded_limit = max(1, min(int(limit), 100))
        with self._connect() as db:
            rows = db.execute(
                "SELECT id, goal, status, plan_json, result_json, created_at, updated_at "
                "FROM tasks ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (bounded_limit,),
            ).fetchall()
        return [
            {"id": row[0], "goal": row[1], "status": row[2],
             "plan": json.loads(row[3]),
             "result": json.loads(row[4]) if row[4] else None,
             "created_at": row[5], "updated_at": row[6]}
            for row in rows
        ]

    def set_status(self, task_id: str, status: str, result: dict | None = None) -> dict | None:
        if status not in self.VALID_STATUSES:
            raise ValueError("Invalid task status")
        with self._connect() as db:
            cursor = db.execute(
                "UPDATE tasks SET status = ?, result_json = ?, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, json.dumps(result) if result is not None else None, task_id),
            )
            if cursor.rowcount == 0:
                return None
        return self.get(task_id)
