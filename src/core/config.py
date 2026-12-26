# Core Utilities - Configuration Management

import json
import logging
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class BatteryConfig:
    """Battery monitoring configuration."""

    low_threshold: int = 20
    high_threshold: int = 80
    critical_threshold: int = 10
    monitor_interval: int = 10000  # milliseconds
    record_interval: int = 60000  # milliseconds


@dataclass
class UIConfig:
    """UI configuration."""

    theme: str = "light"
    show_notifications: bool = True
    start_minimized: bool = False
    minimize_to_tray: bool = True
    language: str = "en"


@dataclass
class OptimizationConfig:
    """Optimization configuration."""

    auto_optimize: bool = False
    brightness_level: int = 50
    volume_level: int = 50
    kill_background_apps: bool = True
    clear_temp_files: bool = True


@dataclass
class MLConfig:
    """Machine learning configuration."""

    enable_predictions: bool = True
    anomaly_detection: bool = True
    prediction_interval: int = 3600000  # 1 hour in ms


@dataclass
class AppConfig:
    """Complete application configuration."""

    battery: BatteryConfig = field(default_factory=BatteryConfig)
    ui: UIConfig = field(default_factory=UIConfig)
    optimization: OptimizationConfig = field(default_factory=OptimizationConfig)
    ml: MLConfig = field(default_factory=MLConfig)

    @classmethod
    def load(cls, path: Path | None = None) -> "AppConfig":
        """Load configuration from file."""
        if path is None:
            path = Path.home() / ".battery_optimizer" / "config.json"

        try:
            if path.exists():
                with open(path, "r") as f:
                    data = json.load(f)

                def section(model, name):
                    values = data.get(name, {})
                    return model(
                        **{
                            f.name: values[f.name]
                            for f in fields(model)
                            if f.name in values
                        }
                    )

                return cls(
                    battery=section(BatteryConfig, "battery"),
                    ui=section(UIConfig, "ui"),
                    optimization=section(OptimizationConfig, "optimization"),
                    ml=section(MLConfig, "ml"),
                )
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as e:
            logger.warning(f"Failed to load config, using defaults: {e}")

        return cls()

    def save(self, path: Path | None = None):
        """Save configuration to file."""
        if path is None:
            path = Path.home() / ".battery_optimizer" / "config.json"

        from config import Config

        settings = Config(path.parent)
        settings.config_file = path
        merged = settings.load_config()
        for name, values in self.to_dict().items():
            merged.setdefault(name, {}).update(values)
        settings.save_config(merged)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "battery": asdict(self.battery),
            "ui": asdict(self.ui),
            "optimization": asdict(self.optimization),
            "ml": asdict(self.ml),
        }

    def get(self, section: str, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        section_obj = getattr(self, section, None)
        if section_obj:
            return getattr(section_obj, key, default)
        return default

    def set(self, section: str, key: str, value: Any):
        """Set a configuration value."""
        section_obj = getattr(self, section, None)
        if section_obj and hasattr(section_obj, key):
            setattr(section_obj, key, value)


class ConfigValidator:
    """Validate configuration values."""

    @staticmethod
    def validate(config: AppConfig) -> list[str]:
        """Validate configuration and return list of errors."""
        errors = []

        # Battery thresholds
        if not 0 <= config.battery.low_threshold <= 100:
            errors.append("Battery low_threshold must be 0-100")

        if not 0 <= config.battery.high_threshold <= 100:
            errors.append("Battery high_threshold must be 0-100")

        if config.battery.low_threshold >= config.battery.high_threshold:
            errors.append("low_threshold must be less than high_threshold")

        if not 1000 <= config.battery.monitor_interval <= 300000:
            errors.append("monitor_interval must be 1000-300000 ms")

        # UI
        if config.ui.theme not in ("light", "dark", "auto"):
            errors.append("theme must be 'light', 'dark', or 'auto'")

        # Optimization
        if not 10 <= config.optimization.brightness_level <= 100:
            errors.append("brightness_level must be 10-100")

        if not 0 <= config.optimization.volume_level <= 100:
            errors.append("volume_level must be 0-100")

        return errors


# Global config instance
_config: AppConfig | None = None


def get_config() -> AppConfig:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = AppConfig.load()
    return _config


def reload_config():
    """Reload configuration from file."""
    global _config
    _config = AppConfig.load()
    return _config
