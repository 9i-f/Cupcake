# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Keeping her windows on the desktop (under apps, visible after Win+D) or always on top."""

import ctypes
import os

from cupcake.config import IS_WIN


_W32 = {}


def _w32():
    """Private ctypes prototypes for the layering calls (so other modules' windll settings are not touched)."""
    if not _W32 and IS_WIN:
        from ctypes import wintypes as W
        u = ctypes.windll.user32
        P = lambda name, res, *a: ctypes.WINFUNCTYPE(res, *a)((name, u))
        _W32.update(
            root=P("GetAncestor", W.HWND, W.HWND, W.UINT),
            pos=P("SetWindowPos", W.BOOL, W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT),
            fg=P("GetForegroundWindow", W.HWND),
            cls=P("GetClassNameW", ctypes.c_int, W.HWND, W.LPWSTR, ctypes.c_int),
            rel=P("GetWindow", W.HWND, W.HWND, W.UINT),
            exstyle=P("GetWindowLongW", W.LONG, W.HWND, ctypes.c_int),
            iconic=P("IsIconic", W.BOOL, W.HWND),
            show=P("ShowWindow", W.BOOL, W.HWND, ctypes.c_int),
            pid=P("GetWindowThreadProcessId", W.DWORD, W.HWND, ctypes.POINTER(ctypes.c_ulong)),
            valid=P("IsWindow", W.BOOL, W.HWND),
            visible=P("IsWindowVisible", W.BOOL, W.HWND),
            find=P("FindWindowW", W.HWND, W.LPCWSTR, W.LPCWSTR),
            findex=P("FindWindowExW", W.HWND, W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR),
        )
    return _W32


_DESK = {"hwnd": None}


def desktop_view():
    """The top-level window that holds the desktop icons (Progman, or a WorkerW on some Windows versions).
    Win+D ("Show desktop") brings this window to the front."""
    D = _w32()
    h = _DESK["hwnd"]
    if h and D["valid"](h) and D["findex"](h, None, "SHELLDLL_DefView", None):
        return h
    h = None
    prog = D["find"]("Progman", None)
    if prog and D["findex"](prog, None, "SHELLDLL_DefView", None):
        h = prog
    else:
        w = D["findex"](None, None, "WorkerW", None)
        for _ in range(64):
            if not w:
                break
            if D["findex"](w, None, "SHELLDLL_DefView", None):
                h = w
                break
            w = D["findex"](None, w, "WorkerW", None)
    _DESK["hwnd"] = h or prog
    return _DESK["hwnd"]


def _class_of(hwnd):
    buf = ctypes.create_unicode_buffer(64)
    _w32()["cls"](hwnd, buf, 64)
    return buf.value


def _mine(hwnd):
    pid = ctypes.c_ulong(0)
    _w32()["pid"](hwnd, ctypes.byref(pid))
    return pid.value == os.getpid()


def _is_above(hwnd, other):
    """True if hwnd is somewhere above `other` in the window stack."""
    D = _w32()
    h = D["rel"](hwnd, 2)           # GW_HWNDNEXT: walk down from hwnd
    for _ in range(3000):
        if not h:
            return False
        if h == other:
            return True
        h = D["rel"](h, 2)
    return False


def _right_above(hwnd, desk):
    """True if hwnd sits just above `desk`, with only her own or invisible windows in between."""
    D = _w32()
    h = D["rel"](desk, 3)           # GW_HWNDPREV: walk up from the desktop
    for _ in range(200):
        if not h:
            return False
        if h == hwnd:
            return True
        if D["visible"](h) and not _mine(h):
            return False
        h = D["rel"](h, 3)
    return False


def set_layer(win, on_top):
    """on_top=False keeps the window directly above the desktop: every app window covers it, and when
    Win+D ("Show desktop") brings the desktop to the front, she comes along instead of vanishing.
    Menus, the taskbar and other pop-ups don't move her (no flicker). on_top=True floats it above everything."""
    try:
        if getattr(win, "_dc_top", None) != bool(on_top):
            win.attributes("-topmost", bool(on_top))
            win._dc_top = bool(on_top)
        if not IS_WIN:
            if not on_top:
                win.lower()
            return
        D = _w32()
        hwnd = D["root"](win.winfo_id(), 2)  # GA_ROOT
        if not hwnd:
            return
        if D["iconic"](hwnd):        # minimized by "Show desktop" / "minimize all": come back, without taking focus
            D["show"](hwnd, 4)       # SW_SHOWNOACTIVATE
        if on_top:
            return
        flags = 0x0001 | 0x0002 | 0x0010 | 0x0200   # NOSIZE | NOMOVE | NOACTIVATE | NOOWNERZORDER
        desk = desktop_view()
        fg = D["fg"]()
        if fg and fg != desk and _class_of(fg) in ("WorkerW", "Progman") and (not desk or _is_above(fg, desk)):
            desk = fg                # a desktop window was raised in front of the icon window: stay above that one
        if not desk:
            D["pos"](hwnd, 1, 0, 0, 0, 0, flags)    # HWND_BOTTOM (no desktop window found)
            return
        if _right_above(hwnd, desk):
            return                                  # already in place: leave her be (no flicker)
        after = D["rel"](desk, 3)                   # the window just above the desktop: go right under it
        if after and D["exstyle"](after, -20) & 0x8:   # it's topmost (the taskbar): use HWND_TOP instead,
            after = None                            # so she never becomes topmost herself
        D["pos"](hwnd, after or 0, 0, 0, 0, 0, flags)
    except Exception:
        pass
