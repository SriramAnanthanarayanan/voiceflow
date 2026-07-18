"""VoiceFlow Desktop entry point."""

import sys

from PySide6.QtWidgets import QApplication

from voiceflow.app.controller import AppController
from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.single_instance import SingleInstance

logger = get_logger(__name__)


def main() -> int:
    """Run VoiceFlow Desktop."""
    guard = SingleInstance()
    if not guard.acquire():
        logger.info("Exiting: VoiceFlow is already running")
        return 0

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # Tray app: no windows = keep running
    app.setApplicationName("VoiceFlow")

    try:
        controller = AppController()
        controller.set_exit_callback(app.quit)
        controller.start()
    except Exception as e:
        logger.critical(f"Startup failed: {e}", exc_info=True)
        return 1

    exit_code = app.exec()
    controller.stop()
    guard.release()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
