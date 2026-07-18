"""Tests for settings persistence."""

import pytest

from voiceflow.app.config.settings import Settings, SettingsStore


@pytest.fixture
def store(tmp_path):
    return SettingsStore(db_path=tmp_path / "test.db")


def test_load_defaults(store):
    settings = store.load()
    assert settings == Settings()


def test_save_and_load_roundtrip(store):
    settings = Settings(
        hotkey="right shift",
        whisper_model="base",
        auto_paste=False,
        copy_only=True,
        language="en",
        start_with_windows=True,
    )
    store.save(settings)
    loaded = store.load()
    assert loaded == settings


def test_set_single_value(store):
    store.set("whisper_model", "base")
    assert store.load().whisper_model == "base"


def test_set_bool_value(store):
    store.set("auto_paste", False)
    assert store.load().auto_paste is False


def test_set_unknown_key_raises(store):
    with pytest.raises(KeyError):
        store.set("nonexistent", "value")


def test_persistence_across_instances(tmp_path):
    db = tmp_path / "persist.db"
    store1 = SettingsStore(db_path=db)
    store1.set("hotkey", "f13")

    store2 = SettingsStore(db_path=db)
    assert store2.load().hotkey == "f13"
