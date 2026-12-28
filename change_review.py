"""Read current Windows settings before presenting a change for review."""

import logging
import subprocess

log = logging.getLogger(__name__)


def read_volume():
    from comtypes import CoInitialize, CoUninitialize

    CoInitialize()
    try:
        from pycaw.pycaw import AudioUtilities

        return round(
            AudioUtilities.GetSpeakers().EndpointVolume.GetMasterVolumeLevelScalar()
            * 100
        )
    finally:
        CoUninitialize()


def read_brightness():
    try:
        import screen_brightness_control as sbc

        values = sbc.get_brightness()
    except ImportError:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness -ErrorAction Stop).CurrentBrightness",
            ],
            capture_output=True,
            check=True,
            timeout=5,
            text=True,
            creationflags=0x08000000,
        )
        values = [int(value) for value in result.stdout.split()]
    return values[0] if values and len(set(values)) == 1 else None


DC_SETTINGS = {
    "Processor limit on battery": ("SUB_PROCESSOR", "PROCTHROTTLEMAX"),
    "Wi-Fi saving mode": (
        "19cbb8fa-5279-450e-9fac-8a3d5fedd0c1",
        "12bbebe6-58d6-4636-95bb-3217ef867c1a",
    ),
}
PLANS = {
    "Power Saver": "a1841308-3541-4fab-bc81-f71556f20b4a",
    "Balanced": "381b4222-f694-41f0-9685-ff5bb260df2e",
    "High performance": "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c",
}


def capture(optimizer, targets):
    before = {}
    readers = {
        "Plan": optimizer.active_plan,
        "Brightness": read_brightness,
        "Volume": read_volume,
    }
    for name in targets:
        try:
            if name in DC_SETTINGS:
                plan = PLANS.get(targets.get("Plan")) or optimizer.active_plan()
                before[name] = (
                    plan,
                    optimizer.power_indices(*DC_SETTINGS[name], plan)[1],
                )
            else:
                before[name] = readers[name]()
        except Exception:
            log.exception("Could not read %s for preview", name)
            before[name] = None
    if "Brightness" in targets:
        try:
            plan = PLANS.get(targets.get("Plan")) or (PLANS["Power Saver"] if targets.get("Plan") == "Windows Power Saver" else optimizer.active_plan())
            before["Display policy"] = (plan,*optimizer.power_indices("7516b95f-f776-4464-8c53-06167f40cc99","f1fbfde2-a960-4165-9f88-50667911ce96",plan))
        except Exception:
            before["Display policy"] = None
    return before


def describe(before, targets):
    lines = []
    for key, target in targets.items():
        suffix = "" if key in ("Plan", "Wi-Fi saving mode") else "%"
        current = before.get(key)
        if key in DC_SETTINGS and current is not None:
            current = current[1]
        old = "unknown (cannot restore)" if current is None else f"{current}{suffix}"
        lines.append(f"{key}: {old} → {target}{suffix}")
    if "Display policy" in before:
        policy = before["Display policy"]
        lines.append(f"Display policy · AC {policy[1]}% / battery {policy[2]}%" if policy else "Policy fallback disabled · no snapshot")
    return "\n".join(lines)


def restore(optimizer, saved):
    setters = {
        "Plan": optimizer.activate_plan,
        "Brightness": optimizer.reduce_screen_brightness,
        "Volume": optimizer.set_volume_level,
    }
    restored = True
    for key, value in list(saved.items()):
        try:
            if key == "Display policy":
                ok = optimizer.set_display_policy(*value)
            elif key in DC_SETTINGS:
                scheme, index = value
                ok = optimizer.set_dc_limit(*DC_SETTINGS[key], index, scheme)
            else:
                ok = setters[key](value)
            if ok:
                del saved[key]
                continue
        except Exception:
            log.exception("Restore failed for %s", key)
        restored = False
    return restored
