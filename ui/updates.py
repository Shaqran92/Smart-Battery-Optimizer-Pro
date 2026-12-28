"""Non-blocking update notices. No downloaded program is run automatically."""

import time
from pathlib import Path
from PyQt6.QtCore import QObject, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox
from config import config
from release_updates import WINDOW, check, version_tuple, stage_installer
from src.version import VERSION
from utils.thread_pool import thread_pool


class ReleaseMonitor(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.pending = self.manual = self.downloading = False
        self.latest = None
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.request)
        window.update_link.clicked.connect(self.offer)
        self.configure()

    def configure(self):
        self.timer.stop()
        if config.get("ui", "release_checks"):
            self.timer.start(15000)

    def request(self, manual=False):
        if self.window.closing or self.downloading:
            return
        self.manual = self.manual or manual
        if self.pending:
            return
        self.timer.stop()
        self.delay = 3600000
        self.pending = True
        if manual:
            self.window.status_bar.showMessage("Checking GitHub for updates…", 8000)
        thread_pool.run_async(
            check,
            config.config_dir / "latest-release.json",
            manual,
            on_result=self.received,
            on_error=self.failed,
            on_complete=self.finished,
        )

    def received(self, data):
        if self.window.closing or not (
            self.manual or config.get("ui", "release_checks")
        ):
            return
        self.delay = max(1000, int((WINDOW + data["checked"] - time.time()) * 1000))
        self.latest = data
        btn = self.window.update_link
        newer = version_tuple(data["tag"]) > version_tuple(VERSION)
        btn.setVisible(newer)
        if newer:
            btn.setText("Update to " + data["tag"])
            if self.manual:
                self.offer()
        elif self.manual:
            QMessageBox.information(
                self.window,
                "Software updates",
                f"Installed v{VERSION} · Latest public release {data['tag']}\nNo newer stable release is available.",
            )

    def failed(self, error):
        if self.manual and not self.window.closing:
            self.window.status_bar.showMessage(
                "GitHub unavailable. Try again later.", 8000
            )

    def finished(self):
        self.pending = self.manual = False
        if config.get("ui", "release_checks") and not self.window.closing:
            self.timer.start(self.delay)

    def offer(self):
        if not self.latest or self.downloading or self.window.closing:
            return
        tag = self.latest["tag"]
        if not self.latest["installer"]:
            self.window.open_project_page("/releases/tag/" + tag)
            return
        choice = QMessageBox.question(
            self.window,
            "Software update",
            f"Download the {tag} Windows installer from GitHub?\n\nThe app checks SHA256 and opens the download folder. Review the publisher before running the installer. Close Battery Pro first.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        self.downloading = True
        self.window.update_link.setEnabled(False)
        self.window.update_link.setText("Downloading…")

        def done(file):
            if not self.window.closing:
                QMessageBox.information(
                    self.window,
                    "Checksum matched",
                    f"Installer saved to {file}. A checksum does not verify the publisher.",
                )
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(file.parent)))

        def failed(error):
            if not self.window.closing:
                QMessageBox.warning(
                    self.window,
                    "Download failed",
                    "Could not download and verify the installer. Check your connection or view the release on GitHub.",
                )

        def finish():
            self.downloading = False
            self.window.update_link.setEnabled(True)
            self.window.update_link.setText("Update to " + tag)

        thread_pool.run_async(
            stage_installer,
            tag,
            Path.home() / ".battery_optimizer" / "updates",
            on_result=done,
            on_error=failed,
            on_complete=finish,
        )
