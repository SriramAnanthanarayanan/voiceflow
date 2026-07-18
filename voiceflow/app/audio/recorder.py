"""Audio recording from microphone."""

import numpy as np
import sounddevice as sd
import threading
from dataclasses import dataclass, field
from typing import Optional
from collections import deque

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import SAMPLE_RATE, CHANNELS, CHUNK_SAMPLES

logger = get_logger(__name__)


@dataclass
class AudioBuffer:
    """Thread-safe audio buffer for recording."""
    frames: deque = field(default_factory=deque)
    lock: threading.Lock = field(default_factory=threading.Lock)
    max_seconds: int = 300  # Max 5 minutes

    def append(self, frame: np.ndarray) -> None:
        """Add frame to buffer."""
        with self.lock:
            self.frames.append(frame)

    def get_audio(self) -> np.ndarray:
        """Get all recorded audio as single array."""
        with self.lock:
            if not self.frames:
                return np.array([], dtype=np.float32)
            return np.concatenate(list(self.frames))

    def clear(self) -> None:
        """Clear buffer."""
        with self.lock:
            self.frames.clear()

    def duration_seconds(self) -> float:
        """Get total duration of recorded audio."""
        audio = self.get_audio()
        return len(audio) / SAMPLE_RATE


class AudioRecorder:
    """
    Records audio from microphone into buffer.

    Runs in background thread. Thread-safe.
    """

    def __init__(
        self,
        sample_rate: int = SAMPLE_RATE,
        channels: int = CHANNELS,
        device_name: str = "",
    ):
        """
        Initialize audio recorder.

        Args:
            sample_rate: Sample rate in Hz
            channels: Number of audio channels
            device_name: Substring of input device name; empty = system default
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.device_name = device_name
        self.buffer = AudioBuffer()
        self._recording = False
        self._stream: Optional[sd.InputStream] = None
        self._thread: Optional[threading.Thread] = None
        self._error: Optional[Exception] = None

    def start(self) -> None:
        """Start recording audio."""
        if self._recording:
            logger.warning("Recording already in progress")
            return

        self.buffer.clear()
        self._error = None
        self._recording = True

        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        logger.info("Audio recording started")

    def stop(self) -> np.ndarray:
        """
        Stop recording and return audio data.

        Returns:
            Audio numpy array (float32, mono)
        """
        if not self._recording:
            logger.warning("Recording not in progress")
            return np.array([], dtype=np.float32)

        self._recording = False
        if self._thread:
            self._thread.join(timeout=2.0)

        logger.info(f"Audio recording stopped ({self.buffer.duration_seconds():.1f}s)")
        return self.buffer.get_audio()

    def get_duration(self) -> float:
        """Get current recording duration in seconds."""
        return self.buffer.duration_seconds()

    def get_error(self) -> Optional[Exception]:
        """Get any error that occurred during recording."""
        return self._error

    def _resolve_device(self) -> Optional[int]:
        """
        Find input device index matching device_name substring.

        Returns None (system default) if no name set or no match found.
        """
        if not self.device_name:
            return None

        wanted = self.device_name.lower()
        for idx, dev in enumerate(sd.query_devices()):
            if dev["max_input_channels"] > 0 and wanted in dev["name"].lower():
                logger.debug(f"Using input device {idx}: {dev['name']}")
                return idx

        logger.warning(
            f"Input device matching '{self.device_name}' not found; "
            "falling back to system default"
        )
        return None

    def _record_loop(self) -> None:
        """Main recording loop (runs in background thread)."""
        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.float32,
                blocksize=CHUNK_SAMPLES,
                latency="low",
                device=self._resolve_device(),
            ) as stream:
                self._stream = stream
                logger.debug(f"Audio stream opened: {self.sample_rate}Hz, {self.channels}ch")

                while self._recording:
                    frame, overflowed = stream.read(CHUNK_SAMPLES)
                    if overflowed:
                        logger.warning("Audio buffer overflow")
                    self.buffer.append(frame.flatten())

        except Exception as e:
            logger.error(f"Recording error: {e}", exc_info=True)
            self._error = e
        finally:
            self._stream = None
            self._recording = False
