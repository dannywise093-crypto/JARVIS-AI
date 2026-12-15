"""Bounded, per-session audio frame channel for real-time native adapters.

This is an in-process transport primitive, not a network/WebSocket endpoint.
Network hosts must authenticate the paired device before publishing frames.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from threading import RLock
from time import monotonic
from typing import Deque


@dataclass(frozen=True)
class AudioFrame:
    sequence: int
    payload: bytes
    content_type: str
    received_at: float


class AudioFrameChannel:
    """A bounded FIFO that applies backpressure by rejecting excess frames."""

    ALLOWED_TYPES = frozenset({
        "audio/pcm;rate=16000;channels=1",
        "audio/pcm;rate=24000;channels=1",
        "audio/pcm;rate=48000;channels=1",
    })

    def __init__(self, *, max_frames: int = 32, max_frame_bytes: int = 64 * 1024,
                 max_total_bytes: int = 1024 * 1024):
        if max_frames < 1 or max_frame_bytes < 2 or max_total_bytes < max_frame_bytes:
            raise ValueError("Invalid audio channel limits")
        self.max_frames = max_frames
        self.max_frame_bytes = max_frame_bytes
        self.max_total_bytes = max_total_bytes
        self._frames: Deque[AudioFrame] = deque()
        self._total_bytes = 0
        self._next_sequence = 1
        self._closed = False
        self._lock = RLock()

    def publish(self, payload: bytes, content_type: str) -> AudioFrame:
        if not isinstance(payload, bytes) or not payload or len(payload) % 2:
            raise ValueError("Audio frame must contain non-empty 16-bit PCM bytes")
        if content_type not in self.ALLOWED_TYPES:
            raise ValueError("Unsupported PCM format")
        if len(payload) > self.max_frame_bytes:
            raise ValueError("Audio frame exceeds the configured limit")
        with self._lock:
            if self._closed:
                raise RuntimeError("Audio channel is closed")
            if len(self._frames) >= self.max_frames or self._total_bytes + len(payload) > self.max_total_bytes:
                raise BufferError("Audio channel is full; consumer must drain frames")
            frame = AudioFrame(self._next_sequence, payload, content_type, monotonic())
            self._next_sequence += 1
            self._frames.append(frame)
            self._total_bytes += len(payload)
            return frame

    def read(self) -> AudioFrame | None:
        with self._lock:
            if not self._frames:
                return None
            frame = self._frames.popleft()
            self._total_bytes -= len(frame.payload)
            return frame

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._frames.clear()
            self._total_bytes = 0

    @property
    def closed(self) -> bool:
        with self._lock:
            return self._closed

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "queued_frames": len(self._frames),
                "queued_bytes": self._total_bytes,
                "max_frames": self.max_frames,
                "max_total_bytes": self.max_total_bytes,
                "closed": self._closed,
                "next_sequence": self._next_sequence,
            }
