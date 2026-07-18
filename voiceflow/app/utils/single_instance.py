"""Single-instance guard using a Windows named mutex.

The OS releases the mutex automatically when the process exits (even on
crash), so no stale-lock cleanup is needed.
"""

import ctypes
from ctypes import wintypes

from voiceflow.app.utils.logging import get_logger

logger = get_logger(__name__)

_MUTEX_NAME = "Global\\VoiceFlowDesktop_SingleInstance"
_ERROR_ALREADY_EXISTS = 183


class SingleInstance:
    """Holds a named mutex for the lifetime of the process."""

    def __init__(self, name: str = _MUTEX_NAME):
        self._name = name
        self._handle: int | None = None

    def acquire(self) -> bool:
        """
        Try to become the single running instance.

        Returns:
            True if this is the first instance, False if one already runs.
        """
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        self._handle = kernel32.CreateMutexW(None, False, self._name)

        if kernel32.GetLastError() == _ERROR_ALREADY_EXISTS:
            logger.warning("Another VoiceFlow instance is already running")
            return False

        logger.debug("Single-instance mutex acquired")
        return True

    def release(self) -> None:
        """Release the mutex (also happens automatically at process exit)."""
        if self._handle:
            ctypes.windll.kernel32.CloseHandle(self._handle)
            self._handle = None
