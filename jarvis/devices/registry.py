"""SQLite-backed inventory for explicitly paired devices.

The registry never scans or enrolls devices automatically. Online state is
derived from authenticated heartbeat timestamps.
"""
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from dataclasses import replace

from jarvis.devices.models import DeviceRecord, utc_now

_DEVICE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{2,127}$")
_ALLOWED_PLATFORMS = {"android", "windows", "linux", "macos", "iot", "server", "other"}


class DeviceRegistry:
    def __init__(self, database_path: str = ":memory:", offline_after_seconds: int = 90) -> None:
        if offline_after_seconds < 1:
            raise ValueError("offline_after_seconds must be positive")
        self.offline_after_seconds = offline_after_seconds
        self._lock = RLock()
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(database_path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("""CREATE TABLE IF NOT EXISTS paired_devices (
            device_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            platform TEXT NOT NULL,
            adapter TEXT NOT NULL,
            capabilities_json TEXT NOT NULL,
            last_seen TEXT
        )""")
        self._db.execute("""CREATE TABLE IF NOT EXISTS device_credentials (
            device_id TEXT PRIMARY KEY REFERENCES paired_devices(device_id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL
        )""")
        self._db.commit()

    def register_paired(self, device: DeviceRecord) -> DeviceRecord:
        if not _DEVICE_ID.fullmatch(device.device_id):
            raise ValueError("Invalid device identifier")
        if not device.name.strip():
            raise ValueError("Device name is required")
        if device.platform not in _ALLOWED_PLATFORMS:
            raise ValueError("Unsupported device platform")
        if not device.paired:
            raise PermissionError("Only explicitly paired devices can be registered")
        if any(not cap or "." not in cap for cap in device.capabilities):
            raise ValueError("Capabilities must use namespaced identifiers")
        with self._lock, self._db:
            try:
                self._db.execute(
                    """INSERT INTO paired_devices
                    (device_id, name, platform, adapter, capabilities_json, last_seen)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (device.device_id, device.name, device.platform, device.adapter,
                     json.dumps(list(device.capabilities)), device.last_seen),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("Device is already registered") from exc
        return device

    def _record(self, row: sqlite3.Row) -> DeviceRecord:
        return DeviceRecord(
            device_id=row["device_id"], name=row["name"], platform=row["platform"],
            adapter=row["adapter"], paired=True,
            capabilities=tuple(json.loads(row["capabilities_json"])),
            last_seen=row["last_seen"],
        )

    def _with_status(self, device: DeviceRecord) -> dict:
        result = device.to_dict()
        if not device.last_seen:
            result["connection_status"] = "offline"
        else:
            try:
                seen = datetime.fromisoformat(device.last_seen)
                if seen.tzinfo is None:
                    seen = seen.replace(tzinfo=timezone.utc)
                age = datetime.now(timezone.utc) - seen.astimezone(timezone.utc)
                result["connection_status"] = (
                    "online" if age <= timedelta(seconds=self.offline_after_seconds)
                    else "offline"
                )
            except ValueError:
                result["connection_status"] = "offline"
        return result

    def heartbeat(self, device_id: str) -> dict:
        with self._lock, self._db:
            cursor = self._db.execute(
                "UPDATE paired_devices SET last_seen = ? WHERE device_id = ?",
                (utc_now(), device_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(f"Unknown device: {device_id}")
            row = self._db.execute(
                "SELECT * FROM paired_devices WHERE device_id = ?", (device_id,)
            ).fetchone()
        return self._with_status(self._record(row))

    def store_token_hash(self, device_id: str, token_hash: str) -> None:
        """Persist only a one-way device-token hash, never the raw credential."""
        with self._lock, self._db:
            exists = self._db.execute(
                "SELECT 1 FROM paired_devices WHERE device_id = ?", (device_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"Unknown device: {device_id}")
            self._db.execute(
                """INSERT INTO device_credentials (device_id, token_hash)
                   VALUES (?, ?)
                   ON CONFLICT(device_id) DO UPDATE SET token_hash = excluded.token_hash""",
                (device_id, token_hash),
            )

    def get_token_hash(self, device_id: str) -> str | None:
        with self._lock:
            row = self._db.execute(
                "SELECT token_hash FROM device_credentials WHERE device_id = ?",
                (device_id,),
            ).fetchone()
        return row["token_hash"] if row else None

    def remove(self, device_id: str) -> bool:
        """Remove a paired device and its credential; returns False if absent."""
        with self._lock, self._db:
            self._db.execute(
                "DELETE FROM device_credentials WHERE device_id = ?", (device_id,)
            )
            cursor = self._db.execute(
                "DELETE FROM paired_devices WHERE device_id = ?", (device_id,)
            )
            return cursor.rowcount > 0

    def list_devices(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT * FROM paired_devices ORDER BY device_id"
            ).fetchall()
        return [self._with_status(self._record(row)) for row in rows]

    def get(self, device_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT * FROM paired_devices WHERE device_id = ?", (device_id,)
            ).fetchone()
        return self._with_status(self._record(row)) if row else None
