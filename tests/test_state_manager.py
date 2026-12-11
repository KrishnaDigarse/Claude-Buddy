"""Tests for state manager."""
import unittest
from app.animation import AnimationController, AnimationState, create_idle_animation, create_sleeping_animation
from app.state_manager import StateManager, CharacterState, Event


class TestStateManager(unittest.TestCase):
    """Test state manager functionality."""

    def setUp(self):
        controller = AnimationController()
        controller.register_animation(create_idle_animation())
        controller.register_animation(create_sleeping_animation())
        # Register new Milestone 2 animations
        from app.animation import create_working_animation, create_thinking_animation, create_waiting_animation, create_completed_animation
        controller.register_animation(create_working_animation())
        controller.register_animation(create_thinking_animation())
        controller.register_animation(create_waiting_animation())
        controller.register_animation(create_completed_animation())
        controller.set_state(AnimationState.IDLE)
        self.manager = StateManager(controller)

    def test_initial_state(self):
        self.assertEqual(self.manager.get_state(), CharacterState.IDLE)

    def test_set_state(self):
        result = self.manager.set_state(CharacterState.SLEEPING)
        self.assertTrue(result)
        self.assertEqual(self.manager.get_state(), CharacterState.SLEEPING)

    def test_new_states(self):
        """Test all new Milestone 2 states."""
        for state in [CharacterState.WORKING, CharacterState.THINKING,
                      CharacterState.WAITING, CharacterState.COMPLETED]:
            result = self.manager.set_state(state)
            self.assertTrue(result, f"Failed to set {state}")
            self.assertEqual(self.manager.get_state(), state)

    def test_toggle_sleep(self):
        self.assertEqual(self.manager.get_state(), CharacterState.IDLE)
        self.manager.toggle_sleep()
        self.assertEqual(self.manager.get_state(), CharacterState.SLEEPING)
        self.manager.toggle_sleep()
        self.assertEqual(self.manager.get_state(), CharacterState.IDLE)

    def test_pause_resume(self):
        self.assertFalse(self.manager.is_paused())
        self.manager.pause()
        self.assertTrue(self.manager.is_paused())
        self.manager.resume()
        self.assertFalse(self.manager.is_paused())

    def test_pause_prevents_state_change(self):
        self.manager.pause()
        result = self.manager.set_state(CharacterState.SLEEPING)
        self.assertFalse(result)
        self.assertEqual(self.manager.get_state(), CharacterState.IDLE)

    def test_animation_speed(self):
        self.manager.set_animation_speed(2.0)
        # Speed is delegated to controller
        self.assertEqual(self.manager._controller._speed_multiplier, 2.0)

    def test_callbacks(self):
        states = []
        self.manager.on("state_changed", lambda old, new: states.append((old, new)))

        self.manager.set_state(CharacterState.SLEEPING)
        self.assertEqual(len(states), 1)
        self.assertEqual(states[0], (CharacterState.IDLE, CharacterState.SLEEPING))

    def test_event_queue(self):
        events = []
        self.manager.on("event_received", lambda e: events.append(e))

        event = Event(type="test_event", data={"key": "value"})
        self.manager.receive_event(event)

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].type, "test_event")
        self.assertEqual(events[0].data["key"], "value")

    def test_process_events(self):
        event1 = Event(type="event1")
        event2 = Event(type="event2")

        self.manager.receive_event(event1)
        self.manager.receive_event(event2)

        processed = self.manager.process_events()
        self.assertEqual(len(processed), 2)
        self.assertEqual(processed[0].type, "event1")
        self.assertEqual(processed[1].type, "event2")

        # Queue should be empty now
        processed = self.manager.process_events()
        self.assertEqual(len(processed), 0)

    def test_claude_event_handling(self):
        """Test the integration point for Milestone 2."""
        events_received = []
        self.manager.on("event_received", lambda e: events_received.append(e))

        # Simulate Claude Code hook event
        self.manager.handle_claude_event("task_started", {"task_id": "123"})
        self.manager.process_events()  # Process queued events

        self.assertEqual(len(events_received), 1)
        self.assertEqual(events_received[0].type, "task_started")
        self.assertEqual(events_received[0].data["task_id"], "123")

    def test_claude_event_state_mapping(self):
        """Test that Claude Code events map to correct character states."""
        test_cases = [
            ("task_started", CharacterState.WORKING),
            ("pre_tool_use", CharacterState.WORKING),
            ("tool_executing", CharacterState.WORKING),
            ("thinking", CharacterState.THINKING),
            ("planning", CharacterState.THINKING),
            ("waiting_permission", CharacterState.WAITING),
            ("input_required", CharacterState.WAITING),
            ("permission_requested", CharacterState.WAITING),
            ("task_completed", CharacterState.COMPLETED),
            ("agent_completed", CharacterState.COMPLETED),
            ("tool_completed", CharacterState.COMPLETED),
            ("idle", CharacterState.IDLE),
            ("sleep", CharacterState.SLEEPING),
        ]

        for event_type, expected_state in test_cases:
            with self.subTest(event_type=event_type):
                self.manager.set_state(CharacterState.IDLE)  # Reset
                self.manager.handle_claude_event(event_type, {})
                self.manager.process_events()  # Process queued events
                self.assertEqual(self.manager.get_state(), expected_state,
                                 f"{event_type} should map to {expected_state}")

    def test_unknown_event_does_not_change_state(self):
        """Unknown events should not change state."""
        self.manager.set_state(CharacterState.IDLE)
        self.manager.handle_claude_event("unknown_event_type", {})
        self.manager.process_events()
        self.assertEqual(self.manager.get_state(), CharacterState.IDLE)


if __name__ == "__main__":
    unittest.main()