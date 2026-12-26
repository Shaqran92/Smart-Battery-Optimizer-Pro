"""Shared version for the Windows application and the optional API."""

import json
from pathlib import Path

VERSION: str = json.loads(
    (Path(__file__).resolve().parent.parent / "version.json").read_text(
        encoding="utf-8"
    )
)["version"]
