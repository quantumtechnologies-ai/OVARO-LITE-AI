"""Wake-word detection interfaces.

Actual wake-word detection requires a compatible local detector/model.
This module provides a pluggable interface and safe defaults.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass
class WakeWordResult:
    detected: bool
    phrase: Optional[str] = None
    confidence: Optional[float] = None
    error: Optional[str] = None


class WakeWordDetector(Protocol):
    name: str
    phrase: str

    def is_available(self) -> bool: ...
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def process_audio_chunk(self, chunk: bytes) -> WakeWordResult: ...


class UnavailableWakeWordDetector:
    name = "unavailable-wakeword"
    phrase = "hey ovaro"

    def __init__(self, phrase: str = "hey ovaro", reason: str = "No wake-word model/detector configured."):
        self.phrase = phrase
        self.reason = reason
        self._running = False

    def is_available(self) -> bool:
        return False

    def start(self) -> None:
        raise RuntimeError(self.reason)

    def stop(self) -> None:
        self._running = False

    def process_audio_chunk(self, chunk: bytes) -> WakeWordResult:
        return WakeWordResult(detected=False, phrase=self.phrase, error=self.reason)


class MockWakeWordDetector:
    """Deterministic detector for tests (NOT a real audio wake-word engine)."""
    name = "mock-wakeword"

    def __init__(self, phrase: str = "hey ovaro", available: bool = True):
        self.phrase = phrase
        self.available = available
        self.running = False
        self._next = False

    def is_available(self) -> bool:
        return self.available

    def start(self) -> None:
        if not self.available:
            raise RuntimeError("Wake-word detector unavailable")
        self.running = True

    def stop(self) -> None:
        self.running = False

    def trigger_once(self) -> None:
        self._next = True

    def process_audio_chunk(self, chunk: bytes) -> WakeWordResult:
        if not self.available:
            return WakeWordResult(detected=False, phrase=self.phrase, error="Wake-word detector unavailable")
        if self._next:
            self._next = False
            return WakeWordResult(detected=True, phrase=self.phrase, confidence=1.0)
        return WakeWordResult(detected=False, phrase=self.phrase)
