"""Main application controller — wires all components together."""

import threading

import numpy as np

from voiceflow.app.audio import AudioRecorder
from voiceflow.app.clipboard import TextPaster
from voiceflow.app.config import Settings, SettingsStore
from voiceflow.app.config import startup
from voiceflow.app.hotkeys import HotkeyListener
from voiceflow.app.speech import WhisperTranscriber
from voiceflow.app.ui import Overlay, SystemTray
from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import AppState

logger = get_logger(__name__)


class AppController:
    """
    Orchestrates: hotkey press → record → transcribe → paste.

    Owns all components. State machine prevents overlapping operations.
    """

    def __init__(self) -> None:
        self._state = AppState.IDLE
        self._state_lock = threading.Lock()
        self._enabled = True

        self.settings_store = SettingsStore()
        self.settings: Settings = self.settings_store.load()

        self.recorder = AudioRecorder(device_name=self.settings.input_device)
        self.transcriber = WhisperTranscriber(model=self.settings.whisper_model)
        self.paster = TextPaster(copy_only=self.settings.copy_only)
        self.overlay = Overlay()
        self.tray = SystemTray(
            on_toggle_enabled=self._on_toggle_enabled,
            on_settings=self._on_settings,
            on_exit=self._on_exit,
            on_toggle_startup=self._on_toggle_startup,
            startup_enabled=startup.is_startup_enabled(),
            hotkey=self.settings.hotkey,
        )

        self.hotkeys = HotkeyListener(hotkey=self.settings.hotkey)
        self.hotkeys.on_press(self._on_hotkey_press)
        self.hotkeys.on_release(self._on_hotkey_release)

        self._exit_callback = None

    def start(self) -> None:
        """Start all background services."""
        self.tray.show()
        self.hotkeys.start()

        if problem := self.transcriber.is_available():
            logger.warning(f"Transcriber not ready: {problem}")
            self.tray.notify("VoiceFlow — setup needed", problem)

        logger.info("VoiceFlow started")

    def stop(self) -> None:
        """Stop all background services."""
        self.hotkeys.stop()
        self.tray.hide()
        logger.info("VoiceFlow stopped")

    def set_exit_callback(self, callback) -> None:
        """Register app-exit callback (usually QApplication.quit)."""
        self._exit_callback = callback

    # --- Hotkey handlers (background thread) ---

    def _on_hotkey_press(self) -> None:
        """Hotkey pressed: start recording."""
        if not self._enabled:
            return

        with self._state_lock:
            if self._state != AppState.IDLE:
                logger.debug(f"Ignoring press in state {self._state}")
                return
            self._state = AppState.LISTENING

        self.recorder.start()
        self.tray.set_recording(True)
        self.overlay.show_listening_signal.emit()

    def _on_hotkey_release(self) -> None:
        """Hotkey released: stop recording, transcribe, paste."""
        with self._state_lock:
            if self._state != AppState.LISTENING:
                return
            self._state = AppState.PROCESSING

        audio = self.recorder.stop()
        self.tray.set_recording(False)

        if error := self.recorder.get_error():
            self._handle_error(f"Microphone error: {error}")
            return

        if len(audio) == 0:
            self._handle_error("No audio recorded")
            return

        peak = float(np.max(np.abs(audio)))
        if peak < 0.001:
            self._handle_error("No sound detected — check microphone")
            logger.warning(f"Silent recording (peak={peak:.5f}); wrong input device?")
            return

        # Transcribe in worker thread — keep hotkey thread responsive
        threading.Thread(
            target=self._transcribe_and_paste, args=(audio,), daemon=True
        ).start()

    def _transcribe_and_paste(self, audio) -> None:
        """Transcribe audio and paste result (worker thread)."""
        try:
            result = self.transcriber.transcribe(audio, language=self.settings.language)

            if not result.success:
                self._handle_error(result.error or "Empty transcription")
                return

            if self.settings.auto_paste or self.settings.copy_only:
                self.paster.paste(result.text)

            self.overlay.show_result_signal.emit(result.word_count)
            logger.info(f"Transcribed {result.word_count} words")

        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            self._handle_error(str(e))
        finally:
            with self._state_lock:
                self._state = AppState.IDLE

    def _handle_error(self, message: str) -> None:
        """Show error and reset state."""
        logger.error(message)
        self.overlay.show_error_signal.emit(message)
        with self._state_lock:
            self._state = AppState.IDLE

    # --- Tray handlers (main thread) ---

    def _on_toggle_enabled(self, enabled: bool) -> None:
        self._enabled = enabled

    def _on_toggle_startup(self, enable: bool) -> None:
        ok = startup.enable_startup() if enable else startup.disable_startup()
        if ok:
            self.settings.start_with_windows = enable
            self.settings_store.save(self.settings)
        else:
            # Revert checkbox if registry write failed
            self.tray.set_startup_checked(not enable)
            self.tray.notify("VoiceFlow", "Could not change startup setting")

    def _on_settings(self) -> None:
        # Settings dialog: future phase
        self.tray.notify("VoiceFlow", "Settings dialog coming soon")

    def _on_exit(self) -> None:
        self.stop()
        if self._exit_callback:
            self._exit_callback()
