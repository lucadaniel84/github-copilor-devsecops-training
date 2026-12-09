#!/usr/bin/env python3
"""Print the system uptime in a human-readable format."""

import platform
import re
import subprocess
import time


def get_uptime_seconds():
    system = platform.system()

    if system == "Linux":
        with open("/proc/uptime", encoding="ascii") as uptime_file:
            return float(uptime_file.read().split()[0])

    if system == "Windows":
        import ctypes

        return ctypes.windll.kernel32.GetTickCount64() / 1000

    if system == "Darwin":
        boot_time = subprocess.check_output(
            ["sysctl", "-n", "kern.boottime"], text=True
        )
        match = re.search(r"sec = (\d+)", boot_time)
        if match:
            return time.time() - int(match.group(1))
        raise RuntimeError("Could not determine the system boot time")

    raise NotImplementedError(f"Uptime is not supported on {system}")


def format_uptime(seconds):
    total_seconds = int(seconds)
    days, remainder = divmod(total_seconds, 24 * 60 * 60)
    hours, remainder = divmod(remainder, 60 * 60)
    minutes, seconds = divmod(remainder, 60)

    parts = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    if not parts or seconds:
        parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")
    return ", ".join(parts)


if __name__ == "__main__":
    print(f"System uptime: {format_uptime(get_uptime_seconds())}")
