"""
Scheduler UI Widget for Smart Battery Optimizer Pro
"""
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
    QDialog, QDialogButtonBox, QFormLayout, QTimeEdit, QCheckBox,
    QComboBox, QMessageBox, QScrollArea, QListWidget, QListWidgetItem
)
from PyQt6.QtCore import Qt, QTime, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, AnimatedButton

logger = logging.getLogger(__name__)


class ScheduledTaskCard(ModernCard):
    """Card displaying a scheduled task"""
    
    delete_requested = pyqtSignal(str)  # task_name
    toggle_requested = pyqtSignal(str, bool)  # task_name, enabled
    
    def __init__(self, task_data, parent=None):
        super().__init__(parent)
        self.task_data = task_data
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        layout = QHBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        # Task icon
        icon_label = QLabel(self.get_task_icon())
        icon_label.setFont(QFont("Segoe UI Emoji", 24))
        icon_label.hide()
        
        # Task info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(5)
        
        name_label = QLabel(self.task_data.get("name", "Unnamed Task"))
        name_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        name_label.setStyleSheet("color: #ffffff; background: transparent;")
        info_layout.addWidget(name_label)
        
        time_str = self.task_data.get("time", "00:00")
        task_type = self.task_data.get("type", "optimization")
        desc_label = QLabel(f"⏰ {time_str} • {task_type.replace('_', ' ').title()}")
        desc_label.setFont(QFont("Segoe UI", 9))
        desc_label.setStyleSheet("color: #94a3b8; background: transparent;")
        info_layout.addWidget(desc_label)
        from scheduler import next_run
        next_time = next_run(self.task_data)
        label = next_time.strftime("%a %d %b %H:%M") if next_time else "Disabled"
        info_layout.addWidget(QLabel(f"Next if enabled: {label} · Last triggered: {self.task_data.get('last_trigger', 'Never')}"))
        
        # Weekdays
        weekdays = self.task_data.get("weekdays")
        if weekdays:
            days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            active_days = [days[i] for i in weekdays if i < 7]
            days_label = QLabel(f"{', '.join(active_days)}")
            days_label.setFont(QFont("Segoe UI", 9))
            days_label.setStyleSheet("color: #94a3b8; background: transparent;")
            info_layout.addWidget(days_label)
        
        layout.addLayout(info_layout, 1)
        
        # Enable/disable toggle
        from ui.custom_widgets import ToggleSwitch
        self.toggle = ToggleSwitch()
        self.toggle.setAccessibleName("Enable " + self.task_data["name"])
        self.toggle.setChecked(self.task_data.get("enabled", True))
        self.toggle.toggled.connect(
            lambda checked: self.toggle_requested.emit(self.task_data["id"], checked)
        )
        layout.addWidget(self.toggle)
        
        # Delete button
        delete_btn = AnimatedButton("Delete")
        delete_btn._color = QColor("#F44336")
        delete_btn._hover_color = QColor("#D32F2F")
        delete_btn.setMinimumSize(92, 40)
        delete_btn.clicked.connect(
            lambda: self.delete_requested.emit(self.task_data["id"])
        )
        layout.addWidget(delete_btn)
        
        self.setLayout(layout)
    
    def get_task_icon(self):
        """Get icon based on task type"""
        task_type = self.task_data.get("type", "")
        icons = {
            "optimization": "⚡",
            "battery_check": "🔋",
            "cleanup": "🧹",
            "backup": "💾"
        }
        return icons.get(task_type, "📋")


class CreateTaskDialog(QDialog):
    """Dialog for creating scheduled tasks"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Scheduled Task")
        self.setMinimumWidth(450)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1120;
            }
            QLabel {
                color: #ffffff;
                background: transparent;
            }
            QLineEdit, QComboBox, QTimeEdit {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 10px 14px;
                color: #ffffff;
            }
            QLineEdit:focus, QComboBox:focus, QTimeEdit:focus {
                border-color: #00b4d8;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 10px;
            }
            QComboBox QAbstractItemView {
                background-color: #151e2d;
                color: #ffffff;
                selection-background-color: #00b4d8;
                selection-color: #0b1120;
            }
            QCheckBox {
                color: #ffffff;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 2px solid #3a4a5a;
                background-color: #0b1120;
            }
            QCheckBox::indicator:checked {
                background-color: #00b4d8;
                border-color: #00b4d8;
            }
            QDialogButtonBox QPushButton {
                min-width: 90px;
                min-height: 32px;
                padding: 8px 20px;
                border: 1px solid #00b4d8;
                border-radius: 6px;
                background-color: transparent;
                color: #00b4d8;
                font-weight: 600;
            }
            QDialogButtonBox QPushButton:hover {
                background-color: rgba(0, 200, 255, 0.15);
            }
        """)
        self.init_ui()
    
    def init_ui(self):
        """Initialize dialog UI"""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Form
        form = QFormLayout()
        form.setSpacing(15)
        
        # Task name
        from PyQt6.QtWidgets import QLineEdit
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g., Daily Optimization")
        form.addRow("Task Name:", self.name_input)
        
        # Task type
        self.type_combo = QComboBox()
        self.type_combo.addItems([
            "Battery Optimization",
            "Memory Cleanup",
            "Temp File Cleanup",
            "Battery Status Check"
        ])
        form.addRow("Task Type:", self.type_combo)
        
        # Time
        self.time_edit = QTimeEdit()
        self.time_edit.setTime(QTime(9, 0))
        self.time_edit.setDisplayFormat("hh:mm")
        form.addRow("Run Time:", self.time_edit)
        
        layout.addLayout(form)
        
        # Weekdays
        days_group = ModernCard()
        days_layout = QVBoxLayout()
        days_layout.setContentsMargins(15, 15, 15, 15)
        
        days_title = QLabel("Run on Days")
        days_title.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        days_title.setStyleSheet("color: #00b4d8; background: transparent;")
        days_layout.addWidget(days_title)
        
        days_row = QHBoxLayout()
        self.day_checks = []
        for day in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
            check = QCheckBox(day)
            check.setChecked(day in ["Mon", "Tue", "Wed", "Thu", "Fri"])
            self.day_checks.append(check)
            days_row.addWidget(check)
        days_layout.addLayout(days_row)
        
        days_group.setLayout(days_layout)
        layout.addWidget(days_group)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def accept(self):
        if not self.name_input.text().strip():
            self.name_input.setFocus()
            self.name_input.setPlaceholderText("Enter a task name")
            return
        if not any(box.isChecked() for box in self.day_checks):
            QMessageBox.warning(self, "Schedule", "Choose at least one day.")
            return
        super().accept()

    def get_task_data(self):
        """Get task data from input"""
        type_map = {
            "Battery Optimization": "optimization",
            "Memory Cleanup": "memory_cleanup",
            "Temp File Cleanup": "temp_cleanup",
            "Battery Status Check": "battery_check"
        }
        
        weekdays = [i for i, check in enumerate(self.day_checks) if check.isChecked()]
        
        return {
            "name": self.name_input.text(),
            "type": type_map.get(self.type_combo.currentText(), "optimization"),
            "time": self.time_edit.time().toString("HH:mm"),
            "enabled": True,
            "weekdays": weekdays,
            "options": {}
        }


class SchedulerWidget(QWidget):
    """Scheduler UI widget for managing scheduled tasks"""
    
    def __init__(self, scheduler, parent=None):
        super().__init__(parent)
        self.scheduler = scheduler
        self.task_cards = []
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Tasks list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        
        scroll_widget = QWidget()
        self.tasks_layout = QVBoxLayout()
        self.tasks_layout.setSpacing(15)
        
        # Load existing tasks
        self.load_tasks()
        
        self.tasks_layout.addStretch()
        scroll_widget.setLayout(self.tasks_layout)
        scroll.setWidget(scroll_widget)
        
        main_layout.addWidget(scroll, 1)
        self.setLayout(main_layout)
    
    def create_header(self):
        """Create header section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)
        
        # Title row
        title_layout = QHBoxLayout()
        
        title = QLabel("Task Scheduler")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        # Scheduler toggle
        from ui.custom_widgets import ToggleSwitch
        toggle_layout = QHBoxLayout()
        toggle_label = QLabel("Scheduler")
        toggle_label.setFont(QFont("Segoe UI", 11))
        toggle_label.setStyleSheet("color: #ffffff; background: transparent;")
        self.scheduler_toggle = ToggleSwitch()
        self.scheduler_toggle.setAccessibleName("Scheduler")
        self.scheduler_toggle.setChecked(self.scheduler.enabled)
        self.scheduler_toggle.toggled.connect(self.toggle_scheduler)
        toggle_layout.addWidget(toggle_label)
        toggle_layout.addWidget(self.scheduler_toggle)
        title_layout.addLayout(toggle_layout)
        
        # Add task button
        add_btn = AnimatedButton("Add Task")
        add_btn._color = QColor("#00b4d8")
        add_btn._hover_color = QColor("#00a0cc")
        add_btn.clicked.connect(self.create_task)
        title_layout.addWidget(add_btn)
        
        layout.addLayout(title_layout)
        
        # Description
        from datetime import datetime
        desc = QLabel(f"Local time · {datetime.now().astimezone().tzname()} · Keep the app running. Missed minutes are skipped. Triggers appear in Timeline.")
        desc.setWordWrap(True)
        desc.setFont(QFont("Segoe UI", 11))
        desc.setStyleSheet("color: #94a3b8; background: transparent;")
        layout.addWidget(desc)
        
        card.setLayout(layout)
        return card
    
    def load_tasks(self):
        """Load and display tasks"""
        # Clear existing cards
        for card in self.task_cards:
            card.deleteLater()
        self.task_cards.clear()
        
        tasks = self.scheduler.get_tasks()
        
        if not tasks:
            # Show empty state
            empty_label = QLabel("No scheduled tasks\n\nClick 'Add Task' to create your first scheduled task")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setFont(QFont("Segoe UI", 12))
            empty_label.setStyleSheet("color: #94a3b8; padding: 40px; background: transparent;")
            self.tasks_layout.addWidget(empty_label)
            self.task_cards.append(empty_label)
        else:
            for task in tasks:
                card = ScheduledTaskCard(task)
                card.delete_requested.connect(self.delete_task)
                card.toggle_requested.connect(self.toggle_task)
                self.tasks_layout.addWidget(card)
                self.task_cards.append(card)
    
    def create_task(self):
        """Open create task dialog"""
        dialog = CreateTaskDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_task_data()
            
            if not data["name"].strip():
                QMessageBox.warning(self, "Error", "Task name cannot be empty!")
                return
            
            # Add task
            self.scheduler.add_task(
                data["name"],
                data["type"],
                data["time"],
                data["options"],
                data["weekdays"]
            )
            
            # Reload
            self.load_tasks()
            
            QMessageBox.information(
                self, "Success",
                f"Task '{data['name']}' scheduled for {data['time']}"
            )
    
    def delete_task(self, task_name):
        """Delete a task"""
        reply = QMessageBox.question(
            self, "Delete Task",
            "Delete this scheduled task?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.scheduler.remove_task(task_name)
            self.load_tasks()
    
    def toggle_task(self, task_name, enabled):
        """Toggle task enabled state"""
        self.scheduler.toggle_task(task_name, enabled)
    
    def toggle_scheduler(self, enabled):
        """Toggle scheduler on/off"""
        if enabled:
            self.scheduler.start()
            logger.info("Scheduler started")
        else:
            self.scheduler.stop()
            logger.info("Scheduler stopped")
