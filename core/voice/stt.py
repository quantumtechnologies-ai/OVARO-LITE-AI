"""Speech-to-text interfaces (offline-first, provider-independent).

No paid APIs. No network uploads. Actual recognition depends on locally
available models/providers; this module provides safe interfaces and a
testable mock provider.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Protocol


@dataclass
class STTResult:
    text: str
    confidence: Optional[float] = None
    is_final: bool = True
    language: Optional[str] = None
    error: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.error is None


class STTProvider(Protocol):
    name: str

    def is_available(self) -> bool: ...
    def load(self) -> None: ...
    def unload(self) -> None: ...
    def transcribe(self, audio_path: Path, language: Optional[str] = None, timeout_s: float = 15.0) -> STTResult: ...


class UnavailableSTTProvider:
    name = "unavailable-stt"

    def __init__(self, reason: str = "No offline STT model/provider configured."):
        self.reason = reason

    def is_available(self) -> bool:
        return False

    def load(self) -> None:
        raise RuntimeError(self.reason)

    def unload(self) -> None:
        return None

    def transcribe(self, audio_path: Path, language: Optional[str] = None, timeout_s: float = 15.0) -> STTResult:
        return STTResult(text="", error=self.reason, is_final=True, language=language)


class MockSTTProvider:
    """Deterministic provider for tests/mocks (NOT real-device STT)."""
    name = "mock-stt"

    def __init__(self, text: str = "", available: bool = True):
        self._text = text
        self._available = available
        self.loaded = False

    def is_available(self) -> bool:
        return self._available

    def load(self) -> None:
        if not self._available:
            raise RuntimeError("Mock STT unavailable")
        self.loaded = True

    def unload(self) -> None:
        self.loaded = False

    def transcribe(self, audio_path: Path, language: Optional[str] = None, timeout_s: float = 15.0) -> STTResult:
        if not self._available:
            return STTResult(text="", error="Mock STT unavailable", language=language)
        if not Path(audio_path).exists():
            return STTResult(text="", error="Audio file not found", language=language)
        return STTResult(text=self._text, confidence=1.0, is_final=True, language=language)
