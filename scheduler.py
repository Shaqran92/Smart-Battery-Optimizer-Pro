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
            self.timer.start(15000)
    
    def start(self):
        """Start the scheduler"""
        config.set("scheduler", "enabled", value=True)
        self.timer.start(15000)
        self.enabled = True
        logger.info("Task scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        config.set("scheduler", "enabled", value=False)
        self.timer.stop()
        self.enabled = False
        logger.info("Task scheduler stopped")
    
    def check_tasks(self):
        """Check if any tasks should be triggered"""
        self.tasks = config.get("scheduler", "tasks", default=[])
        now = datetime.now()
        current_time = now.time()
        current_weekday = now.weekday()
        
        from copy import deepcopy
        updated = deepcopy(self.tasks)
        due = []
        for task in updated:
            if not task.get("enabled", True):
                continue
            
            task_time = datetime.strptime(task["time"], "%H:%M").time()
            
            # Check if it's time to run
            if current_time.hour == task_time.hour and current_time.minute == task_time.minute:
                # Check weekday filter
                if "weekdays" in task:
                    if current_weekday not in task["weekdays"]:
                        continue
                
                occurrence = now.strftime("%Y-%m-%d %H:%M")
                if task.get("last_trigger") == occurrence:
                    continue
                task["last_trigger"] = occurrence
                due.append(task)
        if due:
            try:
                self.save_tasks(updated)
            except OSError:
                logger.exception("Could not persist scheduled occurrence")
                return
            for task in due:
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
        
        self.save_tasks(self.tasks + [task])
        logger.info(f"Added scheduled task: {name}")
    
    def remove_task(self, name):
        """Remove a scheduled task"""
        self.save_tasks([t for t in self.tasks if t["id"] != name])
        logger.info(f"Removed scheduled task: {name}")
    
    def toggle_task(self, name, enabled):
        """Enable or disable a task"""
        self.save_tasks([dict(task, enabled=enabled) if task["id"] == name else task
                         for task in self.tasks])
    
    def save_tasks(self, tasks=None):
        """Save tasks to config"""
        config.set("scheduler", "tasks", value=self.tasks if tasks is None else tasks)
        self.tasks = config.get("scheduler", "tasks")
    
    def get_tasks(self):
        """Get all tasks"""
        return self.tasks

def next_run(task, now=None):
    from datetime import timedelta
    if not task.get("enabled", True):
        return None
    now = now or datetime.now()
    hour, minute = map(int, task["time"].split(":"))
    for offset in range(8):
        candidate = (now + timedelta(days=offset)).replace(hour=hour, minute=minute, second=0, microsecond=0)
        if candidate.weekday() not in task.get("weekdays", range(7)):
            continue
        if candidate >= now.replace(second=0, microsecond=0) and task.get("last_trigger") != candidate.strftime("%Y-%m-%d %H:%M"):
            return candidate
    return None
