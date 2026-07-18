"""Speech recognition using whisper.cpp."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

import numpy as np
import scipy.io.wavfile as wavfile

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import (
    DEFAULT_MODEL,
    SAMPLE_RATE,
    MODEL_CACHE_DIR,
    WHISPER_BIN,
    TRANSCRIPTION_TIMEOUT_S,
)

logger = get_logger(__name__)

# Hide console window when spawning whisper-cli.exe from a GUI app
_CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# Whisper emits bracketed non-speech markers for silence/noise/music,
# e.g. [BLANK_AUDIO], [MUSIC], (wind blowing), *silence*
_NON_SPEECH_RE = re.compile(r"\[[^\]]*\]|\([^)]*\)|\*[^*]*\*")


def strip_non_speech(text: str) -> str:
    """Remove whisper's non-speech markers and collapse whitespace."""
    cleaned = _NON_SPEECH_RE.sub(" ", text)
    return " ".join(cleaned.split())


@dataclass
class TranscriptionResult:
    """Result from speech transcription."""
    text: str
    language: str = "en"
    word_count: int = 0
    confidence: float = 0.0
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        """Whether transcription succeeded."""
        return self.error is None and bool(self.text.strip())


class WhisperTranscriber:
    """
    Transcribes audio using the whisper.cpp CLI binary.

    Offline, local speech recognition. Spawns whisper-cli.exe per request;
    the tiny/base models load in well under a second on modern CPUs.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        model_dir: Path = MODEL_CACHE_DIR,
        binary_path: Path = WHISPER_BIN,
    ):
        """
        Initialize transcriber.

        Args:
            model: Model size (tiny, base, small, medium, large)
            model_dir: Directory containing ggml model files
            binary_path: Path to whisper-cli executable
        """
        self.model = model
        self.model_dir = Path(model_dir)
        self.binary_path = Path(binary_path)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self._model_path = self._resolve_model_path()

    def is_available(self) -> Optional[str]:
        """
        Check binary and model exist.

        Returns:
            None if ready, otherwise a human-readable problem description.
        """
        if not self.binary_path.exists():
            return f"whisper-cli not found: {self.binary_path}"
        if not self._model_path.exists():
            return (
                f"Model '{self.model}' missing. Download ggml-{self.model}.bin "
                f"into {self.model_dir}"
            )
        return None

    def transcribe(
        self,
        audio: np.ndarray,
        language: str = "auto",
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.

        Args:
            audio: Audio numpy array (float32, mono, 16 kHz)
            language: Language code (e.g., 'en', 'auto')

        Returns:
            TranscriptionResult with transcribed text
        """
        if audio is None or len(audio) == 0:
            return TranscriptionResult(text="", error="No audio provided")

        if problem := self.is_available():
            return TranscriptionResult(text="", error=problem)

        temp_audio: Optional[Path] = None
        try:
            temp_audio = self._write_wav(audio)
            text = self._run_whisper(temp_audio, language)
            text = strip_non_speech(text)

            if not text:
                return TranscriptionResult(text="", error="Nothing recognized")

            return TranscriptionResult(
                text=text,
                language=language,
                word_count=len(text.split()),
            )

        except subprocess.TimeoutExpired:
            logger.error("Transcription timed out")
            return TranscriptionResult(text="", error="Transcription timed out")
        except Exception as e:
            logger.error(f"Transcription error: {e}", exc_info=True)
            return TranscriptionResult(text="", error=str(e))
        finally:
            if temp_audio:
                temp_audio.unlink(missing_ok=True)
                temp_audio.with_suffix(".wav.txt").unlink(missing_ok=True)

    def _write_wav(self, audio: np.ndarray) -> Path:
        """Write float32 audio to a temporary 16-bit WAV file."""
        pcm16 = np.clip(audio * 32767, -32768, 32767).astype(np.int16)
        fd, name = tempfile.mkstemp(suffix=".wav", prefix="voiceflow_")
        import os
        os.close(fd)
        path = Path(name)
        wavfile.write(path, SAMPLE_RATE, pcm16)
        return path

    def _run_whisper(self, audio_path: Path, language: str) -> str:
        """Run whisper-cli and return transcribed text from its output file."""
        cmd = [
            str(self.binary_path),
            "-m", str(self._model_path),
            "-f", str(audio_path),
            "--no-timestamps",
            "--no-prints",
            "--output-txt",
            "--output-file", str(audio_path),  # writes <audio_path>.txt
        ]
        if language and language != "auto":
            cmd += ["--language", language]

        logger.debug(f"Running: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TRANSCRIPTION_TIMEOUT_S,
            creationflags=_CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"whisper-cli failed (exit {result.returncode}): "
                f"{result.stderr.strip()[:200]}"
            )

        txt_file = audio_path.with_suffix(".wav.txt")
        if txt_file.exists():
            return txt_file.read_text(encoding="utf-8")

        # Fallback: parse stdout (transcript lines)
        return result.stdout

    def _resolve_model_path(self) -> Path:
        """Get expected model file path."""
        model_file = self.model_dir / f"ggml-{self.model}.bin"
        if not model_file.exists():
            logger.warning(f"Model not found: {model_file}")
            logger.info("Download from: https://huggingface.co/ggerganov/whisper.cpp/")
        return model_file

    def set_model(self, model: str) -> None:
        """Change model (takes effect on next transcription)."""
        self.model = model
        self._model_path = self._resolve_model_path()
        logger.info(f"Model changed to: {model}")
