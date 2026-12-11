"""Animation system for Claude Buddy - 8-bit Chef Character."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Callable
import random


class AnimationState(Enum):
    """Character animation states."""
    # Core states for 8-bit chef
    IDLE = "idle"           # Resting/waiting between cooking
    SLEEPING = "sleeping"   # Sleeping (Zzz)
    WORKING = "working"     # Actively cooking at stove
    # Milestone 2: Claude Code integration states (mapped to core states)
    THINKING = "thinking"   # Planning recipes (maps to idle with thought)
    WAITING = "waiting"     # Waiting for user/input (maps to idle with watch)
    COMPLETED = "completed" # Task done celebration (maps to happy idle)


@dataclass
class AnimationFrame:
    """Single animation frame with duration."""
    frame_index: int
    duration_ms: int
    callback: Optional[Callable] = None


@dataclass
class Animation:
    """Animation definition with frames and metadata."""
    name: str
    frames: List[AnimationFrame]
    loop: bool = True
    priority: int = 0  # Higher priority interrupts lower

    def total_duration(self) -> int:
        return sum(f.duration_ms for f in self.frames)


class AnimationController:
    """Manages animation playback and state transitions."""

    def __init__(self, speed_multiplier: float = 1.0):
        self._animations: Dict[str, Animation] = {}
        self._current_state: AnimationState = AnimationState.IDLE
        self._current_animation: Optional[Animation] = None
        self._frame_index: int = 0
        self._frame_timer: int = 0
        self._paused: bool = False
        self._speed_multiplier: float = speed_multiplier
        self._callbacks: Dict[str, List[Callable]] = {
            "frame_changed": [],
            "animation_completed": [],
            "state_changed": [],
        }
        self._blink_timer: int = 0
        self._blink_interval: int = 3000  # ms
        self._sparkle_timer: int = 0
        self._sparkle_interval: int = 5000  # ms
        self._show_sparkle: bool = False
        self._sparkle_duration: int = 300  # ms
        self._sparkle_elapsed: int = 0

    def register_animation(self, animation: Animation) -> None:
        """Register an animation by name."""
        self._animations[animation.name] = animation

    def set_speed(self, multiplier: float) -> None:
        """Set animation speed multiplier."""
        self._speed_multiplier = max(0.1, min(3.0, multiplier))

    def pause(self) -> None:
        """Pause animation."""
        self._paused = True

    def resume(self) -> None:
        """Resume animation."""
        self._paused = False

    def is_paused(self) -> bool:
        return self._paused

    def set_state(self, state: AnimationState, force: bool = False) -> bool:
        """Change animation state."""
        anim_name = state.value
        if anim_name not in self._animations:
            return False

        new_animation = self._animations[anim_name]
        if self._current_animation == new_animation and not force:
            return False

        old_state = self._current_state
        self._current_state = state
        self._current_animation = new_animation
        self._frame_index = 0
        self._frame_timer = 0

        for callback in self._callbacks["state_changed"]:
            callback(old_state, state)
        return True

    def get_state(self) -> AnimationState:
        return self._current_state

    def get_current_frame(self) -> int:
        """Get current frame index."""
        if self._current_animation is None:
            return 0
        return min(self._frame_index, len(self._current_animation.frames) - 1)

    def update(self, delta_ms: int) -> bool:
        """
        Update animation by delta milliseconds.
        Returns True if frame changed (needs repaint).
        """
        if self._paused or self._current_animation is None:
            self._update_effects(delta_ms)
            return False

        self._frame_timer += delta_ms
        self._update_effects(delta_ms)

        frame = self._current_animation.frames[self._frame_index]
        frame_duration = int(frame.duration_ms / self._speed_multiplier)

        if self._frame_timer >= frame_duration:
            self._frame_timer = 0
            self._frame_index += 1

            if frame.callback:
                frame.callback()

            if self._frame_index >= len(self._current_animation.frames):
                if self._current_animation.loop:
                    self._frame_index = 0
                else:
                    self._frame_index = len(self._current_animation.frames) - 1
                    for callback in self._callbacks["animation_completed"]:
                        callback(self._current_state)
                    return True

            for callback in self._callbacks["frame_changed"]:
                callback(self._frame_index)
            return True

        return False

    def _update_effects(self, delta_ms: int) -> None:
        """Update blink and sparkle effects."""
        # Blink effect (only in idle state)
        if self._current_state == AnimationState.IDLE:
            self._blink_timer += delta_ms
            if self._blink_timer >= self._blink_interval:
                self._blink_timer = 0
                self._blink_interval = random.randint(2000, 5000)

        # Sparkle effect
        if self._show_sparkle:
            self._sparkle_elapsed += delta_ms
            if self._sparkle_elapsed >= self._sparkle_duration:
                self._show_sparkle = False
                self._sparkle_elapsed = 0
        else:
            self._sparkle_timer += delta_ms
            if self._sparkle_timer >= self._sparkle_interval:
                self._sparkle_timer = 0
                self._sparkle_interval = random.randint(4000, 8000)
                self._show_sparkle = True

    def is_blinking(self) -> bool:
        """Check if character should blink (briefly during blink interval)."""
        # Blink for ~150ms at the start of each blink interval
        return self._blink_timer < 150 and self._current_state == AnimationState.IDLE

    def is_sparkling(self) -> bool:
        return self._show_sparkle

    def on(self, event: str, callback: Callable) -> None:
        """Register event callback."""
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    def off(self, event: str, callback: Callable) -> None:
        """Unregister event callback."""
        if event in self._callbacks and callback in self._callbacks[event]:
            self._callbacks[event].remove(callback)


def create_idle_animation() -> Animation:
    """Create idle animation: chef resting, breathing, occasional look around."""
    frames = []
    # 8 frames matching test expectations: 8 * 200ms = 1600ms
    # Frame indices: 0=neutral, 1=inhale, 2=exhale, 3=inhale, 4=exhale, 5=blink, 6=look, 7=rest
    idle_frames = [0, 1, 2, 3, 4, 5, 6, 7]
    for i, offset in enumerate(idle_frames):
        frames.append(AnimationFrame(frame_index=offset, duration_ms=200))
    return Animation(name="idle", frames=frames, loop=True, priority=0)


def create_sleeping_animation() -> Animation:
    """Create sleeping animation: slower breathing with Zzz."""
    frames = []
    # 6 frames matching test: 6 * 400ms = 2400ms
    sleep_frames = [0, 1, 2, 3, 4, 5]
    for i, offset in enumerate(sleep_frames):
        frames.append(AnimationFrame(frame_index=offset, duration_ms=400))
    return Animation(name="sleeping", frames=frames, loop=True, priority=0)


def create_working_animation() -> Animation:
    """Create working animation: chef cooking at stove - stirring, flipping."""
    frames = []
    # 8 frames matching test expectations, priority 10
    # Frame sequence: 0=neutral, 1=stir1, 2=stir2, 3=flip, 4=stir2, 5=stir1, 6=season, 7=wipe brow
    work_frames = [0, 1, 2, 3, 2, 1, 4, 5]
    for i, offset in enumerate(work_frames):
        duration = 120 if offset == 3 else 85  # Flip takes longer
        frames.append(AnimationFrame(frame_index=offset, duration_ms=duration))
    return Animation(name="working", frames=frames, loop=True, priority=10)


def create_thinking_animation() -> Animation:
    """Create thinking animation: chef planning recipe, hand on chin."""
    frames = []
    # 6 frames matching test: priority 5
    think_frames = [0, 6, 7, 6, 0, 8]  # hand on chin, deep thought, rest
    for i, offset in enumerate(think_frames):
        frames.append(AnimationFrame(frame_index=offset, duration_ms=500))
    return Animation(name="thinking", frames=frames, loop=True, priority=5)


def create_waiting_animation() -> Animation:
    """Create waiting animation: chef checking pocket watch/timer."""
    frames = []
    # 8 frames matching test: priority 8
    wait_frames = [0, 9, 0, 9, 10, 10, 0, 9]  # check watch, tap foot
    for i, offset in enumerate(wait_frames):
        duration = 200 if offset == 10 else 300
        frames.append(AnimationFrame(frame_index=offset, duration_ms=duration))
    return Animation(name="waiting", frames=frames, loop=True, priority=8)


def create_completed_animation() -> Animation:
    """Create completed animation: chef presenting dish proudly."""
    frames = []
    # 10 frames matching test: 10 * 120ms = 1200ms, non-looping, priority 15
    celeb_frames = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    for i, offset in enumerate(celeb_frames):
        frames.append(AnimationFrame(frame_index=offset, duration_ms=120))
    return Animation(name="completed", frames=frames, loop=False, priority=15)


def create_default_controller(speed: float = 1.0) -> AnimationController:
    """Create animation controller with chef animations."""
    controller = AnimationController(speed)
    controller.register_animation(create_idle_animation())
    controller.register_animation(create_sleeping_animation())
    controller.register_animation(create_working_animation())
    controller.register_animation(create_thinking_animation())
    controller.register_animation(create_waiting_animation())
    controller.register_animation(create_completed_animation())
    controller.set_state(AnimationState.IDLE)
    return controller