"""State manager for Claude Buddy - handles character state and external events."""
from enum import Enum
from typing import Callable, Dict, List, Optional, Any
from dataclasses import dataclass
import threading
import time

from .animation import AnimationController, AnimationState


class CharacterState(Enum):
    """High-level character states."""
    IDLE = "idle"
    SLEEPING = "sleeping"
    # Milestone 2: Claude Code integration states
    WORKING = "working"
    THINKING = "thinking"
    WAITING = "waiting"
    COMPLETED = "completed"


@dataclass
class Event:
    """Event from external source (e.g., Claude Code hooks)."""
    type: str
    data: Dict[str, Any] = None
    timestamp: float = None

    def __post_init__(self):
        if self.data is None:
            self.data = {}
        if self.timestamp is None:
            self.timestamp = time.time()


class StateManager:
    """
    Manages character state and provides interface for external events.
    Designed for future Claude Code integration via local IPC.
    """

    def __init__(self, animation_controller: AnimationController):
        self._controller = animation_controller
        self._character_state = CharacterState.IDLE
        self._callbacks: Dict[str, List[Callable]] = {
            "state_changed": [],
            "event_received": [],
        }
        self._event_queue: List[Event] = []
        self._lock = threading.Lock()
        self._paused = False

        # Connect to animation controller
        self._controller.on("state_changed", self._on_animation_state_changed)

    def _on_animation_state_changed(self, old_state: AnimationState, new_state: AnimationState) -> None:
        """Sync character state with animation state."""
        new_char_state = self._animation_to_character_state(new_state)
        if new_char_state != self._character_state:
            old_char_state = self._character_state
            self._character_state = new_char_state
            self._emit("state_changed", old_char_state, new_char_state)

    def _animation_to_character_state(self, anim_state: AnimationState) -> CharacterState:
        mapping = {
            AnimationState.IDLE: CharacterState.IDLE,
            AnimationState.SLEEPING: CharacterState.SLEEPING,
            AnimationState.WORKING: CharacterState.WORKING,
            AnimationState.THINKING: CharacterState.THINKING,
            AnimationState.WAITING: CharacterState.WAITING,
            AnimationState.COMPLETED: CharacterState.COMPLETED,
        }
        return mapping.get(anim_state, CharacterState.IDLE)

    def _character_to_animation_state(self, char_state: CharacterState) -> AnimationState:
        mapping = {
            CharacterState.IDLE: AnimationState.IDLE,
            CharacterState.SLEEPING: AnimationState.SLEEPING,
            CharacterState.WORKING: AnimationState.WORKING,
            CharacterState.THINKING: AnimationState.THINKING,
            CharacterState.WAITING: AnimationState.WAITING,
            CharacterState.COMPLETED: AnimationState.COMPLETED,
        }
        return mapping.get(char_state, AnimationState.IDLE)

    def get_state(self) -> CharacterState:
        """Get current character state."""
        return self._character_state

    def set_state(self, state: CharacterState, force: bool = False) -> bool:
        """Set character state."""
        if self._paused:
            return False
        anim_state = self._character_to_animation_state(state)
        return self._controller.set_state(anim_state, force)

    def toggle_sleep(self) -> CharacterState:
        """Toggle between idle and sleeping."""
        if self._character_state == CharacterState.SLEEPING:
            self.set_state(CharacterState.IDLE)
        else:
            self.set_state(CharacterState.SLEEPING)
        return self._character_state

    def pause(self) -> None:
        """Pause all animations."""
        self._paused = True
        self._controller.pause()

    def resume(self) -> None:
        """Resume animations."""
        self._paused = False
        self._controller.resume()

    def is_paused(self) -> bool:
        return self._paused

    def set_animation_speed(self, speed: float) -> None:
        """Set animation speed multiplier."""
        self._controller.set_speed(speed)

    # Event handling for future Claude Code integration
    def receive_event(self, event: Event) -> None:
        """Receive external event (thread-safe)."""
        with self._lock:
            self._event_queue.append(event)
        self._emit("event_received", event)

    def process_events(self) -> List[Event]:
        """Process queued events. Call from main thread."""
        with self._lock:
            events = self._event_queue.copy()
            self._event_queue.clear()

        # Map Claude Code hook events to character states
        state_mapping = {
            # Task/agent events
            "task_started": CharacterState.WORKING,
            "agent_started": CharacterState.WORKING,
            "tool_executing": CharacterState.WORKING,
            "pre_tool_use": CharacterState.WORKING,

            # Thinking/planning
            "thinking": CharacterState.THINKING,
            "planning": CharacterState.THINKING,

            # Waiting for user
            "waiting_permission": CharacterState.WAITING,
            "input_required": CharacterState.WAITING,
            "permission_requested": CharacterState.WAITING,

            # Completion
            "task_completed": CharacterState.COMPLETED,
            "agent_completed": CharacterState.COMPLETED,
            "tool_completed": CharacterState.COMPLETED,

            # Idle/sleep
            "idle": CharacterState.IDLE,
            "sleep": CharacterState.SLEEPING,
        }

        for event in events:
            if event.type in state_mapping:
                self.set_state(state_mapping[event.type])

        return events

    def handle_claude_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        Handle events from Claude Code hooks.
        This is the main integration point for Milestone 2.
        Maps Claude Code hook events to character states.
        Queues event for main-thread processing.
        """
        event = Event(type=event_type, data=data)
        self.receive_event(event)

    # Callback system
    def on(self, event: str, callback: Callable) -> None:
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    def off(self, event: str, callback: Callable) -> None:
        if event in self._callbacks and callback in self._callbacks[event]:
            self._callbacks[event].remove(callback)

    def _emit(self, event: str, *args, **kwargs) -> None:
        for callback in self._callbacks.get(event, []):
            try:
                callback(*args, **kwargs)
            except Exception:
                pass  # Fail silently for callbacks