"""Local recovery journal and deployment controls."""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path


def monitoring_only():
    return os.getenv("SBOP_MONITOR_ONLY", "").lower() in {"1", "true", "yes", "on"}


def atomic_text(path, text, encoding="utf-8"):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with temp.open("w", encoding=encoding, newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Journal:
    def __init__(self):
        self.file = Path.home() / ".battery_optimizer" / "changes.json"
        self.file.parent.mkdir(exist_ok=True, parents=True)
        self.entries = []
        self.error = False
        if self.file.exists():
            try:
                rows = json.loads(self.file.read_text(encoding="utf8"))
                if not isinstance(rows, list) or any(
                    not isinstance(r, dict)
                    or not isinstance(r.get("remaining"), dict)
                    or not isinstance(r.get("targets"), dict)
                    or not isinstance(r.get("status"), str)
                    or not isinstance(r.get("time"), str)
                    for r in rows
                ):
                    raise ValueError()
                self.entries = rows
            except (OSError, ValueError):
                self.error = True

    def commit(self, rows):
        if self.error:
            raise OSError(
                "Recovery history is unreadable. Back up and repair changes.json."
            )
        atomic_text(self.file, json.dumps(rows[-100:], indent=2))
        self.entries = rows[-100:]

    def begin(self, saved, targets):
        self.commit(
            self.entries
            + [
                dict(
                    time=datetime.now().isoformat(timespec="seconds"),
                    before=saved.copy(),
                    remaining=saved.copy(),
                    targets=targets.copy(),
                    status="Reviewed",
                )
            ]
        )

    def finish(self, status, remaining):
        if self.entries:
            self.commit(
                self.entries[:-1]
                + [dict(self.entries[-1], status=status, remaining=remaining.copy())]
            )
