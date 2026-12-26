# Tests package configuration

import os
import sys
from pathlib import Path

import pytest

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    from config import Config, config

    for key, value in vars(Config(tmp_path / ".battery_optimizer")).items():
        monkeypatch.setattr(config, key, value)
    from battery_health import BatteryHealth

    monkeypatch.setattr(BatteryHealth, "_windows_battery_cache", {})
    monkeypatch.setattr(BatteryHealth, "_cache_time", float("inf"))
