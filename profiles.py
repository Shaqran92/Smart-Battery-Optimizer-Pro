import logging
from config import config

logger = logging.getLogger(__name__)

class BatteryProfile:
    """Battery optimization profiles"""
    
    BUILT_IN_PROFILES = {
        "maximum_performance": {
            "name": "Maximum Performance",
            "description": "Best performance, higher battery consumption",
            "settings": {
                "brightness": 100,
                "cpu_limit": 100,
                "auto_terminate": False,
                "enable_battery_saver": False,
                "low_battery_threshold": 10,
                "high_battery_threshold": 100
            }
        },
        "balanced": {
            "name": "Balanced",
            "description": "Balance between performance and battery life",
            "settings": {
                "brightness": 70,
                "cpu_limit": 80,
                "auto_terminate": False,
                "enable_battery_saver": False,
                "low_battery_threshold": 20,
                "high_battery_threshold": 80
            }
        },
        "power_saver": {
            "name": "Power Saver",
            "description": "Maximum battery life, reduced performance",
            "settings": {
                "brightness": 40,
                "cpu_limit": 50,
                "auto_terminate": True,
                "enable_battery_saver": True,
                "low_battery_threshold": 30,
                "high_battery_threshold": 80
            }
        },
        "ultra_power_saver": {
            "name": "Ultra Power Saver",
            "description": "Extreme battery saving mode",
            "settings": {
                "brightness": 20,
                "cpu_limit": 30,
                "auto_terminate": True,
                "enable_battery_saver": True,
                "low_battery_threshold": 40,
                "high_battery_threshold": 70
            }
        }
    }
    
    def __init__(self):
        self.current_profile = config.get("profiles", "current", default="balanced")
        self.custom_profiles = config.get("profiles", "custom_profiles", default={})
    
    def get_profile(self, profile_name):
        """Get profile settings"""
        if profile_name in self.BUILT_IN_PROFILES:
            return self.BUILT_IN_PROFILES[profile_name]
        elif profile_name in self.custom_profiles:
            return self.custom_profiles[profile_name]
        else:
            logger.warning(f"Profile '{profile_name}' not found")
            return None
    
    def set_profile(self, profile_name):
        """Set current profile"""
        profile = self.get_profile(profile_name)
        if profile:
            self.current_profile = profile_name
            config.set("profiles", "current", value=profile_name)
            logger.info(f"Profile changed to: {profile_name}")
            return True
        return False
    
    def get_current_profile(self):
        """Get current active profile"""
        return self.get_profile(self.current_profile)
    
    def create_custom_profile(self, name, description, settings, display_name=None):
        if name in self.BUILT_IN_PROFILES:
            raise ValueError("Built-in profiles cannot be changed.")
        updated = dict(self.custom_profiles)
        updated[name] = {"name": display_name or name, "description": description, "settings": settings}
        config.set("profiles", "custom_profiles", value=updated)
        self.custom_profiles = updated

    def delete_custom_profile(self, name):
        if name not in self.custom_profiles or name == self.current_profile:
            return False
        if any(task.get("options", {}).get("profile") == name for task in config.get("scheduler", "tasks", default=[])):
            return False
        updated = dict(self.custom_profiles)
        del updated[name]
        config.set("profiles", "custom_profiles", value=updated)
        self.custom_profiles = updated
        return True

    def get_all_profiles(self):
        """Get all available profiles"""
        all_profiles = {}
        all_profiles.update(self.BUILT_IN_PROFILES)
        all_profiles.update(self.custom_profiles)
        return all_profiles