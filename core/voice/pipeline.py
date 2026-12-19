"""Voice pipeline scaffold.

States:
- IDLE: wake-word monitoring only (no STT/TTS model kept loaded)
- ACTIVE: capture/transcribe -> orchestrator -> TTS playback
- DISABLED: mic/wake-word stopped

This is a safe, modular scaffold. Real mic capture/wake-word/STT models may be
unavailable in this environment; the pipeline reports honest limitations.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from core.voice.stt import STTProvider, UnavailableSTTProvider
from core.voice.tts import TTSAdapter
from core.voice.wakeword import WakeWordDetector, UnavailableWakeWordDetector


class VoiceState(str, Enum):
    IDLE = "idle"
    ACTIVE = "active"
    DISABLED = "disabled"


@dataclass
class VoiceConfig:
    enabled: bool = False
    wake_phrase: str = "hey ovaro"
    language: str = "en"
    stt_timeout_s: float = 15.0
    tts_enabled: bool = False


class VoicePipeline:
    def __init__(self, orchestrator, config: Optional[VoiceConfig] = None,
                 wake_detector: Optional[WakeWordDetector] = None,
                 stt: Optional[STTProvider] = None,
                 tts: Optional[TTSAdapter] = None):
        self.orchestrator = orchestrator
        self.config = config or VoiceConfig()
        self.state = VoiceState.DISABLED
        self.wake_detector = wake_detector or UnavailableWakeWordDetector(phrase=self.config.wake_phrase)
        self.stt = stt or UnavailableSTTProvider()
        self.tts = tts or TTSAdapter(enabled=self.config.tts_enabled)
        self.last_error: Optional[str] = None

    def enable(self) -> dict:
        self.config.enabled = True
        self.state = VoiceState.IDLE
        return {"ok": True, "state": self.state.value, "message": "Voice pipeline enabled (IDLE). Wake-word/STT depend on available local models."}

    def disable(self) -> dict:
        self.config.enabled = False
        try:
            self.wake_detector.stop()
        except Exception:
            pass
        try:
            self.stt.unload()
        except Exception:
            pass
        self.state = VoiceState.DISABLED
        return {"ok": True, "state": self.state.value, "message": "Voice pipeline disabled. Microphone/wake-word monitoring stopped."}

    def start_idle(self) -> dict:
        if not self.config.enabled:
            return {"ok": False, "state": self.state.value, "message": "Voice pipeline is disabled."}
        self.state = VoiceState.IDLE
        if self.wake_detector.is_available():
            try:
                self.wake_detector.start()
            except Exception as e:
                self.last_error = str(e)
                return {"ok": False, "state": self.state.value, "message": f"Wake-word unavailable: {e}"}
        return {"ok": True, "state": self.state.value, "message": "Idle. Wake-word active only if detector/model is available."}

    def handle_wake_audio_chunk(self, chunk: bytes) -> dict:
        if self.state != VoiceState.IDLE:
            return {"ok": False, "state": self.state.value, "detected": False, "message": "Not in IDLE state."}
        result = self.wake_detector.process_audio_chunk(chunk)
        if result.error and not result.detected:
            return {"ok": False, "state": self.state.value, "detected": False, "message": result.error}
        if result.detected:
            self.state = VoiceState.ACTIVE
            return {"ok": True, "state": self.state.value, "detected": True, "message": "Wake phrase detected."}
        return {"ok": True, "state": self.state.value, "detected": False, "message": "No wake phrase."}

    def handle_audio_input(self, audio_path: Path) -> dict:
        """ACTIVE path: audio file -> STT -> orchestrator -> optional TTS."""
        if not self.config.enabled:
            return {"ok": False, "state": self.state.value, "message": "Voice pipeline is disabled."}
        if self.state not in (VoiceState.ACTIVE, VoiceState.IDLE):
            return {"ok": False, "state": self.state.value, "message": "Voice pipeline not active."}
        self.state = VoiceState.ACTIVE
        if not self.stt.is_available():
            self.state = VoiceState.IDLE
            return {"ok": False, "state": self.state.value, "message": "STT unavailable: no offline model/provider configured."}
        try:
            self.stt.load()
            stt_result = self.stt.transcribe(audio_path, language=self.config.language, timeout_s=self.config.stt_timeout_s)
        except Exception as e:
            self.state = VoiceState.IDLE
            return {"ok": False, "state": self.state.value, "message": f"STT failed: {e.__class__.__name__}"}
        finally:
            try:
                self.stt.unload()
            except Exception:
                pass

        if not stt_result.ok or not (stt_result.text or "").strip():
            self.state = VoiceState.IDLE
            msg = stt_result.error or "No speech recognized."
            return {"ok": False, "state": self.state.value, "message": msg, "transcript": stt_result.text}

        response = self.orchestrator.handle_text(stt_result.text)
        tts_result = None
        if self.config.tts_enabled and response.text:
            tts_result = self.tts.speak(response.text)

        # return to idle after handling one utterance
        self.state = VoiceState.IDLE
        return {
            "ok": True,
            "state": self.state.value,
            "transcript": stt_result.text,
            "response_text": response.text,
            "intent": response.intent,
            "tts": None if tts_result is None else {"ok": tts_result.ok, "message": tts_result.message, "audio_path": str(tts_result.audio_path) if tts_result.audio_path else None},
        }

    def status(self) -> dict:
        return {
            "enabled": self.config.enabled,
            "state": self.state.value,
            "wake_phrase": self.config.wake_phrase,
            "wake_detector_available": self.wake_detector.is_available(),
            "stt_available": self.stt.is_available(),
            "tts_enabled": self.config.tts_enabled,
            "language": self.config.language,
        }
