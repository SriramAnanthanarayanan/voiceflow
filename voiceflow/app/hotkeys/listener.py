"""Global hotkey listener for voice recording trigger."""

import keyboard
import threading
from dataclasses import dataclass
from typing import Callable, Optional

from voiceflow.app.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class HotkeyEvent:
    """Hotkey press/release event."""
    hotkey: str
    is_pressed: bool
    timestamp: float


class HotkeyListener:
    """
    Monitors global hotkey for press and release events.

    Runs in background thread. Calls callbacks for press/release.
    """

    def __init__(self, hotkey: str = "f9"):
        """
        Initialize hotkey listener.

        Args:
            hotkey: Single key name (e.g., "f9", "right ctrl", "pause")
        """
        self.hotkey = hotkey
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._press_callback: Optional[Callable] = None
        self._release_callback: Optional[Callable] = None
        self._lock = threading.Lock()

    def on_press(self, callback: Callable) -> None:
        """Register callback for hotkey press."""
        self._press_callback = callback

    def on_release(self, callback: Callable) -> None:
        """Register callback for hotkey release."""
        self._release_callback = callback

    def start(self) -> None:
        """Start listening for hotkey events."""
        if self._running:
            logger.warning("Hotkey listener already running")
            return

        self._running = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        logger.info(f"Hotkey listener started: {self.hotkey}")

    def stop(self) -> None:
        """Stop listening for hotkey events."""
        if not self._running:
            return

        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        logger.info("Hotkey listener stopped")

    def _listen_loop(self) -> None:
        """Main listener loop (runs in background thread)."""
        press_hook = None
        release_hook = None
        try:
            # Full key name ("f9", "right ctrl") — must not be shortened,
            # otherwise e.g. "ctrl" would match BOTH ctrl keys.
            press_hook = keyboard.on_press_key(self.hotkey, self._on_key_press)
            release_hook = keyboard.on_release_key(self.hotkey, self._on_key_release)

            while self._running:
                threading.Event().wait(0.1)

        except Exception as e:
            logger.error(f"Hotkey listener error: {e}", exc_info=True)
            self._running = False
        finally:
            for hook in (press_hook, release_hook):
                if hook is not None:
                    try:
                        keyboard.unhook(hook)
                    except (KeyError, ValueError):
                        pass

    def _on_key_press(self, _) -> None:
        """Handle key press event."""
        try:
            with self._lock:
                if self._press_callback:
                    self._press_callback()
        except Exception as e:
            logger.error(f"Error in press callback: {e}", exc_info=True)

    def _on_key_release(self, _) -> None:
        """Handle key release event."""
        try:
            with self._lock:
                if self._release_callback:
                    self._release_callback()
        except Exception as e:
            logger.error(f"Error in release callback: {e}", exc_info=True)

    def set_hotkey(self, hotkey: str) -> None:
        """
        Change hotkey dynamically.

        Note: Requires restart to take effect.
        """
        was_running = self._running
        if was_running:
            self.stop()

        self.hotkey = hotkey
        logger.info(f"Hotkey changed to: {hotkey}")

        if was_running:
            self.start()
