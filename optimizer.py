from typing import Dict, List, Optional, Callable, Any, Tuple
import psutil
import subprocess
import logging
import time
from pathlib import Path
from process_manager import can_terminate
import sys
from ctypes import cast, POINTER
import os
import ctypes
from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from config import config
from battery_health import BatteryHealth
from profiles import BatteryProfile
import platform

logger = logging.getLogger(__name__)

# Hide console window when running subprocess commands
CREATE_NO_WINDOW: int = 0x08000000 if sys.platform == 'win32' else 0

class BatteryOptimizer(QObject):
    """Enhanced battery optimizer with thread-safe operations"""
    
    # Signals for thread-safe UI updates
    optimization_started = pyqtSignal()
    optimization_progress = pyqtSignal(str, int)  # message, progress
    optimization_complete = pyqtSignal(dict)  # results
    error_occurred = pyqtSignal(str)
    battery_status_changed = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.battery_health = BatteryHealth()
        self.profile_manager = BatteryProfile()
        self.previous_plan = None
        self.is_optimizing = False
        self.stop_requested = False
        
        # Load settings from config
        self.excluded_processes = config.get("processes", "excluded", default=[])
        self.protected_processes = config.get("processes", "protected", default=[])
        self.low_battery_threshold = config.get("battery", "low_threshold", default=20)
        self.high_battery_threshold = config.get("battery", "high_threshold", default=80)
        
        # Results tracking
        self.optimization_results = {
            "processes_terminated": 0,
            "memory_freed": 0,
            "temp_files_deleted": 0,
            "startup_items_disabled": 0,
            "errors": []
        }
    
    def get_battery_status(self):
        """Get current battery status"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                status = {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "secsleft": battery.secsleft
                }
                self.battery_status_changed.emit(status)
                return status
            return None
        except Exception as e:
            logger.error(f"Failed to get battery status: {e}")
            return None
    
    def get_charging_recommendation(self):
        """Get charging recommendation"""
        return self.battery_health.get_charging_recommendation()
    
    @staticmethod
    def active_plan():
        import re
        response = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True,
                                  check=True, timeout=5, creationflags=CREATE_NO_WINDOW)
        match = re.search(r"[0-9a-fA-F-]{36}", response.stdout)
        if not match:
            raise ValueError("Cannot determine current power plan")
        return match.group().lower()

    def activate_plan(self, guid):
        current = self.active_plan()
        if current == guid.lower():
            return True
        subprocess.run(["powercfg", "/setactive", guid], capture_output=True, check=True, timeout=5,
                       creationflags=CREATE_NO_WINDOW)
        self.previous_plan = current
        return self.active_plan() == guid.lower()

    def restore_plan(self):
        return bool(self.previous_plan) and self.activate_plan(self.previous_plan)

    def enable_battery_saver(self):
        return self.activate_plan("a1841308-3541-4fab-bc81-f71556f20b4a")

    def disable_battery_saver(self):
        return self.activate_plan("381b4222-f694-41f0-9685-ff5bb260df2e")

    def reduce_screen_brightness(self, brightness=50):
        """Reduce screen brightness with multiple fallback methods"""
        if type(brightness) is not int or not 0 <= brightness <= 100:
            logger.warning(f"Invalid brightness value: {brightness}")
            return False
        
        # Method 1: Try screen_brightness_control library (most compatible)
        try:
            import screen_brightness_control as sbc
            sbc.set_brightness(brightness)
            if brightness not in sbc.get_brightness():
                raise RuntimeError("Brightness could not be verified")
            logger.info(f"Screen brightness set to {brightness}% via sbc")
            return True
        except ImportError:
            logger.debug("screen_brightness_control not available, trying WMI")
        except Exception as e:
            logger.debug(f"sbc failed: {e}, trying WMI")
        
        # Method 2: Try WMI method (laptop displays)
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
                 "$ErrorActionPreference = 'Stop'\n"
                 "$display = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods\n"
                 f"if ($display.WmiSetBrightness(1,{brightness}).ReturnValue -ne 0) {{exit 1}}\n"
                 "$actual = Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness\n"
                 f"if ($actual.CurrentBrightness -ne {brightness}) {{exit 1}}"],
                check=True,
                capture_output=True,
                text=True,
                timeout=10,
                creationflags=CREATE_NO_WINDOW
            )
            
            if result.returncode == 0 and "Exception" not in result.stderr:
                logger.info(f"Screen brightness set to {brightness}% via WMI")
                return True
        except Exception as e:
            logger.debug(f"WMI brightness failed: {e}")
        
        # Method 3: Try powercfg method (power plan brightness)
        try:
            for mode in ("/setdcvalueindex", "/setacvalueindex"):
                subprocess.run(["powercfg", mode, "SCHEME_CURRENT", "7516b95f-f776-4464-8c53-06167f40cc99",
                                "f1fbfde2-a960-4165-9f88-50667911ce96", str(brightness)],
                               check=True, timeout=5, creationflags=CREATE_NO_WINDOW)
            subprocess.run(["powercfg", "/setactive", "SCHEME_CURRENT"], check=True, timeout=5,
                           creationflags=CREATE_NO_WINDOW)
            ac, dc = self.power_indices("7516b95f-f776-4464-8c53-06167f40cc99", "f1fbfde2-a960-4165-9f88-50667911ce96")
            if (ac, dc) != (brightness, brightness):
                raise RuntimeError("Brightness plan values did not match")
            logger.info("Verified brightness policy, physical brightness unavailable")
            return True
        except Exception as e:
            logger.error(f"All brightness methods failed: {e}")
            self.error_occurred.emit("Brightness control not available on this device")
            return False
    
    def set_volume_level(self, level=50):
        """Set system volume level (Windows only)"""
        if type(level) is not int or not 0 <= level <= 100:
            logger.warning(f"Invalid volume value: {level}")
            return False
        
        try:
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
            CoInitialize()
            try:
                return self._set_endpoint(level, AudioUtilities, IAudioEndpointVolume, CLSCTX_ALL)
            finally:
                CoUninitialize()
        except Exception as error:
            logger.error("Audio adjustment failed: %s", error)
            return False

    def _set_endpoint(self, level, AudioUtilities, IAudioEndpointVolume, CLSCTX_ALL):
        try:
            devices = AudioUtilities.GetSpeakers()
            
            # pycaw versions differ: older exposes Activate() directly,
            # newer wraps the COM device in AudioDevice with ._dev
            try:
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            except AttributeError:
                # Newer pycaw: access the raw COM IMMDevice via ._dev
                interface = devices._dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            volume.SetMasterVolumeLevelScalar(level / 100.0, None)
            if abs(volume.GetMasterVolumeLevelScalar() * 100 - level) > 1:
                return False
            return True
        except Exception as e:
            logger.error(f"Failed to set volume: {e}")
            self.error_occurred.emit(f"Failed to set volume: {str(e)}")
            return False
    
    def optimize_memory(self):
        import gc
        process = psutil.Process()
        before = process.memory_info().rss
        gc.collect()
        if platform.system() == "Windows":
            if not ctypes.windll.psapi.EmptyWorkingSet(ctypes.c_void_p(-1)):
                return False
        self.optimization_results["memory_freed"] = (before - process.memory_info().rss) / 1048576
        return True

    @staticmethod
    def process_candidates(stopped):
        targets = {name.casefold() for name in config.get("optimization", "target_apps",
                   default=["whatsapp.exe", "spotify.exe", "discord.exe"])}
        for process in psutil.process_iter(["name", "status", "create_time"]):
            try:
                name = process.info["name"]
                if not can_terminate(process.pid, name):
                    continue
                if stopped:
                    matches = process.info["status"] in (psutil.STATUS_STOPPED, psutil.STATUS_ZOMBIE)
                else:
                    matches = name.casefold() in targets
                if matches:
                    yield (process.pid, process.create_time(), name)
            except psutil.Error:
                continue

    def terminate_selected(self, stopped, selected):
        eligible = set(self.process_candidates(stopped))
        count = 0
        for identity in selected:
            if self.stop_requested:
                break
            if identity not in eligible:
                continue
            pid, created, name = identity
            try:
                process = psutil.Process(pid)
                if process.create_time() != created or process.name() != name or not can_terminate(pid, name):
                    continue
                process.terminate()
                process.wait(timeout=3)
                count += 1
                logger.info("Terminated reviewed process PID %d", pid)
            except psutil.Error as error:
                logger.warning("Could not close %s: %s", name, error)
        self.optimization_results["processes_terminated"] += count
        return count == len(selected) and count > 0

    def kill_background_apps(self, confirm_callback=None):
        selected = [item for item in self.process_candidates(False) if confirm_callback and confirm_callback(item[2])]
        before = self.optimization_results["processes_terminated"]
        self.terminate_selected(False, selected)
        return self.optimization_results["processes_terminated"] - before

    def disable_startup_items(self, confirm_callback=None):
        """Disable startup items with confirmation"""
        import winreg
        registry_paths = [
            (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run")
        ]
        
        disabled_count = 0
        
        for hive, key_path in registry_paths:
            try:
                key = winreg.OpenKey(hive, key_path, 0, winreg.KEY_ALL_ACCESS | winreg.KEY_WOW64_64KEY)
                
                items_to_disable = []
                count = winreg.QueryInfoKey(key)[1]
                
                for i in range(count):
                    try:
                        name, value, _ = winreg.EnumValue(key, i)
                        
                        # Skip essential items
                        if any(x in name.lower() for x in ["security", "driver", "antivirus"]):
                            continue
                        
                        # Ask for confirmation
                        if confirm_callback and confirm_callback(name, value):
                            items_to_disable.append(name)
                    except OSError:
                        break
                
                # Disable selected items
                for item in items_to_disable:
                    try:
                        winreg.DeleteValue(key, item)
                        logger.info(f"Disabled startup item: {item}")
                        disabled_count += 1
                    except Exception as e:
                        logger.error(f"Failed to disable {item}: {e}")
                
                winreg.CloseKey(key)
                
            except PermissionError:
                logger.warning(f"Permission denied for {key_path}")
            except Exception as e:
                logger.error(f"Failed to access {key_path}: {e}")
        
        self.optimization_results["startup_items_disabled"] = disabled_count
        return disabled_count
    
    @staticmethod
    def cleanup_candidates():
        # Only stale, ordinary user temp files. Never traverse junctions.
        root = Path.home() / "AppData" / "Local" / "Temp"
        if not root.is_dir() or root.is_symlink() or getattr(root, "is_junction", lambda: False)():
            return
        cutoff = time.time() - 7 * 86400
        for path in root.glob("*.tmp"):
            try:
                info = path.lstat()
                if path.is_file() and not path.is_symlink() and info.st_mtime < cutoff:
                    yield (str(path), info.st_size, info.st_mtime_ns, info.st_ino)
            except OSError:
                continue

    def clear_temp_files(self, selected=()):
        eligible = set(self.cleanup_candidates())
        count = size = 0
        for identity in selected:
            if self.stop_requested:
                break
            if identity not in eligible:
                continue
            try:
                path = Path(identity[0])
                current = path.lstat()
                if path.is_symlink() or (current.st_size, current.st_mtime_ns, current.st_ino) != identity[1:]:
                    continue
                path.unlink()
                logger.info("Deleted reviewed temporary file number %d", count + 1)
                count += 1
                size += identity[1]
            except OSError as error:
                logger.warning("Skipped temporary file: %s", error)
        self.optimization_results.update(temp_files_deleted=count, space_freed_mb=size / 1048576)
        return count, size

    @staticmethod
    def power_indices(subgroup, setting, scheme="SCHEME_CURRENT"):
        import re
        output = subprocess.run(["powercfg", "/query", scheme, subgroup, setting],
                                capture_output=True, text=True, timeout=5, check=True,
                                creationflags=CREATE_NO_WINDOW).stdout
        values = re.findall(r"0x([0-9a-fA-F]+)\s*$", output, re.MULTILINE)
        if len(values) < 2:
            raise ValueError("Power setting readback unavailable")
        return int(values[-2], 16), int(values[-1], 16)

    @staticmethod
    def set_dc_limit(subgroup, setting, value, scheme="SCHEME_CURRENT"):
        for command in (["/setdcvalueindex", scheme, subgroup, setting, str(value)],
                        ["/setactive", "SCHEME_CURRENT"]):
            subprocess.run(["powercfg", *command], capture_output=True, timeout=10, check=True,
                           creationflags=CREATE_NO_WINDOW)
        return BatteryOptimizer.power_indices(subgroup, setting, scheme)[1] == value

    def apply_profile(self, profile_name):
        profile = self.profile_manager.get_profile(profile_name)
        if not profile:
            return False
        settings = profile["settings"]
        saver = settings.get("enable_battery_saver", False)
        if profile_name == "maximum_performance":
            switched = self.activate_plan("8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")
        else:
            switched = self.enable_battery_saver() if saver else self.disable_battery_saver()
        if not switched:
            return False
        if not self.reduce_screen_brightness(settings.get("brightness", 70)):
            return False
        if "cpu_limit" in settings:
            return self.set_dc_limit("SUB_PROCESSOR", "PROCTHROTTLEMAX", settings["cpu_limit"])
        return True

    def run_full_optimization(self, options=None):
        if self.is_optimizing:
            return False
        options = options if options is not None else {"optimize_memory": True}
        self.is_optimizing = True
        self.stop_requested = False
        result = {"processes_terminated": 0, "memory_freed": 0, "temp_files_deleted": 0,
                  "space_freed_mb": 0, "errors": [], "actions": {}, "status": "failed"}
        self.optimization_results = result
        selected = options.get("selected", {})
        def clean():
            files = selected.get("clear_temp", ())
            return bool(files) and self.clear_temp_files(files)[0] == len(files)

        operations = {
            "terminate_stopped": lambda: self.terminate_selected(True, selected.get("terminate_stopped", ())),
            "kill_background": lambda: self.terminate_selected(False, selected.get("kill_background", ())),
            "optimize_memory": self.optimize_memory,
            "clear_temp": clean,
            "enable_battery_saver": self.enable_battery_saver,
            "reduce_brightness": lambda: self.reduce_screen_brightness(options.get("brightness_level", 50)),
            "reduce_volume": lambda: self.set_volume_level(options.get("volume_level", 30)),
        }
        actions = [key for key in operations if options.get(key)]
        threshold = options.get("memory_threshold", 0)
        if "optimize_memory" in actions and threshold and psutil.Process().memory_info().rss < threshold * 1048576:
            actions.remove("optimize_memory")
            result["skipped"] = ["Memory below configured threshold"]
        started = time.monotonic()
        self.optimization_started.emit()
        try:
            for index, key in enumerate(actions):
                if self.stop_requested:
                    break
                self.optimization_progress.emit(key.replace("_", " "), int(index * 100 / len(actions)))
                try:
                    success = bool(operations[key]())
                except Exception as error:
                    logger.exception("Action failed: %s", key)
                    result["errors"].append(f"{key}: {error}")
                    success = False
                else:
                    if not success and not self.stop_requested:
                        result["errors"].append(key)
                result["actions"][key] = success
                logger.info("Optimization %s succeeded=%s", key, success)
            if self.stop_requested:
                result["status"] = "cancelled"
            elif not actions:
                result["status"] = "no actions"
            elif not result["errors"]:
                result["status"] = "completed"
            elif any(result["actions"].values()) or result["processes_terminated"] or result["temp_files_deleted"]:
                result["status"] = "partial"
        finally:
            self.is_optimizing = False
            result["duration_seconds"] = time.monotonic() - started
            result["success"] = result["status"] == "completed"
            self.optimization_complete.emit(result)
        return result["success"]

    def stop_optimization(self):
        self.stop_requested = True
