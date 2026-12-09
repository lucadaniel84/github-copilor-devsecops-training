#!/usr/bin/env python3
"""Print system uptime in a human-readable format."""

import math
import platform
import re
import subprocess
import time
from pathlib import Path


class UptimeError(RuntimeError):
    """Raised when system uptime cannot be retrieved or validated."""


def _validate_seconds(value):
    """Return a validated, non-negative uptime value as a float."""
    try:
        seconds = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise UptimeError("Uptime value is not a valid number") from exc

    if not math.isfinite(seconds) or seconds < 0:
        raise UptimeError("Uptime value must be finite and non-negative")
    return seconds


def _linux_uptime():
    """Read uptime from the kernel-provided procfs file."""
    try:
        fields = Path("/proc/uptime").read_text(encoding="ascii").split()
        if not fields:
            raise UptimeError("The uptime file is empty")
        return _validate_seconds(fields[0])
    except OSError as exc:
        raise UptimeError("Could not read /proc/uptime") from exc


def _windows_uptime():
    """Get uptime from the Windows kernel API."""
    try:
        import ctypes

        get_tick_count64 = ctypes.windll.kernel32.GetTickCount64
        get_tick_count64.restype = ctypes.c_ulonglong
        return _validate_seconds(get_tick_count64() / 1000)
    except (AttributeError, OSError) as exc:
        raise UptimeError("Could not retrieve uptime using the Windows API") from exc


def _macos_uptime():
    """Get boot time using the system sysctl utility with a timeout."""
    try:
        result = subprocess.run(
            ["/usr/sbin/sysctl", "-n", "kern.boottime"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
            shell=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise UptimeError("Could not retrieve boot time using sysctl") from exc

    match = re.search(r"\bsec\s*=\s*(\d+)\b", result.stdout)
    if match is None:
        raise UptimeError("Could not parse the system boot time")

    return _validate_seconds(time.time() - int(match.group(1)))


def get_uptime_seconds():
    """Return system uptime in seconds, or raise UptimeError on failure."""
    try:
        system = platform.system()
    except Exception as exc:
        raise UptimeError("Could not determine the operating system") from exc

    handlers = {
        "Linux": _linux_uptime,
        "Windows": _windows_uptime,
        "Darwin": _macos_uptime,
    }
    handler = handlers.get(system)
    if handler is None:
        raise UptimeError(f"Uptime is not supported on {system!r}")

    return _validate_seconds(handler())


def format_uptime(seconds):
    """Format non-negative seconds as days, hours, minutes, and seconds."""
    total_seconds = int(_validate_seconds(seconds))
    days, remainder = divmod(total_seconds, 24 * 60 * 60)
    hours, remainder = divmod(remainder, 60 * 60)
    minutes, remaining_seconds = divmod(remainder, 60)

    parts = []
    for value, unit in (
        (days, "day"),
        (hours, "hour"),
        (minutes, "minute"),
        (remaining_seconds, "second"),
    ):
        if value or not parts:
            parts.append(f"{value} {unit}{'' if value == 1 else 's'}")
    return ", ".join(parts)


def main():
    """Print uptime and return a process status code."""
    try:
        uptime = get_uptime_seconds()
        print(f"System uptime: {format_uptime(uptime)}")
        return 0
    except UptimeError as exc:
        print(f"Error: {exc}")
        return 1
    except (KeyboardInterrupt, BrokenPipeError):
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
