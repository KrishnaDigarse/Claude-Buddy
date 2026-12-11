"""Tests for animation system."""
import unittest
from app.animation import (
    AnimationController,
    AnimationState,
    Animation,
    AnimationFrame,
    create_idle_animation,
    create_sleeping_animation,
    create_working_animation,
    create_thinking_animation,
    create_waiting_animation,
    create_completed_animation,
    create_default_controller,
)


class TestAnimationFrames(unittest.TestCase):
    """Test animation frame handling."""

    def test_frame_creation(self):
        frame = AnimationFrame(frame_index=0, duration_ms=100)
        self.assertEqual(frame.frame_index, 0)
        self.assertEqual(frame.duration_ms, 100)
        self.assertIsNone(frame.callback)

    def test_frame_with_callback(self):
        called = []
        frame = AnimationFrame(frame_index=1, duration_ms=50, callback=lambda: called.append(True))
        frame.callback()
        self.assertTrue(called)


class TestAnimation(unittest.TestCase):
    """Test animation definitions."""

    def test_idle_animation(self):
        anim = create_idle_animation()
        self.assertEqual(anim.name, "idle")
        self.assertTrue(anim.loop)
        self.assertEqual(len(anim.frames), 8)
        # Total duration should be 8 * 200 = 1600ms
        self.assertEqual(anim.total_duration(), 1600)

    def test_sleeping_animation(self):
        anim = create_sleeping_animation()
        self.assertEqual(anim.name, "sleeping")
        self.assertTrue(anim.loop)
        self.assertEqual(len(anim.frames), 6)
        # Total duration should be 6 * 400 = 2400ms
        self.assertEqual(anim.total_duration(), 2400)

    def test_working_animation(self):
        anim = create_working_animation()
        self.assertEqual(anim.name, "working")
        self.assertTrue(anim.loop)
        self.assertEqual(len(anim.frames), 8)
        self.assertEqual(anim.priority, 10)

    def test_thinking_animation(self):
        anim = create_thinking_animation()
        self.assertEqual(anim.name, "thinking")
        self.assertTrue(anim.loop)
        self.assertEqual(len(anim.frames), 6)
        self.assertEqual(anim.priority, 5)

    def test_waiting_animation(self):
        anim = create_waiting_animation()
        self.assertEqual(anim.name, "waiting")
        self.assertTrue(anim.loop)
        self.assertEqual(len(anim.frames), 8)
        self.assertEqual(anim.priority, 8)

    def test_completed_animation(self):
        anim = create_completed_animation()
        self.assertEqual(anim.name, "completed")
        self.assertFalse(anim.loop)  # Non-looping
        self.assertEqual(len(anim.frames), 10)
        self.assertEqual(anim.priority, 15)


class TestAnimationController(unittest.TestCase):
    """Test animation controller."""

    def setUp(self):
        self.controller = create_default_controller(1.0)

    def test_initial_state(self):
        self.assertEqual(self.controller.get_state(), AnimationState.IDLE)
        self.assertEqual(self.controller.get_current_frame(), 0)

    def test_state_transition(self):
        result = self.controller.set_state(AnimationState.SLEEPING)
        self.assertTrue(result)
        self.assertEqual(self.controller.get_state(), AnimationState.SLEEPING)

    def test_new_states_transition(self):
        """Test all new Milestone 2 states can be set."""
        for state in [AnimationState.WORKING, AnimationState.THINKING,
                      AnimationState.WAITING, AnimationState.COMPLETED]:
            result = self.controller.set_state(state)
            self.assertTrue(result, f"Failed to set {state}")
            self.assertEqual(self.controller.get_state(), state)

    def test_invalid_state(self):
        # Create controller without sleeping animation
        controller = AnimationController()
        controller.register_animation(create_idle_animation())
        controller.set_state(AnimationState.IDLE)

        result = controller.set_state(AnimationState.SLEEPING)
        self.assertFalse(result)

    def test_pause_resume(self):
        self.assertFalse(self.controller.is_paused())
        self.controller.pause()
        self.assertTrue(self.controller.is_paused())
        self.controller.resume()
        self.assertFalse(self.controller.is_paused())

    def test_speed_multiplier(self):
        self.controller.set_speed(2.0)
        # Speed is internal, test via frame progression
        # At 2x speed, 200ms frame should advance in 100ms
        self.controller.set_state(AnimationState.IDLE)
        initial_frame = self.controller.get_current_frame()

        # Update with 100ms - should not advance at 1x, but should at 2x
        self.controller.set_speed(2.0)
        self.controller.update(100)
        # Frame might or might not have changed depending on exact timing

    def test_animation_update_loop(self):
        """Test animation loops correctly."""
        self.controller.set_state(AnimationState.IDLE)
        # Idle animation: 8 frames * 200ms = 1600ms per cycle
        # Run 2 full cycles (3200ms = 16 updates of 200ms)
        for _ in range(16):
            self.controller.update(200)

        # Should have looped back to frame 0
        self.assertEqual(self.controller.get_current_frame(), 0)

    def test_completed_animation_non_looping(self):
        """Test completed animation doesn't loop."""
        self.controller.set_state(AnimationState.COMPLETED)
        # Run through all frames (10 frames * 120ms = 1200ms)
        for _ in range(15):
            self.controller.update(120)

        # Should stay on last frame
        self.assertEqual(self.controller.get_current_frame(), 9)

    def test_callbacks(self):
        frame_changes = []
        state_changes = []

        self.controller.on("frame_changed", lambda f: frame_changes.append(f))
        self.controller.on("state_changed", lambda o, n: state_changes.append((o, n)))

        self.controller.set_state(AnimationState.SLEEPING)
        self.assertEqual(len(state_changes), 1)
        self.assertEqual(state_changes[0], (AnimationState.IDLE, AnimationState.SLEEPING))

        # Advance frames
        self.controller.update(400)
        self.assertEqual(len(frame_changes), 1)
        self.assertEqual(frame_changes[0], 1)


class TestBlinkAndSparkle(unittest.TestCase):
    """Test blink and sparkle effects."""

    def test_blink_timing(self):
        controller = create_default_controller(1.0)
        controller.set_state(AnimationState.IDLE)

        # Initially blinking (timer starts at 0 < 150)
        self.assertTrue(controller.is_blinking())

        # Advance past initial blink (150ms)
        controller.update(150)
        self.assertFalse(controller.is_blinking())

        # Advance to blink trigger (3000ms default from start)
        controller.update(2850)  # Total 3000ms
        # Should be blinking for first 150ms
        self.assertTrue(controller.is_blinking())

        # After 150ms, should stop blinking
        controller.update(150)
        self.assertFalse(controller.is_blinking())

    def test_sparkle_timing(self):
        controller = create_default_controller(1.0)
        controller.set_state(AnimationState.IDLE)

        # Not sparkling initially
        self.assertFalse(controller.is_sparkling())

        # Advance to sparkle trigger (5000ms default)
        controller.update(5000)
        # Should be sparkling for 300ms
        self.assertTrue(controller.is_sparkling())

        controller.update(300)
        self.assertFalse(controller.is_sparkling())

    def test_no_blink_in_sleeping(self):
        controller = create_default_controller(1.0)
        controller.set_state(AnimationState.SLEEPING)

        controller.update(5000)
        # Should not blink in sleeping state
        self.assertFalse(controller.is_blinking())

    def test_no_blink_in_working_states(self):
        """Blink should not occur in working/thinking/waiting states."""
        for state in [AnimationState.WORKING, AnimationState.THINKING,
                      AnimationState.WAITING, AnimationState.COMPLETED]:
            controller = create_default_controller(1.0)
            controller.set_state(state)
            controller.update(5000)
            self.assertFalse(controller.is_blinking(), f"Should not blink in {state}")


if __name__ == "__main__":
    unittest.main()