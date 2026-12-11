"""Local IPC server for Claude Code integration."""
import json
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Callable, Dict, Any, Optional
from urllib.parse import urlparse, parse_qs

from .state_manager import StateManager, Event


class IPCRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for IPC."""

    # Disable logging
    def log_message(self, format, *args):
        pass

    def do_POST(self):
        """Handle POST requests for events."""
        parsed = urlparse(self.path)

        if parsed.path == "/event":
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')

            try:
                data = json.loads(body) if body else {}
                event_type = data.get("type", "unknown")
                event_data = data.get("data", {})

                # Forward to state manager
                if hasattr(self.server, 'state_manager'):
                    self.server.state_manager.handle_claude_event(event_type, event_data)

                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "ok"}).encode())

            except json.JSONDecodeError:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b'Invalid JSON')
        else:
            self.send_response(404)
            self.end_headers()

    def do_GET(self):
        """Handle GET requests for status."""
        parsed = urlparse(self.path)

        if parsed.path == "/status":
            if hasattr(self.server, 'state_manager'):
                state = self.server.state_manager.get_state().value
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"state": state}).encode())
            else:
                self.send_response(503)
                self.end_headers()
        elif parsed.path == "/health":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
        else:
            self.send_response(404)
            self.end_headers()


class IPCServer:
    """Local HTTP server for receiving Claude Code events."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8765):
        self.host = host
        self.port = port
        self.server: Optional[HTTPServer] = None
        self.thread: Optional[threading.Thread] = None
        self.state_manager: Optional[StateManager] = None
        self._running = False

    def set_state_manager(self, state_manager: StateManager) -> None:
        """Set the state manager to forward events to."""
        self.state_manager = state_manager

    def start(self) -> bool:
        """Start the IPC server in a background thread."""
        if self._running:
            return True

        try:
            self.server = HTTPServer((self.host, self.port), IPCRequestHandler)
            self.server.state_manager = self.state_manager

            self.thread = threading.Thread(target=self._run_server, daemon=True)
            self.thread.start()

            # Wait a moment for server to start
            time.sleep(0.1)
            self._running = True
            return True
        except OSError as e:
            print(f"Failed to start IPC server on {self.host}:{self.port}: {e}")
            return False

    def _run_server(self) -> None:
        """Run the HTTP server."""
        if self.server:
            self.server.serve_forever()

    def stop(self) -> None:
        """Stop the IPC server."""
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self._running = False
        if self.thread:
            self.thread.join(timeout=1.0)

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}"


def create_ipc_server(state_manager: StateManager, port: int = 8765) -> IPCServer:
    """Create and configure IPC server with state manager."""
    server = IPCServer(port=port)
    server.set_state_manager(state_manager)
    return server