import json
import os
from pathlib import Path

class Config:
    """Centralized configuration management"""
    
    DEFAULT_CONFIG = {
        "battery": {
            "low_threshold": 20,
            "high_threshold": 80,
            "full_threshold": 100,
            "check_interval": 60,
            "enable_smart_charging": True,
            "charge_limit_enabled": False,
            "charge_limit_threshold": 80
        },
        "optimization": {
            "auto_optimize_on_low_battery": True,
            "brightness_level": 30,
            "volume_level": 30,
            "memory_threshold": 300
        },
        "ui": {
            "theme": "intel_dark",
            "show_notifications": True,
            "minimize_to_tray": True,
            "start_minimized": False,
            "refresh_interval": 5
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
    
    def __init__(self):
        self.config_dir = Path.home() / ".battery_optimizer"
        self.config_file = self.config_dir / "config.json"
        self.backup_dir = self.config_dir / "backups"
        self.config = self.load_config()
        
    def load_config(self):
        """Load configuration from file or create default"""
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            self.backup_dir.mkdir(parents=True, exist_ok=True)
            
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    # Merge with defaults to add any new keys
                    return self._merge_configs(self.DEFAULT_CONFIG, config)
            else:
                self.save_config(self.DEFAULT_CONFIG)
                return self.DEFAULT_CONFIG.copy()
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.DEFAULT_CONFIG.copy()
    
    def _merge_configs(self, default, loaded):
        """Merge loaded config with defaults"""
        merged = default.copy()
        for key, value in loaded.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
        return merged
    
    def save_config(self, config=None):
        """Save configuration to file"""
        try:
            if config is None:
                config = self.config
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
            return True
        except Exception as e:
            print(f"Error saving config: {e}")
            return False
    
    def get(self, *keys, default=None):
        """Get nested configuration value"""
        value = self.config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value
    
    def set(self, *keys, value):
        """Set nested configuration value"""
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
        self.save_config()
    
    def reset_to_defaults(self):
        """Reset configuration to defaults"""
        self.config = self.DEFAULT_CONFIG.copy()
        self.save_config()

# Global config instance
config = Config()