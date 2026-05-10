"""
Platform Abstraction Layer
Provides cross-platform compatibility for battery and system operations
"""
import logging
import platform
import sys
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class PlatformAdapter(ABC):
    """Abstract base class for platform-specific operations"""
    
    @abstractmethod
    def get_battery_info(self) -> Optional[Dict[str, Any]]:
        """Get battery information"""
        pass
    
    @abstractmethod
    def set_power_plan(self, plan: str) -> bool:
        """Set system power plan"""
        pass
    
    @abstractmethod
    def set_brightness(self, level: int) -> bool:
        """Set screen brightness"""
        pass
    
    @abstractmethod
    def get_running_processes(self) -> List[Dict[str, Any]]:
        """Get list of running processes"""
        pass
    
    @abstractmethod
    def terminate_process(self, pid: int) -> bool:
        """Terminate a process by PID"""
        pass


class WindowsAdapter(PlatformAdapter):
    """Windows-specific implementations"""
    
    def __init__(self):
        import psutil
        self.psutil = psutil
        
    def get_battery_info(self) -> Optional[Dict[str, Any]]:
        try:
            battery = self.psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "seconds_left": battery.secsleft if battery.secsleft > 0 else None
                }
            return None
        except Exception as e:
            logger.error(f"Failed to get battery info: {e}")
            return None
    
    def set_power_plan(self, plan: str) -> bool:
        import subprocess
        
        plans = {
            "power_saver": "a1841308-3541-4fab-bc81-f71556f20b4a",
            "balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
            "performance": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
        }
        
        plan_guid = plans.get(plan.lower())
        if not plan_guid:
            logger.warning(f"Unknown power plan: {plan}")
            return False
            
        try:
            result = subprocess.run(
                ["powercfg", "/setactive", plan_guid],
                capture_output=True,
                timeout=5,
                creationflags=0x08000000  # CREATE_NO_WINDOW
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to set power plan: {e}")
            return False
    
    def set_brightness(self, level: int) -> bool:
        import subprocess
        
        level = max(0, min(100, level))
        try:
            result = subprocess.run(
                f'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"',
                shell=True,
                capture_output=True,
                timeout=10,
                creationflags=0x08000000
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to set brightness: {e}")
            return False
    
    def get_running_processes(self) -> List[Dict[str, Any]]:
        processes = []
        for proc in self.psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                processes.append({
                    "pid": info['pid'],
                    "name": info['name'],
                    "cpu_percent": info['cpu_percent'] or 0,
                    "memory_percent": info['memory_percent'] or 0
                })
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                continue
        return processes
    
    def terminate_process(self, pid: int) -> bool:
        try:
            proc = self.psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=3)
            return True
        except Exception as e:
            logger.error(f"Failed to terminate process {pid}: {e}")
            return False


class LinuxAdapter(PlatformAdapter):
    """Linux-specific implementations"""
    
    def __init__(self):
        import psutil
        self.psutil = psutil
        
    def get_battery_info(self) -> Optional[Dict[str, Any]]:
        try:
            battery = self.psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "seconds_left": battery.secsleft if battery.secsleft > 0 else None
                }
            return None
        except Exception as e:
            logger.error(f"Failed to get battery info: {e}")
            return None
    
    def set_power_plan(self, plan: str) -> bool:
        # Linux uses different power management (cpufreq governors)
        import subprocess
        
        governors = {
            "power_saver": "powersave",
            "balanced": "ondemand",
            "performance": "performance"
        }
        
        governor = governors.get(plan.lower(), "ondemand")
        
        try:
            result = subprocess.run(
                ["cpupower", "frequency-set", "-g", governor],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception as e:
            logger.warning(f"Failed to set power plan: {e}")
            return False
    
    def set_brightness(self, level: int) -> bool:
        level = max(0, min(100, level))
        try:
            # Try using brightnessctl
            import subprocess
            result = subprocess.run(
                ["brightnessctl", "set", f"{level}%"],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception as e:
            logger.error(f"Failed to set brightness: {e}")
            return False
    
    def get_running_processes(self) -> List[Dict[str, Any]]:
        processes = []
        for proc in self.psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                processes.append({
                    "pid": info['pid'],
                    "name": info['name'],
                    "cpu_percent": info['cpu_percent'] or 0,
                    "memory_percent": info['memory_percent'] or 0
                })
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                continue
        return processes
    
    def terminate_process(self, pid: int) -> bool:
        try:
            proc = self.psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=3)
            return True
        except Exception as e:
            logger.error(f"Failed to terminate process {pid}: {e}")
            return False


class MacOSAdapter(PlatformAdapter):
    """macOS-specific implementations"""
    
    def __init__(self):
        import psutil
        self.psutil = psutil
    
    def get_battery_info(self) -> Optional[Dict[str, Any]]:
        try:
            battery = self.psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "seconds_left": battery.secsleft if battery.secsleft > 0 else None
                }
            return None
        except Exception as e:
            logger.error(f"Failed to get battery info: {e}")
            return None
    
    def set_power_plan(self, plan: str) -> bool:
        # macOS uses pmset for power management
        import subprocess
        
        try:
            if plan.lower() == "power_saver":
                subprocess.run(["pmset", "-a", "lowpowermode", "1"], capture_output=True)
            else:
                subprocess.run(["pmset", "-a", "lowpowermode", "0"], capture_output=True)
            return True
        except Exception as e:
            logger.error(f"Failed to set power plan: {e}")
            return False
    
    def set_brightness(self, level: int) -> bool:
        level = max(0, min(100, level))
        try:
            import subprocess
            brightness_value = level / 100.0
            result = subprocess.run(
                ["osascript", "-e", f'tell application "System Events" to set value of property list item "brightness" of property list file "/Library/Preferences/.GlobalPreferences.plist" to {brightness_value}'],
                capture_output=True,
                timeout=5
            )
            return True
        except Exception as e:
            logger.error(f"Failed to set brightness: {e}")
            return False
    
    def get_running_processes(self) -> List[Dict[str, Any]]:
        processes = []
        for proc in self.psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                processes.append({
                    "pid": info['pid'],
                    "name": info['name'],
                    "cpu_percent": info['cpu_percent'] or 0,
                    "memory_percent": info['memory_percent'] or 0
                })
            except (self.psutil.NoSuchProcess, self.psutil.AccessDenied):
                continue
        return processes
    
    def terminate_process(self, pid: int) -> bool:
        try:
            proc = self.psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=3)
            return True
        except Exception as e:
            logger.error(f"Failed to terminate process {pid}: {e}")
            return False


def get_platform_adapter() -> PlatformAdapter:
    """Get the appropriate platform adapter for the current OS"""
    system = platform.system()
    
    if system == "Windows":
        return WindowsAdapter()
    elif system == "Linux":
        return LinuxAdapter()
    elif system == "Darwin":
        return MacOSAdapter()
    else:
        logger.warning(f"Unsupported platform: {system}, falling back to Linux adapter")
        return LinuxAdapter()


# Global platform adapter
platform_adapter = get_platform_adapter()
