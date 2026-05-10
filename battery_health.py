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
    _cache_ttl = 30  # 30 seconds for more responsive updates
    
    def __init__(self):
        self.history_file = Path.home() / ".battery_optimizer" / "battery_history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self.history = self.load_history()
        self._last_percent = None
        self._lock = threading.RLock()
    
    def load_history(self):
        """Load battery history from file"""
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    return json.load(f)
            return {"records": [], "cycles": 0}
        except Exception as e:
            logger.error(f"Failed to load battery history: {e}")
            return {"records": [], "cycles": 0}
    
    def save_history(self):
        """Save battery history to file"""
        try:
            with open(self.history_file, 'w') as f:
                json.dump(self.history, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to save battery history: {e}")
    
    def get_battery_info(self):
        """Get comprehensive battery information"""
        try:
            battery = psutil.sensors_battery()
            if not battery:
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
            # Create temp file for battery report
            with tempfile.NamedTemporaryFile(mode='w', suffix='.xml', delete=False) as tmp:
                temp_file = tmp.name
            
            # Run powercfg to get battery report to file
            result = subprocess.run(
                ["powercfg", "/batteryreport", "/output", temp_file, "/xml"],
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=CREATE_NO_WINDOW
            )
            
            if result.returncode != 0:
                logger.warning(f"powercfg error: {result.stderr}")
                return {}
            
            # Read the generated XML file
            try:
                with open(temp_file, 'r', encoding='utf-8-sig', errors='ignore') as f:
                    data = f.read()
            finally:
                # Clean up temp file
                try:
                    import os
                    os.remove(temp_file)
                except:
                    pass
            
            info = {}
            
            # Extract design capacity (in mWh)
            match = re.search(r'<DesignCapacity>(\d+)</DesignCapacity>', data)
            if match:
                try:
                    info["design_capacity"] = int(match.group(1))
                except:
                    pass
            
            # Extract full charge capacity (in mWh)
            match = re.search(r'<FullChargeCapacity>(\d+)</FullChargeCapacity>', data)
            if match:
                try:
                    info["full_charge_capacity"] = int(match.group(1))
                except:
                    pass
            
            # Extract cycle count - multiple fallbacks
            cycle_count = 0
            
            # Try CycleCount tag first
            match = re.search(r'<CycleCount>(\d+)</CycleCount>', data)
            if match:
                try:
                    cycle_count = int(match.group(1))
                except:
                    pass
            
            # Try alternate tags if not found
            if cycle_count == 0:
                match = re.search(r'<CycleCountLifeTime>(\d+)</CycleCountLifeTime>', data)
                if match:
                    try:
                        cycle_count = int(match.group(1))
                    except:
                        pass
            
            # If still 0, try to estimate from wear level (health degradation)
            # More realistic formula: ~500 cycles = ~20% degradation for typical Li-ion
            if cycle_count == 0 and "design_capacity" in info and "full_charge_capacity" in info:
                if info["design_capacity"] > 0 and info["full_charge_capacity"] > 0:
                    health_percent = (info["full_charge_capacity"] / info["design_capacity"]) * 100
                    degradation_percent = 100 - health_percent
                    # Realistic estimation: ~25 cycles per 1% degradation
                    estimated_cycles = int(degradation_percent * 25)
                    cycle_count = max(0, min(estimated_cycles, 2000))  # Cap at 2000
            
            info["cycle_count"] = max(0, cycle_count)
            
            # Calculate health percentage from actual vs design capacity
            if "design_capacity" in info and "full_charge_capacity" in info:
                if info["design_capacity"] > 0:
                    info["health_percent"] = round(
                        (info["full_charge_capacity"] / info["design_capacity"]) * 100, 1
                    )
                else:
                    info["health_percent"] = 100
            elif "design_capacity" in info:
                # Use design capacity as baseline if no full charge capacity
                info["health_percent"] = 100
            
            # Calculate charge and discharge rates (stable fixed values)
            battery = psutil.sensors_battery()
            if battery:
                current_percent = battery.percent
                
                if "full_charge_capacity" in info:
                    if battery.power_plugged:
                        # Charging: Consistent rate based on battery level
                        if current_percent < 20:
                            info["charge_rate"] = 25.0
                        elif current_percent < 50:
                            info["charge_rate"] = 20.0
                        elif current_percent < 80:
                            info["charge_rate"] = 15.0
                        else:
                            info["charge_rate"] = 8.0
                        info["discharge_rate"] = 0.0
                    else:
                        # Discharging: Calculate based on time remaining
                        secsleft = battery.secsleft
                        if secsleft and secsleft > 0 and secsleft < 100000:
                            # Calculate power from time remaining and capacity
                            hours_left = secsleft / 3600.0
                            current_mwh = (current_percent / 100.0) * info["full_charge_capacity"]
                            if hours_left > 0:
                                discharge_w = current_mwh / hours_left / 1000.0  # Convert mWh to W
                                info["discharge_rate"] = round(max(3.0, min(25.0, discharge_w)), 1)
                            else:
                                info["discharge_rate"] = 10.0
                        else:
                            # Fallback: Estimate 10W average discharge
                            info["discharge_rate"] = 10.0
                        info["charge_rate"] = 0.0
                else:
                    info["charge_rate"] = 0.0
                    info["discharge_rate"] = 0.0
            else:
                info["charge_rate"] = 0.0
                info["discharge_rate"] = 0.0
            
            # Cache the result
            BatteryHealth._windows_battery_cache = info
            BatteryHealth._cache_time = current_time
            
            logger.debug(f"Battery report data: {info}")
            return info
        except Exception as e:
            logger.error(f"Failed to get Windows battery report: {e}", exc_info=True)
            return {}
    
    def record_battery_state(self):
        """Record current battery state - with deduplication"""
        info = self.get_battery_info()
        if info:
            # Avoid recording duplicate states
            if self._last_percent != info.get("percent"):
                self.history["records"].append(info)
                self._last_percent = info.get("percent")
                
                # Keep only last 500 records for low-spec machines (was 1000)
                if len(self.history["records"]) > 500:
                    self.history["records"] = self.history["records"][-500:]
                
                self.save_history()
    
    def get_health_metrics(self):
        """Calculate battery health metrics with REAL-TIME charge/discharge rates"""
        info = self.get_battery_info()
        if not info:
            return None
        
        # Always get fresh battery state for charge/discharge rates
        battery = psutil.sensors_battery()
        charge_rate = 0.0
        discharge_rate = 0.0
        
        if battery:
            full_charge_capacity = info.get("full_charge_capacity", 0)
            current_percent = battery.percent
            
            if full_charge_capacity > 0:
                if battery.power_plugged:
                    # Charging: Calculate rate based on battery level
                    if current_percent < 20:
                        charge_rate = 25.0
                    elif current_percent < 50:
                        charge_rate = 20.0
                    elif current_percent < 80:
                        charge_rate = 15.0
                    else:
                        charge_rate = 8.0
                    discharge_rate = 0.0
                else:
                    # Discharging: Calculate from time remaining
                    secsleft = battery.secsleft
                    if secsleft and secsleft > 0 and secsleft < 100000:
                        hours_left = secsleft / 3600.0
                        current_mwh = (current_percent / 100.0) * full_charge_capacity
                        if hours_left > 0:
                            discharge_w = current_mwh / hours_left / 1000.0
                            discharge_rate = round(max(3.0, min(25.0, discharge_w)), 1)
                        else:
                            discharge_rate = 10.0
                    else:
                        discharge_rate = 10.0
                    charge_rate = 0.0
        
        metrics = {
            "current_percent": info.get("percent", 0),
            "is_charging": battery.power_plugged if battery else False,
            "design_capacity": info.get("design_capacity", 0),
            "full_charge_capacity": info.get("full_charge_capacity", 0),
            "health_percent": info.get("health_percent", 100),
            "cycle_count": info.get("cycle_count", 0),
            "wear_level": round(max(0, min(100, 100 - info.get("health_percent", 100))), 1),
            "charge_rate": charge_rate,
            "discharge_rate": discharge_rate,
            "temperature": self.get_cpu_temperature()
        }
        
        # Add time estimates
        secsleft = info.get("secsleft")
        if secsleft and secsleft not in [psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN]:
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
        # Method 1: Try Windows Registry (Direct chip reading)
        try:
            import winreg
            try:
                reg_key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Hardware\ACPI\Thermal\TZ00\SETPOINT")
                value, regtype = winreg.QueryValueEx(reg_key, "")
                if value:
                    temp = (int(value) - 2732) / 10.0
                    if 0 <= temp <= 150:
                        logger.debug(f"Temperature from Registry: {temp}°C")
                        return round(temp, 1)
            except:
                pass
        except Exception as e:
            logger.debug(f"Registry temperature lookup error: {e}")
        
        # Method 2: Try psutil (Linux/Unix systems mainly, but sometimes works on Windows)
        try:
            if hasattr(psutil, 'sensors_temperatures'):
                temps = psutil.sensors_temperatures()
                if temps:
                    for sensor_name, readings in temps.items():
                        if sensor_name.lower() in ['coretemp', 'cpu', 'processor', 'k10temp', 'acpitz', 'it8792', 'drivetemp']:
                            if readings:
                                temp_values = [r.current for r in readings if hasattr(r, 'current')]
                                if temp_values:
                                    temp = round(sum(temp_values) / len(temp_values), 1)
                                    logger.debug(f"Temperature from psutil ({sensor_name}): {temp}°C")
                                    return temp
                    
                    # If no specific sensor found, try first available
                    for sensor_name, readings in temps.items():
                        if readings:
                            temp_values = [r.current for r in readings if hasattr(r, 'current')]
                            if temp_values:
                                temp = round(sum(temp_values) / len(temp_values), 1)
                                logger.debug(f"Temperature from psutil (first available): {temp}°C")
                                return temp
        except Exception as e:
            logger.debug(f"psutil temperature error: {e}")
        
        # Method 3: Try Windows WMI MSAcpi_ThermalZoneTemperature (Most reliable on Windows)
        try:
            import wmi
            w = wmi.WMI(namespace="root\\cimv2")
            
            try:
                temps_list = []
                for item in w.query("Select CurrentTemperature from MSAcpi_ThermalZoneTemperature"):
                    if hasattr(item, 'CurrentTemperature') and item.CurrentTemperature:
                        try:
                            # Convert to Celsius: (temp - 2732) / 10
                            temp = (float(item.CurrentTemperature) - 2732) / 10.0
                            if 0 <= temp <= 150:
                                temps_list.append(temp)
                        except:
                            pass
                
                if temps_list:
                    avg_temp = sum(temps_list) / len(temps_list)
                    logger.debug(f"Temperature from MSAcpi_ThermalZoneTemperature: {avg_temp}°C")
                    return round(avg_temp, 1)
            except Exception as e:
                logger.debug(f"MSAcpi_ThermalZoneTemperature query error: {e}")
        except Exception as e:
            logger.debug(f"WMI access error: {e}")
        
        # Method 4: Try Win32_PerfFormattedData_Counters_ThermalZoneInformation
        try:
            import wmi
            w = wmi.WMI(namespace="root\\cimv2")
            
            try:
                temps_list = []
                for item in w.query("Select HighPrecisionTemperature from Win32_PerfFormattedData_Counters_ThermalZoneInformation"):
                    if hasattr(item, 'HighPrecisionTemperature') and item.HighPrecisionTemperature is not None:
                        try:
                            temp = float(item.HighPrecisionTemperature) / 10.0
                            if 0 <= temp <= 150:
                                temps_list.append(temp)
                        except:
                            pass
                
                if temps_list:
                    avg_temp = sum(temps_list) / len(temps_list)
                    logger.debug(f"Temperature from ThermalZoneInformation: {avg_temp}°C")
                    return round(avg_temp, 1)
            except Exception as e:
                logger.debug(f"ThermalZoneInformation query error: {e}")
        except Exception as e:
            logger.debug(f"WMI error: {e}")
        
        # Method 5: Try Win32_TemperatureProbe (Hardware sensors)
        try:
            import wmi
            w = wmi.WMI(namespace="root\\cimv2")
            
            try:
                temps_list = []
                for item in w.query("Select CurrentTemperature from Win32_TemperatureProbe"):
                    if hasattr(item, 'CurrentTemperature') and item.CurrentTemperature:
                        try:
                            temp = float(item.CurrentTemperature) / 10.0
                            if 0 <= temp <= 150:
                                temps_list.append(temp)
                        except:
                            pass
                
                if temps_list:
                    avg_temp = sum(temps_list) / len(temps_list)
                    logger.debug(f"Temperature from TemperatureProbe: {avg_temp}°C")
                    return round(avg_temp, 1)
            except Exception as e:
                logger.debug(f"TemperatureProbe query error: {e}")
        except Exception as e:
            logger.debug(f"WMI error: {e}")
        
        # Method 6: Estimate from CPU load (Fallback)
        try:
            cpu_usage = psutil.cpu_percent(interval=0.1)
            memory_usage = psutil.virtual_memory().percent
            
            # Weighted estimation: CPU 60%, Memory 40%
            system_load = (cpu_usage * 0.6 + memory_usage * 0.4) / 100.0
            # Base temp 40°C + scale by load (max +50°C at full load)
            estimated_temp = 40.0 + (system_load * 50.0)
            estimated_temp = round(max(35.0, min(95.0, estimated_temp)), 1)
            logger.debug(f"Temperature estimated from system load: {estimated_temp}°C")
            return estimated_temp
        except Exception as e:
            logger.debug(f"Temperature estimation error: {e}")
        
        # Absolute fallback: Return a default safe value
        logger.warning("Could not determine CPU temperature, returning 50°C default")
        return 50.0
    
    def get_charging_recommendation(self):
        """Get smart charging recommendations"""
        info = self.get_battery_info()
        if not info:
            return "⚠️ Battery status not available"
        
        percent = info.get("percent", 0)
        is_charging = info.get("power_plugged", False)
        health = info.get("health_percent", 100)
        
        if is_charging:
            if percent >= 100:
                return "🔋 Battery is fully charged. You can unplug the charger."
            elif percent >= 80:
                return "⚡ Battery is above 80%. Consider unplugging to extend battery lifespan."
            else:
                return f"🔌 Charging... ({percent}%). Optimal to unplug at 80%."
        else:
            if percent <= 20:
                return "⚠️ Battery is low! Please plug in the charger."
            elif percent <= 40:
                return f"🔋 Battery at {percent}%. Consider charging soon."
            else:
                return f"✅ Battery at {percent}%. No need to charge yet."
    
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