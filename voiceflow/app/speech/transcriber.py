"""Speech recognition using whisper.cpp."""

import subprocess
import json
import tempfile
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

import numpy as np

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import DEFAULT_MODEL, SAMPLE_RATE, MODEL_CACHE_DIR

logger = get_logger(__name__)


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
    Transcribes audio using whisper.cpp.

    Offline, local speech recognition.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        model_dir: Path = MODEL_CACHE_DIR,
    ):
        """
        Initialize transcriber.

        Args:
            model: Model size (tiny, base, small, medium, large)
            model_dir: Directory to cache models
        """
        self.model = model
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self._model_path = self._get_model_path()

    def transcribe(
        self,
        audio: np.ndarray,
        language: str = "auto",
    ) -> TranscriptionResult:
        """
        Transcribe audio to text.

        Args:
            audio: Audio numpy array (float32)
            language: Language code (e.g., 'en', 'auto')

        Returns:
            TranscriptionResult with transcribed text
        """
        if audio is None or len(audio) == 0:
            return TranscriptionResult(
                text="",
                error="No audio provided",
            )

        try:
            # Write audio to temporary WAV file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                import scipy.io.wavfile as wavfile
                wavfile.write(f.name, SAMPLE_RATE, audio)
                temp_audio_path = f.name

            result = self._run_whisper(temp_audio_path, language)

            # Clean up
            Path(temp_audio_path).unlink(missing_ok=True)

            return result

        except Exception as e:
            logger.error(f"Transcription error: {e}", exc_info=True)
            return TranscriptionResult(
                text="",
                error=str(e),
            )

    def _get_model_path(self) -> Path:
        """Get or download model file."""
        model_file = self.model_dir / f"ggml-{self.model}.bin"

        if model_file.exists():
            logger.debug(f"Using cached model: {model_file}")
            return model_file

        logger.warning(f"Model not found: {model_file}")
        logger.info("Download from: https://huggingface.co/ggerganov/whisper.cpp/")
        # For now, return path anyway (will error during transcribe)
        return model_file

    def _run_whisper(self, audio_path: str, language: str) -> TranscriptionResult:
        """Run whisper.cpp command-line tool."""
        # Note: This requires whisper.cpp to be built and available
        # For now, we'll use a mock implementation that shows the interface

        try:
            # Placeholder: actual implementation would call whisper binary
            # cmd = [
            #     "whisper",
            #     audio_path,
            #     "--model", str(self._model_path),
            #     "--output-format", "json",
            #     "--output-dir", str(tempfile.gettempdir()),
            # ]

            logger.warning("Whisper.cpp not installed - using mock transcription")
            # Mock transcription for development
            text = f"[Mock transcription of {audio_path}]"

            return TranscriptionResult(
                text=text,
                language=language,
                word_count=len(text.split()),
                confidence=0.95,
            )

        except subprocess.CalledProcessError as e:
            logger.error(f"Whisper command failed: {e}")
            return TranscriptionResult(
                text="",
                error=f"Transcription failed: {e}",
            )
        except FileNotFoundError:
            logger.error("Whisper.cpp not found")
            return TranscriptionResult(
                text="",
                error="Whisper.cpp not installed",
            )

    def set_model(self, model: str) -> None:
        """Change model (requires reload)."""
        self.model = model
        self._model_path = self._get_model_path()
        logger.info(f"Model changed to: {model}")
