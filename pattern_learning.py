"""
Usage Pattern Learning Module
Tracks and learns user's battery usage patterns for intelligent suggestions
"""
import logging
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from collections import defaultdict
import statistics

logger = logging.getLogger(__name__)


class PatternLearner:
    """Learns and predicts battery usage patterns"""
    
    def __init__(self):
        self.data_dir = Path.home() / ".battery_optimizer" / "patterns"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.patterns_file = self.data_dir / "usage_patterns.json"
        self.profiles_file = self.data_dir / "learned_profiles.json"
        
        # Pattern storage
        self._hourly_usage: Dict[int, List[float]] = defaultdict(list)
        self._daily_usage: Dict[int, List[float]] = defaultdict(list)  # 0=Monday
        self._app_usage: Dict[str, Dict] = defaultdict(lambda: {"count": 0, "total_cpu": 0})
        
        # Load existing patterns
        self._load_patterns()
    
    def record_sample(self, data: Dict[str, Any]):
        """
        Record a usage sample for pattern learning.
        
        Args:
            data: Dictionary with battery_percent, cpu_percent, apps list
        """
        try:
            now = datetime.now()
            hour = now.hour
            weekday = now.weekday()
            
            battery = data.get("battery_percent", 0)
            cpu = data.get("cpu_percent", 0)
            apps = data.get("active_apps", [])
            
            # Record hourly pattern
            if len(self._hourly_usage[hour]) >= 200:
                self._hourly_usage[hour] = self._hourly_usage[hour][-199:]
            self._hourly_usage[hour].append(cpu)
            
            # Record daily pattern
            if len(self._daily_usage[weekday]) >= 500:
                self._daily_usage[weekday] = self._daily_usage[weekday][-499:]
            self._daily_usage[weekday].append(battery)
            
            # Record app usage
            for app in apps:
                self._app_usage[app]["count"] += 1
                self._app_usage[app]["total_cpu"] += cpu / max(1, len(apps))
                
        except Exception as e:
            logger.error(f"Failed to record sample: {e}")
    
    def get_hourly_prediction(self, hour: Optional[int] = None) -> Dict[str, Any]:
        """
        Get predicted usage for a specific hour.
        
        Args:
            hour: Hour (0-23), defaults to current hour
            
        Returns:
            Prediction with expected CPU usage and confidence
        """
        if hour is None:
            hour = datetime.now().hour
            
        samples = self._hourly_usage.get(hour, [])
        
        if len(samples) < 5:
            return {
                "hour": hour,
                "predicted_cpu": None,
                "confidence": 0,
                "intensity": "unknown",
                "sample_count": len(samples)
            }
        
        avg_cpu = statistics.mean(samples)
        std_dev = statistics.stdev(samples) if len(samples) > 1 else 0
        
        # Confidence based on sample count and consistency
        confidence = min(0.95, len(samples) / 50) * (1 - min(0.5, std_dev / 50))
        
        # Categorize intensity
        if avg_cpu < 15:
            intensity = "light"
        elif avg_cpu < 40:
            intensity = "moderate"
        elif avg_cpu < 70:
            intensity = "heavy"
        else:
            intensity = "intensive"
        
        return {
            "hour": hour,
            "predicted_cpu": round(avg_cpu, 1),
            "std_dev": round(std_dev, 1),
            "confidence": round(confidence, 2),
            "intensity": intensity,
            "sample_count": len(samples)
        }
    
    def get_daily_prediction(self, weekday: Optional[int] = None) -> Dict[str, Any]:
        """
        Get predicted battery usage for a day of week.
        
        Args:
            weekday: Day (0=Monday to 6=Sunday), defaults to today
            
        Returns:
            Prediction with expected average battery level
        """
        if weekday is None:
            weekday = datetime.now().weekday()
            
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        samples = self._daily_usage.get(weekday, [])
        
        if len(samples) < 5:
            return {
                "day": day_names[weekday],
                "weekday": weekday,
                "predicted_avg_battery": None,
                "confidence": 0
            }
        
        avg_battery = statistics.mean(samples)
        confidence = min(0.9, len(samples) / 100)
        
        return {
            "day": day_names[weekday],
            "weekday": weekday,
            "predicted_avg_battery": round(avg_battery, 1),
            "confidence": round(confidence, 2),
            "sample_count": len(samples)
        }
    
    def get_top_power_apps(self, n: int = 5) -> List[Dict[str, Any]]:
        """
        Get top N apps by power consumption.
        
        Args:
            n: Number of apps to return
            
        Returns:
            List of apps with usage statistics
        """
        apps = []
        for app_name, stats in self._app_usage.items():
            if stats["count"] > 0:
                avg_cpu = stats["total_cpu"] / stats["count"]
                apps.append({
                    "name": app_name,
                    "avg_cpu": round(avg_cpu, 1),
                    "usage_count": stats["count"]
                })
        
        # Sort by average CPU usage
        apps.sort(key=lambda x: x["avg_cpu"], reverse=True)
        return apps[:n]
    
    def suggest_profile(self) -> Optional[str]:
        """
        Suggest an optimal battery profile based on learned patterns.
        
        Returns:
            Suggested profile name or None
        """
        current_hour = datetime.now().hour
        prediction = self.get_hourly_prediction(current_hour)
        
        if prediction["confidence"] < 0.3:
            return None
            
        intensity = prediction.get("intensity", "unknown")
        
        if intensity == "light":
            return "balanced"
        elif intensity == "moderate":
            return "balanced"
        elif intensity == "heavy":
            return "performance"
        else:
            return "performance"
    
    def get_optimal_charge_times(self) -> List[Tuple[int, int]]:
        """
        Find optimal charging time windows based on usage patterns.
        
        Returns:
            List of (start_hour, end_hour) tuples for low-usage periods
        """
        low_usage_hours = []
        
        for hour in range(24):
            prediction = self.get_hourly_prediction(hour)
            if prediction["confidence"] > 0.3:
                if prediction.get("intensity") == "light":
                    low_usage_hours.append(hour)
        
        # Group consecutive hours
        windows = []
        if low_usage_hours:
            start = low_usage_hours[0]
            prev = start
            
            for hour in low_usage_hours[1:]:
                if hour != prev + 1:
                    windows.append((start, prev))
                    start = hour
                prev = hour
            windows.append((start, prev))
        
        return windows
    
    def save_patterns(self):
        """Save learned patterns to disk"""
        try:
            data = {
                "hourly": dict(self._hourly_usage),
                "daily": dict(self._daily_usage),
                "apps": dict(self._app_usage),
                "last_saved": datetime.now().isoformat()
            }
            
            with open(self.patterns_file, 'w') as f:
                json.dump(data, f, indent=2)
                
            logger.debug("Patterns saved")
            
        except Exception as e:
            logger.error(f"Failed to save patterns: {e}")
    
    def _load_patterns(self):
        """Load patterns from disk"""
        if not self.patterns_file.exists():
            return
            
        try:
            with open(self.patterns_file, 'r') as f:
                data = json.load(f)
                
            # Restore hourly patterns (convert string keys to int)
            for hour, values in data.get("hourly", {}).items():
                self._hourly_usage[int(hour)] = values
                
            for day, values in data.get("daily", {}).items():
                self._daily_usage[int(day)] = values
                
            self._app_usage = defaultdict(
                lambda: {"count": 0, "total_cpu": 0},
                data.get("apps", {})
            )
            
            logger.debug("Patterns loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load patterns: {e}")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of learned patterns"""
        total_hourly = sum(len(v) for v in self._hourly_usage.values())
        total_daily = sum(len(v) for v in self._daily_usage.values())
        total_apps = len(self._app_usage)
        
        # Find busiest hour
        busiest_hour = None
        max_cpu = 0
        for hour in range(24):
            pred = self.get_hourly_prediction(hour)
            if pred["predicted_cpu"] and pred["predicted_cpu"] > max_cpu:
                max_cpu = pred["predicted_cpu"]
                busiest_hour = hour
        
        return {
            "total_hourly_samples": total_hourly,
            "total_daily_samples": total_daily,
            "tracked_apps": total_apps,
            "busiest_hour": busiest_hour,
            "has_sufficient_data": total_hourly > 100
        }


# Singleton instance
pattern_learner = PatternLearner()
