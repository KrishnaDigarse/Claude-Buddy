#!/usr/bin/env python3
"""
Claude Code Hook Script for Claude Buddy Integration.

This script is designed to be used as a Claude Code hook. It sends events
to the local IPC server running in the Claude Buddy application.

IMPORTANT: Claude Code passes hook data via stdin as JSON with a
`hook_event_name` field (NOT via CLAUDE_HOOK_EVENT env var).

Usage:
    # In your Claude Code settings.json hooks:
    {
      "hooks": {
        "PreToolUse": [{"matcher": ".*", "command": "python path/to/claude_hooks.py"}],
        "PostToolUse": [{"matcher": ".*", "command": "python path/to/claude_hooks.py"}],
        "UserPromptSubmit": [{"command": "python path/to/claude_hooks.py"}],
        "Notification": [{"command": "python path/to/claude_hooks.py"}],
        "Stop": [{"command": "python path/to/claude_hooks.py"}],
        "SubagentStop": [{"command": "python path/to/claude_hooks.py"}]
      }
    }

Or run directly for testing:
    python claude_hooks.py task_started
    python claude_hooks.py tool_executing --tool Bash
    python claude_hooks.py waiting_permission
    python claude_hooks.py task_completed
"""

import sys
import json
import argparse
from typing import Dict, Any
from urllib import request, error


DEFAULT_IPC_URL = "http://127.0.0.1:8765/event"


# Map official Claude Code hook event names to our internal event types
HOOK_EVENT_MAP = {
    "UserPromptSubmit": "task_started",
    "PreToolUse": "pre_tool_use",
    "PostToolUse": "post_tool_use",
    "Notification": "notification",
    "Stop": "task_completed",
    "SubagentStop": "agent_completed",
}


def send_event(event_type: str, data: Dict[str, Any], url: str = DEFAULT_IPC_URL) -> bool:
    """Send an event to the Claude Buddy IPC server."""
    payload = json.dumps({"type": event_type, "data": data}).encode('utf-8')

    req = request.Request(
        url,
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )

    try:
        with request.urlopen(req, timeout=2) as response:
            if response.status == 200:
                return True
    except error.URLError:
        pass  # Server not running, fail silently
    except Exception:
        pass  # Any other error, fail silently

    return False


def get_hook_data() -> Dict[str, Any]:
    """Read hook data from stdin (provided by Claude Code as JSON)."""
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def handle_user_prompt_submit(hook_data: Dict[str, Any]) -> None:
    """Handle UserPromptSubmit hook - user sent a message."""
    send_event("task_started", {"prompt": hook_data.get("prompt", "")[:100]})


def handle_pre_tool_use(hook_data: Dict[str, Any]) -> None:
    """Handle PreToolUse hook - tool is about to execute."""
    tool_name = hook_data.get("tool_name", "unknown")
    send_event("pre_tool_use", {"tool": tool_name, "input": hook_data.get("tool_input", {})})


def handle_post_tool_use(hook_data: Dict[str, Any]) -> None:
    """Handle PostToolUse hook - tool completed."""
    tool_name = hook_data.get("tool_name", "unknown")
    send_event("tool_completed", {"tool": tool_name, "result": hook_data.get("tool_result", {})})


def handle_notification(hook_data: Dict[str, Any]) -> None:
    """Handle Notification hook - various notifications (permission, etc.)."""
    notification_type = hook_data.get("notification_type", "unknown")
    message = hook_data.get("message", "")

    if "permission" in notification_type.lower() or "input" in notification_type.lower():
        send_event("waiting_permission", {"type": notification_type, "message": message})
    else:
        send_event("notification", {"type": notification_type, "message": message})


def handle_stop(hook_data: Dict[str, Any]) -> None:
    """Handle Stop hook - task completed."""
    send_event("task_completed", {"reason": hook_data.get("stop_reason", "completed")})


def handle_subagent_stop(hook_data: Dict[str, Any]) -> None:
    """Handle SubagentStop hook - subagent completed."""
    send_event("agent_completed", {"agent": hook_data.get("agent_name", "unknown")})


def process_hook_event(hook_data: Dict[str, Any]) -> None:
    """Process a hook event based on hook_event_name from stdin JSON."""
    hook_event_name = hook_data.get("hook_event_name", "")

    if hook_event_name in HOOK_EVENT_MAP:
        handler_name = HOOK_EVENT_MAP[hook_event_name]
        # Call the appropriate handler
        handlers = {
            "task_started": handle_user_prompt_submit,
            "pre_tool_use": handle_pre_tool_use,
            "post_tool_use": handle_post_tool_use,
            "notification": handle_notification,
            "task_completed": handle_stop,
            "agent_completed": handle_subagent_stop,
        }
        if handler_name in handlers:
            handlers[handler_name](hook_data)
    else:
        # Unknown hook event - could log for debugging
        pass


def main():
    parser = argparse.ArgumentParser(description="Claude Buddy hook handler")
    parser.add_argument("event_type", nargs="?", help="Event type to send (for manual testing)")
    parser.add_argument("--url", default=DEFAULT_IPC_URL, help="IPC server URL")
    parser.add_argument("--tool", help="Tool name for tool events")
    parser.add_argument("--data", help="Additional JSON data")

    # Known hook types for manual testing
    hook_types = [
        "pre_tool_use", "post_tool_use", "user_prompt_submit",
        "notification", "stop", "subagent_stop",
        "task_started", "tool_executing", "waiting_permission",
        "task_completed", "agent_completed", "tool_completed",
        "idle", "sleep", "thinking", "planning"
    ]
    parser.add_argument("--hook", choices=hook_types, help="Hook type to simulate")

    args = parser.parse_args()

    # If running as a hook (stdin has data from Claude Code), process it
    if not sys.stdin.isatty():
        hook_data = get_hook_data()
        process_hook_event(hook_data)
        return

    # Manual testing mode
    if args.hook:
        event_type = args.hook
    elif args.event_type:
        event_type = args.event_type
    else:
        parser.print_help()
        return

    data = {}
    if args.data:
        try:
            data = json.loads(args.data)
        except json.JSONDecodeError:
            print("Invalid JSON data", file=sys.stderr)
            return

    if args.tool:
        data["tool"] = args.tool

    success = send_event(event_type, data, args.url)
    if success:
        print(f"Sent event: {event_type}")
    else:
        print(f"Failed to send event (is Buddy running?)", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()