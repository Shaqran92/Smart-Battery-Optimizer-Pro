"""Local diagnostics with an explicit allowlist of fields."""

import platform

from src.version import VERSION


def environment_report(repository):
    return {
        "version": VERSION,
        "os": platform.system(),
        "release": platform.release(),
        "python": platform.python_version(),
        "history_samples": repository.get_states_count() if repository else None,
    }
