"""Serialize desktop sample persistence without running SQLite in the event loop."""

from collections import deque

from PyQt6.QtCore import QObject, QTimer
from utils.thread_pool import thread_pool


class HistoryWriter(QObject):
    def __init__(self, health, parent):
        super().__init__(parent)
        self.health = health
        self.queue = deque()
        self.running = False
        self.retry = QTimer(self)
        self.retry.setSingleShot(True)
        self.retry.timeout.connect(self.pump)
        self.failures = self.dropped = 0

    def submit(self, item):
        if len(self.queue) >= 128:
            self.dropped += 1
            return
        self.queue.append((dict(item), self.health.generation))
        self.pump()

    def clear(self):
        self.health.clear_history()
        self.queue.clear()
        self.failures = self.dropped = 0
        self.retry.stop()

    def pump(self):
        if self.running or not self.queue or self.retry.isActive():
            return
        self.running = True
        pending = self.queue[0]

        def success(_):
            if self.queue and self.queue[0] is pending:
                self.queue.popleft()
                self.failures = 0

        def failure(message):
            if self.queue and self.queue[0] is pending:
                self.failures += 1
                self.retry.start(min(30000, 250 * 2 ** min(7, self.failures)))

        def done():
            self.running = False
            self.pump()

        def save():
            self.health.record_battery_state(*pending)
            return True

        thread_pool.run_async(
            save, on_result=success, on_error=failure, on_complete=done
        )
