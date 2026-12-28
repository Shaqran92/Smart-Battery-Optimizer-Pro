"""
Battery Calibration Wizard Dialog
Step-by-step wizard to guide users through battery calibration
"""
import logging
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QStackedWidget, QWidget, QFrame, QProgressBar
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
import psutil
from datetime import datetime
from pathlib import Path
import json

from ui.custom_widgets import ModernCard, AnimatedButton

logger = logging.getLogger(__name__)


class CalibrationWizard(QDialog):
    """Battery calibration wizard dialog"""
    
    calibration_complete = pyqtSignal(dict)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Battery Calibration Wizard")
        self.setMinimumSize(600, 500)
        self.setModal(True)
        
        self.current_step = 0
        self.calibration_data = {
            "start_time": None,
            "start_percent": None,
            "end_time": None,
            "end_percent": None,
            "completed": False
        }
        
        self.history_file = Path.home() / ".battery_optimizer" / "calibration_history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.init_ui()
        self.apply_styling()
        
    def init_ui(self):
        """Initialize the wizard UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header
        header = QLabel("Battery Calibration Wizard")
        header.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        header.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(header)
        
        # Progress indicator
        self.progress = QProgressBar()
        self.progress.setRange(0, 4)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        layout.addWidget(self.progress)
        
        # Stacked widget for steps
        self.stack = QStackedWidget()
        
        # Step 1: Introduction
        self.stack.addWidget(self.create_intro_step())
        
        # Step 2: Drain instructions
        self.stack.addWidget(self.create_drain_step())
        
        # Step 3: Charge instructions
        self.stack.addWidget(self.create_charge_step())
        
        # Step 4: Complete
        self.stack.addWidget(self.create_complete_step())
        
        layout.addWidget(self.stack)
        
        # Navigation buttons
        nav_layout = QHBoxLayout()
        
        self.back_btn = AnimatedButton("← Back")
        self.back_btn.clicked.connect(self.go_back)
        self.back_btn.setEnabled(False)
        nav_layout.addWidget(self.back_btn)
        
        nav_layout.addStretch()
        
        self.next_btn = AnimatedButton("Next →")
        self.next_btn.clicked.connect(self.go_next)
        nav_layout.addWidget(self.next_btn)
        
        layout.addLayout(nav_layout)
        self.setLayout(layout)
        
    def apply_styling(self):
        """Apply dark theme styling"""
        self.setStyleSheet("""
            QDialog {
                background: #0b1120;
            }
            QLabel {
                color: #ffffff;
                background: transparent;
            }
            QProgressBar {
                background: #1e293b;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00b4d8, stop:1 #0099cc);
                border-radius: 4px;
            }
        """)
        
    def create_intro_step(self):
        """Create introduction step"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        card = ModernCard()
        card_layout = QVBoxLayout()
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)
        
        title = QLabel("Why Calibrate Your Battery?")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        card_layout.addWidget(title)
        
        info = QLabel(
            "Battery calibration helps your device accurately report remaining battery life. "
            "Over time, the battery gauge can become inaccurate due to many partial charge cycles.\n\n"
            "Calibration involves:\n"
            "• Fully draining the battery to ~5%\n"
            "• Fully charging to 100%\n"
            "• Letting the battery 'rest' while fully charged\n\n"
            "This process takes several hours and should be done every 2-3 months."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94a3b8; line-height: 1.5;")
        info.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(info)
        
        # Current battery status
        battery = psutil.sensors_battery()
        if battery:
            status_text = f"Current battery: {battery.percent}%"
            if battery.power_plugged:
                status_text += " (plugged in)"
            status = QLabel(status_text)
            status.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            status.setStyleSheet("color: #00b4d8;")
            card_layout.addWidget(status)
        
        card.setLayout(card_layout)
        layout.addWidget(card)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def create_drain_step(self):
        """Create drain instructions step"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        card = ModernCard()
        card_layout = QVBoxLayout()
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)
        
        title = QLabel("Step 1: Drain Battery")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        card_layout.addWidget(title)
        
        info = QLabel(
            "Unplug your charger and use your device normally until the battery drops to 5% or lower.\n\n"
            "Tips during draining:\n"
            "• Keep screen brightness at a reasonable level\n"
            "• Use your device as you normally would\n"
            "• Avoid heavy gaming or rendering tasks\n"
            "• Save your work frequently"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94a3b8;")
        info.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(info)
        
        # Current status
        self.drain_status = QLabel("Checking battery status...")
        self.drain_status.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        card_layout.addWidget(self.drain_status)
        
        card.setLayout(card_layout)
        layout.addWidget(card)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def create_charge_step(self):
        """Create charge instructions step"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        card = ModernCard()
        card_layout = QVBoxLayout()
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)
        
        title = QLabel("Step 2: Full Charge")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        card_layout.addWidget(title)
        
        info = QLabel(
            "Now plug in your charger and let the battery charge to 100%.\n\n"
            "Important:\n"
            "• Leave the charger plugged in for at least 2 hours after reaching 100%\n"
            "• This allows the battery to fully saturate\n"
            "• You can use the device while charging"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94a3b8;")
        info.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(info)
        
        # Current status
        self.charge_status = QLabel("Checking battery status...")
        self.charge_status.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        card_layout.addWidget(self.charge_status)
        
        card.setLayout(card_layout)
        layout.addWidget(card)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def create_complete_step(self):
        """Create completion step"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        card = ModernCard()
        card_layout = QVBoxLayout()
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(15)
        
        title = QLabel("Calibration Complete!")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        card_layout.addWidget(title)
        
        info = QLabel(
            "Your battery has been calibrated successfully!\n\n"
            "The battery gauge should now provide more accurate readings. "
            "We recommend repeating this process every 2-3 months for optimal accuracy.\n\n"
            "Next calibration reminder will be set automatically."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94a3b8;")
        info.setFont(QFont("Segoe UI", 11))
        card_layout.addWidget(info)
        
        # Summary
        self.summary_label = QLabel("")
        self.summary_label.setFont(QFont("Segoe UI", 11))
        self.summary_label.setStyleSheet("color: #00b4d8;")
        card_layout.addWidget(self.summary_label)
        
        card.setLayout(card_layout)
        layout.addWidget(card)
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def go_next(self):
        """Go to next step"""
        if self.current_step < 3:
            battery=psutil.sensors_battery()
            if not battery:
                self.next_btn.setToolTip("No battery detected")
                return
            if self.current_step == 1 and (battery.power_plugged or battery.percent > 5):
                self.update_drain_status()
                return
            if self.current_step == 2 and (not battery.power_plugged or battery.percent < 100):
                self.update_charge_status()
                return
            self.current_step += 1
            self.stack.setCurrentIndex(self.current_step)
            self.progress.setValue(self.current_step)
            self.back_btn.setEnabled(True)
            
            if self.current_step == 1:
                # Record start of calibration
                battery = psutil.sensors_battery()
                if battery:
                    self.calibration_data["start_time"] = datetime.now().isoformat()
                    self.calibration_data["start_percent"] = battery.percent
                self.update_drain_status()
                
            elif self.current_step == 2:
                self.update_charge_status()
                
            elif self.current_step == 3:
                # Complete calibration
                self.complete_calibration()
                self.next_btn.setText("Finish")
        else:
            self.accept()
            
    def go_back(self):
        """Go to previous step"""
        if self.current_step > 0:
            self.current_step -= 1
            self.stack.setCurrentIndex(self.current_step)
            self.progress.setValue(self.current_step)
            
            if self.current_step == 0:
                self.back_btn.setEnabled(False)
            self.next_btn.setText("Next →")
            
    def update_drain_status(self):
        """Update drain step status"""
        battery = psutil.sensors_battery()
        if battery:
            if battery.power_plugged:
                self.drain_status.setText("Please unplug the charger to begin draining")
                self.drain_status.setStyleSheet("color: #FF9800;")
            elif battery.percent <= 5:
                self.drain_status.setText("Battery is low enough! Click Next to continue.")
                self.drain_status.setStyleSheet("color: #4CAF50;")
            else:
                self.drain_status.setText(f"Current: {battery.percent}% - Continue using until 5%")
                self.drain_status.setStyleSheet("color: #00b4d8;")
                
    def update_charge_status(self):
        """Update charge step status"""
        battery = psutil.sensors_battery()
        if battery:
            if not battery.power_plugged:
                self.charge_status.setText("Please plug in the charger")
                self.charge_status.setStyleSheet("color: #FF9800;")
            elif battery.percent >= 100:
                self.charge_status.setText("Fully charged! Click Next to complete.")
                self.charge_status.setStyleSheet("color: #4CAF50;")
            else:
                self.charge_status.setText(f"Charging: {battery.percent}% - Wait for 100%")
                self.charge_status.setStyleSheet("color: #00b4d8;")
                
    def complete_calibration(self):
        """Complete the calibration process"""
        battery = psutil.sensors_battery()
        if battery:
            self.calibration_data["end_time"] = datetime.now().isoformat()
            self.calibration_data["end_percent"] = battery.percent
            self.calibration_data["completed"] = True
            
        # Save to history
        self.save_calibration()
        
        # Update summary
        self.summary_label.setText(
            f"Calibration completed on {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        
        self.calibration_complete.emit(self.calibration_data)
        
    def save_calibration(self):
        """Save calibration to history"""
        try:
            history = []
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    history = json.load(f)
                    
            history.append(self.calibration_data)
            
            # Keep last 10 calibrations
            if len(history) > 10:
                history = history[-10:]
                
            with open(self.history_file, 'w') as f:
                json.dump(history, f, indent=4)
                
        except Exception as e:
            logger.error(f"Failed to save calibration history: {e}")
            
    def get_calibration_history(self):
        """Get calibration history"""
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load calibration history: {e}")
        return []
