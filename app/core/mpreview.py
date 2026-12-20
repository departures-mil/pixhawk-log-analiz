"""Read the DataFlash file held by Mission Planner's Review a Log window."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import subprocess
import sys

_TITLE = re.compile(r'^Log Browser - (.+\.(?:bin|log))(?: - .*)?$', re.I)


def _device_files(pid):
    import psutil

    try:
        return [item.path for item in psutil.Process(pid).open_files()]
    except psutil.AccessDenied:
        # A deleted unrelated handle can make psutil's public path filter fail.
        from psutil import _psutil_windows

        volumes = []
        for drive in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            name = drive + ':'
            target = ctypes.create_unicode_buffer(2048)
            if ctypes.windll.kernel32.QueryDosDeviceW(name, target, len(target)):
                volumes.append((target.value + '\\', name + '\\'))
        return [
            mount + path[len(device):]
            for path in _psutil_windows.proc_open_files(pid)
            for device, mount in volumes
            if path.casefold().startswith(device.casefold())
        ]


def active_log(preferred=0):
    """Return (window handle, visible filename, exact path or None)."""
    if sys.platform != 'win32':
        return None
    import psutil

    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = wintypes.HWND
    windows = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def collect(hwnd, unused):
        if not user.IsWindowVisible(hwnd):
            return True
        title = ctypes.create_unicode_buffer(user.GetWindowTextLengthW(hwnd) + 1)
        user.GetWindowTextW(hwnd, title, len(title))
        match = _TITLE.fullmatch(title.value)
        if match:
            pid = wintypes.DWORD()
            user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            windows.append((hwnd, pid.value, match[1]))
        return True

    user.EnumWindows(collect, 0)
    foreground = user.GetForegroundWindow()
    windows.sort(key=lambda window: (window[0] != foreground, window[0] != preferred))
    for hwnd, pid, name in windows:
        try:
            if psutil.Process(pid).name().casefold() != 'missionplanner.exe':
                continue
            paths = {os.path.normcase(p): p for p in _device_files(pid)
                     if Path(p).name.casefold() == name.casefold() and os.path.isfile(p)}
            return hwnd, name, next(iter(paths.values())) if len(paths) == 1 else None
        except (psutil.Error, OSError):
            continue
    return None


def arrange(mission, pixhawk):
    """Fit both windows into Mission Planner's current monitor work area."""
    class MonitorInfo(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('monitor', wintypes.RECT),
                    ('work', wintypes.RECT), ('flags', wintypes.DWORD)]

    user = ctypes.windll.user32
    user.MonitorFromWindow.argtypes = (wintypes.HWND, wintypes.DWORD)
    user.MonitorFromWindow.restype = wintypes.HMONITOR
    monitor = user.MonitorFromWindow(mission, 2)
    data = MonitorInfo(ctypes.sizeof(MonitorInfo))
    if not user.GetMonitorInfoW(monitor, ctypes.byref(data)):
        return False
    r = data.work
    w, h = r.right - r.left, r.bottom - r.top
    left = round(w * .58)
    user.ShowWindow(mission, 9)
    for hwnd, x, width in ((mission, r.left, left), (pixhawk, r.left + left, w - left)):
        user.SetWindowPos(wintypes.HWND(hwnd), None, x, r.top, width, h, 0x0014)
    return True


def plot_fields(path, preferred, fields, replace=False):
    """Check matching field nodes in the Review a Log window for this exact file."""
    match = active_log(preferred)
    if not match or not match[2] or not os.path.samefile(path, match[2]):
        raise RuntimeError('The same log must be open in Mission Planner Review a Log.')
    valid = [field for field in fields if re.fullmatch(r'\w+(?:\[\d+\])?\.\w+', field, re.ASCII)]
    if not valid and not replace:
        return []
    script = Path(__file__).resolve().parents[1] / 'data' / 'mp_review_plot.ps1'
    shell = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    args = [str(shell), '-NoProfile', '-NonInteractive', '-File', str(script),
            '-Window', str(match[0]), '-LogName', match[1]]
    if valid:
        args.extend(('-Fields', ';'.join(valid)))
    if replace:
        args.append('-ReplaceGraph')
    result = subprocess.run(args,
                            capture_output=True, text=True, errors='replace', timeout=22,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise RuntimeError(result.stderr.strip().splitlines()[0] if result.stderr else 'Review a Log could not plot the fields.')
    return [line for line in result.stdout.splitlines() if line in valid]
