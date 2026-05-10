"""
Per-Application Battery Power Usage Monitor
Tracks power consumption by process and application
"""
import psutil
import logging
from collections import defaultdict
from datetime import datetime, timedelta
import threading
import json
from pathlib import Path

logger = logging.getLogger(__name__)

class AppPowerMonitor:
    """Monitor per-application power usage"""
    
    def __init__(self):
        self.history_file = Path.home() / ".battery_optimizer" / "app_power_history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.power_history = defaultdict(lambda: {"samples": [], "total_time": 0})
        self.previous_cpu_times = {}
        self._lock = threading.Lock()
        self._load_history()
    
    def _load_history(self):
        """Load historical power usage data"""
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    data = json.load(f)
                    self.power_history = defaultdict(lambda: {"samples": [], "total_time": 0}, data)
        except Exception as e:
            logger.debug(f"Failed to load power history: {e}")
    
    def _save_history(self):
        """Save power history to file"""
        try:
            with open(self.history_file, 'w') as f:
                json.dump(dict(self.power_history), f, indent=2)
        except Exception as e:
            logger.debug(f"Failed to save power history: {e}")
    
    def get_top_power_consumers(self, top_n=5):
        """Get top N power consuming applications
        
        Returns:
            list: [{"name": "Chrome", "power_percent": 45.2, "consumed_wh": 1.2, "time_seen": "2h 15m"}, ...]
        """
        try:
            total_cpu_percent = psutil.cpu_percent(interval=0.1)
            if total_cpu_percent == 0:
                return []
            
            app_usage = {}
            current_time = datetime.now()
            
            with self._lock:
                for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                    try:
                        proc_info = proc.info
                        name = proc_info['name']
                        cpu_percent = proc_info.get('cpu_percent', 0) or 0
                        memory_percent = proc_info.get('memory_percent', 0) or 0
                        
                        # Estimate power: CPU contribution (70%) + Memory (30%)
                        estimated_power = (cpu_percent * 0.007) + (memory_percent * 0.003)
                        
                        if name not in app_usage:
                            app_usage[name] = {
                                "cpu": 0,
                                "memory": 0,
                                "estimated_power": 0,
                                "count": 0
                            }
                        
                        app_usage[name]["cpu"] += cpu_percent
                        app_usage[name]["memory"] += memory_percent
                        app_usage[name]["estimated_power"] += estimated_power
                        app_usage[name]["count"] += 1
                        
                        # Track in history
                        if name not in self.power_history:
                            self.power_history[name]["samples"] = []
                        
                        self.power_history[name]["samples"].append({
                            "timestamp": current_time.isoformat(),
                            "power": estimated_power
                        })
                        self.power_history[name]["total_time"] += 1
                        
                        # Keep only last 1000 samples per app
                        if len(self.power_history[name]["samples"]) > 1000:
                            self.power_history[name]["samples"] = self.power_history[name]["samples"][-1000:]
                    
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                
                # Calculate percentages
                total_power = sum(app["estimated_power"] for app in app_usage.values())
                results = []
                
                for name, data in app_usage.items():
                    if total_power > 0:
                        power_percent = (data["estimated_power"] / total_power) * 100
                    else:
                        power_percent = 0
                    
                    # Estimate energy consumed (mWh)
                    # Assuming average device power is ~15W when battery is in use
                    consumed_wh = (data["estimated_power"] * 15) / 1000
                    
                    time_seen_minutes = data["total_time"]
                    hours = time_seen_minutes // 60
                    minutes = time_seen_minutes % 60
                    time_str = f"{int(hours)}h {int(minutes)}m" if hours > 0 else f"{int(minutes)}m"
                    
                    results.append({
                        "name": name,
                        "power_percent": round(power_percent, 1),
                        "consumed_wh": round(consumed_wh, 2),
                        "time_seen": time_str,
                        "cpu_usage": round(data["cpu"] / data["count"], 1),
                        "memory_usage": round(data["memory"] / data["count"], 1)
                    })
                
                # Sort by power usage and return top N
                results.sort(key=lambda x: x["power_percent"], reverse=True)
                self._save_history()
                return results[:top_n]
        
        except Exception as e:
            logger.debug(f"Error getting power consumers: {e}")
            return []
    
    def get_daily_summary(self):
        """Get daily power usage summary
        
        Returns:
            dict: {"total_app_power": 15.3, "most_power_hungry": "Chrome", "avg_cpu_load": 12.5}
        """
        try:
            consumers = self.get_top_power_consumers(top_n=10)
            if not consumers:
                return {
                    "total_app_power": 0,
                    "most_power_hungry": "None",
                    "avg_cpu_load": 0,
                    "tracking_since": datetime.now().isoformat()
                }
            
            total_power = sum(c["power_percent"] for c in consumers)
            avg_cpu = sum(c["cpu_usage"] for c in consumers) / len(consumers) if consumers else 0
            
            return {
                "total_app_power": round(total_power, 1),
                "most_power_hungry": consumers[0]["name"],
                "avg_cpu_load": round(avg_cpu, 1),
                "app_count": len(consumers),
                "tracking_since": datetime.now().isoformat()
            }
        except Exception as e:
            logger.debug(f"Error getting daily summary: {e}")
            return {}
    
    def get_optimization_suggestions(self):
        """Get suggestions to reduce power consumption
        
        Returns:
            list: ["Close Chrome (45.2% power)", "Disable Bluetooth (2.1% power)", ...]
        """
        try:
            consumers = self.get_top_power_consumers(top_n=5)
            suggestions = []
            
            for app in consumers:
                if app["power_percent"] > 20:
                    suggestions.append(f"Close {app['name']} ({app['power_percent']}% power)")
                elif app["power_percent"] > 10:
                    suggestions.append(f"Minimize {app['name']} ({app['power_percent']}% power)")
            
            return suggestions if suggestions else ["System is running efficiently"]
        
        except Exception as e:
            logger.debug(f"Error getting suggestions: {e}")
            return []

# Singleton instance
_app_power_monitor = None

def get_app_power_monitor():
    """Get or create the singleton power monitor"""
    global _app_power_monitor
    if _app_power_monitor is None:
        _app_power_monitor = AppPowerMonitor()
    return _app_power_monitor
