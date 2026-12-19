import tempfile
import unittest
from pathlib import Path

from core.orchestrator import Orchestrator, OrchestratorConfig
from core.voice.pipeline import VoicePipeline, VoiceConfig, VoiceState
from core.voice.stt import MockSTTProvider, UnavailableSTTProvider
from core.voice.tts import TTSAdapter
from core.voice.wakeword import MockWakeWordDetector


class VoicePipelineTests(unittest.TestCase):
    def test_state_transitions(self):
        o = Orchestrator()
        vp = VoicePipeline(o, config=VoiceConfig(enabled=False), wake_detector=MockWakeWordDetector())
        self.assertEqual(vp.state, VoiceState.DISABLED)
        vp.enable()
        self.assertEqual(vp.state, VoiceState.IDLE)
        vp.disable()
        self.assertEqual(vp.state, VoiceState.DISABLED)

    def test_wake_word_detection_mock(self):
        o = Orchestrator()
        det = MockWakeWordDetector()
        vp = VoicePipeline(o, config=VoiceConfig(enabled=True), wake_detector=det)
        vp.enable()
        r1 = vp.handle_wake_audio_chunk(b"noise")
        self.assertFalse(r1["detected"])
        det.trigger_once()
        r2 = vp.handle_wake_audio_chunk(b"hey ovaro")
        self.assertTrue(r2["detected"])
        self.assertEqual(vp.state, VoiceState.ACTIVE)

    def test_audio_input_stt_unavailable_is_honest(self):
        o = Orchestrator()
        vp = VoicePipeline(o, config=VoiceConfig(enabled=True), stt=UnavailableSTTProvider())
        vp.enable()
        vp.state = VoiceState.ACTIVE
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.wav"
            p.write_bytes(b"RIFF")
            res = vp.handle_audio_input(p)
        self.assertFalse(res["ok"])
        self.assertIn("unavailable", res["message"].lower())

    def test_audio_input_to_orchestrator_response_mock_stt(self):
        o = Orchestrator()
        o.handle_text("hey ovaro")
        stt = MockSTTProvider(text="what time is it")
        vp = VoicePipeline(o, config=VoiceConfig(enabled=True, tts_enabled=False), stt=stt)
        vp.enable()
        vp.state = VoiceState.ACTIVE
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.wav"
            p.write_bytes(b"RIFF")
            res = vp.handle_audio_input(p)
        self.assertTrue(res["ok"])
        self.assertEqual(res["transcript"], "what time is it")
        self.assertIn("current time", res["response_text"].lower())
        self.assertEqual(vp.state, VoiceState.IDLE)  # returns to idle

    def test_disabled_pipeline_rejects_audio(self):
        o = Orchestrator()
        vp = VoicePipeline(o, config=VoiceConfig(enabled=False), stt=MockSTTProvider(text="hello"))
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "a.wav"
            p.write_bytes(b"RIFF")
            res = vp.handle_audio_input(p)
        self.assertFalse(res["ok"])
        self.assertIn("disabled", res["message"].lower())


class TTSAdapterTests(unittest.TestCase):
    def test_tts_disabled(self):
        tts = TTSAdapter(enabled=False)
        r = tts.speak("hello")
        self.assertFalse(r.ok)

    def test_play_missing_player(self):
        tts = TTSAdapter(enabled=True)
        # simulate missing player by pointing to non-existent command via PATH-less check
        # call play on a fake path but force shutil.which to None by using subclass
        class NoPlayer(TTSAdapter):
            def play(self, audio_path):
                return TTSAdapter.play.__get__(self, TTSAdapter)(audio_path)
        # Monkeypatch shutil.which locally
        import core.voice.tts as tts_mod
        old = tts_mod.shutil.which
        tts_mod.shutil.which = lambda name: None
        try:
            r = tts.play(Path("/tmp/fake.wav"))
        finally:
            tts_mod.shutil.which = old
        self.assertFalse(r.ok)
        self.assertIn("unavailable", r.message.lower())


if __name__ == "__main__":
    unittest.main()
