"""Check stable releases and stage only the official matching Windows installer."""

import hashlib
import json
import re
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen

from operations import atomic_text
from src.version import VERSION

PROJECT = "Shaqran92/Smart-Battery-Optimizer-Pro"
LATEST = f"https://api.github.com/repos/{PROJECT}/releases/latest"
WINDOW = 6 * 3600


def version_tuple(tag):
    if not isinstance(tag, str) or not re.fullmatch(
        r"v?[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", tag
    ):
        raise ValueError("Invalid stable release version")
    return tuple(int(n) for n in tag.removeprefix("v").split("."))


def installer_name(tag):
    version_tuple(tag)
    return f"SmartBatteryOptimizer_Setup_{tag}.exe"


def fetch_latest():
    req = Request(
        LATEST,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Smart-Battery-Optimizer/{VERSION}",
        },
    )
    with urlopen(req, timeout=8) as response:
        data = json.loads(response.read(1024 * 1024))
    if data.get("draft") or data.get("prerelease"):
        raise ValueError("No stable release")
    tag = data["tag_name"]
    version_tuple(tag)
    if not tag.startswith("v"):
        raise ValueError("Invalid release tag")
    names = {asset["name"] for asset in data["assets"] if asset["state"] == "uploaded"}
    return {
        "tag": tag,
        "installer": {installer_name(tag), "SHA256SUMS.txt"} <= names,
        "checked": time.time(),
    }


def cached_release(path):
    try:
        data = json.loads(path.read_text(encoding="utf8"))
        version_tuple(data["tag"])
        if (
            data["tag"].startswith("v")
            and isinstance(data["installer"], bool)
            and 0 <= time.time() - data["checked"] < WINDOW
        ):
            return data
    except (OSError, TypeError, KeyError, ValueError):
        pass
    return None


def check(path, force=False):
    if not force:
        recent = cached_release(path)
        if recent:
            return recent
    current = fetch_latest()
    try:
        atomic_text(path, json.dumps(current))
    except OSError:
        pass
    return current


def stage_installer(tag, folder):
    if version_tuple(tag) <= version_tuple(VERSION) or not tag.startswith("v"):
        raise ValueError("This release is not newer")
    name = installer_name(tag)
    base = f"https://github.com/{PROJECT}/releases/download/{tag}/"
    with urlopen(base + "SHA256SUMS.txt", timeout=10) as response:
        manifest = response.read(16384).decode("utf-8-sig")
    hashes = [
        line.split()[0]
        for line in manifest.splitlines()
        if re.fullmatch(r"[0-9a-fA-F]{64}\s+" + re.escape(name), line)
    ]
    if len(hashes) != 1:
        raise ValueError("Installer checksum unavailable")
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
        tmp = Path(out.name)
    try:
        digest = hashlib.sha256()
        with urlopen(base + name, timeout=25) as response, tmp.open("wb") as output:
            while chunk := response.read(262144):
                if output.tell() + len(chunk) > 256 * 1024 * 1024:
                    raise ValueError("Unexpected size")
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != hashes[0].lower():
            raise ValueError("Installer checksum mismatch")
        target = folder / name
        tmp.replace(target)
        return target
    finally:
        tmp.unlink(missing_ok=True)
