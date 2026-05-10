import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, 
    QCheckBox, QGroupBox, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor

from ui.custom_widgets import (
    ModernCard, AnimatedButton, ModernProgressBar, LoadingSpinner,
    ToggleSwitch
)
from ui.animations import FadeAnimation, BounceAnimation

logger = logging.getLogger(__name__)

class OptimizationWidget(QWidget):
    """Modern optimization control panel"""
    
    optimize_requested = pyqtSignal(dict)
    stop_requested = pyqtSignal()
    individual_action = pyqtSignal(str)  # Action name
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_optimizing = False
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Scroll area for content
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
        scroll_layout = QVBoxLayout()
        scroll_layout.setSpacing(20)
        
        # Optimization options
        options_section = self.create_options_section()
        scroll_layout.addWidget(options_section)
        
        # Progress section
        progress_section = self.create_progress_section()
        scroll_layout.addWidget(progress_section)
        
        # Individual tools
        tools_section = self.create_tools_section()
        scroll_layout.addWidget(tools_section)
        
        # Advanced options
        advanced_section = self.create_advanced_section()
        scroll_layout.addWidget(advanced_section)
        
        scroll_layout.addStretch()
        scroll_widget.setLayout(scroll_layout)
        scroll.setWidget(scroll_widget)
        
        main_layout.addWidget(scroll)
        self.setLayout(main_layout)
    
    def create_header(self):
        """Create header section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        # Title
        title = QLabel("⚡ Battery Optimization")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        # Description
        desc = QLabel("Optimize your system for maximum battery life and performance")
        desc.setFont(QFont("Segoe UI", 10))
        desc.setStyleSheet("color: #94a3b8; background: transparent;")
        layout.addWidget(desc)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        
        self.optimize_btn = AnimatedButton("🚀 Start Full Optimization")
        self.optimize_btn.setMinimumHeight(50)
        self.optimize_btn.clicked.connect(self.start_optimization)
        btn_layout.addWidget(self.optimize_btn)
        
        self.stop_btn = AnimatedButton("🛑 Stop Optimization")
        self.stop_btn.setMinimumHeight(50)
        self.stop_btn._color = QColor("#F44336")
        self.stop_btn._hover_color = QColor("#D32F2F")
        self.stop_btn.clicked.connect(self.stop_optimization)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_btn)
        
        layout.addLayout(btn_layout)
        
        card.setLayout(layout)
        return card
    
    def create_options_section(self):
        """Create optimization options section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("🎯 Optimization Options")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Options grid
        options_grid = QGridLayout()
        options_grid.setSpacing(12)
        
        # Option 1: Terminate stopped processes
        self.opt_terminate_stopped = self.create_option_row(
            "🛑 Terminate Stopped Processes",
            "Close unresponsive and zombie processes",
            True
        )
        options_grid.addLayout(self.opt_terminate_stopped, 0, 0)
        
        # Option 2: Kill background apps
        self.opt_kill_background = self.create_option_row(
            "📱 Kill Background Apps",
            "Terminate non-essential background applications",
            False
        )
        options_grid.addLayout(self.opt_kill_background, 0, 1)
        
        # Option 3: Optimize memory
        self.opt_optimize_memory = self.create_option_row(
            "🧠 Optimize Memory",
            "Clear RAM cache and free up memory",
            True
        )
        options_grid.addLayout(self.opt_optimize_memory, 1, 0)
        
        # Option 4: Clear temp files
        self.opt_clear_temp = self.create_option_row(
            "🧹 Clear Temporary Files",
            "Delete temporary and cache files",
            True
        )
        options_grid.addLayout(self.opt_clear_temp, 1, 1)
        
        # Option 5: Reduce brightness
        self.opt_reduce_brightness = self.create_option_row(
            "🔅 Reduce Brightness",
            "Lower screen brightness to save power",
            True
        )
        options_grid.addLayout(self.opt_reduce_brightness, 2, 0)
        
        # Option 6: Battery saver mode
        self.opt_battery_saver = self.create_option_row(
            "🔋 Enable Battery Saver",
            "Activate Windows battery saver mode",
            True
        )
        options_grid.addLayout(self.opt_battery_saver, 2, 1)
        
        layout.addLayout(options_grid)
        card.setLayout(layout)
        return card
    
    def create_option_row(self, title, description, checked=False):
        """Create an option row with toggle"""
        layout = QVBoxLayout()
        layout.setSpacing(8)
        
        # Container
        container = ModernCard()
        container.setObjectName("OptionCard")
        container_layout = QHBoxLayout()
        container_layout.setContentsMargins(15, 15, 15, 15)
        
        # Text
        text_layout = QVBoxLayout()
        text_layout.setSpacing(5)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #ffffff; background: transparent;")
        text_layout.addWidget(title_label)
        
        desc_label = QLabel(description)
        desc_label.setFont(QFont("Segoe UI", 9))
        desc_label.setStyleSheet("color: #94a3b8; background: transparent;")
        desc_label.setWordWrap(True)
        text_layout.addWidget(desc_label)
        
        container_layout.addLayout(text_layout, 1)
        
        # Toggle switch
        toggle = ToggleSwitch()
        toggle.setChecked(checked)
        container_layout.addWidget(toggle)
        
        container.setLayout(container_layout)
        layout.addWidget(container)
        
        # Store toggle reference
        layout.toggle = toggle
        
        return layout
    
    def create_progress_section(self):
        """Create compact progress section"""
        card = ModernCard()
        card.setObjectName("ProgressCard")
        card.setFixedHeight(120)  # Smaller height
        
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        
        # Title with spinner
        title_layout = QHBoxLayout()
        
        title = QLabel("📊 Optimization Progress")
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title_layout.addWidget(title)
        
        title_layout.addStretch()
        
        self.spinner = LoadingSpinner(size=20)
        self.spinner.hide()
        title_layout.addWidget(self.spinner)
        
        layout.addLayout(title_layout)
        
        # Status label
        self.status_label = QLabel("Status: Idle")
        self.status_label.setFont(QFont("Segoe UI", 9))
        self.status_label.setStyleSheet("color: #94a3b8; background: transparent;")
        self.status_label.setFixedHeight(16)
        layout.addWidget(self.status_label)
        
        # Progress bar - smaller
        self.progress_bar = ModernProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(14)
        layout.addWidget(self.progress_bar)
        
        # Results area - compact
        self.results_label = QLabel("")
        self.results_label.setFont(QFont("Segoe UI", 8))
        self.results_label.setWordWrap(True)
        self.results_label.setFixedHeight(30)
        self.results_label.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.results_label.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(self.results_label)
        
        card.setLayout(layout)
        return card
    
    def create_tools_section(self):
        """Create individual tools section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("🔧 Individual Tools")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Tools grid
        tools_grid = QGridLayout()
        tools_grid.setSpacing(15)
        
        # Tool buttons
        tools = [
            ("🔅 Adjust Brightness", "brightness"),
            ("🔊 Adjust Volume", "volume"),
            ("🧠 Optimize Memory", "memory"),
            ("🧹 Clear Temp Files", "temp"),
            ("🚀 Manage Startup", "startup"),
            ("🛑 Kill Background Apps", "kill_apps"),
            ("⚙️ CPU Throttling", "cpu_throttle"),
            ("🌐 Network Optimization", "network")
        ]
        
        row, col = 0, 0
        for tool_name, action in tools:
            btn = AnimatedButton(tool_name)
            btn.clicked.connect(lambda checked, a=action: self.individual_action.emit(a))
            btn._color = QColor("#1e293b")
            btn._hover_color = QColor("#00b4d8")
            tools_grid.addWidget(btn, row, col)
            
            col += 1
            if col > 1:
                col = 0
                row += 1
        
        layout.addLayout(tools_grid)
        card.setLayout(layout)
        return card
    
    def create_advanced_section(self):
        """Create advanced options section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        # Title
        title = QLabel("⚙️ Advanced Options")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Sliders and options
        from PyQt6.QtWidgets import QSlider, QSpinBox
        
        # Brightness level
        brightness_layout = QHBoxLayout()
        brightness_layout.addWidget(QLabel("Brightness Level:"))
        self.brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self.brightness_slider.setRange(10, 100)
        self.brightness_slider.setValue(50)
        self.brightness_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.brightness_slider.setTickInterval(10)
        brightness_layout.addWidget(self.brightness_slider)
        self.brightness_value = QLabel("50%")
        self.brightness_slider.valueChanged.connect(
            lambda v: self.brightness_value.setText(f"{v}%")
        )
        brightness_layout.addWidget(self.brightness_value)
        layout.addLayout(brightness_layout)
        
        # Volume level
        volume_layout = QHBoxLayout()
        volume_layout.addWidget(QLabel("Volume Level:"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(30)
        self.volume_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.volume_slider.setTickInterval(10)
        volume_layout.addWidget(self.volume_slider)
        self.volume_value = QLabel("30%")
        self.volume_slider.valueChanged.connect(
            lambda v: self.volume_value.setText(f"{v}%")
        )
        volume_layout.addWidget(self.volume_value)
        layout.addLayout(volume_layout)
        
        # Memory threshold
        memory_layout = QHBoxLayout()
        memory_layout.addWidget(QLabel("Memory Threshold:"))
        self.memory_spin = QSpinBox()
        self.memory_spin.setRange(100, 1000)
        self.memory_spin.setValue(300)
        self.memory_spin.setSuffix(" MB")
        memory_layout.addWidget(self.memory_spin)
        memory_layout.addStretch()
        layout.addLayout(memory_layout)
        
        card.setLayout(layout)
        return card
    
    def start_optimization(self):
        """Start optimization process"""
        options = {
            "terminate_stopped": self.opt_terminate_stopped.toggle.isChecked(),
            "kill_background": self.opt_kill_background.toggle.isChecked(),
            "optimize_memory": self.opt_optimize_memory.toggle.isChecked(),
            "clear_temp": self.opt_clear_temp.toggle.isChecked(),
            "reduce_brightness": self.opt_reduce_brightness.toggle.isChecked(),
            "enable_battery_saver": self.opt_battery_saver.toggle.isChecked(),
            "brightness_level": self.brightness_slider.value(),
            "volume_level": self.volume_slider.value(),
            "memory_threshold": self.memory_spin.value()
        }
        
        self.is_optimizing = True
        self.optimize_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.spinner.start()
        self.results_label.setText("")  # Clear instead of hide
        self.progress_bar.setValue(0)
        
        self.optimize_requested.emit(options)
    
    def stop_optimization(self):
        """Stop optimization process"""
        self.stop_requested.emit()
    
    def on_optimization_started(self):
        """Handle optimization started"""
        self.status_label.setText("Status: Running optimization...")
        self.status_label.setStyleSheet("color: #00b4d8; background: transparent;")
    
    def on_optimization_progress(self, message, progress):
        """Handle optimization progress"""
        self.status_label.setText(f"Status: {message}")
        self.progress_bar.setValue(progress)
        
        # Color based on progress
        if progress < 50:
            self.progress_bar.setColor("#FF9800")
        elif progress < 100:
            self.progress_bar.setColor("#00b4d8")
        else:
            self.progress_bar.setColor("#00b4d8")
    
    def on_optimization_complete(self, results):
        """Handle optimization complete"""
        self.is_optimizing = False
        self.optimize_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.spinner.stop()
        
        self.status_label.setText("Status: Optimization Complete ✓")
        self.status_label.setStyleSheet("color: #00b4d8; background: transparent;")
        self.progress_bar.setValue(100)
        self.progress_bar.setColor("#00b4d8")
        
        # Show results
        results_text = f"""
        <b>Optimization Results:</b><br>
        • Processes terminated: {results.get('processes_terminated', 0)}<br>
        • Memory freed: {results.get('memory_freed', 0):.2f} MB<br>
        • Temp files deleted: {results.get('temp_files_deleted', 0)}<br>
        • Space freed: {results.get('space_freed_mb', 0):.2f} MB
        """
        
        if results.get('errors'):
            results_text += f"<br>• Errors: {len(results['errors'])}"
        
        self.results_label.setText(results_text)
        # No need to show() - already visible with fixed height
        
        # Bounce animation on optimize button
        BounceAnimation.bounce(self.optimize_btn)
        
        # Reset after delay
        QTimer.singleShot(5000, self.reset_progress)
    
    def reset_progress(self):
        """Reset progress UI"""
        self.progress_bar.setValue(0)
        self.status_label.setText("Status: Idle")
        self.status_label.setStyleSheet("color: #94a3b8; background: transparent;")
        FadeAnimation.fadeOut(self.results_label, on_finished=self.results_label.hide)