"""PCM voice activity and barge-in primitives; native adapters supply frames."""
from dataclasses import dataclass
from math import sqrt
from threading import RLock
from typing import Callable

@dataclass(frozen=True)
class VoiceActivity:
    speaking: bool
    speech_started: bool = False
    speech_ended: bool = False
    energy: float = 0.0

class VoiceActivityDetector:
    """Energy VAD for mono signed 16-bit little-endian PCM frames."""
    def __init__(self, threshold: float = 450.0, start_frames: int = 3,
                 end_silence_frames: int = 12, max_frame_bytes: int = 32000):
        if threshold <= 0 or start_frames < 1 or end_silence_frames < 1:
            raise ValueError("VAD thresholds and frame counts must be positive")
        if max_frame_bytes < 2 or max_frame_bytes % 2:
            raise ValueError("Maximum PCM frame size must be a positive even number")
        self.threshold = float(threshold)
        self.start_frames = start_frames
        self.end_silence_frames = end_silence_frames
        self.max_frame_bytes = max_frame_bytes
        self._speaking = False
        self._speech_count = 0
        self._silence_count = 0

    def reset(self):
        self._speaking = False
        self._speech_count = 0
        self._silence_count = 0

    def process(self, frame: bytes) -> VoiceActivity:
        if not isinstance(frame, bytes) or not frame or len(frame) % 2:
            raise ValueError("VAD requires non-empty 16-bit PCM frames")
        if len(frame) > self.max_frame_bytes:
            raise ValueError("PCM frame exceeds configured size limit")
        samples = [int.from_bytes(frame[i:i+2], "little", signed=True)
                   for i in range(0, len(frame), 2)]
        energy = sqrt(sum(x*x for x in samples) / len(samples))
        active = energy >= self.threshold
        started = ended = False
        if active:
            self._silence_count = 0
            self._speech_count += 1
            if not self._speaking and self._speech_count >= self.start_frames:
                self._speaking = True
                started = True
        else:
            self._speech_count = 0
            if self._speaking:
                self._silence_count += 1
                if self._silence_count >= self.end_silence_frames:
                    self._speaking = False
                    self._silence_count = 0
                    ended = True
        return VoiceActivity(self._speaking, started, ended, energy)

class BargeInController:
    """Stop current playback when user speech is detected."""
    def __init__(self, stop_playback: Callable[[], None]):
        self._stop_playback = stop_playback
        self._lock = RLock()
        self._playback_active = False
        self._interrupted = False

    def playback_started(self):
        with self._lock:
            self._playback_active = True
            self._interrupted = False

    def playback_finished(self):
        with self._lock:
            self._playback_active = False

    def user_speech_started(self) -> bool:
        with self._lock:
            if not self._playback_active:
                return False
            self._playback_active = False
            self._interrupted = True
        self._stop_playback()
        return True

    @property
    def interrupted(self):
        with self._lock:
            return self._interrupted
