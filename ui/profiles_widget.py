import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
    QScrollArea, QMessageBox, QLineEdit, QDialog, QDialogButtonBox,
    QFormLayout, QSpinBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import ModernCard, AnimatedButton, ToggleSwitch
from ui.animations import FadeAnimation, ScaleAnimation

logger = logging.getLogger(__name__)

class ProfileCard(ModernCard):
    """Individual profile card"""
    
    activated = pyqtSignal(str)  # profile_id
    delete_requested = pyqtSignal(str)  # profile_id
    
    def __init__(self, profile_id, profile_data, is_custom=False, parent=None):
        super().__init__(parent)
        self.profile_id = profile_id
        self.profile_data = profile_data
        self.is_custom = is_custom
        self.is_active = False
        self.init_ui()
    
    def init_ui(self):
        """Initialize profile card UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        # Header row - Icon and Title on same line, vertically centered
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        
        # Profile icon in a fixed-size container
        icon = self.get_profile_icon()
        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Emoji", 22))
        icon_label.setFixedSize(40, 40)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(0, 200, 255, 0.15), stop:1 rgba(0, 200, 255, 0.05));
                border-radius: 10px;
            }
        """)
        header_layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignVCenter)
        
        # Title - same row as icon, vertically centered
        self.name_label = QLabel(self.profile_data["name"])
        self.name_label.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        self.name_label.setStyleSheet("color: #00b4d8; background: transparent;")
        header_layout.addWidget(self.name_label, 1, Qt.AlignmentFlag.AlignVCenter)
        
        layout.addLayout(header_layout)
        
        # Description - separate row below header
        self.desc_label = QLabel(self.profile_data["description"])
        self.desc_label.setFont(QFont("Segoe UI", 9))
        self.desc_label.setStyleSheet("color: #94a3b8; margin-left: 0px; background: transparent;")
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)
        
        # Settings preview
        settings_layout = QGridLayout()
        settings_layout.setSpacing(10)
        
        settings = self.profile_data["settings"]
        
        # Brightness
        settings_layout.addWidget(QLabel("🔅 Brightness:"), 0, 0)
        settings_layout.addWidget(QLabel(f"{settings.get('brightness', 100)}%"), 0, 1)
        
        # CPU Limit
        settings_layout.addWidget(QLabel("💻 CPU Limit:"), 0, 2)
        settings_layout.addWidget(QLabel(f"{settings.get('cpu_limit', 100)}%"), 0, 3)
        
        # Battery Saver
        settings_layout.addWidget(QLabel("🔋 Battery Saver:"), 1, 0)
        status = "On" if settings.get('enable_battery_saver', False) else "Off"
        settings_layout.addWidget(QLabel(status), 1, 1)
        
        # Auto Terminate
        settings_layout.addWidget(QLabel("🛑 Auto Terminate:"), 1, 2)
        status = "Yes" if settings.get('auto_terminate', False) else "No"
        settings_layout.addWidget(QLabel(status), 1, 3)
        
        layout.addLayout(settings_layout)
        
        # Activate button
        self.activate_btn = AnimatedButton("✓ Activate Profile")
        self.activate_btn.clicked.connect(lambda: self.activated.emit(self.profile_id))
        layout.addWidget(self.activate_btn)
        
        # Delete button (only for custom profiles)
        if self.is_custom:
            self.delete_btn = AnimatedButton("🗑️ Delete Profile")
            self.delete_btn._color = QColor("#F44336")
            self.delete_btn._hover_color = QColor("#D32F2F")
            self.delete_btn.clicked.connect(lambda: self.delete_requested.emit(self.profile_id))
            layout.addWidget(self.delete_btn)
        
        # Active indicator
        self.active_indicator = QLabel("● ACTIVE")
        self.active_indicator.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.active_indicator.setStyleSheet("color: #00b4d8; background: transparent;")
        self.active_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.active_indicator.hide()
        layout.addWidget(self.active_indicator)
        
        self.setLayout(layout)
        self.setMinimumHeight(250)
    
    def get_profile_icon(self):
        """Get profile icon based on type"""
        icons = {
            "maximum_performance": "🚀",
            "balanced": "⚖️",
            "power_saver": "🔋",
            "ultra_power_saver": "🌙"
        }
        return icons.get(self.profile_id, "⚙️")
    
    def set_active(self, active):
        """Set active state"""
        self.is_active = active
        if active:
            self.activate_btn.hide()
            self.active_indicator.show()
            self.setStyleSheet("ModernCard { border: 2px solid #00b4d8; }")
        else:
            self.activate_btn.show()
            self.active_indicator.hide()
            self.setStyleSheet("")

class CreateProfileDialog(QDialog):
    """Dialog for creating custom profiles"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create Custom Profile")
        self.setMinimumWidth(500)
        self.setStyleSheet("""
            QDialog {
                background-color: #0b1120;
            }
            QLabel {
                color: #ffffff;
                background: transparent;
            }
            QLineEdit, QSpinBox {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 10px 14px;
                color: #ffffff;
            }
            QLineEdit:focus, QSpinBox:focus {
                border-color: #00b4d8;
            }
            QGroupBox {
                color: #00b4d8;
                font-weight: bold;
                border: 1px solid #1e293b;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 10px;
                background-color: #151e2d;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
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
        
        # Profile name
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter profile name")
        form.addRow("Profile Name:", self.name_input)
        
        # Description
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("Enter description")
        form.addRow("Description:", self.desc_input)
        
        # Brightness
        self.brightness_spin = QSpinBox()
        self.brightness_spin.setRange(10, 100)
        self.brightness_spin.setValue(70)
        self.brightness_spin.setSuffix("%")
        form.addRow("Brightness:", self.brightness_spin)
        
        # CPU Limit
        self.cpu_spin = QSpinBox()
        self.cpu_spin.setRange(30, 100)
        self.cpu_spin.setValue(80)
        self.cpu_spin.setSuffix("%")
        form.addRow("CPU Limit:", self.cpu_spin)
        
        # Low battery threshold
        self.low_battery_spin = QSpinBox()
        self.low_battery_spin.setRange(10, 50)
        self.low_battery_spin.setValue(20)
        self.low_battery_spin.setSuffix("%")
        form.addRow("Low Battery Threshold:", self.low_battery_spin)
        
        # High battery threshold
        self.high_battery_spin = QSpinBox()
        self.high_battery_spin.setRange(60, 100)
        self.high_battery_spin.setValue(80)
        self.high_battery_spin.setSuffix("%")
        form.addRow("High Battery Threshold:", self.high_battery_spin)
        
        # Auto terminate
        self.auto_terminate_toggle = ToggleSwitch()
        form.addRow("Auto Terminate Apps:", self.auto_terminate_toggle)
        
        # Battery saver
        self.battery_saver_toggle = ToggleSwitch()
        form.addRow("Enable Battery Saver:", self.battery_saver_toggle)
        
        layout.addLayout(form)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def get_profile_data(self):
        """Get profile data from inputs"""
        return {
            "name": self.name_input.text(),
            "description": self.desc_input.text(),
            "settings": {
                "brightness": self.brightness_spin.value(),
                "cpu_limit": self.cpu_spin.value(),
                "auto_terminate": self.auto_terminate_toggle.isChecked(),
                "enable_battery_saver": self.battery_saver_toggle.isChecked(),
                "low_battery_threshold": self.low_battery_spin.value(),
                "high_battery_threshold": self.high_battery_spin.value()
            }
        }

class ProfilesWidget(QWidget):
    """Power profiles management widget"""
    
    profile_activated = pyqtSignal(str)  # profile_id
    
    def __init__(self, profile_manager, parent=None):
        super().__init__(parent)
        self.profile_manager = profile_manager
        self.profile_cards = {}
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Scroll area for profiles
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background-color: transparent; }
            QScrollBar:vertical {
                border: none;
                background-color: #0b1120;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background-color: #1e293b;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #00b4d8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: none;
                border: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)
        
        scroll_widget = QWidget()
        self.profiles_layout = QGridLayout()
        self.profiles_layout.setSpacing(20)
        
        # Load profiles
        self.load_profiles()
        
        scroll_widget.setLayout(self.profiles_layout)
        scroll.setWidget(scroll_widget)
        
        main_layout.addWidget(scroll)
        self.setLayout(main_layout)
    
    def create_header(self):
        """Create header section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)
        
        # Title
        title_layout = QHBoxLayout()
        
        title = QLabel("⚙️ Power Profiles")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        # Create profile button
        create_btn = AnimatedButton("➕ Create Custom Profile")
        create_btn._color = QColor("#00b4d8")
        create_btn._hover_color = QColor("#00a0cc")
        create_btn.clicked.connect(self.create_custom_profile)
        title_layout.addWidget(create_btn)
        
        layout.addLayout(title_layout)
        
        # Description
        desc = QLabel("Select a power profile to optimize battery usage and performance")
        desc.setFont(QFont("Segoe UI", 11))
        desc.setStyleSheet("color: #94a3b8; background: transparent;")
        layout.addWidget(desc)
        
        card.setLayout(layout)
        return card
    
    def load_profiles(self):
        """Load and display all profiles"""
        profiles = self.profile_manager.get_all_profiles()
        current_profile = self.profile_manager.current_profile
        built_in = ["maximum_performance", "balanced", "power_saver", "ultra_power_saver"]
        
        row, col = 0, 0
        for profile_id, profile_data in profiles.items():
            is_custom = profile_id not in built_in
            card = ProfileCard(profile_id, profile_data, is_custom=is_custom)
            card.activated.connect(self.on_profile_activated)
            card.delete_requested.connect(self.delete_profile)
            
            if profile_id == current_profile:
                card.set_active(True)
            
            self.profile_cards[profile_id] = card
            self.profiles_layout.addWidget(card, row, col)
            
            col += 1
            if col > 1:  # 2 columns
                col = 0
                row += 1
    
    def on_profile_activated(self, profile_id):
        """Handle profile activation"""
        # Deactivate all cards
        for card_id, card in self.profile_cards.items():
            card.set_active(card_id == profile_id)
        
        # Emit signal
        self.profile_activated.emit(profile_id)
        
        # Show success message
        profile = self.profile_manager.get_profile(profile_id)
        QMessageBox.information(
            self,
            "Profile Activated",
            f"Successfully activated '{profile['name']}' profile!"
        )
    
    def create_custom_profile(self):
        """Open create profile dialog"""
        dialog = CreateProfileDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_profile_data()
            
            if not data["name"]:
                QMessageBox.warning(self, "Error", "Profile name cannot be empty!")
                return
            
            # Create profile
            profile_id = data["name"].lower().replace(" ", "_")
            self.profile_manager.create_custom_profile(
                profile_id,
                data["description"],
                data["settings"]
            )
            
            # Reload profiles
            self.clear_profiles()
            self.load_profiles()
            
            QMessageBox.information(
                self,
                "Success",
                f"Custom profile '{data['name']}' created successfully!"
            )
    
    def clear_profiles(self):
        """Clear all profile cards"""
        for i in reversed(range(self.profiles_layout.count())):
            widget = self.profiles_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        self.profile_cards.clear()
    
    def delete_profile(self, profile_id):
        """Delete a custom profile"""
        reply = QMessageBox.question(
            self, "Delete Profile",
            f"Are you sure you want to delete '{profile_id}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.profile_manager.delete_custom_profile(profile_id):
                self.clear_profiles()
                self.load_profiles()
                QMessageBox.information(self, "Success", "Profile deleted successfully!")
            else:
                QMessageBox.warning(self, "Error", "Failed to delete profile. It may be a built-in profile.")