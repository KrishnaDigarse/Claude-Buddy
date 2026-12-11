"""System tray integration for Claude Buddy."""
from typing import Callable, Optional
from PySide6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QAction, QPolygon
from PySide6.QtCore import Qt, QSize, QRect, QPoint


class TrayManager:
    """Manages system tray icon and menu."""

    def __init__(self, app: QApplication, parent_widget=None):
        self.app = app
        self.parent_widget = parent_widget
        self.tray_icon: Optional[QSystemTrayIcon] = None
        self.menu: Optional[QMenu] = None

        # Callbacks
        self.on_show_hide: Optional[Callable] = None
        self.on_pause_resume: Optional[Callable] = None
        self.on_settings: Optional[Callable] = None
        self.on_exit: Optional[Callable] = None
        self.on_reset_position: Optional[Callable] = None
        self.on_toggle_always_on_top: Optional[Callable] = None

        self._visible = True
        self._paused = False
        self._always_on_top = True

        self._setup_tray()

    def _setup_tray(self) -> None:
        """Create tray icon and menu."""
        # Create icon pixmap
        icon_pixmap = self._create_icon_pixmap(32)
        icon = QIcon(icon_pixmap)

        self.tray_icon = QSystemTrayIcon(icon, self.app)
        self.tray_icon.setToolTip("Claude Buddy")

        # Create menu
        self.menu = QMenu()
        self.menu.setStyleSheet("""
            QMenu {
                background-color: #2d2d30;
                color: #cccccc;
                border: 1px solid #3e3e42;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 24px 6px 24px;
                border-radius: 2px;
            }
            QMenu::item:selected {
                background-color: #3e3e42;
            }
            QMenu::separator {
                height: 1px;
                background: #3e3e42;
                margin: 4px 8px;
            }
        """)

        # Show/Hide action
        self.action_show_hide = QAction("Hide Buddy", self.menu)
        self.action_show_hide.triggered.connect(self._toggle_visibility)
        self.menu.addAction(self.action_show_hide)

        # Pause/Resume action
        self.action_pause_resume = QAction("Pause Animation", self.menu)
        self.action_pause_resume.triggered.connect(self._toggle_pause)
        self.menu.addAction(self.action_pause_resume)

        self.menu.addSeparator()

        # Always on top toggle
        self.action_always_on_top = QAction("Always on Top ✓", self.menu)
        self.action_always_on_top.setCheckable(True)
        self.action_always_on_top.setChecked(True)
        self.action_always_on_top.triggered.connect(self._toggle_always_on_top)
        self.menu.addAction(self.action_always_on_top)

        # Reset position
        self.action_reset_pos = QAction("Reset Position", self.menu)
        self.action_reset_pos.triggered.connect(self._reset_position)
        self.menu.addAction(self.action_reset_pos)

        self.menu.addSeparator()

        # Settings
        self.action_settings = QAction("Settings...", self.menu)
        self.action_settings.triggered.connect(self._open_settings)
        self.menu.addAction(self.action_settings)

        self.menu.addSeparator()

        # Exit
        self.action_exit = QAction("Exit", self.menu)
        self.action_exit.triggered.connect(self._exit_app)
        self.menu.addAction(self.action_exit)

        self.tray_icon.setContextMenu(self.menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _create_icon_pixmap(self, size: int) -> QPixmap:
        """Create a simple 8-bit chef icon for the tray."""
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        painter.setRenderHint(QPainter.TextAntialiasing, False)

        center = size // 2
        scale = size / 32.0

        # Chef hat (red triangle with brim)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(200, 60, 60))
        # Hat main
        hat_points = [
            QPoint(int(center - 12 * scale), int(center - 8 * scale)),
            QPoint(int(center - 24 * scale), int(center - 20 * scale)),
            QPoint(int(center - 6 * scale), int(center - 12 * scale)),
            QPoint(int(center + 6 * scale), int(center - 12 * scale)),
            QPoint(int(center + 24 * scale), int(center - 20 * scale)),
            QPoint(int(center + 12 * scale), int(center - 8 * scale)),
        ]
        painter.drawPolygon(QPolygon(hat_points))
        # White band
        painter.setBrush(QColor(255, 255, 255))
        painter.drawRect(int(center - 6 * scale), int(center - 10 * scale),
                         int(12 * scale), int(6 * scale))
        # Hat brim
        painter.setBrush(QColor(150, 45, 45))
        painter.drawRect(int(center - 24 * scale), int(center - 8 * scale),
                         int(48 * scale), int(4 * scale))

        # Face (skin)
        painter.setBrush(QColor(240, 190, 150))
        painter.drawEllipse(int(center - 8 * scale), int(center + 4 * scale),
                            int(16 * scale), int(12 * scale))

        # Moustache (black)
        painter.setBrush(QColor(25, 25, 25))
        painter.drawRect(int(center - 2 * scale), int(center + 10 * scale),
                         int(4 * scale), int(2 * scale))

        painter.end()
        return pixmap

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        """Handle tray icon clicks."""
        if reason == QSystemTrayIcon.DoubleClick:
            self._toggle_visibility()

    def _toggle_visibility(self) -> None:
        self._visible = not self._visible
        self.action_show_hide.setText("Show Buddy" if not self._visible else "Hide Buddy")
        if self.on_show_hide:
            self.on_show_hide(self._visible)

    def _toggle_pause(self) -> None:
        self._paused = not self._paused
        self.action_pause_resume.setText("Resume Animation" if self._paused else "Pause Animation")
        if self.on_pause_resume:
            self.on_pause_resume(self._paused)

    def _toggle_always_on_top(self, checked: bool) -> None:
        self._always_on_top = checked
        self.action_always_on_top.setText("Always on Top ✓" if checked else "Always on Top")
        if self.on_toggle_always_on_top:
            self.on_toggle_always_on_top(checked)

    def _reset_position(self) -> None:
        if self.on_reset_position:
            self.on_reset_position()

    def _open_settings(self) -> None:
        if self.on_settings:
            self.on_settings()

    def _exit_app(self) -> None:
        if self.on_exit:
            self.on_exit()

    def set_visibility(self, visible: bool) -> None:
        """Update visibility from external source."""
        self._visible = visible
        self.action_show_hide.setText("Show Buddy" if not visible else "Hide Buddy")

    def set_paused(self, paused: bool) -> None:
        """Update pause state from external source."""
        self._paused = paused
        self.action_pause_resume.setText("Resume Animation" if paused else "Pause Animation")

    def set_always_on_top(self, on_top: bool) -> None:
        """Update always on top from external source."""
        self._always_on_top = on_top
        self.action_always_on_top.setChecked(on_top)
        self.action_always_on_top.setText("Always on Top ✓" if on_top else "Always on Top")

    def show_message(self, title: str, message: str, icon: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.Information) -> None:
        """Show tray notification."""
        if self.tray_icon:
            self.tray_icon.showMessage(title, message, icon, 3000)

    def cleanup(self) -> None:
        """Clean up tray resources."""
        if self.tray_icon:
            self.tray_icon.hide()
            self.tray_icon.deleteLater()
            self.tray_icon = None