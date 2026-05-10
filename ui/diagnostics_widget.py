"""
Diagnostics Widget - System health checks, logs, and troubleshooting
"""
import logging
import subprocess
import os
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QPushButton, QTabWidget, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox
)
from PyQt6.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor
import psutil

from ui.custom_widgets import ModernCard, AnimatedButton
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE, TABLE_STYLE, INPUT_STYLE, COMBOBOX_STYLE

logger = logging.getLogger(__name__)


class DiagnosticWorker(QThread):
    """Run diagnostics in background thread"""
    result_ready = pyqtSignal(str, str, str)  # check_name, status, details
    all_done = pyqtSignal()

    def run(self):
        checks = [
            ("Battery Status", self._check_battery),
            ("Power Configuration", self._check_power),
            ("CPU Health", self._check_cpu),
            ("Memory Usage", self._check_memory),
            ("Disk Health", self._check_disk),
            ("Network Status", self._check_network),
            ("System Uptime", self._check_uptime),
        ]
        for name, func in checks:
            try:
                status, detail = func()
                self.result_ready.emit(name, status, detail)
            except Exception as e:
                self.result_ready.emit(name, "error", str(e))
        self.all_done.emit()

    def _check_battery(self):
        bat = psutil.sensors_battery()
        if not bat:
            return "warning", "No battery detected (desktop?)"
        pct = bat.percent
        plug = bat.power_plugged
        status = "pass" if pct > 20 else ("warning" if pct > 5 else "fail")
        return status, f"{pct}% {'(Charging)' if plug else '(Battery)'}"

    def _check_power(self):
        try:
            r = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=5)
            count = r.stdout.count("GUID:")
            active = [l for l in r.stdout.splitlines() if '*' in l]
            name = active[0].split("(")[1].split(")")[0] if active else "Unknown"
            return "pass", f"{count} plans found. Active: {name}"
        except Exception:
            return "warning", "Could not query power config (run as admin)"

    def _check_cpu(self):
        cpu = psutil.cpu_percent(interval=1)
        if cpu > 90: return "fail", f"CPU at {cpu}% — consider closing apps"
        elif cpu > 60: return "warning", f"CPU at {cpu}% — moderate load"
        return "pass", f"CPU at {cpu}% — healthy"

    def _check_memory(self):
        mem = psutil.virtual_memory()
        if mem.percent > 90: return "fail", f"RAM at {mem.percent}% — {mem.available/1e9:.1f}GB free"
        elif mem.percent > 75: return "warning", f"RAM at {mem.percent}% — {mem.available/1e9:.1f}GB free"
        return "pass", f"RAM at {mem.percent}% — {mem.available/1e9:.1f}GB free"

    def _check_disk(self):
        usage = psutil.disk_usage('/')
        free_gb = usage.free / (1024**3)
        pct = usage.percent
        if pct > 95: return "fail", f"{pct}% used — {free_gb:.1f}GB free (CRITICAL)"
        elif pct > 85: return "warning", f"{pct}% used — {free_gb:.1f}GB free"
        return "pass", f"{pct}% used — {free_gb:.1f}GB free"

    def _check_network(self):
        net = psutil.net_if_addrs()
        count = len([n for n in net if 'loopback' not in n.lower() and 'lo' != n.lower()])
        return "pass", f"{count} network interfaces active"

    def _check_uptime(self):
        boot = datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.now() - boot
        hours = uptime.total_seconds() / 3600
        status = "warning" if hours > 72 else "pass"
        return status, f"Up for {int(hours)}h ({boot.strftime('%b %d %H:%M')})"


class DiagnosticsWidget(QWidget):
    """System diagnostics and troubleshooting"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.check_results = []
        self.init_ui()

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        content = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QLabel("Diagnostics & Troubleshooting")
        header.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_3XL, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; background: transparent;")
        layout.addWidget(header)

        subtitle = QLabel("Run system health checks, view logs, and troubleshoot common issues")
        subtitle.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_MD))
        subtitle.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        layout.addWidget(subtitle)

        # Tabs
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                background-color: transparent;
                border: none;
            }}
            QTabBar::tab {{
                background-color: {Colors.BG_CARD};
                color: {Colors.TEXT_SECONDARY};
                border: 1px solid {Colors.BORDER};
                border-bottom: none;
                border-radius: 8px 8px 0 0;
                padding: 8px 20px;
                font-family: '{Fonts.FAMILY}';
                font-size: {Fonts.SIZE_SM}px;
                margin-right: 2px;
            }}
            QTabBar::tab:selected {{
                background-color: {Colors.BG_PRIMARY};
                color: {Colors.ACCENT};
                border-bottom: 2px solid {Colors.ACCENT};
            }}
            QTabBar::tab:hover {{
                background-color: {Colors.BG_CARD_HOVER};
            }}
        """)

        tabs.addTab(self._create_health_tab(), "🩺 Health Check")
        tabs.addTab(self._create_battery_report_tab(), "📊 Battery Report")
        tabs.addTab(self._create_log_tab(), "📋 Log Viewer")
        tabs.addTab(self._create_troubleshoot_tab(), "🔧 Troubleshooting")
        layout.addWidget(tabs)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def _create_health_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        btn_row = QHBoxLayout()
        run_btn = AnimatedButton("▶ Run Full Diagnostic")
        run_btn.setFixedHeight(38)
        run_btn.clicked.connect(self.run_diagnostics)
        btn_row.addWidget(run_btn)
        btn_row.addStretch()

        self.status_label = QLabel("Ready to run diagnostics")
        self.status_label.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        self.status_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; background: transparent;")
        btn_row.addWidget(self.status_label)
        layout.addLayout(btn_row)

        self.results_table = QTableWidget()
        self.results_table.setColumnCount(3)
        self.results_table.setHorizontalHeaderLabels(["Check", "Status", "Details"])
        self.results_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.results_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.results_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.setStyleSheet(TABLE_STYLE)
        layout.addWidget(self.results_table)
        return widget

    def _create_battery_report_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        info = QLabel(
            "Generate a detailed Windows battery report. "
            "This uses the built-in 'powercfg /batteryreport' command."
        )
        info.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
        info.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
        info.setWordWrap(True)
        layout.addWidget(info)

        btn_row = QHBoxLayout()
        gen_btn = AnimatedButton("📊 Generate Battery Report")
        gen_btn.setFixedHeight(38)
        gen_btn.clicked.connect(self.generate_battery_report)
        btn_row.addWidget(gen_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.battery_report_text = QPlainTextEdit()
        self.battery_report_text.setReadOnly(True)
        self.battery_report_text.setMinimumHeight(250)
        self.battery_report_text.setStyleSheet(INPUT_STYLE)
        self.battery_report_text.setPlainText("Click the button above to generate a report...")
        layout.addWidget(self.battery_report_text)
        return widget

    def _create_log_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        filter_row = QHBoxLayout()
        self.log_filter = QComboBox()
        self.log_filter.addItems(["All", "INFO", "WARNING", "ERROR"])
        self.log_filter.setFixedHeight(34)
        self.log_filter.setStyleSheet(COMBOBOX_STYLE)
        self.log_filter.currentTextChanged.connect(self._filter_logs)
        filter_row.addWidget(QLabel("Filter:"))
        filter_row.addWidget(self.log_filter)
        filter_row.addStretch()

        refresh_btn = AnimatedButton("🔄 Refresh Logs")
        refresh_btn.setFixedHeight(32)
        refresh_btn.clicked.connect(self._load_logs)
        filter_row.addWidget(refresh_btn)
        layout.addLayout(filter_row)

        self.log_text = QPlainTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(300)
        self.log_text.setStyleSheet(INPUT_STYLE + f"""
            QPlainTextEdit {{ font-family: {Fonts.MONO}; font-size: {Fonts.SIZE_SM}px; }}
        """)
        layout.addWidget(self.log_text)
        self._load_logs()
        return widget

    def _create_troubleshoot_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        issues = [
            ("🔋 Battery drains too fast", [
                "Close unused apps and browser tabs",
                "Reduce screen brightness below 60%",
                "Switch to 'Max Battery' power plan",
                "Disable Bluetooth/WiFi when not in use",
                "Run Optimize from the sidebar",
            ]),
            ("🌡️ Laptop runs too hot", [
                "Clean laptop vents and fans",
                "Use a cooling pad",
                "Close CPU-intensive apps",
                "Check Temperature Monitor page",
                "Update GPU and chipset drivers",
            ]),
            ("⚡ Charging issues", [
                "Try a different power outlet",
                "Inspect the charging cable and port",
                "Remove the battery if removable and reinsert",
                "Run Windows Power Troubleshooter",
                "Update BIOS/UEFI firmware",
            ]),
        ]

        for title, steps in issues:
            card = ModernCard()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 14, 18, 14)
            card_layout.setSpacing(6)

            title_lbl = QLabel(title)
            title_lbl.setFont(QFont(Fonts.FAMILY, 12, QFont.Weight.DemiBold))
            title_lbl.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
            card_layout.addWidget(title_lbl)

            for i, step in enumerate(steps, 1):
                step_lbl = QLabel(f"  {i}. {step}")
                step_lbl.setFont(QFont(Fonts.FAMILY, Fonts.SIZE_SM))
                step_lbl.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; background: transparent;")
                card_layout.addWidget(step_lbl)
            layout.addWidget(card)

        layout.addStretch()
        return widget

    def run_diagnostics(self):
        self.check_results = []
        self.results_table.setRowCount(0)
        self.status_label.setText("Running diagnostics...")
        self.status_label.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")

        self.worker = DiagnosticWorker()
        self.worker.result_ready.connect(self._on_check_result)
        self.worker.all_done.connect(self._on_all_done)
        self.worker.start()

    def _on_check_result(self, name, status, details):
        row = self.results_table.rowCount()
        self.results_table.setRowCount(row + 1)

        self.results_table.setItem(row, 0, QTableWidgetItem(name))

        status_icons = {"pass": "✅ Pass", "warning": "⚠️ Warning", "fail": "❌ Fail", "error": "❌ Error"}
        status_item = QTableWidgetItem(status_icons.get(status, status))
        colors = {"pass": Colors.SUCCESS, "warning": Colors.WARNING, "fail": Colors.ERROR, "error": Colors.ERROR}
        status_item.setForeground(QColor(colors.get(status, Colors.TEXT_SECONDARY)))
        self.results_table.setItem(row, 1, status_item)
        self.results_table.setItem(row, 2, QTableWidgetItem(details))
        self.check_results.append({"name": name, "status": status, "details": details})

    def _on_all_done(self):
        passed = sum(1 for r in self.check_results if r["status"] == "pass")
        total = len(self.check_results)
        self.status_label.setText(f"Complete: {passed}/{total} checks passed")
        color = Colors.SUCCESS if passed == total else (Colors.WARNING if passed >= total - 1 else Colors.ERROR)
        self.status_label.setStyleSheet(f"color: {color}; background: transparent;")

    def generate_battery_report(self):
        try:
            report_path = os.path.expanduser("~/battery-report.html")
            result = subprocess.run(
                ["powercfg", "/batteryreport", "/output", report_path],
                capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0:
                self.battery_report_text.setPlainText(
                    f"✅ Battery report generated successfully!\n\n"
                    f"Location: {report_path}\n\n"
                    f"The report has been saved as an HTML file.\n"
                    f"Open it in your browser for full details.\n\n"
                    f"{result.stdout}"
                )
                import webbrowser
                webbrowser.open(report_path)
            else:
                self.battery_report_text.setPlainText(f"❌ Failed to generate report.\n{result.stderr}\n\nTry running as administrator.")
        except Exception as e:
            self.battery_report_text.setPlainText(f"❌ Error: {e}\n\nTry running as administrator.")

    def _load_logs(self):
        from pathlib import Path
        log_dir = Path.home() / ".battery_optimizer" / "logs"
        lines = []
        try:
            if log_dir.exists():
                for f in sorted(log_dir.glob("*.log"), reverse=True)[:5]:
                    lines.extend(f.read_text(errors='ignore').splitlines()[-200:])
        except Exception:
            pass

        if not lines:
            lines = [
                f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: Application started",
                f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: Battery monitoring active",
                f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] INFO: No log files found in {log_dir}",
            ]
        self._all_logs = lines
        self._filter_logs(self.log_filter.currentText())

    def _filter_logs(self, level):
        if level == "All":
            filtered = self._all_logs if hasattr(self, '_all_logs') else []
        else:
            filtered = [l for l in (self._all_logs if hasattr(self, '_all_logs') else []) if level in l]
        self.log_text.setPlainText("\n".join(filtered[-500:]) if filtered else f"No {level} entries found.")
