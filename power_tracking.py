"""
App Power Consumption Tracking Module
Tracks per-application CPU usage and estimates power consumption
"""
import psutil
import logging
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class AppPowerData:
    """Data for a single application's power consumption"""
    name: str
    pid: int
    cpu_percent: float = 0.0
    memory_mb: float = 0.0
    estimated_power_w: float = 0.0
    last_updated: datetime = field(default_factory=datetime.now)


class PowerTracker:
    """Tracks per-application power consumption"""
    
    # Approximation factors for power estimation
    CPU_POWER_FACTOR = 0.5  # Watts per % CPU (varies by system)
    MEMORY_POWER_FACTOR = 0.001  # Watts per MB RAM
    BASE_POWER_PER_PROCESS = 0.1  # Minimal base power for any running process
    
    def __init__(self):
        self._app_data: Dict[str, AppPowerData] = {}
        self._lock = threading.RLock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._update_interval = 10  # seconds
        self._history: List[Dict] = []
        self._max_history = 100
        
    def start(self):
        """Start background power tracking"""
        if self._running:
            return
            
        self._running = True
        self._thread = threading.Thread(target=self._tracking_loop, daemon=True)
        self._thread.start()
        logger.info("Power tracking started")
        
    def stop(self):
        """Stop background power tracking"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        logger.info("Power tracking stopped")
        
    def _tracking_loop(self):
        """Background loop for tracking power consumption"""
        while self._running:
            try:
                self._update_power_data()
            except Exception as e:
                logger.error(f"Power tracking error: {e}")
            time.sleep(self._update_interval)
            
    def _update_power_data(self):
        """Update power data for all running processes"""
        with self._lock:
            new_data = {}
            
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                try:
                    info = proc.info
                    name = info.get('name', 'Unknown')
                    pid = info.get('pid', 0)
                    cpu_percent = info.get('cpu_percent', 0) or 0
                    memory_info = info.get('memory_info')
                    memory_mb = (memory_info.rss / (1024 * 1024)) if memory_info else 0
                    
                    # Estimate power: CPU-weighted + memory factor
                    estimated_power = (
                        self.BASE_POWER_PER_PROCESS +
                        (cpu_percent * self.CPU_POWER_FACTOR / 100) +
                        (memory_mb * self.MEMORY_POWER_FACTOR)
                    )
                    
                    # Group by process name for aggregation
                    if name in new_data:
                        existing = new_data[name]
                        existing.cpu_percent += cpu_percent
                        existing.memory_mb += memory_mb
                        existing.estimated_power_w += estimated_power
                    else:
                        new_data[name] = AppPowerData(
                            name=name,
                            pid=pid,
                            cpu_percent=cpu_percent,
                            memory_mb=memory_mb,
                            estimated_power_w=estimated_power
                        )
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
            self._app_data = new_data
            
            # Record snapshot for history
            snapshot = {
                "timestamp": datetime.now().isoformat(),
                "total_power": sum(d.estimated_power_w for d in new_data.values()),
                "top_apps": self._get_top_consumers(5)
            }
            self._history.append(snapshot)
            if len(self._history) > self._max_history:
                self._history = self._history[-self._max_history:]
                
    def _get_top_consumers(self, n: int = 5) -> List[Dict]:
        """Get top N power consumers"""
        sorted_apps = sorted(
            self._app_data.values(),
            key=lambda x: x.estimated_power_w,
            reverse=True
        )[:n]
        
        return [
            {
                "name": app.name,
                "cpu_percent": round(app.cpu_percent, 1),
                "memory_mb": round(app.memory_mb, 1),
                "power_w": round(app.estimated_power_w, 2)
            }
            for app in sorted_apps
        ]
        
    def get_top_consumers(self, n: int = 5) -> List[Dict]:
        """Public API to get top power consumers"""
        with self._lock:
            return self._get_top_consumers(n)
            
    def get_total_power(self) -> float:
        """Get total estimated power consumption"""
        with self._lock:
            return round(sum(d.estimated_power_w for d in self._app_data.values()), 2)
            
    def get_app_power(self, app_name: str) -> Optional[AppPowerData]:
        """Get power data for a specific app"""
        with self._lock:
            return self._app_data.get(app_name)
            
    def get_history(self) -> List[Dict]:
        """Get power consumption history"""
        with self._lock:
            return list(self._history)


# Global power tracker instance
power_tracker = PowerTracker()
