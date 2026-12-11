"""Settings management for Claude Buddy."""
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


class Settings:
    """Manages application settings with JSON persistence."""

    DEFAULT_SETTINGS = {
        "character_size": 96,
        "animation_speed": 1.0,
        "always_on_top": True,
        "startup_position": {"x": None, "y": None},
        "animation_enabled": True,
        "sound_enabled": False,
        "window_position": {"x": None, "y": None},
    }

    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path(__file__).parent.parent / "config"
        self.config_dir = config_dir
        self.config_file = config_dir / "settings.json"
        self._settings: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load settings from JSON file."""
        self._settings = self.DEFAULT_SETTINGS.copy()
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    self._settings.update(loaded)
            except (json.JSONDecodeError, IOError):
                pass  # Use defaults on error

    def save(self) -> None:
        """Save settings to JSON file."""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=4)
        except IOError:
            pass  # Fail silently

    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting value."""
        return self._settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set a setting value and save."""
        self._settings[key] = value
        self.save()

    def update(self, values: Dict[str, Any]) -> None:
        """Update multiple settings at once."""
        self._settings.update(values)
        self.save()

    @property
    def character_size(self) -> int:
        return self._settings.get("character_size", 96)

    @character_size.setter
    def character_size(self, value: int) -> None:
        self.set("character_size", max(32, min(256, value)))

    @property
    def animation_speed(self) -> float:
        return self._settings.get("animation_speed", 1.0)

    @animation_speed.setter
    def animation_speed(self, value: float) -> None:
        self.set("animation_speed", max(0.1, min(3.0, value)))

    @property
    def always_on_top(self) -> bool:
        return self._settings.get("always_on_top", True)

    @always_on_top.setter
    def always_on_top(self, value: bool) -> None:
        self.set("always_on_top", value)

    @property
    def animation_enabled(self) -> bool:
        return self._settings.get("animation_enabled", True)

    @animation_enabled.setter
    def animation_enabled(self, value: bool) -> None:
        self.set("animation_enabled", value)

    @property
    def sound_enabled(self) -> bool:
        return self._settings.get("sound_enabled", False)

    @sound_enabled.setter
    def sound_enabled(self, value: bool) -> None:
        self.set("sound_enabled", value)

    def get_window_position(self) -> tuple[Optional[int], Optional[int]]:
        pos = self._settings.get("window_position", {"x": None, "y": None})
        return pos.get("x"), pos.get("y")

    def set_window_position(self, x: int, y: int) -> None:
        self._settings["window_position"] = {"x": x, "y": y}
        self.save()

    def get_startup_position(self) -> tuple[Optional[int], Optional[int]]:
        pos = self._settings.get("startup_position", {"x": None, "y": None})
        return pos.get("x"), pos.get("y")

    def set_startup_position(self, x: Optional[int], y: Optional[int]) -> None:
        self._settings["startup_position"] = {"x": x, "y": y}
        self.save()