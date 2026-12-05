"""Cheap system readings through the Win32 API (no psutil). Every call is a few microseconds.
On other systems every reading returns None and the cat simply ignores it."""
import ctypes
import sys
from ctypes import wintypes as wt

IS_WIN = sys.platform == "win32"


class _FT(ctypes.Structure):
    _fields_ = [("lo", wt.DWORD), ("hi", wt.DWORD)]

    def value(self):
        return (self.hi << 32) | self.lo


class _MEM(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class _POWER(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", wt.DWORD), ("BatteryFullLifeTime", wt.DWORD)]


class _LASTINPUT(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


class SysWatch:
    def __init__(self):
        self._prev = None
        self._exclude_fmt = None
        if IS_WIN:
            try:
                self._exclude_fmt = ctypes.windll.user32.RegisterClipboardFormatW(
                    "ExcludeClipboardContentFromMonitorProcessing")
            except Exception:
                pass

    def cpu(self):
        """Total CPU use in % since the previous call."""
        if not IS_WIN:
            return None
        try:
            i, k, u = _FT(), _FT(), _FT()
            ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u))
            cur = (i.value(), k.value() + u.value())  # kernel time includes idle time
            prev, self._prev = self._prev, cur
            if not prev:
                return None
            idle, total = cur[0] - prev[0], cur[1] - prev[1]
            return max(0.0, min(100.0, 100.0 * (total - idle) / total)) if total else None
        except Exception:
            return None

    def ram(self):
        if not IS_WIN:
            return None
        try:
            m = _MEM(); m.dwLength = ctypes.sizeof(_MEM)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return int(m.dwMemoryLoad)
        except Exception:
            return None

    def battery(self):
        """(percent, charging) or None when there is no battery."""
        if not IS_WIN:
            return None
        try:
            p = _POWER()
            ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
            if p.BatteryFlag == 128 or p.BatteryLifePercent == 255:  # no system battery / unknown
                return None
            return int(p.BatteryLifePercent), p.ACLineStatus == 1
        except Exception:
            return None

    def idle_seconds(self):
        """Seconds since the last keyboard/mouse input."""
        if not IS_WIN:
            return None
        try:
            li = _LASTINPUT(); li.cbSize = ctypes.sizeof(_LASTINPUT)
            ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
            return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0
        except Exception:
            return None

    def clipboard_seq(self):
        """Changes whenever the clipboard changes; lets us skip reading it otherwise."""
        if not IS_WIN:
            return None
        try:
            return ctypes.windll.user32.GetClipboardSequenceNumber()
        except Exception:
            return None

    def clipboard_private(self):
        """True when the copying app (e.g. a password manager) asked monitors to ignore it."""
        if not IS_WIN or not self._exclude_fmt:
            return False
        try:
            return bool(ctypes.windll.user32.IsClipboardFormatAvailable(self._exclude_fmt))
        except Exception:
            return False
