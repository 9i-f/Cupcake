# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""The screens: work areas and the list of monitors."""

import ctypes

from cupcake.config import IS_WIN


def work_area(root):
    if IS_WIN:
        try:
            class RECT(ctypes.Structure):
                _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
            r = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
            return r.l, r.t, r.r, r.b
        except Exception:
            pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 40


def list_monitors(root):
    """Every screen: {'id', 'n', 'work': (l, t, r, b) without the taskbar, 'rect', 'primary'}. Main screen first."""
    mons = []
    if IS_WIN:
        try:
            from ctypes import wintypes as wt
            user32 = ctypes.windll.user32

            class MONITORINFOEXW(ctypes.Structure):
                _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT),
                            ("dwFlags", wt.DWORD), ("szDevice", wt.WCHAR * 32)]
            CB = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wt.RECT), ctypes.c_void_p)
            user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

            def cb(hmon, hdc, rc, lp):
                mi = MONITORINFOEXW()
                mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
                if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    w, m = mi.rcWork, mi.rcMonitor
                    mons.append({"id": mi.szDevice, "work": (w.left, w.top, w.right, w.bottom),
                                 "rect": (m.left, m.top, m.right, m.bottom), "primary": bool(mi.dwFlags & 1)})
                return 1
            proc = CB(cb)
            user32.EnumDisplayMonitors(None, None, proc, 0)
        except Exception:
            mons = []
    if not mons:
        l, t, r, b = work_area(root)
        mons = [{"id": "main", "work": (l, t, r, b), "rect": (l, t, r, b), "primary": True}]
    mons.sort(key=lambda m: (not m["primary"], m["rect"][0], m["rect"][1]))
    for i, m in enumerate(mons):
        m["n"] = i + 1
    return mons
