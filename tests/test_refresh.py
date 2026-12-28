"""Stable release checks and user-controlled downloads."""

import hashlib
from io import BytesIO
from unittest.mock import Mock

import pytest

import release_updates as releases


def test_stable_versions():
    assert releases.version_tuple("v5.0.10") > releases.version_tuple("5.0.2")
    for bad in ("../v6.0.0", "v5.0.1-beta", "v5", None):
        with pytest.raises(ValueError):
            releases.version_tuple(bad)


def test_check_cache_and_offline(tmp_path, monkeypatch):
    path = tmp_path / "cache.json"
    now = 1000000
    clock = Mock(return_value=now)
    monkeypatch.setattr(releases, "time", Mock(time=clock))
    data = {"tag": "v6.0.0", "installer": True, "checked": now}
    fetch = Mock(side_effect=[data, OSError("offline"), data])
    monkeypatch.setattr(releases, "fetch_latest", fetch)
    assert releases.check(path) == data
    assert releases.check(path) == data
    fetch.assert_called_once()
    with pytest.raises(OSError):
        releases.check(path, force=True)
    assert releases.check(path) == data
    clock.return_value += releases.WINDOW
    assert releases.check(path) == data
    assert fetch.call_count == 3


@pytest.mark.parametrize("valid", [True, False])
def test_verified_download(tmp_path, monkeypatch, valid):
    tag = "v6.0.0"
    name = releases.installer_name(tag)
    data = b"test payload"
    digest = hashlib.sha256(data).hexdigest()
    request = Mock(
        side_effect=[
            BytesIO(f"{digest}  {name}\n".encode()),
            BytesIO(data if valid else b"partial"),
        ]
    )
    monkeypatch.setattr(releases, "urlopen", request)
    with pytest.raises(ValueError):
        releases.stage_installer("v4.1.1", tmp_path)
    request.assert_not_called()
    if valid:
        assert releases.stage_installer(tag, tmp_path).read_bytes() == data
    else:
        with pytest.raises(ValueError, match="checksum mismatch"):
            releases.stage_installer(tag, tmp_path)
        assert not list(tmp_path.iterdir())


def test_background_notice_and_opt_out(qtbot, monkeypatch):
    from PyQt6.QtWidgets import QMainWindow, QPushButton

    from ui import updates

    widget = QMainWindow()
    qtbot.addWidget(widget)
    widget.update_link = QPushButton(widget)
    widget.closing = False
    enabled = Mock(return_value=True)
    monkeypatch.setattr(updates, "config", Mock(get=enabled))
    monitor = updates.ReleaseMonitor(widget)
    assert monitor.timer.isActive()
    for tag, hidden in [("v4.1.1", True), ("v6.0.0", False)]:
        monitor.received(
            {"checked": updates.time.time(), "tag": tag, "installer": True}
        )
        assert widget.update_link.isHidden() == hidden
    monitor.finished()
    assert monitor.timer.interval() > 21000000
    enabled.return_value = False
    monitor.configure()
    assert not monitor.timer.isActive()
