"""System tray icon and menu."""

from typing import Callable, Optional

from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QBrush
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from voiceflow.app.utils.logging import get_logger

logger = get_logger(__name__)


def _make_icon(color: str) -> QIcon:
    """Create simple circular tray icon."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QBrush(QColor(color)))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(8, 8, 48, 48)
    painter.end()
    return QIcon(pixmap)


class SystemTray:
    """
    System tray icon with Enable/Disable/Settings/Exit menu.
    """

    def __init__(
        self,
        on_toggle_enabled: Optional[Callable[[bool], None]] = None,
        on_settings: Optional[Callable[[], None]] = None,
        on_exit: Optional[Callable[[], None]] = None,
        on_toggle_startup: Optional[Callable[[bool], None]] = None,
        startup_enabled: bool = False,
        hotkey: str = "f9",
    ):
        """
        Initialize tray icon.

        Args:
            on_toggle_enabled: Called with new enabled state
            on_settings: Called when Settings clicked
            on_exit: Called when Exit clicked
            on_toggle_startup: Called with new start-with-Windows state
            startup_enabled: Initial checked state of the startup item
        """
        self._on_toggle_enabled = on_toggle_enabled
        self._on_settings = on_settings
        self._on_exit = on_exit
        self._on_toggle_startup = on_toggle_startup
        self._startup_enabled = startup_enabled
        self._enabled = True

        self._icon_active = _make_icon("#4CAF50")
        self._icon_disabled = _make_icon("#9E9E9E")
        self._icon_recording = _make_icon("#F44336")

        self._tray = QSystemTrayIcon(self._icon_active)
        self._tray.setToolTip(f"VoiceFlow — hold {hotkey.title()} to dictate")
        self._build_menu()

    def _build_menu(self) -> None:
        """Build tray context menu."""
        self._menu = QMenu()

        self._enable_action = QAction("Disable")
        self._enable_action.triggered.connect(self._toggle_enabled)
        self._menu.addAction(self._enable_action)

        self._menu.addSeparator()

        settings_action = QAction("Settings")
        settings_action.triggered.connect(self._handle_settings)
        self._menu.addAction(settings_action)
        self._settings_action = settings_action

        startup_action = QAction("Start with Windows")
        startup_action.setCheckable(True)
        startup_action.setChecked(self._startup_enabled)
        startup_action.triggered.connect(self._handle_toggle_startup)
        self._menu.addAction(startup_action)
        self._startup_action = startup_action

        self._menu.addSeparator()

        exit_action = QAction("Exit")
        exit_action.triggered.connect(self._handle_exit)
        self._menu.addAction(exit_action)
        self._exit_action = exit_action

        self._tray.setContextMenu(self._menu)

    def show(self) -> None:
        """Show tray icon."""
        self._tray.show()
        logger.info("System tray shown")

    def hide(self) -> None:
        """Hide tray icon."""
        self._tray.hide()

    def set_recording(self, recording: bool) -> None:
        """Update icon to reflect recording state."""
        if recording:
            self._tray.setIcon(self._icon_recording)
        else:
            self._tray.setIcon(
                self._icon_active if self._enabled else self._icon_disabled
            )

    def notify(self, title: str, message: str) -> None:
        """Show tray notification balloon."""
        self._tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 3000)

    @property
    def enabled(self) -> bool:
        """Whether dictation is enabled."""
        return self._enabled

    def _toggle_enabled(self) -> None:
        """Toggle enabled state."""
        self._enabled = not self._enabled
        self._enable_action.setText("Disable" if self._enabled else "Enable")
        self._tray.setIcon(self._icon_active if self._enabled else self._icon_disabled)
        logger.info(f"Dictation {'enabled' if self._enabled else 'disabled'}")

        if self._on_toggle_enabled:
            self._on_toggle_enabled(self._enabled)

    def _handle_settings(self) -> None:
        if self._on_settings:
            self._on_settings()

    def _handle_toggle_startup(self, checked: bool) -> None:
        if self._on_toggle_startup:
            self._on_toggle_startup(checked)

    def set_startup_checked(self, checked: bool) -> None:
        """Sync the startup menu checkbox (e.g., after a failed toggle)."""
        self._startup_action.setChecked(checked)

    def _handle_exit(self) -> None:
        logger.info("Exit requested from tray")
        if self._on_exit:
            self._on_exit()
