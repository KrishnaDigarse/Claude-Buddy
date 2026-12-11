"""Tests for settings management."""
import unittest
import tempfile
import shutil
from pathlib import Path

from app.settings import Settings


class TestSettings(unittest.TestCase):
    """Test settings persistence and defaults."""

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_dir = self.temp_dir / "config"
        self.settings = Settings(self.config_dir)

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_default_values(self):
        self.assertEqual(self.settings.character_size, 96)
        self.assertEqual(self.settings.animation_speed, 1.0)
        self.assertTrue(self.settings.always_on_top)
        self.assertTrue(self.settings.animation_enabled)
        self.assertFalse(self.settings.sound_enabled)

    def test_character_size_clamping(self):
        self.settings.character_size = 20
        self.assertEqual(self.settings.character_size, 32)  # Min

        self.settings.character_size = 300
        self.assertEqual(self.settings.character_size, 256)  # Max

        self.settings.character_size = 128
        self.assertEqual(self.settings.character_size, 128)

    def test_animation_speed_clamping(self):
        self.settings.animation_speed = 0.05
        self.assertEqual(self.settings.animation_speed, 0.1)

        self.settings.animation_speed = 5.0
        self.assertEqual(self.settings.animation_speed, 3.0)

        self.settings.animation_speed = 1.5
        self.assertEqual(self.settings.animation_speed, 1.5)

    def test_persistence(self):
        # Change settings
        self.settings.character_size = 128
        self.settings.animation_speed = 1.5
        self.settings.always_on_top = False
        self.settings.animation_enabled = False
        self.settings.sound_enabled = True

        # Create new settings instance - should load from file
        new_settings = Settings(self.config_dir)

        self.assertEqual(new_settings.character_size, 128)
        self.assertEqual(new_settings.animation_speed, 1.5)
        self.assertFalse(new_settings.always_on_top)
        self.assertFalse(new_settings.animation_enabled)
        self.assertTrue(new_settings.sound_enabled)

    def test_window_position(self):
        self.settings.set_window_position(100, 200)
        x, y = self.settings.get_window_position()
        self.assertEqual(x, 100)
        self.assertEqual(y, 200)

        # New instance
        new_settings = Settings(self.config_dir)
        x, y = new_settings.get_window_position()
        self.assertEqual(x, 100)
        self.assertEqual(y, 200)

    def test_startup_position(self):
        self.settings.set_startup_position(50, 60)
        x, y = self.settings.get_startup_position()
        self.assertEqual(x, 50)
        self.assertEqual(y, 60)

        # Test None values
        self.settings.set_startup_position(None, None)
        x, y = self.settings.get_startup_position()
        self.assertIsNone(x)
        self.assertIsNone(y)

    def test_update_multiple(self):
        self.settings.update({
            "character_size": 64,
            "animation_speed": 0.5,
        })
        self.assertEqual(self.settings.character_size, 64)
        self.assertEqual(self.settings.animation_speed, 0.5)

    def test_corrupted_config(self):
        # Write invalid JSON
        config_file = self.config_dir / "settings.json"
        config_file.parent.mkdir(parents=True, exist_ok=True)
        config_file.write_text("{ invalid json")

        # Should fall back to defaults
        new_settings = Settings(self.config_dir)
        self.assertEqual(new_settings.character_size, 96)


if __name__ == "__main__":
    unittest.main()