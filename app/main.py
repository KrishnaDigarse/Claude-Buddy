"""Main entry point for Claude Buddy."""
import sys
from pathlib import Path

# Add parent directory to path for imports
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from app.window import BuddyWindow
from app.tray import TrayManager
from app.settings import Settings
from app.ipc_server import create_ipc_server


def main():
    # Enable high DPI scaling (Qt6 handles this automatically, but set policy for consistency)
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)

    app = QApplication(sys.argv)
    app.setApplicationName("Claude Buddy")
    app.setApplicationDisplayName("Claude Buddy")
    app.setQuitOnLastWindowClosed(False)  # Keep running when window hidden

    # Load settings
    settings = Settings()

    # Create main window
    window = BuddyWindow(settings)

    # Create system tray
    tray = TrayManager(app, window)

    # Create IPC server for Claude Code integration
    ipc_server = create_ipc_server(window.state_manager, port=8765)
    ipc_server.start()

    # Connect tray callbacks
    tray.on_show_hide = lambda visible: window.show_character() if visible else window.hide_character()
    tray.on_pause_resume = lambda paused: window.state_manager.pause() if paused else window.state_manager.resume()
    tray.on_toggle_always_on_top = lambda checked: window._toggle_always_on_top(checked)
    tray.on_reset_position = window._reset_position
    tray.on_settings = lambda: print("Settings dialog not yet implemented")
    tray.on_exit = app.quit

    # Sync initial states
    tray.set_visibility(window.is_character_visible())
    tray.set_paused(window.state_manager.is_paused())
    tray.set_always_on_top(settings.always_on_top)

    # Show window initially
    window.show_character()

    # Handle cleanup on exit
    def cleanup():
        window.cleanup()
        tray.cleanup()
        ipc_server.stop()

    app.aboutToQuit.connect(cleanup)

    # Run application
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())