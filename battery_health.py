import psutil
import subprocess
import re
import logging
import sys
from datetime import datetime
from pathlib import Path
import json
import threading

logger = logging.getLogger(__name__)

# Hide console window when running subprocess
CREATE_NO_WINDOW = 0x08000000 if sys.platform == 'win32' else 0

class BatteryHealth:
    """Track and analyze battery health - Optimized for low-spec machines"""
    
    # Cache windows battery report to avoid repeated subprocess calls
    _windows_battery_cache = None
    _cache_time = None
    _cache_ttl = 3600
    
    def __init__(self):
        self.history_file = Path.home() / ".battery_optimizer" / "battery_history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.generation = 0
        self.history = {"records": [], "cycles": 0}
        self.repository = None
        try:
            from src.infrastructure.database import DatabaseManager, SQLiteBatteryRepository
            self.repository = SQLiteBatteryRepository(DatabaseManager())
            self.repository.import_history(self.history_file)
            self.history["records"] = self.repository.recent_records()
        except Exception:
            logger.exception("History unavailable")

    def clear_history(self):
        with self._lock:
            if self.repository is None:
                raise RuntimeError("History unavailable")
            self.history_file.unlink(missing_ok=True)
            with self.repository.db.get_connection() as conn:
                conn.execute("DELETE FROM battery_states")
                conn.execute("DELETE FROM health_metrics")
                conn.execute("DELETE FROM predictions")
            self.generation += 1
            self.history["records"].clear()

    def get_battery_info(self):
        """Get comprehensive battery information"""
        try:
            self.sample_error = None
            battery = psutil.sensors_battery()
            if not battery:
                self.sample_error = "No battery detected · Retry F5"
                return None
            
            info = {
                "percent": battery.percent,
                "power_plugged": battery.power_plugged,
                "secsleft": battery.secsleft,
                "timestamp": datetime.now().isoformat()
            }
            
            # Get detailed battery info from Windows
            if hasattr(self, '_get_windows_battery_report'):
                windows_info = self._get_windows_battery_report()
                info.update(windows_info)
            
            return info
        except Exception as e:
            self.sample_error = "Battery access denied · F5" if isinstance(e, (PermissionError, psutil.AccessDenied)) else "Battery query failed · Retry F5"
            logger.error(f"Failed to get battery info: {e}")
            return None
    
    def _get_windows_battery_report(self):
        """Get detailed battery information from Windows - Cached"""
        import time
        import tempfile
        
        # Check cache first
        current_time = time.time()
        if BatteryHealth._windows_battery_cache is not None and BatteryHealth._cache_time is not None:
            if (current_time - BatteryHealth._cache_time) < BatteryHealth._cache_ttl:
                return BatteryHealth._windows_battery_cache
        
        try:
            with tempfile.TemporaryDirectory() as directory:
                report = Path(directory) / "battery.xml"
                subprocess.run(
                    ["powercfg", "/batteryreport", "/output", str(report), "/xml"],
                    capture_output=True, check=True, timeout=10, creationflags=CREATE_NO_WINDOW
                )
                from xml.etree import ElementTree
                root = ElementTree.parse(report).getroot()
            info = {}
            for tag, key in (("DesignCapacity", "design_capacity"), ("FullChargeCapacity", "full_charge_capacity"),
                             ("CycleCount", "cycle_count"), ("CycleCountLifeTime", "cycle_count")):
                node = root.find(f".//{{*}}{tag}")
                if node is not None and node.text and node.text.strip().isdigit():
                    info.setdefault(key, int(node.text))
            design = info.get("design_capacity")
            full = info.get("full_charge_capacity")
            if design and full:
                info["health_percent"] = round(min(100, full / design * 100), 1)
            # Cache the result
            BatteryHealth._windows_battery_cache = info
            BatteryHealth._cache_time = current_time
            
            logger.debug(f"Battery report data: {info}")
            return info
        except Exception as e:
            BatteryHealth._windows_battery_cache = {}
            BatteryHealth._cache_time = current_time - self._cache_ttl + 60
            logger.warning("Windows battery report unavailable: %s", e)
            return {}
    
    def record_battery_state(self, info=None, generation=None):
        from src.insights import local_time
        info = info or self.get_battery_info()
        if not info:
            return
        with self._lock:
            if generation is not None and self.generation != generation:
                return
            records = self.history["records"]
            stamp = local_time(info["timestamp"])
            if records:
                previous = records[-1]
                elapsed = stamp - local_time(previous["timestamp"])
                fields = ("percent", "power_plugged", "power_plan")
                if 0 <= elapsed.total_seconds() < 300 and all(previous.get(k) == info.get(k) for k in fields):
                    return
            if not self.repository:
                raise RuntimeError("Local history unavailable")
            with self.repository.db.get_connection() as conn:
                conn.execute("PRAGMA busy_timeout=150")
                self.repository.save_record(info, conn)
                if info.get("health_percent") is not None:
                    prev = conn.execute("SELECT * FROM health_metrics ORDER BY timestamp DESC LIMIT 1").fetchone()
                    if not prev or local_time(prev["timestamp"]).date() != stamp.date() or any(
                            prev[k] != info.get(k) for k in ("design_capacity","full_charge_capacity","cycle_count")):
                        conn.execute("""INSERT INTO health_metrics
                            (design_capacity,full_charge_capacity,cycle_count,health_percent,wear_level,timestamp)
                            VALUES(?,?,?,?,?,?)""", (info["design_capacity"], info["full_charge_capacity"],
                            info.get("cycle_count"), info["health_percent"], round(100-info["health_percent"],1),stamp.isoformat()))
            records.append(dict(info))
            del records[:-500]

    def get_health_metrics(self, info=None):
        info = info or self.get_battery_info()
        if not info:
            return None
        health = info.get("health_percent")
        plugged = info["power_plugged"]
        full = info.get("full_charge_capacity")
        seconds = info.get("secsleft")
        watts = None
        if not plugged and full and seconds and seconds > 0:
            watts = full / 1000 * info["percent"] / 100 * 3600 / seconds
        metrics = {
            **info,
            "current_percent": info["percent"],
            "is_charging": plugged and info["percent"] < 100,
            "health_percent": health,
            "wear_level": round(100 - health, 1) if health is not None else None,
            "cycle_count": info.get("cycle_count"),
            "charge_rate": None,
            "discharge_rate": watts,
            "discharge_source": "Estimated from OS runtime and full capacity" if watts is not None else None,
            "temperature": None,
        }

        # Add time estimates
        secsleft = info.get("secsleft")
        if not plugged and secsleft and secsleft not in [psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN]:
            hours, remainder = divmod(secsleft, 3600)
            minutes, _ = divmod(remainder, 60)
            metrics["time_left"] = f"{int(hours)}h {int(minutes)}m"
        else:
            metrics["time_left"] = "Calculating..." if not info.get("power_plugged") else "N/A"
        
        return metrics
    
    # Temperature caching to avoid slow WMI calls
    _temp_cache = None
    _temp_cache_time = None
    _temp_cache_ttl = 60  # Cache temperature for 60 seconds
    
    def get_cpu_temperature(self):
        """Get CPU temperature with multiple fallback methods - CACHED"""
        import time
        
        # Return cached temperature if valid (avoid slow WMI calls)
        current_time = time.time()
        if BatteryHealth._temp_cache is not None and BatteryHealth._temp_cache_time is not None:
            if (current_time - BatteryHealth._temp_cache_time) < BatteryHealth._temp_cache_ttl:
                return BatteryHealth._temp_cache
        
        temp_result = self._get_cpu_temperature_uncached()
        
        # Cache the result
        BatteryHealth._temp_cache = temp_result
        BatteryHealth._temp_cache_time = current_time
        
        return temp_result
    
    def _get_cpu_temperature_uncached(self):
        # Method 2: Try psutil (Linux/Unix systems mainly, but sometimes works on Windows)
        try:
            if hasattr(psutil, 'sensors_temperatures'):
                temps = psutil.sensors_temperatures()
                if temps:
                    for sensor_name, readings in temps.items():
                        if sensor_name.lower() in ['coretemp', 'cpu', 'processor', 'k10temp', 'zenpower']:
                            if readings:
                                temp_values = [r.current for r in readings if hasattr(r, 'current')]
                                if temp_values:
                                    temp = round(sum(temp_values) / len(temp_values), 1)
                                    logger.debug(f"Temperature from psutil ({sensor_name}): {temp}°C")
                                    return temp
                    
        except Exception as e:
            logger.debug(f"psutil temperature error: {e}")
        
        # Generic ACPI zones and disk sensors do not identify a CPU package.
        return None

    def get_charging_recommendation(self):
        """Get smart charging recommendations"""
        info = self.get_battery_info()
        if not info:
            return "Battery status not available"
        
        percent = info.get("percent", 0)
        is_charging = info.get("power_plugged", False)
        health = info.get("health_percent", 100)
        
        if is_charging:
            if percent >= 100:
                return "Battery is fully charged. You can unplug the charger."
            elif percent >= 80:
                return "Battery is above 80%. Consider unplugging to extend battery lifespan."
            else:
                return f"Charging... ({percent}%). Optimal to unplug at 80%."
        else:
            if percent <= 20:
                return "Battery is low! Please plug in the charger."
            elif percent <= 40:
                return f"Battery at {percent}%. Consider charging soon."
            else:
                return f"Battery at {percent}%. No need to charge yet."
    
    def export_report(self, filepath):
        """Export battery health report"""
        try:
            metrics = self.get_health_metrics()
            report = {
                "timestamp": datetime.now().isoformat(),
                "metrics": metrics,
                "history": self.history
            }
            
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Failed to export report: {e}")
            return False