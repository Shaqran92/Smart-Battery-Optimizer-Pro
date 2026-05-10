# Application Layer - Battery Monitor Service

import psutil
import logging
from datetime import datetime
from typing import Optional, Callable
from threading import Thread, Event
import time

from src.domain.entities import BatteryState, HealthMetrics
from src.domain.interfaces import BatteryRepository, NotificationGateway

logger = logging.getLogger(__name__)


class BatteryMonitorService:
    """
    Application service for battery monitoring.
    Handles real-time battery state tracking with adaptive intervals.
    """
    
    # Monitoring configuration
    MIN_INTERVAL = 5  # seconds
    MAX_INTERVAL = 60  # seconds
    DEFAULT_INTERVAL = 10  # seconds
    
    def __init__(
        self,
        repository: BatteryRepository,
        notification_gateway: Optional[NotificationGateway] = None,
        low_battery_threshold: int = 20,
        high_battery_threshold: int = 80
    ):
        self.repository = repository
        self.notification_gateway = notification_gateway
        self.low_threshold = low_battery_threshold
        self.high_threshold = high_battery_threshold
        
        # State
        self._running = False
        self._stop_event = Event()
        self._interval = self.DEFAULT_INTERVAL
        self._last_state: Optional[BatteryState] = None
        self._callbacks: list[Callable[[BatteryState], None]] = []
        self._monitor_thread: Optional[Thread] = None
    
    def start(self):
        """Start battery monitoring in background thread"""
        if self._running:
            return
        
        self._running = True
        self._stop_event.clear()
        self._monitor_thread = Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("Battery monitoring started")
    
    def stop(self):
        """Stop battery monitoring"""
        self._running = False
        self._stop_event.set()
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info("Battery monitoring stopped")
    
    def subscribe(self, callback: Callable[[BatteryState], None]):
        """Subscribe to battery state updates"""
        self._callbacks.append(callback)
    
    def unsubscribe(self, callback: Callable[[BatteryState], None]):
        """Unsubscribe from battery state updates"""
        if callback in self._callbacks:
            self._callbacks.remove(callback)
    
    def get_current_state(self) -> Optional[BatteryState]:
        """Get current battery state"""
        return self._read_battery_state()
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self._running and not self._stop_event.is_set():
            try:
                state = self._read_battery_state()
                
                if state:
                    # Adaptive interval based on state
                    self._adjust_interval(state)
                    
                    # Check if significant change
                    if self._should_persist(state):
                        self.repository.save_state(state)
                        self._check_notifications(state)
                        self._notify_subscribers(state)
                    
                    self._last_state = state
                
            except Exception as e:
                logger.error(f"Battery monitoring error: {e}")
            
            self._stop_event.wait(self._interval)
    
    def _read_battery_state(self) -> Optional[BatteryState]:
        """Read current battery state from system"""
        try:
            battery = psutil.sensors_battery()
            if not battery:
                return None
            
            return BatteryState(
                percent=int(battery.percent),
                is_charging=battery.power_plugged and battery.percent < 100,
                power_plugged=battery.power_plugged,
                seconds_left=battery.secsleft if battery.secsleft > 0 else None,
                timestamp=datetime.now()
            )
        except Exception as e:
            logger.error(f"Failed to read battery state: {e}")
            return None
    
    def _adjust_interval(self, state: BatteryState):
        """Adjust monitoring interval based on battery state"""
        if state.is_charging:
            # Slower updates when charging
            self._interval = 30
        elif state.percent <= 10:
            # Very frequent updates at critical levels
            self._interval = 5
        elif state.percent <= self.low_threshold:
            # More frequent updates at low battery
            self._interval = 10
        else:
            # Normal interval
            self._interval = 15
    
    def _should_persist(self, state: BatteryState) -> bool:
        """Check if state should be persisted"""
        if self._last_state is None:
            return True
        
        # Persist on significant changes
        if abs(state.percent - self._last_state.percent) >= 1:
            return True
        
        # Persist on charging state change
        if state.is_charging != self._last_state.is_charging:
            return True
        
        # Persist on plug state change
        if state.power_plugged != self._last_state.power_plugged:
            return True
        
        return False
    
    def _check_notifications(self, state: BatteryState):
        """Check and send notifications if needed"""
        if not self.notification_gateway:
            return
        
        try:
            # Low battery notification
            if state.is_low_battery(self.low_threshold):
                if not self._last_state or not self._last_state.is_low_battery(self.low_threshold):
                    self.notification_gateway.send_alert(
                        "low_battery",
                        f"Battery is low ({state.percent}%). Please plug in charger."
                    )
            
            # High battery notification (for battery longevity)
            if state.is_charging and state.percent >= self.high_threshold:
                if not self._last_state or self._last_state.percent < self.high_threshold:
                    self.notification_gateway.send_notification(
                        "Battery at 80%",
                        "Consider unplugging to extend battery lifespan."
                    )
            
            # Full battery notification
            if state.is_charging and state.percent >= 100:
                if not self._last_state or self._last_state.percent < 100:
                    self.notification_gateway.send_notification(
                        "Battery Full",
                        "Battery is fully charged. You can unplug the charger."
                    )
        
        except Exception as e:
            logger.error(f"Notification error: {e}")
    
    def _notify_subscribers(self, state: BatteryState):
        """Notify all subscribers of state change"""
        for callback in self._callbacks:
            try:
                callback(state)
            except Exception as e:
                logger.error(f"Subscriber callback error: {e}")
