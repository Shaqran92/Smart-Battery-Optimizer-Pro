import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QColor
import psutil

from ui.custom_widgets import (
    ModernCard, StatCard, CircularProgress, AnimatedButton, 
    ModernProgressBar, GlassCard
)
from ui.animations import FadeAnimation
from utils.thread_pool import thread_pool

# GPU monitoring
try:
    import GPUtil
    GPU_AVAILABLE = True
except Exception:
    GPU_AVAILABLE = False

logger = logging.getLogger(__name__)

class DashboardWidget(QWidget):
    """Modern dashboard widget with glassmorphism design"""
    
    optimize_clicked = pyqtSignal()
    system_monitor_clicked = pyqtSignal()
    settings_clicked = pyqtSignal()
    report_clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.metrics = {}
        self.hardware_pending = False
        self.gpu_name = None
        self.hardware_timer = QTimer(self)
        self.hardware_timer.timeout.connect(self.refresh_hardware)

        self._last_net_io = None
        self._last_net_time = None
        self.init_ui()
        self.start_updates()
    
    def init_ui(self):
        """Initialize the dashboard UI"""
        # Create scroll area with improved styling
        from PyQt6.QtWidgets import QScrollArea
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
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
        
        # Content widget
        content_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(18)
        
        # Battery Status Section
        battery_section = self.create_battery_section()
        main_layout.addWidget(battery_section)
        
        # Quick Stats Grid
        stats_grid = self.create_stats_grid()
        main_layout.addLayout(stats_grid)
        
        # Quick Actions
        actions = self.create_quick_actions()
        main_layout.addWidget(actions)
        
        # AI Score Badge + Smart Tip
        ai_section = self.create_ai_section()
        main_layout.addWidget(ai_section)
        
        main_layout.addStretch()
        content_widget.setLayout(main_layout)
        scroll.setWidget(content_widget)
        
        # Main layout with scroll
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)
        self.setLayout(outer_layout)
    
    def create_battery_section(self):
        """Create battery status section with improved alignment"""
        card = ModernCard()
        card.setObjectName("BatteryCard")
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(40)
        
        # Left: Circular progress
        self.battery_circle = CircularProgress()
        self.battery_circle.setFixedSize(180, 180)
        layout.addWidget(self.battery_circle)
        
        # Right: Battery info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(12)
        
        # Header row: Icon + Status + Percentage
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)
        
        # Icon container (left aligned)
        
        # Status info (title on top, status below)
        status_info = QVBoxLayout()
        status_info.setSpacing(2)
        
        self.battery_status = QLabel("Battery Status")
        self.battery_status.setFont(QFont("Segoe UI", 11))
        self.battery_status.setStyleSheet("color: #94a3b8; font-weight: 500; background: transparent;")
        status_info.addWidget(self.battery_status)
        
        self.charging_status = QLabel("Checking...")
        self.charging_status.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        self.charging_status.setStyleSheet("color: #00b4d8; background: transparent;")
        status_info.addWidget(self.charging_status)
        
        header_layout.addLayout(status_info)
        header_layout.addStretch()
        info_layout.addLayout(header_layout)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("background-color: #1e293b;")
        separator.setFixedHeight(1)
        info_layout.addWidget(separator)
        
        # Info rows with consistent icon alignment
        def create_info_row(label_text):
            row = QHBoxLayout()
            row.setSpacing(12)
            
            
            label = QLabel(label_text)
            label.setFont(QFont("Segoe UI", 11))
            label.setStyleSheet("color: #ffffff; background: transparent;")
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(label)
            
            row.addStretch()
            return row, label
        
        # Time remaining row
        time_row, self.time_remaining = create_info_row("Estimated: Calculating...")
        info_layout.addLayout(time_row)
        
        # Health row
        health_row, self.battery_health_label = create_info_row("Health unavailable")
        info_layout.addLayout(health_row)
        
        # Recommendation card
        self.recommendation_card = ModernCard()
        self.recommendation_card.setObjectName("RecommendationCard")
        rec_layout = QHBoxLayout()
        rec_layout.setContentsMargins(15, 12, 15, 12)
        rec_layout.setSpacing(12)
        
        
        rec_content = QVBoxLayout()
        rec_content.setSpacing(2)
        
        rec_title = QLabel("Recommendation")
        rec_title.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        rec_title.setStyleSheet("color: #00b4d8; background: transparent;")
        rec_content.addWidget(rec_title)
        
        self.recommendation_text = QLabel("Analyzing battery status...")
        self.recommendation_text.setFont(QFont("Segoe UI", 10))
        self.recommendation_text.setStyleSheet("color: #94a3b8; background: transparent;")
        self.recommendation_text.setWordWrap(True)
        rec_content.addWidget(self.recommendation_text)
        
        rec_layout.addLayout(rec_content, 1)
        self.recommendation_card.setLayout(rec_layout)
        self.recommendation_card.setStyleSheet("""
            ModernCard {
                background-color: rgba(0, 200, 255, 0.08);
                border-radius: 10px;
                border: 1px solid rgba(0, 200, 255, 0.2);
            }
        """)
        info_layout.addWidget(self.recommendation_card)
        
        info_layout.addStretch()
        layout.addLayout(info_layout, 1)
        
        card.setLayout(layout)
        return card
    
    def create_stats_grid(self):
        """Create system stats grid"""
        grid = QGridLayout()
        grid.setSpacing(15)
        
        # CPU Card
        self.cpu_card = StatCard("", "CPU Usage", "0", "%")
        grid.addWidget(self.cpu_card, 0, 0)
        
        # RAM Card
        self.ram_card = StatCard("", "RAM Usage", "0", "%")
        grid.addWidget(self.ram_card, 0, 1)
        
        # Disk Card
        self.disk_card = StatCard("", "Disk Usage", "0", "%")
        grid.addWidget(self.disk_card, 0, 2)
        
        # Processes Card
        self.processes_card = StatCard("", "Active Processes", "0", "running")
        grid.addWidget(self.processes_card, 0, 3)
        
        # Temperature Card (if available)
        self.temp_card = StatCard("", "CPU Temp", "N/A", "")
        grid.addWidget(self.temp_card, 1, 0)
        
        # Network Card
        self.network_card = StatCard("", "Network", "0", "MB/s")
        grid.addWidget(self.network_card, 1, 1)
        
        # Uptime Card
        self.uptime_card = StatCard("", "Uptime", "0", "hours")
        grid.addWidget(self.uptime_card, 1, 2)
        
        # Power Plan Card
        self.power_card = StatCard("", "Windows plan", "Reading…", "")
        grid.addWidget(self.power_card, 1, 3)
        
        # GPU Card (row 2)
        self.gpu_card = StatCard("", "GPU", "N/A", "")
        grid.addWidget(self.gpu_card, 2, 0)
        
        # GPU Memory Card
        self.gpu_mem_card = StatCard("", "GPU Memory", "N/A", "")
        grid.addWidget(self.gpu_mem_card, 2, 1)
        
        # GPU Temp Card
        self.gpu_temp_card = StatCard("", "GPU Temp", "N/A", "")
        grid.addWidget(self.gpu_temp_card, 2, 2)
        
        return grid
    
    def create_quick_actions(self):
        """Create quick actions section"""
        card = ModernCard()
        card.setObjectName("QuickActionsCard")
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        
        # Title
        title = QLabel("Quick Actions")
        title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8; background: transparent;")
        layout.addWidget(title)
        
        # Buttons grid
        buttons_layout = QGridLayout()
        buttons_layout.setSpacing(12)
        
        # Optimize button
        self.optimize_btn = AnimatedButton("Optimize Now")
        self.optimize_btn.clicked.connect(self.optimize_clicked.emit)
        self.optimize_btn._color = QColor("#1976D2")
        self.optimize_btn._hover_color = QColor("#1565C0")
        buttons_layout.addWidget(self.optimize_btn, 0, 0)
        
        # System Monitor button
        self.monitor_btn = AnimatedButton("System Monitor")
        self.monitor_btn.clicked.connect(self.system_monitor_clicked.emit)
        self.monitor_btn._color = QColor("#7B1FA2")
        self.monitor_btn._hover_color = QColor("#6A1B9A")
        buttons_layout.addWidget(self.monitor_btn, 0, 1)
        
        # Battery Report button
        self.report_btn = AnimatedButton("Battery Report")
        self.report_btn.clicked.connect(self.report_clicked.emit)
        self.report_btn._color = QColor("#F57C00")
        self.report_btn._hover_color = QColor("#E65100")
        buttons_layout.addWidget(self.report_btn, 1, 0)
        
        # Settings button
        self.settings_btn = AnimatedButton("Settings")
        self.settings_btn.clicked.connect(self.settings_clicked.emit)
        self.settings_btn._color = QColor("#0097A7")
        self.settings_btn._hover_color = QColor("#00838F")
        buttons_layout.addWidget(self.settings_btn, 1, 1)
        
        layout.addLayout(buttons_layout)
        card.setLayout(layout)
        return card
    
    def create_ai_section(self):
        """Create AI score badge and smart tip section"""
        card = ModernCard()
        card.setObjectName("AIBadgeCard")
        layout = QHBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(20)
        
        # AI Score Badge
        badge_frame = QFrame()
        badge_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(0, 200, 255, 0.15), stop:1 rgba(156, 39, 176, 0.15));
                border: 1px solid rgba(0, 200, 255, 0.3);
                border-radius: 16px;
            }
        """)
        badge_layout = QVBoxLayout(badge_frame)
        badge_layout.setContentsMargins(20, 12, 20, 12)
        badge_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        badge_title = QLabel("AI Score")
        badge_title.setFont(QFont("Segoe UI", 9))
        badge_title.setStyleSheet("color: #94a3b8; background: transparent;")
        badge_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_layout.addWidget(badge_title)
        
        self.ai_grade_label = QLabel("--")
        self.ai_grade_label.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        self.ai_grade_label.setStyleSheet("color: #00b4d8; background: transparent;")
        self.ai_grade_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_layout.addWidget(self.ai_grade_label)
        
        self.ai_score_label = QLabel("Loading...")
        self.ai_score_label.setFont(QFont("Segoe UI", 9))
        self.ai_score_label.setStyleSheet("color: #94a3b8; background: transparent;")
        self.ai_score_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_layout.addWidget(self.ai_score_label)
        
        badge_frame.setFixedWidth(140)
        layout.addWidget(badge_frame)
        
        # Smart Tip
        tip_frame = QVBoxLayout()
        tip_title = QLabel("Smart Tip")
        tip_title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        tip_title.setStyleSheet("color: #00b4d8; background: transparent;")
        tip_frame.addWidget(tip_title)
        
        self.smart_tip_label = QLabel("Loading AI recommendations...")
        self.smart_tip_label.setFont(QFont("Segoe UI", 11))
        self.smart_tip_label.setStyleSheet("""
            color: #b0bec5; background: rgba(0, 200, 255, 0.05);
            padding: 12px; border-radius: 8px;
        """)
        self.smart_tip_label.setWordWrap(True)
        tip_frame.addWidget(self.smart_tip_label)
        
        # ML Predicted remaining time
        self.ml_time_label = QLabel("")
        self.ml_time_label.setFont(QFont("Segoe UI", 10))
        self.ml_time_label.setStyleSheet("color: #4CAF50; background: transparent;")
        tip_frame.addWidget(self.ml_time_label)
        
        layout.addLayout(tip_frame, 1)
        card.setLayout(layout)
        return card
    
    def update_ai_badge(self, grade, score):
        """Update AI score badge on dashboard"""
        if hasattr(self, 'ai_grade_label'):
            self.ai_grade_label.setText(grade)
            self.ai_score_label.setText(f"{score}%")
            
            grade_colors = {
                "A+": "#00C853", "A": "#4CAF50", "A-": "#7CB342",
                "B+": "#8BC34A", "B": "#9CCC65", "B-": "#C0CA33",
                "C+": "#FFEB3B", "C": "#FFC107", "C-": "#FFB300",
                "D": "#FF9800", "F": "#F44336"
            }
            color = grade_colors.get(grade, "#00b4d8")
            self.ai_grade_label.setStyleSheet(f"color: {color}; background: transparent;")
    
    def update_smart_tip(self, tip):
        """Update smart tip text"""
        if hasattr(self, 'smart_tip_label'):
            self.smart_tip_label.setText(tip)
    
    def update_ml_time(self, time_str):
        """Update ML predicted remaining time"""
        if hasattr(self, 'ml_time_label'):
            self.ml_time_label.setText(f"ML Predicted: {time_str}")
    
    def start_updates(self):
        """Start periodic updates"""
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_dashboard)
        self.update_timer.start(2000)  # Update every 2 seconds for smooth performance
        
        # Initial update
        self.update_dashboard()
    
    def update_dashboard(self):
        """Update dashboard data"""
        try:
            # Battery
            from types import SimpleNamespace
            battery = SimpleNamespace(**self.metrics) if self.metrics else None
            if battery:
                percent = battery.percent
                is_charging = battery.power_plugged
                
                self.battery_circle.setValue(percent)
                
                if is_charging:
                    self.charging_status.setText(f"Plugged in ({percent}%)")
                    self.battery_circle.color = QColor("#4CAF50")
                else:
                    self.charging_status.setText(f"On Battery ({percent}%)")
                    if percent > 50:
                        self.battery_circle.color = QColor("#00b4d8")  # Intel cyan
                    elif percent > 20:
                        self.battery_circle.color = QColor("#FF9800")
                    else:
                        self.battery_circle.color = QColor("#F44336")
                
                
                # Time estimate
                if not is_charging and battery.secsleft and battery.secsleft not in [psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN]:
                    hours, remainder = divmod(battery.secsleft, 3600)
                    minutes, _ = divmod(remainder, 60)
                    self.time_remaining.setText(f"Estimated: {int(hours)}h {int(minutes)}m remaining")
                else:
                    if is_charging:
                        self.time_remaining.setText("AC connected · runtime estimate paused")
                    else:
                        self.time_remaining.setText("Estimated: Calculating...")
                
                health = self.metrics.get("health_percent")
                self.battery_health_label.setText(f"Health: {health}%" if health is not None else "Health unavailable")

                # Smart recommendation
                if is_charging and percent >= 80:
                    self.recommendation_text.setText("On AC power. Review charge reminders in Settings.")
                elif not is_charging and percent <= 10:
                    self.recommendation_text.setText("Critical battery. Connect a charger soon.")
                elif not is_charging and percent <= 20:
                    self.recommendation_text.setText("Low battery. Save your work and consider Power Saver.")
                elif not is_charging and percent > 50:
                    self.recommendation_text.setText("Battery level healthy. Optimal for normal use.")
                elif is_charging:
                    self.recommendation_text.setText("On AC power. Review charge reminders in Settings.")
                else:
                    self.recommendation_text.setText("Consider reducing brightness to extend battery life.")
            
            else:
                self.battery_health_label.setText("Health unavailable")
                self.charging_status.setText("Battery unavailable")
                self.time_remaining.clear()
                self.recommendation_text.setText("Check the battery connection and press F5 to retry.")
            self.battery_circle.setVisible(battery is not None)
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0)
            self.cpu_card.setValue(f"{cpu_percent:.1f}", "%")
            
            # RAM
            ram = psutil.virtual_memory()
            self.ram_card.setValue(f"{ram.percent:.1f}", "%")
            
            # Disk
            disk = psutil.disk_usage('/')
            self.disk_card.setValue(f"{disk.percent:.1f}", "% · Low space" if disk.percent >= 90 else "%")
            self.disk_card.title_label.setText("Storage · review Settings" if disk.percent >= 90 else "Disk usage")
            self.disk_card.setToolTip(f"{disk.free / 2**30:.1f} GiB free. Review Windows Settings → System → Storage.")
            
            # Processes
            process_count = len(psutil.pids())
            self.processes_card.setValue(process_count, "running")
            
            # Network - Calculate current speed
            import time
            net_io = psutil.net_io_counters()
            current_time = time.monotonic()
            
            if self._last_net_io is not None and self._last_net_time is not None:
                time_delta = current_time - self._last_net_time
                if time_delta > 0:
                    bytes_delta = (net_io.bytes_sent + net_io.bytes_recv) - \
                                  (self._last_net_io.bytes_sent + self._last_net_io.bytes_recv)
                    speed_kbps = (bytes_delta / time_delta) / 1024  # KB/s
                    
                    if bytes_delta < 0:
                        self.network_card.setValue("--", "Counter reset")
                    elif speed_kbps >= 1024:
                        self.network_card.setValue(f"{speed_kbps/1024:.1f}", "MB/s")
                    else:
                        self.network_card.setValue(f"{speed_kbps:.0f}", "KB/s")
            else:
                self.network_card.setValue("0", "KB/s")
            
            self._last_net_io = net_io
            self._last_net_time = current_time
            
            # Uptime
            boot_time = psutil.boot_time()
            from datetime import datetime
            uptime = datetime.now().timestamp() - boot_time
            uptime_hours = uptime / 3600
            self.uptime_card.setValue(f"{uptime_hours:.1f}", "hours")
            
            # GPU monitoring
            if GPU_AVAILABLE:
                try:
                    gpus = getattr(self, "gpu_sample", [])
                    if gpus:
                        gpu = gpus[0]  # Primary GPU
                        # GPU Usage
                        self.gpu_card.setValue(f"{gpu.load * 100:.0f}", f"% - {gpu.name[:20]}")
                        # GPU Memory
                        mem_used = gpu.memoryUsed
                        mem_total = gpu.memoryTotal
                        self.gpu_mem_card.setValue(f"{mem_used:.0f}", f"/{mem_total:.0f} MB")
                        # GPU Temp
                        if gpu.temperature:
                            self.gpu_temp_card.setValue(f"{gpu.temperature:.0f}", "°C")
                        else:
                            self.gpu_temp_card.setValue("N/A", "")
                    else:
                        self.gpu_card.setValue("N/A", "Unavailable")
                        self.gpu_mem_card.setValue("N/A", "")
                        self.gpu_temp_card.setValue("N/A", "")
                except Exception as e:
                    logger.debug(f"GPU monitoring error: {e}")
                    self.gpu_card.setValue("N/A", "")
        except Exception as e:
            logger.error(f"Failed to update dashboard: {e}")
    
    def refresh_hardware(self):
        if not self.isVisible() or self.hardware_pending:
            return
        self.hardware_pending = True
        thread_pool.run_async(self.read_hardware, on_result=self.show_hardware,
                              on_complete=lambda: setattr(self, "hardware_pending", False))

    def read_hardware(self):
        import subprocess
        def query(args):
            try:
                return subprocess.run(args, capture_output=True, check=True, text=True, timeout=5,
                                      creationflags=0x08000000).stdout.strip()
            except (OSError, subprocess.SubprocessError, ValueError):
                return ""
        scheme = query(["powercfg", "/getactivescheme"])
        gpu = self.gpu_name
        if not GPU_AVAILABLE and gpu is None:
            gpu = query(["wmic", "path", "win32_videocontroller", "get", "Name"]).splitlines()
            gpu = next((line.strip() for line in gpu[1:] if line.strip()), "N/A")
        gpu_sample = []
        if GPU_AVAILABLE:
            try:
                gpu_sample = GPUtil.getGPUs()
            except Exception:
                logger.exception("GPU readings unavailable")
        return scheme, gpu, self.window_health.get_cpu_temperature(), gpu_sample

    def show_hardware(self, result):
        scheme, self.gpu_name, temperature, self.gpu_sample = result
        import time
        self.observed_plan = (scheme.split("(")[-1].rstrip(")") or None, time.monotonic())
        self.power_card.setValue(scheme.split("(")[-1].rstrip(")") or "N/A", "")
        self.temp_card.setValue(f"{temperature:.1f}" if temperature is not None else "N/A",
                                "°C" if temperature is not None else "")
        self.gpu_card.setVisible(bool(self.gpu_sample or (self.gpu_name and self.gpu_name != "N/A")))
        self.gpu_mem_card.setVisible(bool(self.gpu_sample))
        self.gpu_temp_card.setVisible(bool(self.gpu_sample))
        if not self.gpu_sample:
            self.gpu_card.setValue((self.gpu_name or "")[:22], "")
            self.gpu_mem_card.setValue("N/A", "")
            self.gpu_temp_card.setValue("N/A", "")

    def update_battery_recommendation(self, recommendation):
        """Update battery recommendation"""
        self.recommendation_text.setText(recommendation)