"""Tests for audio buffer."""

import numpy as np

from voiceflow.app.audio.recorder import AudioBuffer
from voiceflow.app.utils.constants import SAMPLE_RATE


def test_empty_buffer_returns_empty_array():
    buffer = AudioBuffer()
    audio = buffer.get_audio()
    assert len(audio) == 0
    assert audio.dtype == np.float32


def test_append_and_concatenate():
    buffer = AudioBuffer()
    frame1 = np.ones(100, dtype=np.float32)
    frame2 = np.zeros(50, dtype=np.float32)
    buffer.append(frame1)
    buffer.append(frame2)

    audio = buffer.get_audio()
    assert len(audio) == 150
    assert np.all(audio[:100] == 1.0)
    assert np.all(audio[100:] == 0.0)


def test_clear():
    buffer = AudioBuffer()
    buffer.append(np.ones(100, dtype=np.float32))
    buffer.clear()
    assert len(buffer.get_audio()) == 0


def test_duration():
    buffer = AudioBuffer()
    buffer.append(np.zeros(SAMPLE_RATE, dtype=np.float32))  # 1 second
    assert buffer.duration_seconds() == 1.0
