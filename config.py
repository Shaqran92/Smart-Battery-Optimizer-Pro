import json
import os
import tempfile
import shutil
from copy import deepcopy
from datetime import datetime
from uuid import uuid4
from pathlib import Path

class Config:
    """Centralized configuration management"""
    
    DEFAULT_CONFIG = {
        "battery": {
            "low_threshold": 20,
            "high_threshold": 80,
            "full_threshold": 100,
            "check_interval": 30,
            "enable_smart_charging": True,
            "charge_limit_enabled": False,
            "charge_limit_threshold": 80
        },
        "optimization": {
            "auto_optimize_on_low_battery": False,
            "brightness_level": 30,
            "volume_level": 30,
            "memory_threshold": 300
        },
        "ui": {
            "theme": "intel_dark",
            "show_notifications": True,
            "notify_sound": False,
            "notify_low": True,
            "notify_full": True,
            "notify_optimization": True,
            "minimize_to_tray": True,
            "start_minimized": False,
            "refresh_interval": 3,
            "release_checks": True
        },
        "processes": {
            "excluded": ["explorer.exe", "Code.exe", "python.exe", "chrome.exe"],
            "protected": ["System", "Registry", "smss.exe", "csrss.exe", 
                         "wininit.exe", "services.exe", "lsass.exe", "dwm.exe"],
            "auto_terminate_stopped": False
        },
        "logging": {
            "level": "INFO",
            "max_file_size": 10485760,  # 10MB
            "backup_count": 5
        },
        "scheduler": {
            "enabled": False,
            "tasks": []
        },
        "profiles": {
            "current": "balanced",
            "custom_profiles": {}
        }
    }
    
    def __init__(self, directory=None):
        self.config_dir = Path(directory or Path.home() / ".battery_optimizer")
        self.config_file = self.config_dir / "config.json"
        self.backup_dir = self.config_dir / "backups"
        self.config = self.load_config()
        self._revision = self._disk_revision()

    def _disk_revision(self):
        import hashlib
        try:
            return hashlib.sha256(self.config_file.read_bytes()).digest()
        except FileNotFoundError:
            return None

    def load_config(self):
        if self.config_file.exists():
            try:
                return self.validate(json.loads(self.config_file.read_text(encoding="utf-8-sig")))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                # Preserve unreadable input before a future save.
                self.backup_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.config_file, self.backup_dir / f"invalid-{uuid4()}.json")
        return deepcopy(self.DEFAULT_CONFIG)

    @classmethod
    def validate(cls, data):
        if not isinstance(data, dict) or data.get("schema_version", 1) != 1:
            raise ValueError("Unsupported configuration format")
        candidate = deepcopy(data)
        candidate["schema_version"] = 1
        for section, defaults in cls.DEFAULT_CONFIG.items():
            values = candidate.setdefault(section, {})
            if not isinstance(values, dict):
                raise ValueError(f"Invalid {section} settings")
            for key, default in defaults.items():
                value = values.setdefault(key, deepcopy(default))
                if type(value) is not type(default):
                    raise ValueError(f"Invalid {section}.{key}")
                if isinstance(value, list) and section == "processes" and not all(isinstance(x, str) for x in value):
                    raise ValueError("Expected process names")
        battery = candidate["battery"]
        if not 0 <= battery["low_threshold"] < battery["high_threshold"] <= 100:
            raise ValueError("Low threshold must be below the high threshold")
        for key in ("charge_limit_threshold", "full_threshold"):
            if not 1 <= battery[key] <= 100:
                raise ValueError(f"Invalid {key}")
        for key in ("brightness_level", "volume_level"):
            if not 0 <= candidate["optimization"][key] <= 100:
                raise ValueError(f"Invalid {key}")
        for interval in (battery["check_interval"], candidate["ui"]["refresh_interval"]):
            if not 1 <= interval <= 86400:
                raise ValueError("Invalid sampling interval")
        if not 1 <= candidate["logging"]["backup_count"] <= 100 or candidate["logging"]["max_file_size"] <= 0:
            raise ValueError("Invalid log retention")
        targets = candidate["optimization"].get("target_apps", [])
        if not isinstance(targets, list) or not all(isinstance(name, str) for name in targets):
            raise ValueError("Invalid application names")
        ids = set()
        for task in candidate["scheduler"]["tasks"]:
            if not isinstance(task, dict) or not isinstance(task.get("name"), str) or not task["name"].strip():
                raise ValueError("Invalid task name")
            task.setdefault("id", uuid4().hex)
            if not isinstance(task["id"], str) or task["id"] in ids:
                raise ValueError("Invalid task ID")
            ids.add(task["id"])
            if task["type"] == "optimize":
                task["type"] = "optimization"
            if task["type"] not in ("optimization", "memory_cleanup", "temp_cleanup", "battery_check", "profile"):
                raise ValueError("Unknown task type")
            if not isinstance(task.get("time"), str):
                raise ValueError("Invalid task time")
            datetime.strptime(task["time"], "%H:%M")
            if not isinstance(task.setdefault("options", {}), dict) or type(task.setdefault("enabled", True)) is not bool:
                raise ValueError("Invalid task options")
            if not isinstance(task.get("weekdays", []), list) or any(day not in range(7) for day in task.get("weekdays", [])):
                raise ValueError("Invalid weekday")
            if task["type"] == "profile" and not isinstance(task["options"].get("profile"), str):
                raise ValueError("Missing scheduled profile")
        for profile in candidate["profiles"]["custom_profiles"].values():
            if not isinstance(profile, dict) or not isinstance(profile.get("name"), str) or not isinstance(profile.get("settings"), dict):
                raise ValueError("Invalid profile")
            settings = profile["settings"]
            if not isinstance(profile.get("description", ""), str):
                raise ValueError("Invalid profile description")
            profile.setdefault("description", "")
            for flag in ("enable_battery_saver", "auto_terminate"):
                if type(settings.get(flag, False)) is not bool:
                    raise ValueError("Invalid profile option")
            for key in ("brightness", "cpu_limit", "low_battery_threshold", "high_battery_threshold"):
                if key in settings and (type(settings[key]) is not int or not 0 <= settings[key] <= 100):
                    raise ValueError(f"Invalid profile {key}")
        return candidate

    def save_config(self, config=None):
        from PyQt6.QtCore import QLockFile
        self.config_dir.mkdir(parents=True, exist_ok=True)
        lock = QLockFile(str(self.config_dir / "settings.lock"))
        if not lock.tryLock(100):
            raise OSError("Another settings update is in progress")
        try:
            if self._disk_revision() != self._revision:
                self.config = self.load_config()
                self._revision = self._disk_revision()
                raise OSError("Settings changed in another window. Reopen settings and retry.")
            result = self._commit(config)
            self._revision = self._disk_revision()
            return result
        finally:
            lock.unlock()

    def _commit(self, config):
        candidate = self.validate(self.config if config is None else config)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.config_dir, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_text(json.dumps(candidate, indent=4), encoding="utf8")
            if self.config_file.exists():
                self.backup_dir.mkdir(exist_ok=True)
                shutil.copy2(self.config_file, self.backup_dir / "previous.json")
            os.replace(temporary, self.config_file)
        finally:
            temporary.unlink(missing_ok=True)
        self.config = candidate
        return True

    def get(self, *keys, default=None):
        value = self.config
        for key in keys:
            if not isinstance(value, dict) or key not in value:
                return default
            value = value[key]
        return value

    def set(self, *keys, value):
        candidate = deepcopy(self.config)
        target = candidate
        for key in keys[:-1]:
            target = target.setdefault(key, {})
        target[keys[-1]] = value
        return self.save_config(candidate)

    def reset_to_defaults(self):
        return self.save_config(self.DEFAULT_CONFIG)


config = Config()
