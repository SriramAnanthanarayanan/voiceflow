"""Tests for transcription result handling."""

import numpy as np

from voiceflow.app.speech.transcriber import (
    TranscriptionResult,
    WhisperTranscriber,
    strip_non_speech,
)


def test_result_success():
    result = TranscriptionResult(text="hello world", word_count=2)
    assert result.success


def test_result_failure_on_error():
    result = TranscriptionResult(text="", error="boom")
    assert not result.success


def test_result_failure_on_empty_text():
    result = TranscriptionResult(text="   ")
    assert not result.success


def test_transcribe_empty_audio_returns_error(tmp_path):
    transcriber = WhisperTranscriber(model_dir=tmp_path)
    result = transcriber.transcribe(np.array([], dtype=np.float32))
    assert not result.success
    assert result.error == "No audio provided"


def test_transcribe_none_returns_error(tmp_path):
    transcriber = WhisperTranscriber(model_dir=tmp_path)
    result = transcriber.transcribe(None)
    assert not result.success


def test_strip_non_speech_blank_audio():
    assert strip_non_speech("[BLANK_AUDIO]") == ""


def test_strip_non_speech_mixed():
    assert strip_non_speech("[MUSIC] hello there (wind blowing) world") == "hello there world"


def test_strip_non_speech_plain_text_untouched():
    assert strip_non_speech("hello world") == "hello world"


def test_strip_non_speech_asterisk_markers():
    assert strip_non_speech("*silence*") == ""
