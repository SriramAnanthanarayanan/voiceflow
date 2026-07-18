"""Floating overlay shown during recording and after transcription."""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import (
    OVERLAY_WIDTH,
    OVERLAY_HEIGHT,
    OVERLAY_OPACITY,
    OVERLAY_DISPLAY_MS,
)

logger = get_logger(__name__)


class Overlay(QWidget):
    """
    Small frameless overlay.

    Never steals focus. Shows recording state and results.
    All public methods are safe to call via signals from other threads.
    """

    show_listening_signal = Signal()
    show_result_signal = Signal(int)
    show_error_signal = Signal(str)
    hide_signal = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._setup_window()
        self._setup_ui()
        self._connect_signals()

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def _setup_window(self) -> None:
        """Configure frameless, focus-free, always-on-top window."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowOpacity(OVERLAY_OPACITY)
        self.setFixedSize(OVERLAY_WIDTH, OVERLAY_HEIGHT)
        self._move_to_bottom_center()

    def _setup_ui(self) -> None:
        """Build label inside rounded container."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._container = QWidget(self)
        self._container.setStyleSheet(
            """
            background-color: rgba(30, 30, 30, 230);
            border-radius: 12px;
            """
        )
        container_layout = QVBoxLayout(self._container)

        self._label = QLabel("", self._container)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setStyleSheet("color: white; background: transparent;")
        font = QFont()
        font.setPointSize(14)
        self._label.setFont(font)
        container_layout.addWidget(self._label)

        layout.addWidget(self._container)

    def _connect_signals(self) -> None:
        """Wire cross-thread signals to slots."""
        self.show_listening_signal.connect(self._show_listening)
        self.show_result_signal.connect(self._show_result)
        self.show_error_signal.connect(self._show_error)
        self.hide_signal.connect(self.hide)

    def _move_to_bottom_center(self) -> None:
        """Position overlay at bottom center of primary screen."""
        screen = QGuiApplication.primaryScreen().availableGeometry()
        x = screen.center().x() - OVERLAY_WIDTH // 2
        y = screen.bottom() - OVERLAY_HEIGHT - 60
        self.move(x, y)

    def _show_listening(self) -> None:
        """Show recording indicator."""
        self._hide_timer.stop()
        self._label.setText("\U0001F3A4 Listening...")
        self.show()
        logger.debug("Overlay: listening")

    def _show_result(self, word_count: int) -> None:
        """Show transcription result briefly."""
        self._label.setText(f"✔ {word_count} words")
        self.show()
        self._hide_timer.start(OVERLAY_DISPLAY_MS)
        logger.debug(f"Overlay: result ({word_count} words)")

    def _show_error(self, message: str) -> None:
        """Show error message briefly."""
        self._label.setText(f"⚠ {message}")
        self.show()
        self._hide_timer.start(OVERLAY_DISPLAY_MS * 2)
        logger.debug(f"Overlay: error ({message})")
