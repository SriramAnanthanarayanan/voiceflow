"""Start-with-Windows registration via the HKCU Run registry key."""

import sys
import winreg
from pathlib import Path

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import APP_ROOT

logger = get_logger(__name__)

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "VoiceFlow"


def _launch_command() -> str:
    """Build the command Windows runs at login."""
    pythonw = Path(sys.executable).parent / "pythonw.exe"
    launcher = APP_ROOT.parent / "launcher.pyw"
    return f'"{pythonw}" "{launcher}"'


def enable_startup() -> bool:
    """
    Register VoiceFlow to start at Windows login.

    Returns:
        True if successful.
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _launch_command())
        logger.info(f"Startup enabled: {_launch_command()}")
        return True
    except OSError as e:
        logger.error(f"Could not enable startup: {e}")
        return False


def disable_startup() -> bool:
    """
    Remove VoiceFlow from Windows startup.

    Returns:
        True if successful (or already absent).
    """
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, APP_NAME)
        logger.info("Startup disabled")
        return True
    except FileNotFoundError:
        return True  # Already not registered
    except OSError as e:
        logger.error(f"Could not disable startup: {e}")
        return False


def is_startup_enabled() -> bool:
    """Check whether VoiceFlow is registered to start at login."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE
        ) as key:
            winreg.QueryValueEx(key, APP_NAME)
        return True
    except FileNotFoundError:
        return False
    except OSError:
        return False
