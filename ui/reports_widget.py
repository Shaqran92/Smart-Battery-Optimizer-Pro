"""
Reports & Export Widget - Generate and manage battery health reports
"""
import logging
import json
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog, QTextEdit
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import psutil

from ui.custom_widgets import ModernCard, AnimatedButton
from ui.theme import Colors, Fonts, SCROLLBAR_STYLE, TABLE_STYLE, INPUT_STYLE

logger = logging.getLogger(__name__)


class ReportsWidget(QWidget):
    """Generate and manage battery reports"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.reports_dir = Path.home() / ".battery_optimizer" / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.init_ui()
        self._refresh_report_list()

    def init_ui(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet(SCROLLBAR_STYLE)

        content = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header


        # Generate buttons
        gen_card = ModernCard()
        gen_layout = QVBoxLayout(gen_card)
        gen_layout.setContentsMargins(20, 18, 20, 18)
        gen_layout.setSpacing(12)

        gen_title = QLabel("Generate Report")
        gen_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        gen_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        gen_layout.addWidget(gen_title)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        for text, handler in [
            ("Battery Health", self.generate_health_report),
            ("Performance", self.generate_performance_report),
            ("Weekly Summary", self.generate_weekly_report),
        ]:
            btn = AnimatedButton(text)
            btn.setFixedHeight(36)
            btn.clicked.connect(handler)
            btn_row.addWidget(btn)
        gen_layout.addLayout(btn_row)
        btn_row = QHBoxLayout()
        for text, handler in [
            ("Battery trends", self.show_trends),
            ("Save diagnostics", self.export_diagnostics),
            ("Export JSON", self.export_all_json),
            ("Export CSV", self.export_csv),
        ]:
            btn = AnimatedButton(text)
            btn.setFixedHeight(36)
            btn.clicked.connect(handler)
            btn_row.addWidget(btn)
        gen_layout.addLayout(btn_row)
        layout.addWidget(gen_card)

        # Report preview
        preview_card = ModernCard()
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(20, 16, 20, 16)

        preview_title = QLabel("Report Preview")
        preview_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        preview_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        preview_layout.addWidget(preview_title)

        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMinimumHeight(220)
        self.preview_text.setStyleSheet(INPUT_STYLE)
        self.preview_text.setPlainText("Generate a report to see preview here...")
        preview_layout.addWidget(self.preview_text)
        layout.addWidget(preview_card)

        # Report history
        history_card = ModernCard()
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(16, 16, 16, 16)

        hist_header = QHBoxLayout()
        hist_title = QLabel("Report History")
        hist_title.setFont(QFont(Fonts.FAMILY, 13, QFont.Weight.DemiBold))
        hist_title.setStyleSheet(f"color: {Colors.ACCENT}; background: transparent;")
        hist_header.addWidget(hist_title)
        hist_header.addStretch()

        open_folder_btn = AnimatedButton("Open Folder")
        open_folder_btn.setFixedHeight(32)
        open_folder_btn.clicked.connect(self.open_reports_folder)
        hist_header.addWidget(open_folder_btn)
        history_layout.addLayout(hist_header)

        self.reports_table = QTableWidget()
        self.reports_table.setColumnCount(4)
        self.reports_table.setHorizontalHeaderLabels(["File Name", "Type", "Size", "Date"])
        self.reports_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.reports_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.reports_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.reports_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.reports_table.verticalHeader().setVisible(False)
        self.reports_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.reports_table.setStyleSheet(TABLE_STYLE)
        history_layout.addWidget(self.reports_table)
        layout.addWidget(history_card)

        layout.addStretch()
        content.setLayout(layout)
        scroll.setWidget(content)

        outer = QVBoxLayout()
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        self.setLayout(outer)

    def _get_battery_data(self):
        data = {"generated_at": datetime.now().isoformat(), "battery": {}, "system": {}}
        try:
            metrics = getattr(self.window(), "metrics", {}) or {}
            if metrics:
                data["battery"] = {key: metrics.get(key) for key in (
                    "timestamp", "percent", "power_plugged", "health_percent", "cycle_count",
                    "design_capacity", "full_charge_capacity", "wear_level", "discharge_rate", "discharge_source")}
                data["battery"]["seconds_left"] = (metrics.get("secsleft") if not metrics["power_plugged"]
                                                  and (metrics.get("secsleft") or 0) > 0 else None)
            data["system"] = {
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "cpu_count": psutil.cpu_count(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
            }
        except Exception as e:
            logger.error(f"Error collecting battery data: {e}")
        return data

    def generate_health_report(self):
        data = self._get_battery_data()
        report_text = self._format_health_report(data)
        self.preview_text.setPlainText(report_text)
        filename = f"health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        (self.reports_dir / filename).write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.preview_text.append(f"Saved to {self.reports_dir / filename}")
        self._refresh_report_list()

    def generate_performance_report(self):
        data = self._get_battery_data()
        from cpu_sampling import shared_sample as sample
        from utils.thread_pool import thread_pool
        if getattr(self, "sampling", False):
            return
        self.sampling = True
        self.preview_text.setPlainText("Sampling CPU activity…")
        thread_pool.run_async(sample, on_result=lambda result: self.performance_ready(data, result),
                              on_error=lambda error: self.preview_text.setPlainText(f"Sample failed. Retry Performance. {error}"),
                              on_complete=lambda: setattr(self, "sampling", False))

    def performance_ready(self, data, result):
        data["system"]["cpu_percent"], rows = result
        data["processes"] = [dict(name=row["name"], pid=row["pid"], cpu=row["cpu_percent"],
                                  memory_mb=row["memory_mb"]) for row in rows[:20]]
        report_text = "=== Performance Report ===\n"
        report_text += f"Generated: {data['generated_at']}\n\n"
        report_text += f"CPU Usage: {data['system'].get('cpu_percent', 0)}%\n"
        report_text += f"Memory Usage: {data['system'].get('memory_percent', 0)}%\n\n"
        report_text += "Top processes (% of machine CPU, idle excluded):\n"
        for p in data.get("processes", [])[:10]:
            report_text += f"  {p['name']}: CPU {p['cpu']:.1f}%, RAM {p['memory_mb'] if p['memory_mb'] is not None else 'unavailable'} MB\n"

        self.preview_text.setPlainText(report_text)
        filename = f"perf_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        (self.reports_dir / filename).write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.preview_text.append(f"Saved to {self.reports_dir / filename}")
        self._refresh_report_list()

    def show_trends(self):
        from src.insights import summarize

        repository = self.window().battery_health.repository
        if repository is None:
            self.preview_text.setPlainText("Battery history unavailable.")
            return
        try:
            data = summarize(repository.db)
        except Exception:
            logger.exception("Could not read battery trends")
            self.preview_text.setPlainText("Could not read battery history.")
            return
        lines = [
            f"Battery trends across {data['windows']} unplugged intervals of at least 15 minutes",
            "Rates are percentage points per hour. Workload and brightness can affect comparisons.",
        ]
        rate = data["forecast_points_per_hour"]
        error = data["mean_absolute_error"]
        change = data["health_change_points"]
        lines.append(f"Expected drain at recent usage   {rate:.2f}" if rate is not None else "Forecast needs four intervals.")
        if error is not None:
            lines.append(f"Mean absolute error   {error:.2f} across {data['evaluations']} later intervals")
        lines.append(f"Health change   {change:+.2f} points" if change is not None else "Health trend needs 30 days with the same design capacity.")
        lines.append("Observed Windows plans with four or more intervals")
        for name, values in data["plans"].items():
            lines.append(f"{name}   {values['points_per_hour']:.2f}   ({values['windows']} intervals)")
        self.preview_text.setPlainText("\n".join(lines))

    def export_diagnostics(self):
        from src.diagnostics import environment_report

        path, _ = QFileDialog.getSaveFileName(self, "Save diagnostics", "diagnostics.json", "JSON (*.json)")
        if path:
            try:
                report = environment_report(self.window().battery_health.repository)
                timings = list(getattr(self.window(), "timings", ()))
                if timings:
                    from math import ceil
                    report["sample_count"] = len(timings)
                    for index, key in enumerate(("collection", "ui_processing", "event_loop_delay")):
                        values = sorted(row[index] for row in timings)
                        for p in (50, 95):
                            report[f"{key}_p{p}_ms"] = round(values[ceil(p * len(values) / 100) - 1], 2)
                contents = json.dumps(report, indent=2)
                Path(path).write_text(contents, encoding="utf-8")
                self.preview_text.setPlainText(contents)
            except Exception as error:
                QMessageBox.warning(self, "Diagnostics", str(error))

    def generate_weekly_report(self):
        from operations import atomic_text
        from utils.thread_pool import thread_pool
        now = datetime.now()
        health = self.window().battery_health
        if not health.repository:
            QMessageBox.warning(self,"Report unavailable","No battery history")
            return
        generation = health.generation
        self.preview_text.setPlainText("Preparing seven calendar days…")

        def done(days):
            if generation != health.generation:
                return
            data = {"generated_at": now.isoformat(), "period_days": 7, "daily_samples": days}
            self.preview_text.setPlainText("Weekly battery summary\n" + "\n".join(
                f"{row['day']}   {row['minimum']}–{row['maximum']}%   Sample mean {row['average']}% ({row['samples']} samples)" for row in days))
            filename = now.strftime("weekly_%Y%m%d_%H%M%S.json")
            try:
                atomic_text(self.reports_dir / filename,json.dumps(data,indent=2))
            except OSError as error:
                QMessageBox.warning(self,"Report unavailable",str(error))
                return
            self.preview_text.append(f"Saved to {self.reports_dir / filename}")
            self._refresh_report_list()

        thread_pool.run_async(health.repository.weekly_summary,now,on_result=done,
            on_error=lambda msg:QMessageBox.warning(self,"Report unavailable",msg))

    def export_all_json(self):
        data = self._get_battery_data()
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export JSON", str(Path.home() / "battery_export.json"), "JSON Files (*.json)"
        )
        if filepath:
            try:
                from operations import atomic_text
                atomic_text(filepath,json.dumps(data,indent=2))
            except OSError as error:
                QMessageBox.warning(self,"Export failed",str(error))
                return
            QMessageBox.information(self, "Export Complete", f"Data exported to:\n{filepath}")

    def export_csv(self):
        import csv
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export CSV", str(Path.home() / "battery_export.csv"), "CSV Files (*.csv)"
        )
        if filepath:
            data = self._get_battery_data()
            from operations import atomic_text
            import io
            try:
                f = io.StringIO(newline="")
                writer = csv.writer(f)
                writer.writerow(["Metric", "Value"])
                writer.writerow(["generated_at", data["generated_at"]])
                for key, val in data.get("battery", {}).items():
                    writer.writerow([f"battery_{key}", val])
                for key, val in data.get("system", {}).items():
                    writer.writerow([f"system_{key}", val])
                atomic_text(filepath,f.getvalue(),"utf-8-sig")
            except OSError as error:
                QMessageBox.warning(self,"Export failed",str(error))
                return
            QMessageBox.information(self, "Export Complete", f"CSV exported to:\n{filepath}")

    def _format_health_report(self, data):
        lines = ["=== Battery Health Report ===", f"Generated: {data['generated_at']}", ""]
        bat = data.get("battery", {})
        lines.append(f"Battery Level: {bat.get('percent', '--')}%")
        lines.append("Power source: " + ("AC" if bat.get("power_plugged") else "Battery" if bat else "Unavailable"))
        for key, title, unit in (("timestamp", "Sample time (local)", ""), ("health_percent", "Health", "%"),
                                 ("full_charge_capacity", "Full capacity", " mWh"), ("design_capacity", "Design capacity", " mWh"),
                                 ("cycle_count", "Firmware cycles", ""), ("discharge_rate", "Estimated discharge", " W")):
            value = bat.get(key)
            lines.append(f"{title}: " + (f"{value}{unit}" if value is not None else "Unavailable"))
        lines.append("Health = full / design capacity. Discharge uses remaining capacity and OS runtime while unplugged.")
        secs = bat.get("seconds_left")
        if secs and secs > 0:
            lines.append(f"Time Remaining: {secs // 3600}h {(secs % 3600) // 60}m")
        lines.append("")
        sys_d = data.get("system", {})
        lines.append(f"CPU Usage: {sys_d.get('cpu_percent', 0)}%")
        lines.append(f"Memory Usage: {sys_d.get('memory_percent', 0)}%")
        lines.append(f"CPU Cores: {sys_d.get('cpu_count', 0)}")
        lines.append(f"Boot Time: {sys_d.get('boot_time', '--')}")
        return "\n".join(lines)

    def _refresh_report_list(self):
        files = sorted(self.reports_dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
        self.reports_table.setRowCount(len(files))
        type_map = {"health": "Health", "perf": "Performance", "weekly": "Weekly"}
        for i, f in enumerate(files[:50]):
            self.reports_table.setItem(i, 0, QTableWidgetItem(f.name))
            rtype = "Other"
            for key, label in type_map.items():
                if key in f.name:
                    rtype = label
                    break
            self.reports_table.setItem(i, 1, QTableWidgetItem(rtype))
            self.reports_table.setItem(i, 2, QTableWidgetItem(f"{f.stat().st_size / 1024:.1f} KB"))
            mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            self.reports_table.setItem(i, 3, QTableWidgetItem(mtime))

    def open_reports_folder(self):
        import os
        os.startfile(str(self.reports_dir))
