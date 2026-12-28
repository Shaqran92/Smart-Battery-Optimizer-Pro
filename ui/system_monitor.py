import logging
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, 
    QTableWidgetItem, QTabWidget, QPushButton, QMessageBox, QLineEdit,
    QComboBox, QHeaderView, QSplitter, QFrame
)
from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
import psutil

try:
    import GPUtil
    GPU_AVAILABLE = True
except Exception:
    GPU_AVAILABLE = False

from process_manager import ProcessManager
from charts.system_charts import SystemResourceChart
from ui.custom_widgets import ModernCard, StatCard, AnimatedButton, LoadingSpinner

logger = logging.getLogger(__name__)

class NumericItem(QTableWidgetItem):
    def __lt__(self, other):
        return self.data(Qt.ItemDataRole.UserRole) < other.data(Qt.ItemDataRole.UserRole)


class SystemMonitorUI(QMainWindow):
    """Enhanced system monitor with modern UI"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Advanced System Monitor")
        area = self.screen().availableGeometry()
        self.resize(min(area.width(), 1400), min(area.height() - 40, 900))
        
        self.process_manager = ProcessManager()
        self.process_manager.process_terminated.connect(self.on_process_terminated)
        self.process_manager.error_occurred.connect(self.on_error)
        
        # Network speed tracking
        self._last_net_io = None
        self._last_net_time = None
        
        self.init_ui()
        self.start_monitoring()
        self.apply_styles()
    
    def init_ui(self):
        """Initialize the UI"""
        from PyQt6.QtWidgets import QScrollArea
        
        # Create scroll area as central widget
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea { border: none; background-color: #0b1120; }
            QScrollBar:vertical {
                border: none;
                background: #151e2d;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #00b4d8;
                min-height: 20px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: #00a0cc;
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
        self.setCentralWidget(scroll)
        
        # Content widget
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # Header
        header = self.create_header()
        main_layout.addWidget(header)
        
        # Create splitter for resizable sections
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Resource overview
        resources = self.create_resource_overview()
        splitter.addWidget(resources)
        
        # Charts
        charts = self.create_charts_section()
        splitter.addWidget(charts)
        
        # Process tables
        processes = self.create_process_section()
        splitter.addWidget(processes)
        
        # Set initial sizes
        splitter.setSizes([200, 300, 400])
        
        main_layout.addWidget(splitter)
        central_widget.setLayout(main_layout)
        scroll.setWidget(central_widget)
        
        # Status bar
        self.statusBar().showMessage("Ready")
    
    def create_header(self):
        """Create header section"""
        card = ModernCard()
        layout = QHBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        
        # Title
        title = QLabel("System Monitor")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setStyleSheet("color: #00b4d8;")
        layout.addWidget(title)
        
        layout.addStretch()
        
        # Refresh button
        refresh_btn = AnimatedButton("Refresh")
        refresh_btn.clicked.connect(self.force_refresh)
        refresh_btn.setFixedSize(120, 40)
        layout.addWidget(refresh_btn)
        
        # Export button
        export_btn = AnimatedButton("Export")
        export_btn._color = QColor("#FF9800")
        export_btn._hover_color = QColor("#F57C00")
        export_btn.clicked.connect(self.export_processes)
        export_btn.setFixedSize(120, 40)
        layout.addWidget(export_btn)
        
        card.setLayout(layout)
        return card
    
    def create_resource_overview(self):
        """Create resource overview section"""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        # Title
        title = QLabel("System Resources")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #ffffff;")
        layout.addWidget(title)
        
        # Stats grid
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(15)
        
        # CPU
        self.cpu_card = StatCard("", "CPU Usage", "0", "%")
        self.cpu_card.setMinimumHeight(140)
        stats_grid.addWidget(self.cpu_card)
        
        # RAM
        self.ram_card = StatCard("", "RAM Usage", "0", "%")
        self.ram_card.setMinimumHeight(140)
        stats_grid.addWidget(self.ram_card)
        
        # Disk
        self.disk_card = StatCard("", "Disk Usage", "0", "%")
        self.disk_card.setMinimumHeight(140)
        stats_grid.addWidget(self.disk_card)
        
        # GPU
        if GPU_AVAILABLE:
            self.gpu_card = StatCard("", "GPU Usage", "0", "%")
            self.gpu_card.setMinimumHeight(140)
            stats_grid.addWidget(self.gpu_card)
        
        # Network
        self.network_card = StatCard("", "Network", "0", "MB/s")
        self.network_card.setMinimumHeight(140)
        stats_grid.addWidget(self.network_card)
        
        layout.addLayout(stats_grid)
        widget.setLayout(layout)
        return widget
    
    def create_charts_section(self):
        """Create charts section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 25, 25, 25)
        
        # Title
        title = QLabel("Real-Time Performance")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet("color: #ffffff;")
        layout.addWidget(title)
        
        # Chart
        self.resource_chart = SystemResourceChart()
        layout.addWidget(self.resource_chart)
        
        card.setLayout(layout)
        return card
    
    def create_process_section(self):
        """Create process management section"""
        card = ModernCard()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(15)
        
        # Controls
        controls = self.create_process_controls()
        layout.addWidget(controls)
        
        # Tab widget for process categories
        self.tab_widget = QTabWidget()
        self.tab_widget.setDocumentMode(True)
        self.tab_widget.setMinimumHeight(350)
        
        # Create tables
        self.user_table = self.create_process_table()
        self.background_table = self.create_process_table()
        self.system_table = self.create_process_table()
        self.all_table = self.create_process_table()
        
        self.tab_widget.addTab(self.user_table, "User Processes")
        self.tab_widget.addTab(self.background_table, "Background")
        self.tab_widget.addTab(self.system_table, "System")
        self.tab_widget.addTab(self.all_table, "All Processes")
        
        layout.addWidget(self.tab_widget, 1)  # Give it stretch factor
        
        # Action buttons
        actions = self.create_action_buttons()
        layout.addWidget(actions)
        
        card.setLayout(layout)
        return card
    
    def create_process_controls(self):
        """Create process control panel"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        # Search
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search processes...")
        self.search_box.textChanged.connect(self.filter_processes)
        self.search_box.setMinimumHeight(35)
        layout.addWidget(self.search_box, 2)
        
        # Sort
        layout.addWidget(QLabel("Sort by:"))
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Name", "CPU %", "Memory", "Status"])
        self.sort_combo.currentTextChanged.connect(self.sort_processes)
        self.sort_combo.setMinimumHeight(35)
        layout.addWidget(self.sort_combo, 1)
        
        widget.setLayout(layout)
        return widget
    
    def create_process_table(self):
        """Create a process table widget"""
        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels([
            "PID", "Name", "CPU %", "Memory (MB)", "Status", "User"
        ])
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(True)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        
        # Set column widths
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        
        table.setColumnWidth(0, 80)
        table.setColumnWidth(2, 100)
        table.setColumnWidth(3, 120)
        table.setColumnWidth(4, 100)
        table.setColumnWidth(5, 150)
        
        # Style - Intel Dark Theme
        table.setStyleSheet("""
            QTableWidget {
                background-color: #151e2d;
                border: none;
                border-radius: 8px;
                color: #ffffff;
                gridline-color: #1e293b;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #1e293b;
            }
            QTableWidget::item:selected {
                background-color: #00b4d8;
                color: #0b1120;
            }
            QTableWidget::item:alternate {
                background-color: #1a2332;
            }
            QHeaderView::section {
                background-color: #0b1120;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #00b4d8;
                font-weight: bold;
                color: #00b4d8;
            }
        """)
        
        # Double-click for details
        table.doubleClicked.connect(self.show_process_details)
        
        return table
    
    def create_action_buttons(self):
        """Create action buttons"""
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        # Terminate button
        terminate_btn = AnimatedButton("Terminate Process")
        terminate_btn._color = QColor("#F44336")
        terminate_btn._hover_color = QColor("#D32F2F")
        terminate_btn.clicked.connect(self.terminate_selected_process)
        layout.addWidget(terminate_btn)
        
        # Details button
        details_btn = AnimatedButton("Process Details")
        details_btn._color = QColor("#2196F3")
        details_btn._hover_color = QColor("#1976D2")
        details_btn.clicked.connect(self.show_process_details)
        layout.addWidget(details_btn)
        
        layout.addStretch()
        
        # Process count
        self.process_count_label = QLabel("Processes: 0")
        self.process_count_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        layout.addWidget(self.process_count_label)
        
        widget.setLayout(layout)
        return widget
    
    def start_monitoring(self):
        """Start monitoring timers"""
        # Update resources every 2 seconds (optimized for performance)
        self.resource_timer = QTimer()
        self.resource_timer.timeout.connect(self.update_resources)
        self.resource_timer.start(2000)
        
        # Update processes every 3 seconds (less frequent for performance)
        self.process_timer = QTimer()
        self.process_timer.timeout.connect(self.update_process_tables)
        self.process_timer.start(3000)
        
        # Initial update
        self.update_resources()
        self.update_process_tables()
    
    def update_resources(self):
        """Update system resource displays"""
        try:
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0)
            self.cpu_card.setValue(f"{cpu_percent:.1f}", "%")
            
            # RAM
            ram = psutil.virtual_memory()
            self.ram_card.setValue(f"{ram.percent:.1f}", "%")
            
            # Disk
            disk = psutil.disk_usage('/')
            self.disk_card.setValue(f"{disk.percent:.1f}", "%")
            
            # GPU
            if GPU_AVAILABLE:
                try:
                    gpus = GPUtil.getGPUs()
                    if gpus:
                        gpu = gpus[0]
                        self.gpu_card.setValue(f"{gpu.load * 100:.1f}", "%")
                except:
                    pass
            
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
            
        except Exception as e:
            logger.error(f"Failed to update resources: {e}")
    
    def update_process_tables(self):
        if getattr(self, "pending", False):
            return
        from utils.thread_pool import thread_pool
        self.pending = True
        self.statusBar().showMessage("Sampling processes…")
        def collect():
            from cpu_sampling import shared_sample
            total, readings = shared_sample(include_inactive=True)
            shares = {(row["pid"], row["created"]): row["cpu_percent"] for row in readings}
            return total, self.process_manager.get_all_processes(force_refresh=True, shares=shares)
        thread_pool.run_async(collect,
                              on_result=self.show_sample, on_complete=lambda: setattr(self, "pending", False))

    def show_sample(self, result):
        total, processes = result
        self.cpu_card.setValue(f"{total:.1f}", "%")
        self.show_processes(processes)

    def show_processes(self, processes):
        try:
            from datetime import datetime
            self.statusBar().showMessage(f"Process sample · {datetime.now():%H:%M:%S} · Windows")
            # Update each table
            self.populate_table(self.user_table, processes["user"])
            self.populate_table(self.background_table, processes["background"])
            self.populate_table(self.system_table, processes["system"])
            
            # All processes
            all_processes = processes["user"] + processes["background"] + processes["system"]
            self.populate_table(self.all_table, all_processes)
            
            # Update count
            count = sum(self.search_box.text().casefold() in p["name"].casefold() for p in all_processes)
            self.process_count_label.setText(f"{count} processes · CPU % of machine" if count else "No matching processes")
            
        except Exception as e:
            logger.error(f"Failed to update process tables: {e}")
    
    def populate_table(self, table, processes):
        """Populate table with process data"""
        # Filter
        filter_text = self.search_box.text()
        if filter_text:
            processes = [p for p in processes if filter_text.lower() in p["name"].lower()]
        
        # Disable sorting temporarily
        table.setSortingEnabled(False)
        table.setRowCount(0)
        
        for process in processes:
            row = table.rowCount()
            table.insertRow(row)
            
            # PID
            pid_item = NumericItem(str(process["pid"]))
            pid_item.setData(Qt.ItemDataRole.UserRole, process["pid"])
            pid_item.setData(Qt.ItemDataRole.UserRole + 1, process.get("created"))
            table.setItem(row, 0, pid_item)
            
            # Name
            table.setItem(row, 1, QTableWidgetItem(process["name"]))
            
            # CPU %
            cpu_item = NumericItem(f"{process['cpu_percent']:.2f}")
            cpu_item.setData(Qt.ItemDataRole.UserRole, process['cpu_percent'])
            table.setItem(row, 2, cpu_item)
            
            # Memory
            mem_item = NumericItem(f"{process['memory_mb']:.2f}")
            mem_item.setData(Qt.ItemDataRole.UserRole, process['memory_mb'])
            table.setItem(row, 3, mem_item)
            
            # Status
            status_item = QTableWidgetItem(process["status"])
            # Color code
            if process["status"] == "running":
                status_item.setForeground(QColor("#4CAF50"))
            elif process["status"] in ["sleeping", "idle"]:
                status_item.setForeground(QColor("#FF9800"))
            else:
                status_item.setForeground(QColor("#F44336"))
            table.setItem(row, 4, status_item)
            
            # User
            table.setItem(row, 5, QTableWidgetItem(process.get("username", "N/A")))
        
        # Re-enable sorting
        table.setSortingEnabled(True)
    
    def filter_processes(self):
        """Filter processes"""
        self.update_process_tables()
    
    def sort_processes(self):
        """Sort processes"""
        sort_by = self.sort_combo.currentText()
        column = {"Name": 1, "CPU %": 2, "Memory": 3, "Status": 4}.get(sort_by, 1)
        
        current_table = self.tab_widget.currentWidget()
        if isinstance(current_table, QTableWidget):
            current_table.sortItems(column, Qt.SortOrder.DescendingOrder if column > 1 else Qt.SortOrder.AscendingOrder)
    
    def force_refresh(self):
        """Force refresh"""
        self.update_resources()
        self.update_process_tables()
        self.statusBar().showMessage("Refreshing processes…", 2000)
    
    def get_selected_pid(self):
        """Get selected process PID"""
        table = self.tab_widget.currentWidget()
        if not isinstance(table, QTableWidget):
            return None
        
        selected = table.selectedItems()
        if not selected:
            return None
        
        row = selected[0].row()
        pid_item = table.item(row, 0)
        return pid_item.data(Qt.ItemDataRole.UserRole) if pid_item else None
    
    def terminate_selected_process(self):
        from operations import monitoring_only
        if monitoring_only():
            self.statusBar().showMessage("Monitoring only · Process termination disabled",5000)
            return
        """Terminate selected process"""
        pid = self.get_selected_pid()
        if not pid:
            QMessageBox.warning(self, "No Selection", "Please select a process to terminate.")
            return
        
        table = self.tab_widget.currentWidget()
        row = table.currentRow()
        process_name = table.item(row, 1).text()
        created = table.item(row, 0).data(Qt.ItemDataRole.UserRole + 1)
        
        reply = QMessageBox.question(
            self,
            "Confirm Termination",
            f"Are you sure you want to terminate '{process_name}' (PID: {pid})? Unsaved work cannot be recovered.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            from utils.thread_pool import thread_pool
            def finished(ok):
                if ok:
                    self.statusBar().showMessage(f"Process {process_name} terminated", 3000)
                QTimer.singleShot(1000, self.update_process_tables)
            thread_pool.run_async(self.process_manager.terminate_process, pid, expected=(created, process_name), on_result=finished)
    
    def show_process_details(self):
        """Show process details"""
        pid = self.get_selected_pid()
        if not pid:
            QMessageBox.warning(self, "No Selection", "Please select a process.")
            return
        
        details = self.process_manager.get_process_details(pid)
        if not details:
            QMessageBox.warning(self, "Error", "Failed to retrieve process details.")
            return
        
        # Create details dialog
        dialog = QMessageBox(self)
        dialog.setWindowTitle(f"Process Details - {details['name']}")
        dialog.setIcon(QMessageBox.Icon.Information)
        
        details_text = f"""
        <h3>Process Information</h3>
        <table>
        <tr><td><b>PID:</b></td><td>{details['pid']}</td></tr>
        <tr><td><b>Name:</b></td><td>{details['name']}</td></tr>
        <tr><td><b>Status:</b></td><td>{details['status']}</td></tr>
        <tr><td><b>User:</b></td><td>{details['username']}</td></tr>
        </table>
        
        <h3>Resource Usage</h3>
        <table>
        <tr><td><b>CPU:</b></td><td>{details['cpu_percent']:.2f}%</td></tr>
        <tr><td><b>Memory:</b></td><td>{details['memory_mb']:.2f} MB ({details['memory_percent']:.2f}%)</td></tr>
        <tr><td><b>Threads:</b></td><td>{details['threads']}</td></tr>
        <tr><td><b>Connections:</b></td><td>{details['connections']}</td></tr>
        </table>
        
        <h3>File Information</h3>
        <table>
        <tr><td><b>Executable:</b></td><td>{details['exe']}</td></tr>
        <tr><td><b>Working Dir:</b></td><td>{details['cwd']}</td></tr>
        </table>
        
        <p><b>Created:</b> {details['create_time']}</p>
        """
        
        dialog.setText(details_text)
        dialog.exec()
    
    def export_processes(self):
        """Export process list"""
        from PyQt6.QtWidgets import QFileDialog
        
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "Export Process List",
            "process_list.csv",
            "CSV Files (*.csv)"
        )
        
        if filepath:
            table = self.tab_widget.currentWidget()
            if not isinstance(table, QTableWidget):
                return
            
            processes = []
            for row in range(table.rowCount()):
                process = {
                    "pid": table.item(row, 0).text(),
                    "name": table.item(row, 1).text(),
                    "cpu_percent": table.item(row, 2).text(),
                    "memory_mb": table.item(row, 3).text(),
                    "status": table.item(row, 4).text(),
                    "username": table.item(row, 5).text()
                }
                processes.append(process)
            
            if self.process_manager.export_to_csv(processes, filepath):
                QMessageBox.information(self, "Success", f"Exported to {filepath}")
            else:
                QMessageBox.warning(self, "Error", "Failed to export")
    
    def on_process_terminated(self, pid, name):
        """Handle process terminated"""
        logger.info(f"Process terminated: {name} (PID: {pid})")
    
    def on_error(self, message):
        """Handle error"""
        logger.error(message)
        QMessageBox.warning(self, "Error", message)
    
    def apply_styles(self):
        """Apply custom styles - Intel Dark Theme"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0b1120;
            }
            QWidget {
                background-color: #0b1120;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 8px 12px;
                color: #ffffff;
            }
            QLineEdit:focus {
                border: 1px solid #00b4d8;
            }
            QComboBox {
                background-color: #151e2d;
                border: 1px solid #1e293b;
                border-radius: 6px;
                padding: 8px 12px;
                color: #ffffff;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 10px;
            }
            QComboBox QAbstractItemView {
                background-color: #151e2d;
                color: #ffffff;
                selection-background-color: #00b4d8;
            }
            QTabWidget::pane {
                border: 1px solid #1e293b;
                background: #151e2d;
                border-radius: 8px;
            }
            QTabBar::tab {
                background: #0b1120;
                color: #94a3b8;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background: #151e2d;
                color: #00b4d8;
                border-bottom: 2px solid #00b4d8;
            }
            QTabBar::tab:hover:!selected {
                color: #ffffff;
            }
            QStatusBar {
                background-color: #0a0f18;
                color: #94a3b8;
            }
            QSplitter::handle {
                background-color: #1e293b;
            }
        """)
    
    def closeEvent(self, event):
        """Clean up on close"""
        self.resource_timer.stop()
        self.process_timer.stop()
        event.accept()