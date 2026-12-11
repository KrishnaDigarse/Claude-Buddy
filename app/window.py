"""Main window for Claude Buddy - frameless transparent desktop window."""
from typing import Optional, Callable
from PySide6.QtWidgets import QWidget, QMenu, QApplication
from PySide6.QtCore import Qt, QPoint, QTimer, QRect
from PySide6.QtGui import QAction, QCursor, QGuiApplication, QScreen

from .character import CharacterWidget
from .animation import AnimationController, create_default_controller
from .state_manager import StateManager, CharacterState
from .settings import Settings


class BuddyWindow(QWidget):
    """Frameless transparent window containing the character."""

    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self._dragging = False
        self._drag_offset = QPoint()
        self._animation_timer: Optional[QTimer] = None

        # Initialize animation system
        self.animation_controller = create_default_controller(settings.animation_speed)
        self.state_manager = StateManager(self.animation_controller)
        self.character = CharacterWidget(self.animation_controller, settings, self)

        # Connect state manager signals
        self.state_manager.on("state_changed", self._on_state_changed)

        self._setup_window()
        self._setup_animation_timer()
        self._restore_position()

    def _setup_window(self) -> None:
        """Configure window properties."""
        # Frameless, transparent, always on top
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |  # No taskbar entry
            Qt.WindowTransparentForInput  # Allow clicks through when not dragging
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        # Set size from settings
        size = self.settings.character_size
        self.resize(size, size)
        self.character.set_size(size)

        # Apply always-on-top setting
        if not self.settings.always_on_top:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
            self.show()  # Re-apply flags

        # Context menu
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)

        # Focus policy - don't steal focus
        self.setFocusPolicy(Qt.NoFocus)

    def _setup_animation_timer(self) -> None:
        """Set up animation update timer."""
        self._animation_timer = QTimer(self)
        self._animation_timer.setInterval(16)  # ~60 FPS
        self._animation_timer.timeout.connect(self._update_animation)
        self._animation_timer.start()

    def _update_animation(self) -> None:
        """Update animation and repaint if needed."""
        if not self.settings.animation_enabled or self.state_manager.is_paused():
            return

        # Process any queued events from external sources
        self.state_manager.process_events()

        # Update animation controller (16ms delta)
        frame_changed = self.animation_controller.update(16)
        if frame_changed:
            self.character.update()

    def _restore_position(self) -> None:
        """Restore window position from settings."""
        x, y = self.settings.get_window_position()
        if x is not None and y is not None:
            # Validate position is on screen
            if self._is_position_valid(x, y):
                self.move(x, y)
                return

        # Default: bottom-right corner
        self._move_to_default_position()

    def _move_to_default_position(self) -> None:
        """Move to bottom-right corner of primary screen."""
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            margin = 20
            x = geo.right() - self.width() - margin
            y = geo.bottom() - self.height() - margin
            self.move(x, y)

    def _is_position_valid(self, x: int, y: int) -> bool:
        """Check if position is on any screen."""
        for screen in QGuiApplication.screens():
            geo = screen.availableGeometry()
            if geo.contains(x, y):
                return True
        return False

    def _save_position(self) -> None:
        """Save current window position."""
        pos = self.pos()
        self.settings.set_window_position(pos.x(), pos.y())

    def _on_state_changed(self, old_state: CharacterState, new_state: CharacterState) -> None:
        """Handle state changes."""
        pass  # Could add logging or effects here

    # Mouse event handlers for dragging
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._drag_offset = event.globalPosition().toPoint() - self.pos()
            event.accept()
        elif event.button() == Qt.RightButton:
            # Right-click handled by context menu policy
            pass
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging and event.buttons() & Qt.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            self.move(new_pos)
            event.accept()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self._save_position()
            event.accept()
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.character.show_speech("Hello!")
            event.accept()
        super().mouseDoubleClickEvent(event)

    def enterEvent(self, event) -> None:
        """Mouse entered character area - subtle reaction."""
        # Could add hover effect here
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        """Mouse left character area."""
        super().leaveEvent(event)

    def _show_context_menu(self, pos) -> None:
        """Show right-click context menu."""
        menu = QMenu(self)
        menu.setStyleSheet("""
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

        state = self.state_manager.get_state()

        # Sleep/Wake
        if state == CharacterState.SLEEPING:
            action_wake = QAction("Wake Up ☀️", menu)
            action_wake.triggered.connect(lambda: self.state_manager.set_state(CharacterState.IDLE))
        else:
            action_sleep = QAction("Go to Sleep 🌙", menu)
            action_sleep.triggered.connect(lambda: self.state_manager.set_state(CharacterState.SLEEPING))
        menu.addAction(action_wake if state == CharacterState.SLEEPING else action_sleep)

        # Pause/Resume
        if self.state_manager.is_paused():
            action_resume = QAction("Resume Animation ▶️", menu)
            action_resume.triggered.connect(self.state_manager.resume)
        else:
            action_pause = QAction("Pause Animation ⏸️", menu)
            action_pause.triggered.connect(self.state_manager.pause)
        menu.addAction(action_resume if self.state_manager.is_paused() else action_pause)

        menu.addSeparator()

        # Always on top
        action_top = QAction("Always on Top", menu)
        action_top.setCheckable(True)
        action_top.setChecked(self.settings.always_on_top)
        action_top.triggered.connect(self._toggle_always_on_top)
        menu.addAction(action_top)

        # Reset position
        action_reset = QAction("Reset Position 🔄", menu)
        action_reset.triggered.connect(self._reset_position)
        menu.addAction(action_reset)

        # Hide
        action_hide = QAction("Hide Buddy", menu)
        action_hide.triggered.connect(self.hide)
        menu.addAction(action_hide)

        menu.addSeparator()

        # Exit
        action_exit = QAction("Exit ❌", menu)
        action_exit.triggered.connect(QApplication.instance().quit)
        menu.addAction(action_exit)

        menu.exec(QCursor.pos())

    def _toggle_always_on_top(self, checked: bool = None) -> None:
        """Toggle always-on-top setting."""
        if checked is None:
            checked = not self.settings.always_on_top
        self.settings.always_on_top = checked
        flags = self.windowFlags()
        if checked:
            flags |= Qt.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()  # Re-apply flags

    def _reset_position(self) -> None:
        """Reset to default bottom-right position."""
        self._move_to_default_position()
        self._save_position()

    def set_animation_enabled(self, enabled: bool) -> None:
        """Enable/disable animation."""
        self.settings.animation_enabled = enabled

    def set_animation_speed(self, speed: float) -> None:
        """Set animation speed."""
        self.settings.animation_speed = speed
        self.animation_controller.set_speed(speed)

    def set_character_size(self, size: int) -> None:
        """Change character size."""
        self.settings.character_size = size
        self.resize(size, size)
        self.character.set_size(size)

    def show_character(self) -> None:
        """Show the character window."""
        self.show()
        self.raise_()

    def hide_character(self) -> None:
        """Hide the character window."""
        self.hide()

    def toggle_visibility(self) -> None:
        """Toggle character visibility."""
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def is_character_visible(self) -> bool:
        return self.isVisible()

    def closeEvent(self, event) -> None:
        """Handle window close - save position and clean up."""
        self._save_position()
        if self._animation_timer:
            self._animation_timer.stop()
        super().closeEvent(event)

    def cleanup(self) -> None:
        """Clean up resources."""
        if self._animation_timer:
            self._animation_timer.stop()
            self._animation_timer.deleteLater()
            self._animation_timer = None