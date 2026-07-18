"""Clipboard management and text pasting."""

import time
import pyperclip
import keyboard

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import PASTE_DELAY_MS

logger = get_logger(__name__)


class TextPaster:
    """
    Pastes text into currently focused application.

    Preserves original clipboard content.
    """

    def __init__(self, copy_only: bool = False):
        """
        Initialize paster.

        Args:
            copy_only: If True, only copy to clipboard (no auto-paste)
        """
        self.copy_only = copy_only

    def paste(self, text: str) -> bool:
        """
        Paste text into focused application.

        Args:
            text: Text to paste

        Returns:
            True if successful
        """
        if not text or not text.strip():
            logger.warning("Empty text, nothing to paste")
            return False

        try:
            original_clipboard = self._save_clipboard()

            pyperclip.copy(text)
            logger.debug(f"Copied {len(text)} chars to clipboard")

            if not self.copy_only:
                time.sleep(PASTE_DELAY_MS / 1000)
                keyboard.send("ctrl+v")
                logger.info(f"Pasted {len(text.split())} words")

                # Restore original clipboard after paste completes
                time.sleep(PASTE_DELAY_MS / 1000)
                self._restore_clipboard(original_clipboard)
            else:
                logger.info(f"Copied {len(text.split())} words (copy-only mode)")

            return True

        except Exception as e:
            logger.error(f"Paste error: {e}", exc_info=True)
            return False

    def _save_clipboard(self) -> str:
        """Save current clipboard content."""
        try:
            return pyperclip.paste()
        except Exception:
            return ""

    def _restore_clipboard(self, content: str) -> None:
        """Restore clipboard content."""
        if content:
            try:
                pyperclip.copy(content)
                logger.debug("Original clipboard restored")
            except Exception as e:
                logger.warning(f"Could not restore clipboard: {e}")

    def set_copy_only(self, copy_only: bool) -> None:
        """Toggle copy-only mode."""
        self.copy_only = copy_only
        logger.info(f"Copy-only mode: {copy_only}")
