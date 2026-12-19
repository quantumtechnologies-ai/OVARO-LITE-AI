import json
import wave
import re
import subprocess
from pathlib import Path

import numpy as np
import onnxruntime as ort


# ==========================================
# OVARO LITE AI - TEXT TO SPEECH ENGINE
# Version: 1.0
# Voice: Michael
# Engine: Kokoro ONNX
# ==========================================

ROOT = Path(__file__).resolve().parent.parent

MODEL_DIR = ROOT / "models" / "kokoro"

MODEL_PATH = MODEL_DIR / "model_quantized.onnx"
CONFIG_PATH = MODEL_DIR / "config_pinned.json"
PHONEMIZER_PATH = MODEL_DIR / "phonemizer" / "misaki-en_us-g2p.json"
VOICE_PATH = MODEL_DIR / "voices" / "am_michael.bin"

OUTPUT_DIR = ROOT / "speech" / "generated"

SAMPLE_RATE = 24000
MAX_TOKENS = 510


class OvaroTTS:

    def __init__(self):

        print("[OVARO] Initializing speech engine...")

        required_files = [
            MODEL_PATH,
            CONFIG_PATH,
            PHONEMIZER_PATH,
            VOICE_PATH
        ]

        for file in required_files:
            if not file.exists():
                raise FileNotFoundError(
                    f"Required asset missing: {file}"
                )

        # Load configuration
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            self.config = json.load(f)

        self.vocab = self.config["vocab"]

        # Load phonemizer dictionary
        with open(PHONEMIZER_PATH, "r", encoding="utf-8") as f:
            self.phonemizer = json.load(f)

        self.gold = self.phonemizer["gold"]
        self.silver = self.phonemizer["silver"]

        self.custom_words = {
            "ovaro": "ˈOvɑɹO",
            "ai": "ˈeɪ ˈaɪ"
        }

        # Load Michael voice
        self.voice = np.fromfile(
            VOICE_PATH,
            dtype=np.float32
        ).reshape(-1, 256)

        if self.voice.shape != (510, 256):
            raise ValueError(
                f"Unexpected Michael voice shape: {self.voice.shape}"
            )

        print("[OVARO] Michael voice loaded.")

        # Configure ONNX Runtime
        options = ort.SessionOptions()
        options.log_severity_level = 3

        self.session = ort.InferenceSession(
            str(MODEL_PATH),
            sess_options=options,
            providers=["CPUExecutionProvider"]
        )

        print("[OVARO] Kokoro ONNX model loaded.")
        print("[OVARO] Speech engine ready.")

    # --------------------------------------
    # TEXT CLEANING
    # --------------------------------------

    def clean_text(self, text):

        if not isinstance(text, str):
            raise TypeError("Input must be text.")

        text = text.strip().lower()

        text = re.sub(r"\s+", " ", text)

        text = re.sub(
            r"[^a-zA-Z0-9\s.,!?;:'-]",
            "",
            text
        )

        if not text:
            raise ValueError("Text is empty.")

        return text

    # --------------------------------------
    # PHONEMIZATION
    # --------------------------------------

    def phonemize(self, text):

        text = self.clean_text(text)

        words = re.findall(
            r"[a-z]+(?:'[a-z]+)?",
            text
        )

        if not words:
            raise ValueError("No valid English words found.")

        phoneme_list = []

        for word in words:

            pronunciation = (
                self.custom_words.get(word)
                or self.gold.get(word)
                or self.silver.get(word)
            )

            if pronunciation is None:
                raise ValueError(
                    f"Word missing from dictionary: {word}"
                )

            phoneme_list.append(pronunciation)

        result = " ".join(phoneme_list)

        return result

    # --------------------------------------
    # PHONEME TO TOKEN CONVERSION
    # --------------------------------------

    def tokenize(self, phonemes):

        ids = []

        for symbol in phonemes:

            if symbol not in self.vocab:
                raise ValueError(
                    f"Unknown Kokoro phoneme: {symbol}"
                )

            ids.append(self.vocab[symbol])

        if len(ids) > MAX_TOKENS:
            raise ValueError("Input is too long.")

        if not ids:
            raise ValueError("No tokens generated.")

        return ids

    # --------------------------------------
    # AUDIO SYNTHESIS
    # --------------------------------------

    def generate_audio(self, ids):

        style_index = len(ids) - 1

        style = self.voice[
            style_index
        ][None, :]

        input_ids = np.array(
            [[0, *ids, 0]],
            dtype=np.int64
        )

        speed = np.array(
            [1.0],
            dtype=np.float32
        )

        outputs = self.session.run(
            ["waveform"],
            {
                "input_ids": input_ids,
                "style": style,
                "speed": speed
            }
        )

        audio = outputs[0].reshape(-1)

        if audio.size == 0:
            raise RuntimeError("Empty audio generated.")

        if not np.isfinite(audio).all():
            raise RuntimeError("Invalid audio values.")

        return audio

    # --------------------------------------
    # WAV EXPORT
    # --------------------------------------

    def save_audio(self, audio, filename):

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path = OUTPUT_DIR / filename

        if output_path.exists():
            raise FileExistsError(
                f"File already exists: {output_path}"
            )

        pcm = (
            np.clip(audio, -1.0, 1.0) * 32767
        ).astype("<i2")

        with wave.open(
            str(output_path),
            "wb"
        ) as wav:

            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)

            wav.writeframes(
                pcm.tobytes()
            )

        return output_path

    # --------------------------------------
    # SPEAK
    # --------------------------------------

    def speak(self, text, filename="ovaro_speech.wav"):

        print("\n[OVARO] Processing text...")

        phonemes = self.phonemize(text)

        print("[OVARO] Phonemization complete.")

        ids = self.tokenize(phonemes)

        print("[OVARO] Generating voice...")

        audio = self.generate_audio(ids)

        output = self.save_audio(
            audio,
            filename
        )

        duration = len(audio) / SAMPLE_RATE

        print("\n[OVARO] Speech generated successfully.")
        print("Voice: Michael")
        print("Duration:", round(duration, 2), "seconds")
        print("File:", output)

        return output

    # --------------------------------------
    # ANDROID PLAYBACK
    # --------------------------------------

    def play(self, audio_path):

        audio_path = Path(audio_path)

        if not audio_path.is_file():
            raise FileNotFoundError(audio_path)

        print("[OVARO] Playing audio...")

        subprocess.run(
            [
                "termux-media-player",
                "play",
                str(audio_path)
            ],
            check=True
        )

    # --------------------------------------
    # COMPLETE SPEAK AND PLAY
    # --------------------------------------

    def speak_and_play(self, text, filename="ovaro_speech.wav"):

        output = self.speak(
            text,
            filename
        )

        self.play(output)

        return output


# ==========================================
# STANDALONE TEST
# ==========================================

if __name__ == "__main__":

    assistant = OvaroTTS()

    test_text = (
        "Hello! I am OVARO, "
        "your personal AI assistant."
    )

    assistant.speak_and_play(
        test_text,
        "ovaro_sentence_v1.wav"
    )
