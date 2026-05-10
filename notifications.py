import logging
from PyQt6.QtWidgets import QSystemTrayIcon
from PyQt6.QtCore import QObject, pyqtSignal
from plyer import notification
import platform

logger = logging.getLogger(__name__)

class NotificationManager(QObject):
    """Manage system notifications"""
    
    notification_sent = pyqtSignal(str, str)  # title, message
    
    def __init__(self, tray_icon=None):
        super().__init__()
        self.tray_icon = tray_icon
        self.notification_history = []
        self.max_history = 50
    
    def send_notification(self, title, message, icon_type="info", duration=5):
        """Send a system notification"""
        try:
            # Try system tray icon first
            if self.tray_icon and isinstance(self.tray_icon, QSystemTrayIcon):
                icon = QSystemTrayIcon.MessageIcon.Information
                if icon_type == "warning":
                    icon = QSystemTrayIcon.MessageIcon.Warning
                elif icon_type == "critical":
                    icon = QSystemTrayIcon.MessageIcon.Critical
                
                self.tray_icon.showMessage(title, message, icon, duration * 1000)
            
            # Fallback to plyer for native notifications
            else:
                if platform.system() == "Windows":
                    notification.notify(
                        title=title,
                        message=message,
                        app_name="Battery Optimizer",
                        timeout=duration
                    )
            
            # Add to history
            self.notification_history.append({
                "title": title,
                "message": message,
                "timestamp": logging.Formatter().formatTime(logging.LogRecord(
                    "", 0, "", 0, "", (), None
                ))
            })
            
            if len(self.notification_history) > self.max_history:
                self.notification_history.pop(0)
            
            self.notification_sent.emit(title, message)
            logger.info(f"Notification: {title} - {message}")
            
        except Exception as e:
            logger.error(f"Failed to send notification: {e}")
    
    def notify_low_battery(self, percent):
        """Notify user about low battery"""
        self.send_notification(
            "Low Battery Warning",
            f"Battery is at {percent}%. Please connect charger.",
            icon_type="warning"
        )
    
    def notify_full_battery(self):
        """Notify user when battery is full"""
        self.send_notification(
            "Battery Fully Charged",
            "You can unplug the charger now.",
            icon_type="info"
        )
    
    def notify_optimization_complete(self, results):
        """Notify when optimization is complete"""
        message = f"Terminated {results.get('processes_terminated', 0)} processes, " \
                 f"Freed {results.get('memory_freed', 0):.1f} MB memory"
        
        self.send_notification(
            "Optimization Complete",
            message,
            icon_type="info"
        )
    
    def get_history(self):
        """Get notification history"""
        return self.notification_history