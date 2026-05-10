from typing import Dict, List, Optional, Callable, Any, Tuple
import psutil
import subprocess
import logging
import winreg
import sys
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from comtypes import CLSCTX_ALL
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
    
    def enable_battery_saver(self):
        """Enable Windows Battery Saver Mode"""
        try:
            # Set to power saver plan
            result = subprocess.run(
                ["powercfg", "/setactive", "a1841308-3541-4fab-bc81-f71556f20b4a"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=CREATE_NO_WINDOW
            )
            if result.returncode == 0:
                logger.info("Battery Saver Mode enabled")
                return True
            else:
                logger.warning(f"Failed to enable battery saver: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Exception enabling battery saver: {e}")
            self.error_occurred.emit(f"Failed to enable battery saver: {str(e)}")
            return False
    
    def disable_battery_saver(self):
        """Disable Windows Battery Saver Mode (return to balanced)"""
        try:
            result = subprocess.run(
                ["powercfg", "/setactive", "381b4222-f694-41f0-9685-ff5bb260df2e"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=CREATE_NO_WINDOW
            )
            if result.returncode == 0:
                logger.info("Battery Saver Mode disabled (Balanced plan)")
                return True
            else:
                logger.warning(f"Failed to disable battery saver: {result.stderr}")
                return False
        except Exception as e:
            logger.error(f"Exception disabling battery saver: {e}")
            return False
    
    def reduce_screen_brightness(self, brightness=50):
        """Reduce screen brightness with multiple fallback methods"""
        if brightness < 0 or brightness > 100:
            logger.warning(f"Invalid brightness value: {brightness}")
            return False
        
        # Method 1: Try screen_brightness_control library (most compatible)
        try:
            import screen_brightness_control as sbc
            sbc.set_brightness(brightness)
            logger.info(f"Screen brightness set to {brightness}% via sbc")
            return True
        except ImportError:
            logger.debug("screen_brightness_control not available, trying WMI")
        except Exception as e:
            logger.debug(f"sbc failed: {e}, trying WMI")
        
        # Method 2: Try WMI method (laptop displays)
        try:
            result = subprocess.run(
                f'powershell -WindowStyle Hidden -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{brightness})"',
                shell=True,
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
            subprocess.run(
                f"powercfg /setdcvalueindex SCHEME_CURRENT 7516b95f-f776-4464-8c53-06167f40cc99 f1fbfde2-a960-4165-9f88-50667911ce96 {brightness}",
                shell=True,
                timeout=5,
                creationflags=CREATE_NO_WINDOW
            )
            subprocess.run(
                f"powercfg /setacvalueindex SCHEME_CURRENT 7516b95f-f776-4464-8c53-06167f40cc99 f1fbfde2-a960-4165-9f88-50667911ce96 {brightness}",
                shell=True,
                timeout=5,
                creationflags=CREATE_NO_WINDOW
            )
            subprocess.run("powercfg /setactive SCHEME_CURRENT", shell=True, timeout=5, creationflags=CREATE_NO_WINDOW)
            logger.info(f"Screen brightness set via powercfg to {brightness}%")
            return True
        except Exception as e:
            logger.error(f"All brightness methods failed: {e}")
            self.error_occurred.emit("Brightness control not available on this device")
            return False
    
    def set_volume_level(self, level=50):
        """Set system volume level (Windows only)"""
        if level < 0 or level > 100:
            logger.warning(f"Invalid volume value: {level}")
            return False
        
        try:
            # Get the default audio endpoint (speakers)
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
            logger.info(f"Volume set to {level}%")
            return True
        except Exception as e:
            logger.error(f"Failed to set volume: {e}")
            self.error_occurred.emit(f"Failed to set volume: {str(e)}")
            return False
    
    def optimize_memory(self):
        """Clear RAM cache"""
        try:
            if platform.system() == "Windows":
                ctypes.windll.psapi.EmptyWorkingSet(ctypes.c_long(-1))
            
            # Get memory stats before and after
            mem_before = psutil.virtual_memory().used
            
            # Force garbage collection
            import gc
            gc.collect()
            
            mem_after = psutil.virtual_memory().used
            freed_mb = (mem_before - mem_after) / (1024 * 1024)
            
            logger.info(f"Memory optimized, freed ~{freed_mb:.2f} MB")
            self.optimization_results["memory_freed"] = freed_mb
            return True
        except Exception as e:
            logger.error(f"Failed to optimize memory: {e}")
            self.error_occurred.emit(f"Failed to optimize memory: {str(e)}")
            return False
    
    def kill_background_apps(self, confirm_callback=None):
        """Terminate background apps with optional confirmation"""
        target_apps = config.get("optimization", "target_apps", 
                                default=["whatsapp.exe", "spotify.exe", "discord.exe"])
        
        terminated = 0
        failed = []
        
        for process in psutil.process_iter(['pid', 'name']):
            try:
                process_name = process.info['name'].lower()
                
                # Skip protected processes
                if any(protected in process_name for protected in self.protected_processes):
                    continue
                
                if process_name in [app.lower() for app in target_apps]:
                    # Ask for confirmation if callback provided
                    if confirm_callback and not confirm_callback(process.info['name']):
                        continue
                    
                    process.terminate()
                    process.wait(timeout=3)
                    
                    if psutil.pid_exists(process.info['pid']):
                        process.kill()
                    
                    logger.info(f"Terminated: {process.info['name']}")
                    terminated += 1
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as e:
                failed.append(process.info['name'])
                logger.warning(f"Failed to terminate {process.info['name']}: {e}")
        
        self.optimization_results["processes_terminated"] = terminated
        if failed:
            self.optimization_results["errors"].extend(failed)
        
        return terminated
    
    def terminate_stopped_programs(self):
        """Terminate stopped or zombie processes"""
        terminated = 0
        
        for process in psutil.process_iter(['pid', 'name', 'status']):
            try:
                name = process.info['name']
                status = process.info['status']
                
                # Skip protected
                if name in self.protected_processes or process.info['pid'] <= 4:
                    continue
                
                if status in [psutil.STATUS_STOPPED, psutil.STATUS_ZOMBIE]:
                    process.terminate()
                    logger.info(f"Terminated stopped/zombie process: {name}")
                    terminated += 1
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        return terminated
    
    def disable_startup_items(self, confirm_callback=None):
        """Disable startup items with confirmation"""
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
    
    def clear_temp_files(self):
        """Clear temporary files safely"""
        temp_dirs = [
            os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Temp'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'AppData', 'Local', 'Temp')
        ]
        
        deleted_count = 0
        deleted_size = 0
        
        for temp_dir in temp_dirs:
            if not os.path.exists(temp_dir):
                continue
            
            try:
                for root, dirs, files in os.walk(temp_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            file_size = os.path.getsize(file_path)
                            os.remove(file_path)
                            deleted_count += 1
                            deleted_size += file_size
                        except (PermissionError, FileNotFoundError, OSError):
                            pass  # Skip locked files
                    
                    # Try to remove empty directories
                    for dir_name in dirs:
                        dir_path = os.path.join(root, dir_name)
                        try:
                            os.rmdir(dir_path)
                        except (PermissionError, OSError):
                            pass
                
                logger.info(f"Cleaned temp folder: {temp_dir}")
                
            except Exception as e:
                logger.error(f"Failed to clean {temp_dir}: {e}")
        
        self.optimization_results["temp_files_deleted"] = deleted_count
        self.optimization_results["space_freed_mb"] = deleted_size / (1024 * 1024)
        
        return deleted_count, deleted_size
    
    def apply_profile(self, profile_name):
        """Apply a battery profile"""
        profile = self.profile_manager.get_profile(profile_name)
        if not profile:
            return False
        
        settings = profile["settings"]
        
        try:
            # Apply brightness
            self.reduce_screen_brightness(settings.get("brightness", 70))
            
            # Enable/disable battery saver
            if settings.get("enable_battery_saver", False):
                self.enable_battery_saver()
            else:
                self.disable_battery_saver()
            
            # Update thresholds
            self.low_battery_threshold = settings.get("low_battery_threshold", 20)
            self.high_battery_threshold = settings.get("high_battery_threshold", 80)
            
            logger.info(f"Applied profile: {profile_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to apply profile {profile_name}: {e}")
            return False
    
    def run_full_optimization(self, options=None):
        """Run full optimization with progress updates"""
        if self.is_optimizing:
            logger.warning("Optimization already in progress")
            return False
        
        # Ensure options is a dict
        if options is None:
            options = {}
        
        self.is_optimizing = True
        self.stop_requested = False
        self.optimization_results = {
            "processes_terminated": 0,
            "memory_freed": 0,
            "temp_files_deleted": 0,
            "startup_items_disabled": 0,
            "space_freed_mb": 0,
            "errors": []
        }
        
        self.optimization_started.emit()
        
        try:
            total_steps = 7
            current_step = 0
            
            # Step 1: Terminate stopped processes
            if not self.stop_requested and options.get("terminate_stopped", True):
                self.optimization_progress.emit("Terminating stopped processes...", int(current_step / total_steps * 100))
                self.terminate_stopped_programs()
                current_step += 1
            
            # Step 2: Kill background apps
            if not self.stop_requested and options.get("kill_background", False):
                self.optimization_progress.emit("Terminating background apps...", int(current_step / total_steps * 100))
                self.kill_background_apps()
                current_step += 1
            
            # Step 3: Optimize memory
            if not self.stop_requested and options.get("optimize_memory", True):
                self.optimization_progress.emit("Optimizing memory...", int(current_step / total_steps * 100))
                self.optimize_memory()
                current_step += 1
            
            # Step 4: Clear temp files
            if not self.stop_requested and options.get("clear_temp", True):
                self.optimization_progress.emit("Clearing temporary files...", int(current_step / total_steps * 100))
                self.clear_temp_files()
                current_step += 1
            
            # Step 5: Reduce brightness
            if not self.stop_requested and options.get("reduce_brightness", True):
                self.optimization_progress.emit("Reducing screen brightness...", int(current_step / total_steps * 100))
                brightness = options.get("brightness_level", 50)
                self.reduce_screen_brightness(brightness)
                current_step += 1
            
            # Step 6: Adjust volume
            if not self.stop_requested and options.get("reduce_brightness", True):
                self.optimization_progress.emit("Adjusting volume...", int(current_step / total_steps * 100))
                volume = options.get("volume_level", 30)
                self.set_volume_level(volume)
                current_step += 1
            
            # Step 7: Enable battery saver
            if not self.stop_requested and options.get("enable_battery_saver", True):
                self.optimization_progress.emit("Enabling battery saver...", int(current_step / total_steps * 100))
                self.enable_battery_saver()
                current_step += 1
            
            self.optimization_progress.emit("Optimization complete!", 100)
            
        except Exception as e:
            logger.error(f"Optimization failed: {e}")
            self.error_occurred.emit(f"Optimization failed: {str(e)}")
            self.optimization_results["errors"].append(str(e))
        
        finally:
            self.is_optimizing = False
            self.optimization_complete.emit(self.optimization_results)
        
        return True
    
    def stop_optimization(self):
        """Request to stop optimization"""
        self.stop_requested = True
        logger.info("Optimization stop requested")