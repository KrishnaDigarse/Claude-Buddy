# Claude Buddy – 8-bit Chef Desktop Companion

An animated 8-bit chef character that lives on your Windows desktop and reacts to your coding activity via Claude Code (including fcc-claude) hooks.

![Claude Buddy](assets/sprites/preview.png)

---

## Features

### Core Desktop Pet (Milestone 1)
- **Original 8-bit chef** – Red chef hat, blue overalls, moustache, cooking station with stove, pot, and frying pan
- **Idle animation** – Chef rests, breathes, blinks, looks around, wipes brow
- **Sleeping animation** – Closed eyes, slower breathing, floating Zzz particles
- **Draggable** – Left-click and drag anywhere on desktop
- **Right-click context menu** – Sleep/Wake, Pause/Resume, Always-on-Top, Reset Position, Hide, Exit
- **Double-click** – Shows a friendly speech bubble
- **System tray** – Show/hide, pause/resume, settings, exit
- **Persistent settings** – Position, size, animation speed saved to JSON
- **Low resource usage** – Efficient 60 FPS animation loop, minimal CPU/RAM

### Claude Code Integration (Milestone 2)
- **Local IPC server** – HTTP endpoint at `http://127.0.0.1:8765`
- **Working state** – Chef actively cooks: stirs pan, flips food, steam rises (~12 FPS)
- **Thinking state** – Chef hand on chin, thought bubble with pulsing dots
- **Waiting state** – Chef checks pocket watch, taps foot impatiently
- **Completed state** – Chef presents dish proudly with happy bounce
- **Hook script** – `claude_hooks.py` integrates with Claude Code / fcc-claude

---

## Quick Start

### Requirements
- **Windows 10/11**
- **Python 3.10+**
- **PySide6** (`pip install PySide6`)

### Installation

```bash
# Clone or navigate to the project
cd claude-buddy

# Install dependencies
pip install -r requirements.txt

# Run the application
python -m app.main
```

The chef appears in the bottom-right corner of your primary monitor.

---

## Usage

### Mouse Interactions
| Action | Effect |
|--------|--------|
| **Left-click + drag** | Move chef anywhere on desktop |
| **Right-click** | Open context menu |
| **Double-click** | Show "Hello!" speech bubble |
| **Tray icon (left-click)** | Toggle visibility |
| **Tray icon (right-click)** | Open tray menu |

### Context Menu (Right-click on Chef)
- **Go to Sleep / Wake Up** – Toggle sleeping state
- **Pause Animation / Resume Animation** – Freeze/unfreeze all animations
- **Always on Top** – Keep chef above other windows
- **Reset Position** – Return to bottom-right corner
- **Hide Chef** – Hide window (app stays running in tray)
- **Exit** – Quit application

### Tray Menu
- **Show/Hide Chef** – Toggle visibility
- **Pause/Resume Animation** – Toggle animation
- **Always on Top** – Toggle always-on-top
- **Reset Position** – Return to default position
- **Settings** – Placeholder (not yet implemented)
- **Exit** – Quit application

---

## Configuration

Settings are stored in `config/settings.json`:

```json
{
    "character_size": 96,
    "animation_speed": 1.0,
    "always_on_top": true,
    "startup_position": {"x": null, "y": null},
    "animation_enabled": true,
    "sound_enabled": false,
    "window_position": {"x": 100, "y": 200}
}
```

| Setting | Range | Description |
|---------|-------|-------------|
| `character_size` | 32–256 | Chef size in pixels |
| `animation_speed` | 0.1–3.0 | Animation speed multiplier |
| `always_on_top` | true/false | Keep window above others |
| `animation_enabled` | true/false | Enable/disable animations |
| `sound_enabled` | true/false | Sound effects (future) |
| `window_position` | x,y | Last window position |
| `startup_position` | x,y/null | Override default position |

---

## Architecture

```
claude-buddy/
├── app/
│   ├── main.py           # Entry point
│   ├── window.py         # Frameless transparent window
│   ├── character.py      # 8-bit chef pixel-art rendering
│   ├── animation.py      # Frame-based animation controller
│   ├── state_manager.py  # State & event handling
│   ├── settings.py       # JSON settings persistence
│   ├── tray.py           # System tray integration
│   └── ipc_server.py     # Local HTTP IPC server (port 8765)
├── assets/
│   ├── sprites/          # Sprite assets (future)
│   └── animations/       # Animation definitions
├── config/
│   └── settings.json     # User settings
├── tests/
│   ├── test_animation.py
│   ├── test_settings.py
│   └── test_state_manager.py
├── claude_hooks.py       # Claude Code hook script
├── requirements.txt
├── README.md
└── .gitignore
```

### Key Components
- **AnimationController** – Frame-based animation with variable durations, callbacks, loop/non-loop support
- **StateManager** – High-level character states, external event interface, thread-safe event queue
- **CharacterWidget** – QPainter-based pixel-art rendering with nearest-neighbor scaling (no anti-aliasing)
- **BuddyWindow** – Frameless, transparent, always-on-top Qt window with drag support
- **TrayManager** – System tray icon with context menu
- **IPCServer** – Local HTTP server for receiving Claude Code events

---

## Claude Code / fcc-claude Integration

The buddy reacts to your coding activity in real-time via the **hooks system**.

### How It Works
1. **Claude Buddy** runs a local HTTP server on `http://127.0.0.1:8765`
2. **Claude Code / fcc-claude** executes `claude_hooks.py` on hook events
3. **Hook script** reads `hook_event_name` from stdin JSON (official spec)
4. **Hook script** POSTs mapped event to IPC server
5. **StateManager** queues event for main thread → chef changes animation

### Supported Hook Events

| Claude Code Hook | `hook_event_name` | Internal Event | Chef State |
|------------------|-------------------|----------------|------------|
| UserPromptSubmit | `UserPromptSubmit` | `task_started` | **Working** (cooking) |
| PreToolUse | `PreToolUse` | `pre_tool_use` | **Working** |
| PostToolUse | `PostToolUse` | `tool_completed` | **Completed** |
| Notification (permission) | `Notification` | `waiting_permission` | **Waiting** (watch/foot tap) |
| Stop | `Stop` | `task_completed` | **Completed** |
| SubagentStop | `SubagentStop` | `agent_completed` | **Completed** |

### Setup for fcc-claude / Standard Claude Code

**1. Find your settings.json location:**
- Windows: `%APPDATA%\Claude\settings.json` or `%USERPROFILE%\.claude\settings.json`
- fcc-claude may use a different path – check its documentation

**2. Add hooks configuration:**
```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ],
    "PreToolUse": [
      { "matcher": ".*", "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ],
    "PostToolUse": [
      { "matcher": ".*", "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ],
    "Notification": [
      { "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ],
    "Stop": [
      { "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ],
    "SubagentStop": [
      { "command": "C:/Users/krish/AppData/Local/Programs/Python/Python310/python.exe C:/buddy/claude_hooks.py" }
    ]
  }
}
```

**Important notes for fcc-claude:**
- Use **forward slashes** in paths (`C:/buddy/claude_hooks.py`) – backslashes get mangled
- Use **absolute path** to python executable
- Place `claude_hooks.py` in a simple path without spaces (e.g., `C:/buddy/`)
- The hook script reads `hook_event_name` from **stdin JSON**, NOT from `CLAUDE_HOOK_EVENT` env var

### Manual Testing (without Claude Code)

```bash
# Test each state manually
cd claude-buddy

# Chef starts cooking
python claude_hooks.py --hook task_started

# Chef waits for permission (watch + foot tap)
python claude_hooks.py --hook waiting_permission

# Chef celebrates completion
python claude_hooks.py --hook task_completed

# Chef goes back to idle
python claude_hooks.py --hook idle

# Chef sleeps
python claude_hooks.py --hook sleep
```

Or via direct HTTP:
```bash
curl -X POST http://127.0.0.1:8765/event -H "Content-Type: application/json" -d '{"type":"task_started"}'
curl -X POST http://127.0.0.1:8765/event -H "Content-Type: application/json" -d '{"type":"waiting_permission"}'
curl -X POST http://127.0.0.1:8765/event -H "Content-Type: application/json" -d '{"type":"task_completed"}'
curl -X POST http://127.0.0.1:8765/event -H "Content-Type: application/json" -d '{"type":"idle"}'
curl -X POST http://127.0.0.1:8765/event -H "Content-Type: application/json" -d '{"type":"sleep"}'
```

### IPC Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/event` | POST | Send event: `{"type": "event_name", "data": {...}}` |
| `/status` | GET | Get current chef state: `{"state": "working"}` |
| `/health` | GET | Health check: `{"status": "healthy"}` |

---

## Troubleshooting

### Chef doesn't react to Claude Code
1. **Verify IPC server is running** – Check `http://127.0.0.1:8765/health`
2. **Check hook script path** – Must be absolute, forward slashes, no spaces
3. **Verify Python path** – Use full path to `python.exe`
4. **Test manually** – Run `python claude_hooks.py --hook task_started`
5. **Check fcc-claude logs** – Hook execution errors may appear there

### Port 8765 already in use
```bash
# Find and kill process using port 8765
netstat -ano | findstr :8765
taskkill /PID <pid> /F
```

### Chef window not visible
- Check system tray (hidden icons area)
- Right-click tray icon → "Show Chef"
- Reset position via context menu or tray menu

### High CPU usage
- Reduce `animation_speed` in settings
- Ensure `animation_enabled` is true (paused uses minimal CPU)

### Settings not persisting
- Check `config/settings.json` write permissions
- Run as administrator once to create config directory

---

## Development

### Running Tests
```bash
cd claude-buddy
python -m pytest tests/ -v
# or
python -m unittest discover tests -v
```

### Adding New Animations
1. Add `AnimationState` enum value in `animation.py`
2. Create `create_*_animation()` function with frame sequence
3. Register in `create_default_controller()`
4. Add rendering in `character.py` paintEvent()
5. Map in `StateManager.process_events()` state_mapping

### Project Principles
- **No unnecessary abstraction** – Direct, readable code
- **Pixel-perfect rendering** – Nearest-neighbor scaling, no anti-aliasing on art
- **Event-driven** – Animation updates via QTimer (16ms ≈ 60 FPS), not busy loops
- **Clean separation** – Rendering, logic, settings, IPC all in separate modules
- **Thread safety** – Events queued from HTTP thread, processed on Qt main thread

---

## License

MIT License – Feel free to use, modify, and distribute.

---

## Credits

Built with **Python 3.10+** and **PySide6 (Qt6)**.  
Original 8-bit chef pixel art created programmatically (no external assets).  
Inspired by classic platformer aesthetics – 100% original character design.

---

## Support

- **Issues**: Check the GitHub repository
- **Logs**: Application prints to stdout/stderr
- **IPC Debug**: `curl http://127.0.0.1:8765/status` for current state