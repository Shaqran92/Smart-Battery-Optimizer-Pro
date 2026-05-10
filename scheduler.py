import logging
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from datetime import datetime, time
from config import config

logger = logging.getLogger(__name__)

class TaskScheduler(QObject):
    """Schedule automated tasks"""
    
    task_triggered = pyqtSignal(str, dict)  # task_name, task_data
    
    def __init__(self):
        super().__init__()
        self.tasks = config.get("scheduler", "tasks", default=[])
        self.enabled = config.get("scheduler", "enabled", default=False)
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_tasks)
        
        if self.enabled:
            self.start()
    
    def start(self):
        """Start the scheduler"""
        self.timer.start(60000)  # Check every minute
        self.enabled = True
        logger.info("Task scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.timer.stop()
        self.enabled = False
        logger.info("Task scheduler stopped")
    
    def check_tasks(self):
        """Check if any tasks should be triggered"""
        current_time = datetime.now().time()
        current_weekday = datetime.now().weekday()
        
        for task in self.tasks:
            if not task.get("enabled", True):
                continue
            
            task_time = datetime.strptime(task["time"], "%H:%M").time()
            
            # Check if it's time to run
            if current_time.hour == task_time.hour and current_time.minute == task_time.minute:
                # Check weekday filter
                if "weekdays" in task:
                    if current_weekday not in task["weekdays"]:
                        continue
                
                logger.info(f"Triggering scheduled task: {task['name']}")
                self.task_triggered.emit(task["name"], task)
    
    def add_task(self, name, task_type, time_str, options=None, weekdays=None):
        """Add a scheduled task"""
        task = {
            "name": name,
            "type": task_type,
            "time": time_str,
            "enabled": True,
            "options": options or {}
        }
        
        if weekdays:
            task["weekdays"] = weekdays
        
        self.tasks.append(task)
        self.save_tasks()
        logger.info(f"Added scheduled task: {name}")
    
    def remove_task(self, name):
        """Remove a scheduled task"""
        self.tasks = [t for t in self.tasks if t["name"] != name]
        self.save_tasks()
        logger.info(f"Removed scheduled task: {name}")
    
    def toggle_task(self, name, enabled):
        """Enable or disable a task"""
        for task in self.tasks:
            if task["name"] == name:
                task["enabled"] = enabled
                break
        self.save_tasks()
    
    def save_tasks(self):
        """Save tasks to config"""
        config.set("scheduler", "tasks", value=self.tasks)
    
    def get_tasks(self):
        """Get all tasks"""
        return self.tasks