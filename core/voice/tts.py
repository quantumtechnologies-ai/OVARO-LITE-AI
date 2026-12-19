"""TTS adapter around the existing speech.tts.OvaroTTS.

Preserves existing TTS implementation/assets; adds safe integration behavior:
- lazy initialization
- graceful failure when dependencies/assets missing
- unique output filename to avoid FileExistsError on overwrite
- playback availability check and timeout
- no background capture/recording
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class TTSResult:
    ok: bool
    message: str
    audio_path: Optional[Path] = None


class TTSAdapter:
    def __init__(self, enabled: bool = True, playback_timeout_s: float = 30.0):
        self.enabled = enabled
        self.playback_timeout_s = playback_timeout_s
        self._engine = None

    def is_available(self) -> bool:
        if not self.enabled:
            return False
        try:
            from speech.tts import OvaroTTS  # local import, preserves module
            return True
        except Exception:
            return False

    def _get_engine(self):
        if self._engine is None:
            from speech.tts import OvaroTTS
            self._engine = OvaroTTS()
        return self._engine

    def synthesize(self, text: str, filename_hint: str = "ovaro_reply.wav") -> TTSResult:
        if not self.enabled:
            return TTSResult(ok=False, message="TTS is disabled.")
        text = (text or "").strip()
        if not text:
            return TTSResult(ok=False, message="No text to synthesize.")
        try:
            engine = self._get_engine()
            out_name = self._unique_name(filename_hint)
            path = engine.speak(text, out_name)
            return TTSResult(ok=True, message="Speech synthesized.", audio_path=Path(path))
        except FileExistsError as e:
            # Existing implementation may refuse overwrite; retry with unique name.
            try:
                engine = self._get_engine()
                out_name = self._unique_name(filename_hint)
                path = engine.speak(text, out_name)
                return TTSResult(ok=True, message="Speech synthesized.", audio_path=Path(path))
            except Exception as e2:
                return TTSResult(ok=False, message=f"TTS failed: {e2.__class__.__name__}")
        except Exception as e:
            return TTSResult(ok=False, message=f"TTS unavailable/failed: {e.__class__.__name__}: {e}")

    def play(self, audio_path: Path) -> TTSResult:
        player = shutil.which("termux-media-player")
        if not player:
            return TTSResult(ok=False, message="Audio playback unavailable: termux-media-player not found.", audio_path=audio_path)
        try:
            subprocess.run([player, "play", str(audio_path)], check=True, timeout=self.playback_timeout_s)
            return TTSResult(ok=True, message="Audio playback completed.", audio_path=audio_path)
        except Exception as e:
            return TTSResult(ok=False, message=f"Audio playback failed: {e.__class__.__name__}", audio_path=audio_path)

    def speak(self, text: str, filename_hint: str = "ovaro_reply.wav") -> TTSResult:
        synth = self.synthesize(text, filename_hint=filename_hint)
        if not synth.ok or not synth.audio_path:
            return synth
        return self.play(synth.audio_path)

    @staticmethod
    def _unique_name(filename_hint: str) -> str:
        p = Path(filename_hint)
        stem = p.stem or "ovaro_reply"
        suffix = p.suffix or ".wav"
        # simple uniqueness without leaking content
        import time, os
        return f"{stem}_{int(time.time())}_{os.getpid()}{suffix}"
