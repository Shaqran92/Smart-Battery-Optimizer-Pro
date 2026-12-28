"""Session analysis, battery passport and reviewed settings in one local workspace."""

import json
import psutil
from statistics import median
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QLineEdit,
    QCompleter,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QFileDialog,
    QTabBar,
    QScrollArea,
)
from operations import atomic_text
from src.session_report import build_report
from ui.analytics_charts_widget import LineChart
from ui.custom_widgets import ModernCard
from ui.theme import TABLE_STYLE
from utils.thread_pool import thread_pool

PLANS = {
    "a1841308-3541-4fab-bc81-f71556f20b4a": "Power Saver",
    "381b4222-f694-41f0-9685-ff5bb260df2e": "Balanced",
    "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c": "High performance",
}


def plan(value):
    return PLANS.get(value, value or "Unidentified")


def label(text, size=13, color="#aabfd5", weight=500):
    widget = QLabel(text)
    widget.setStyleSheet(
        f"background:transparent;color:{color};font-size:{size}px;font-weight:{weight};"
    )
    return widget


def toolbar(window):
    bar = QWidget()
    layout = QHBoxLayout(bar)
    layout.setContentsMargins(20, 14, 20, 6)
    field = QLineEdit()
    field.setClearButtonEnabled(False)
    field.setPlaceholderText("Find a page     Ctrl+K")
    field.setAccessibleName("Find a page")
    field.setMaximumWidth(320)
    field.setMinimumHeight(32)
    routes = {b.text().strip(): b.index for b in window.sidebar.buttons}
    routes["Settings"] = -1
    comp = QCompleter(list(routes), field)
    comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    comp.setFilterMode(Qt.MatchFlag.MatchContains)
    field.setCompleter(comp)

    def navigate(text):
        match = next(
            (
                name
                for name in routes
                if text.strip() and text.strip().lower() in name.lower()
            ),
            None,
        )
        if match:
            window.change_page(routes[match])
            QTimer.singleShot(0, field.clear)

    field.returnPressed.connect(
        lambda: navigate(field.text()) if not comp.popup().isVisible() else None
    )
    comp.activated.connect(navigate)
    action = QAction("Find a page", window)
    action.setShortcut("Ctrl+K")
    action.triggered.connect(field.setFocus)
    window.addAction(action)
    titles = {b.index: b.text() for b in window.sidebar.buttons}
    heading = label(titles[0], 23, "#edf6ff", 650)
    window.stacked_widget.currentChanged.connect(
        lambda i: heading.setText(titles.get(i, "Battery Pro"))
    )
    layout.addWidget(heading)
    layout.addStretch()
    if window.readonly:
        layout.addWidget(label("Monitoring only", 12, "#65e6cd", 600))
    field.setMaximumWidth(235)
    field.setStyleSheet(
        "QLineEdit { background:#111d30;color:#e4eefa;border:1px solid #2b3c53;border-radius:7px;padding:0 12px;} QLineEdit:focus {border-color:#52ced8;}"
    )
    layout.addWidget(field)
    window.update_link = QPushButton()
    window.update_link.setMinimumHeight(32)
    window.update_link.hide()
    layout.addWidget(window.update_link)
    return bar


class Studio(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.serial = 0
        self.data = None
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        frame = QWidget()
        self.frame = frame
        scroll.setWidget(frame)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 12, 20, 20)
        layout.setSpacing(14)
        header = QHBoxLayout()
        header.addWidget(label("History period"))
        header.addStretch()
        self.period = QComboBox()
        self.period.setAccessibleName("History period")
        for days in (7, 30, 90, 365):
            self.period.addItem(f"{days} days", days)
        self.period.setCurrentIndex(1)
        self.period.currentIndexChanged.connect(self.refresh)
        header.addWidget(self.period)
        refresh = QPushButton("Refresh")
        refresh.clicked.connect(self.refresh)
        self.export = QPushButton("Export JSON")
        self.export.clicked.connect(self.save)
        for w in (refresh, self.export):
            w.setMinimumHeight(34)
            header.addWidget(w)
        layout.addLayout(header)
        cards = QHBoxLayout()
        self.values = []
        for title in ["Discharge sessions", "Median drain", "Battery health"]:
            card = ModernCard()
            col = QVBoxLayout(card)
            col.setContentsMargins(16, 12, 16, 12)
            col.addWidget(label(title))
            val = label("—", 22, "#70dfef", 650)
            col.addWidget(val)
            self.values.append(val)
            cards.addWidget(card, 1)
        layout.addLayout(cards)
        self.tabs = QTabBar()
        self.tabs.setStyleSheet(
            "QTabBar::tab{background:#131f31;padding:10px 12px;color:#bdcde2;}QTabBar::tab:selected{background:#173449;color:#77edff;border-bottom:2px solid #43d9ea;}"
        )
        for title in [
            "Sessions",
            "Plan comparison",
            "Health passport",
            "Changes",
            "App cost",
            "Processes",
            "Storage",
        ]:
            self.tabs.addTab(title)
        self.tabs.currentChanged.connect(self.populate)
        layout.addWidget(self.tabs)
        self.note = label("")
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        self.chart = LineChart()
        self.chart.setFixedHeight(205)
        layout.addWidget(self.chart)
        self.table = QTableWidget()
        self.table.setStyleSheet(TABLE_STYLE)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setMinimumHeight(200)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.restore = QPushButton("Restore latest captured settings")
        self.restore.clicked.connect(
            lambda: self.owner.handle_individual_action("restore_settings")
        )
        layout.addWidget(self.restore)
        self.cleanup = QPushButton("Review older samples…")
        self.cleanup.clicked.connect(self.review_storage)
        layout.addWidget(self.cleanup)
        self.footer = label("", 12)
        self.footer.setWordWrap(True)
        layout.addWidget(self.footer)
        self.process = psutil.Process()
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.cost)
        self.costs = []
        self.workloads = []
        self.collecting = False
        self.reset()

    def reset(self):
        self.serial += 1
        self.clock.stop()
        self.data = None
        self.export.setEnabled(False)
        self.table.setRowCount(0)
        self.chart.set_data([])
        self.chart.hide()
        self.restore.hide()
        self.cleanup.hide()
        self.footer.clear()
        self.frame.setMinimumHeight(510)
        self.note.setText("Loading local measurements…")
        for value in self.values:
            value.setText("—")

    def refresh(self, *_args, background=False):
        if background:
            if getattr(self, "loading", False):
                return
        else:
            self.reset()
        self.loading = True
        token = self.serial
        repo = self.owner.battery_health.repository

        def ready(data):
            if token != self.serial:
                return
            self.loading = False
            if background and self.data == data:
                return
            self.data = data
            self.export.setEnabled(True)
            runs = data["sessions"]
            health = data["health"]
            self.values[0].setText(str(len(runs)))
            self.values[1].setText(
                f"{median(r['rate'] for r in runs):.1f} pts/h" if runs else "—"
            )
            self.values[2].setText(
                f"{health[-1]['health_percent']:.1f}%" if health else "—"
            )
            self.footer.setText(
                f"{data['samples']:,} battery readings · {data['invalid']} invalid · Local time"
                + (" · Latest 50,000 only" if data["truncated"] else "")
            )
            self.populate()

        def failed(error):
            if token == self.serial:
                self.loading = False
                self.note.setText(
                    "Local history unavailable. Check storage and refresh."
                )
                self.populate()

        if self.tabs.currentIndex() >= 3:
            self.populate()
        if repo:
            thread_pool.run_async(
                build_report,
                repo.db,
                self.period.currentData(),
                on_result=ready,
                on_error=failed,
            )
        else:
            failed(None)

    def hideEvent(self, event):
        self.clock.stop()
        super().hideEvent(event)

    def cost(self):
        if not self.clock.isActive():
            return
        from datetime import datetime

        p = self.process
        cpu = p.cpu_percent() / max(1, psutil.cpu_count() or 1)
        self.costs.append(
            (
                datetime.now().strftime("%H:%M:%S"),
                round(cpu, 2),
                round(p.memory_info().rss / 1048576, 1),
                p.num_threads(),
            )
        )
        self.costs = self.costs[-60:]
        if self.tabs.currentIndex() == 5 and not self.collecting:
            from cpu_sampling import shared_sample

            self.collecting = True

            def ready(data):
                if self.tabs.currentIndex() != 5 or not self.isVisible():
                    return
                grouped = {}
                for row in data[1]:
                    name = row["name"]
                    grouped[name] = grouped.get(name, 0) + row["cpu_percent"]
                self.workloads = (self.workloads + [grouped])[-60:]
                self.populate()

            thread_pool.run_async(
                shared_sample,
                on_result=ready,
                on_complete=lambda: setattr(self, "collecting", False),
            )
        self.populate()

    def populate(self):
        index = self.tabs.currentIndex()
        self.frame.setMinimumHeight(710 if index in (0, 2) else 510)
        if index not in (4, 5):
            self.clock.stop()
        self.chart.hide()
        self.restore.setVisible(index == 3)
        self.cleanup.setVisible(
            index == 6 and not self.owner.readonly and bool(self.data)
        )
        self.restore.setEnabled(
            bool(self.owner.saved_settings) and not self.owner.readonly
        )
        if not self.data and (index < 3 or index == 6):
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            self.note.setText("Waiting for local measurements. Refresh to retry.")
            return
        if index == 0:
            rows = self.data["sessions"]
            self.note.setText(
                "Unplugged periods of at least 15 minutes. Charging, a rising level, a plan change or a gap over 10 minutes ends a period."
                if rows
                else "No qualifying sessions yet. Use the laptop unplugged on one plan for at least 15 minutes."
            )
            self.plot("Observed drain · points per hour", rows, "rate", "start", True)
            self.fill(
                [
                    "Started",
                    "Minutes",
                    "Charge",
                    "Pts/h",
                    "Expected",
                    "Error",
                    "Plan",
                    "Boundary",
                ],
                [
                    [
                        r["start"][:16].replace("T", " "),
                        r["minutes"],
                        f"{r['initial']} → {r['final']}%",
                        r["rate"],
                        r["forecast"],
                        r["absolute_error"],
                        plan(r["plan"]),
                        r["reason"],
                    ]
                    for r in reversed(rows[-500:])
                ],
            )
        elif index == 1:
            self.note.setText(
                "Compare median drain within each CPU band. A match needs three sessions per plan on two plans. Brightness and other workload differences can still affect results."
            )
            self.fill(
                [
                    "Power plan",
                    "CPU band",
                    "Sessions",
                    "Median pts/h",
                    "Range",
                    "Evidence",
                ],
                [
                    [
                        plan(r["plan"]),
                        f"{r['load']}–{min(100,r['load']+10)}%",
                        r["sessions"],
                        r["rate"],
                        f"{r['low']}–{r['high']}",
                        "Matched" if r["comparable"] else "Collecting",
                    ]
                    for r in self.data["plans"]
                ],
            )
            if not self.table.rowCount():
                self.note.setText(
                    self.note.text()
                    + " No sessions yet with four CPU samples and a known plan."
                )
        elif index == 2:
            rows = self.data["health"]
            self.note.setText(
                "Capacity and cycle counts come from device firmware. A replacement battery can change the baseline."
                if rows
                else "No firmware readings in this period. Some laptops omit battery capacity or cycles."
            )
            self.plot(
                "Recorded battery health · %",
                rows,
                "health_percent",
                "timestamp",
                False,
            )
            self.fill(
                ["Recorded", "Health %", "Full mWh", "Design mWh", "Cycles"],
                [
                    [
                        r["timestamp"][:16].replace("T", " "),
                        r["health_percent"],
                        r["full_charge_capacity"],
                        r["design_capacity"],
                        r["cycle_count"],
                    ]
                    for r in reversed(rows)
                ],
            )
        elif index == 6:
            self.note.setText(
                "Data stays in this Windows profile. Remove older battery samples selectively. Health records, notifications, recovery snapshots and exported files are separate."
            )
            self.fill(
                ["Local storage", "Count or size"],
                [
                    [
                        key.replace("_", " ").title(),
                        round(value, 2) if isinstance(value, float) else value,
                    ]
                    for key, value in self.data["storage"].items()
                ],
            )
        elif index == 3:
            self.note.setText(
                "Settings reviews · last 100 across all dates. Restore applies to the latest snapshot only. Deleted files and unsaved work cannot be recovered."
                if not self.owner.journal.error
                else "Recovery journal unreadable. Changes are blocked until repaired."
            )
            self.fill(
                ["Reviewed", "Outcome", "Requested", "Snapshot"],
                [
                    [
                        r["time"].replace("T", " "),
                        r["status"],
                        ", ".join(f"{k} → {v}" for k, v in r["targets"].items()),
                        ", ".join(r["remaining"]) or "—",
                    ]
                    for r in reversed(self.owner.journal.entries)
                ],
            )
        else:
            if not self.clock.isActive() and self.isVisible():
                self.process.cpu_percent()
                self.clock.start(3000)
                QTimer.singleShot(0, self.cost)
            if index == 5:
                self.note.setText(
                    f"CPU by app · {len(self.workloads)} recent snapshots while viewing this tab. Process names stay in memory. CPU activity is a workload indicator, not measured energy."
                )
                names = {k for sample in self.workloads for k in sample}
                rows = []
                for name in names:
                    history = [sample.get(name, 0) for sample in self.workloads]
                    rows.append(
                        [
                            name,
                            round(sum(history) / len(history), 2),
                            round(max(history), 2),
                            sum(v > 0 for v in history),
                        ]
                    )
                self.fill(
                    ["Application", "Mean CPU %", "Peak CPU %", "Active samples"],
                    sorted(rows, key=lambda r: -r[1])[:30],
                )
                return
            self.note.setText(
                "Live resource cost of this application · 3-second samples while open. CPU is a fraction of the whole machine. This does not measure watts."
            )
            if self.costs:
                self.chart.title = "Optimizer CPU · % of machine"
                self.chart.rates = False
                self.chart.set_data(
                    [row[1] for row in self.costs], [row[0] for row in self.costs]
                )
                self.chart.show()
                self.frame.setMinimumHeight(710)
            self.fill(
                ["Time", "CPU %", "Memory MiB", "Threads"], list(reversed(self.costs))
            )

    def plot(self, title, rows, key, time, rates):
        if rows:
            self.chart.title = title
            self.chart.setAccessibleName(title)
            self.chart.rates = rates
            self.chart.set_data(
                [r[key] for r in rows[-60:]],
                [r[time][5:16].replace("T", " ") for r in rows[-60:]],
            )
            self.chart.show()

    def fill(self, headers, rows):
        self.table.setAccessibleName(self.tabs.tabText(self.tabs.currentIndex()))
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, item in enumerate(row):
                self.table.setItem(
                    i, j, QTableWidgetItem(str(item) if item is not None else "—")
                )

    def review_storage(self):
        from PyQt6.QtWidgets import QInputDialog

        if self.owner.readonly:
            return
        days, ok = QInputDialog.getInt(
            self, "History cleanup", "Keep the last number of days", 365, 7, 3650
        )
        if not ok:
            return
        repo = self.owner.battery_health.repository
        answer = QMessageBox.question(
            self,
            "Delete older samples?",
            f"Delete battery readings older than {days} days? This permanently removes the corresponding session and plan data. Export a copy first.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.cleanup.setEnabled(False)

            def done(count):
                self.refresh()
                self.owner.status_bar.showMessage(
                    f"Removed {count} older battery samples", 5000
                )

            thread_pool.run_async(
                repo.cleanup_old_states,
                days,
                on_result=done,
                on_complete=lambda: self.cleanup.setEnabled(True),
                on_error=lambda msg: QMessageBox.warning(self, "Storage", msg),
            )

    def save(self):
        name, _ = QFileDialog.getSaveFileName(
            self,
            "Save sessions, plans and health",
            "battery-studio.json",
            "JSON (*.json)",
        )
        if name and self.data:
            try:
                atomic_text(name, json.dumps(self.data, indent=2))
            except OSError as error:
                QMessageBox.warning(self, "Export failed", str(error))
