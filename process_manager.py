import psutil
from cpu_sampling import idle, cpu_share
import logging
from PyQt6.QtCore import QObject, pyqtSignal
from datetime import datetime
import threading

logger = logging.getLogger(__name__)

def can_terminate(pid, name):
    from config import config, Config
    import os
    denied = Config.DEFAULT_CONFIG["processes"]["protected"] + config.get("processes", "protected", default=[]) + config.get("processes", "excluded", default=[])
    denied = denied + ["system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "winlogon.exe", "services.exe", "lsass.exe", "svchost.exe", "dwm.exe", "fontdrvhost.exe", "memory compression", "secure system"]
    return not idle(pid, name) and bool(name) and pid > 4 and pid != os.getpid() and name.casefold() not in {item.casefold() for item in denied}


class ProcessManager(QObject):
    """Advanced process management with categorization and caching for low-spec machines"""
    
    process_terminated = pyqtSignal(int, str)  # pid, name
    error_occurred = pyqtSignal(str)
    
    SYSTEM_USERS = ["SYSTEM", "LOCAL SERVICE", "NETWORK SERVICE", "NT AUTHORITY"]
    
    # Cache configuration
    CACHE_TTL = 2  # seconds - reduced for responsiveness
    
    def __init__(self):
        super().__init__()
        self.process_cache = {}
        self.last_update = None
        self._cache_lock = threading.RLock()
        self._last_cache_time = 0
    
    def get_all_processes(self, force_refresh=False, shares=None):
        """Get all processes with aggressive caching"""
        import time
        current_time = time.time()
        
        # Return cached data if valid
        if not force_refresh and self.process_cache and \
           (current_time - self._last_cache_time) < self.CACHE_TTL:
            return self.process_cache
        
        with self._cache_lock:
            processes = {
                "user": [],
                "background": [],
                "system": []
            }
            
            # Batch process iteration for better performance
            try:
                for process in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent',
                                                   'memory_info', 'status', 'create_time']):
                    try:
                        info = process.info
                        if idle(process.pid, info["name"]) or info["create_time"] is None:
                            continue
                        username = info.get('username', '')
                        
                        # Skip if memory info is not available
                        memory_info = info.get('memory_info')
                        if not memory_info:
                            continue
                        
                        process_data = {
                            "pid": info['pid'],
                            "created": info["create_time"],
                            "name": info['name'],
                            "username": username,
                            "cpu_percent": (shares.get((info["pid"], info["create_time"]), 0) if shares is not None else cpu_share(info.get("cpu_percent")) or 0),
                            "memory_mb": memory_info.rss / (1024 * 1024),
                            "status": info.get('status', 'unknown'),
                            "create_time": datetime.fromtimestamp(info['create_time']).strftime('%Y-%m-%d %H:%M:%S')
                        }
                        
                        # Categorize
                        if username and any(sys_user in username.upper() for sys_user in self.SYSTEM_USERS):
                            processes["system"].append(process_data)
                        elif username:
                            processes["user"].append(process_data)
                        else:
                            processes["background"].append(process_data)
                            
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        pass
                
                self.process_cache = processes
                self.last_update = datetime.now()
                self._last_cache_time = current_time
                
            except Exception as e:
                logger.error(f"Error reading processes: {e}")
            
            return processes
    
    def filter_processes(self, processes, filter_text="", sort_by="name", sort_order="asc"):
        """Filter and sort processes"""
        filtered = []
        
        for proc in processes:
            if filter_text.lower() in proc["name"].lower():
                filtered.append(proc)
        
        # Sort
        reverse = sort_order == "desc"
        if sort_by == "cpu":
            filtered.sort(key=lambda x: x["cpu_percent"], reverse=reverse)
        elif sort_by == "memory":
            filtered.sort(key=lambda x: x["memory_mb"], reverse=reverse)
        elif sort_by == "name":
            filtered.sort(key=lambda x: x["name"].lower(), reverse=reverse)
        
        return filtered
    
    def terminate_process(self, pid, force=False, expected=None):
        """Terminate a process by PID"""
        try:
            process = psutil.Process(pid)
            name = process.name()
            
            if expected is not None and (process.create_time(), name) != expected:
                self.error_occurred.emit("The selected process changed. Refresh before trying again.")
                return False
            if not can_terminate(pid, name):
                self.error_occurred.emit("This process is protected or excluded.")
                return False
            if force:
                process.kill()
            else:
                process.terminate()
                process.wait(timeout=3)
                
            logger.info(f"Terminated process: {name} (PID: {pid})")
            self.process_terminated.emit(pid, name)
            return True
            
        except psutil.NoSuchProcess:
            self.error_occurred.emit(f"Process {pid} no longer exists")
            return False
        except psutil.AccessDenied:
            self.error_occurred.emit(f"Access denied: Cannot terminate process {pid}")
            return False
        except Exception as e:
            self.error_occurred.emit(f"Failed to terminate process {pid}: {str(e)}")
            return False
    
    def get_process_details(self, pid):
        """Get detailed information about a process"""
        try:
            process = psutil.Process(pid)
            
            with process.oneshot():
                details = {
                    "pid": pid,
                    "name": process.name(),
                    "exe": process.exe(),
                    "cwd": process.cwd(),
                    "cmdline": " ".join(process.cmdline()),
                    "username": process.username(),
                    "status": process.status(),
                    "cpu_percent": cpu_share(process.cpu_percent(interval=0.1)) or 0,
                    "memory_mb": process.memory_info().rss / (1024 * 1024),
                    "memory_percent": process.memory_percent(),
                    "threads": process.num_threads(),
                    "create_time": datetime.fromtimestamp(process.create_time()).strftime('%Y-%m-%d %H:%M:%S'),
                    "nice": process.nice(),
                }
                
                # Get connections
                try:
                    connections = process.connections()
                    details["connections"] = len(connections)
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    details["connections"] = 0
                
                return details
                
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.error(f"Failed to get details for PID {pid}: {e}")
            return None
    
    def export_to_csv(self, processes, filepath):
        """Export process list to CSV"""
        try:
            import csv
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                if not processes:
                    return False
                
                writer = csv.DictWriter(f, fieldnames=processes[0].keys())
                writer.writeheader()
                writer.writerows(processes)
            
            logger.info(f"Exported {len(processes)} processes to {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to export processes: {e}")
            return False