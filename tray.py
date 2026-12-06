"""Cupcake's icon in the Windows notification area (the "hidden icons" arrow), with plain ctypes.

A hidden window receives the icon's clicks. Tk's own event loop already pumps Windows messages for this thread,
so no extra thread or library is needed. The window procedure must never call into tkinter (tk is busy
dispatching the message and calling it again from inside would lock up and kill the app), so clicks are only
queued here and the app picks them up with poll(). Also writes Cupcake's .ico (used for the tray and the exe).
"""
import ctypes
import os
from collections import deque
import struct
import sys

import cupcake_art as ART

IS_WIN = sys.platform == "win32"


# ---------------------------------------------------------------- the icon file
def _face(size):
    """Cupcake's face cropped from her sitting frame, scaled to size x size (nearest neighbour)."""
    g = ART.render("sit")
    # head region of the sitting frame
    x0, y0, w = (ART.OX + 2 - 9, 4, 19) if ART.PET == "Duck" else (ART.OX + 1 - 11, 0, 23)
    crop = [[(g[y][x] if 0 <= y < ART.FH and 0 <= x < ART.FW else None) for x in range(x0, x0 + w)] for y in range(y0, y0 + w)]
    return [[crop[int(y * w / size)][int(x * w / size)] for x in range(size)] for y in range(size)]


def write_ico(path, sizes=(16, 24, 32, 48, 64, 256)):
    images = []
    for s in sizes:
        px = _face(s)
        rows = []
        for y in range(s - 1, -1, -1):          # bottom-up BGRA
            row = bytearray()
            for x in range(s):
                c = px[y][x]
                if c:
                    v = int(c[1:], 16)
                    row += bytes(((v) & 255, (v >> 8) & 255, (v >> 16) & 255, 255))
                else:
                    row += b"\0\0\0\0"
            rows.append(bytes(row))
        mask_row = ((s + 31) // 32) * 4
        data = struct.pack("<IiiHHIIiiII", 40, s, s * 2, 1, 32, 0, 0, 0, 0, 0, 0) + b"".join(rows) + b"\0" * (mask_row * s)
        images.append((s, data))
    out = struct.pack("<HHH", 0, 1, len(images))
    off = 6 + 16 * len(images)
    for s, data in images:
        out += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), off)
        off += len(data)
    with open(path, "wb") as f:
        f.write(out + b"".join(d for _, d in images))
    return path


# ---------------------------------------------------------------- the tray icon
class Tray:
    WM_TRAY = 0x8000 + 1          # WM_APP + 1
    WM_LBUTTONUP, WM_RBUTTONUP, WM_LBUTTONDBLCLK = 0x0202, 0x0205, 0x0203

    def __init__(self, ico_path, tip, on_left, on_right):
        self.ok = False
        self.queue = deque()
        self.on_left, self.on_right = on_left, on_right
        if not IS_WIN:
            return
        try:
            self._setup(ico_path, tip, on_left, on_right)
            self.ok = True
        except Exception:
            self.ok = False

    def _setup(self, ico_path, tip, on_left, on_right):
        from ctypes import wintypes as wt
        u, sh, k = ctypes.windll.user32, ctypes.windll.shell32, ctypes.windll.kernel32
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
        u.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u.LoadImageW.restype = wt.HANDLE
        u.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
        self.u, self.sh = u, sh
        self.taskbar_msg = u.RegisterWindowMessageW("TaskbarCreated")

        def proc(hwnd, msg, wp, lp):
            try:
                if msg == self.WM_TRAY:
                    ev = lp & 0xFFFF
                    if ev == self.WM_LBUTTONUP:
                        self.queue.append("left")      # only queue: no tkinter calls in here
                    elif ev == self.WM_RBUTTONUP:
                        self.queue.append("right")
                    return 0
                if msg == self.taskbar_msg:            # Explorer restarted: put the icon back
                    self.queue.append("readd")
                    return 0
            except Exception:
                return 0
            return u.DefWindowProcW(hwnd, msg, wp, lp)
        self._proc = WNDPROC(proc)   # keep a reference, or Python frees it and Windows crashes

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                        ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR)]
        hinst = k.GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.lpszClassName = "CupcakeTrayWindow"
        u.RegisterClassW(ctypes.byref(wc))
        # a hidden top-level window (not message-only, so it also hears "TaskbarCreated")
        self.hwnd = u.CreateWindowExW(0, "CupcakeTrayWindow", "Cupcake tray", 0, 0, 0, 0, 0, None, None, hinst, None)
        cx = u.GetSystemMetrics(49) or 16      # SM_CXSMICON
        self.hicon = u.LoadImageW(None, ico_path, 1, cx, cx, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE

        class NOTIFYICONDATAW(ctypes.Structure):
            _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
                        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
                        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
                        ("uVersion", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
                        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wt.HICON)]
        self.nid = NOTIFYICONDATAW()
        self.nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        self.nid.hWnd = self.hwnd
        self.nid.uID = 1
        self.nid.uFlags = 0x1 | 0x2 | 0x4       # NIF_MESSAGE | NIF_ICON | NIF_TIP
        self.nid.uCallbackMessage = self.WM_TRAY
        self.nid.hIcon = self.hicon
        self.nid.szTip = tip[:127]
        self._add()

    def poll(self):
        """Call from the tk loop: runs the clicks that came in since last time."""
        while self.queue:
            ev = self.queue.popleft()
            try:
                if ev == "left":
                    self.on_left()
                elif ev == "right":
                    self.on_right()
                elif ev == "readd":
                    self._add()
            except Exception:
                pass

    def _add(self):
        self.sh.Shell_NotifyIconW(0, ctypes.byref(self.nid))   # NIM_ADD

    def set_tip(self, tip):
        if self.ok:
            self.nid.szTip = tip[:127]
            self.sh.Shell_NotifyIconW(1, ctypes.byref(self.nid))  # NIM_MODIFY

    def set_icon(self, ico_path):
        if not self.ok:
            return
        cx = self.u.GetSystemMetrics(49) or 16
        h = self.u.LoadImageW(None, ico_path, 1, cx, cx, 0x10)
        if h:
            old, self.hicon = self.hicon, h
            self.nid.hIcon = h
            self.sh.Shell_NotifyIconW(1, ctypes.byref(self.nid))   # NIM_MODIFY
            try:
                self.u.DestroyIcon(old)
            except Exception:
                pass

    def foreground(self):
        """Menus opened from the tray need our app in front, or they won't close when you click away."""
        if self.ok:
            self.u.SetForegroundWindow(self.hwnd)

    def remove(self):
        if self.ok:
            try:
                self.sh.Shell_NotifyIconW(2, ctypes.byref(self.nid))   # NIM_DELETE
                self.u.DestroyWindow(self.hwnd)
            except Exception:
                pass
            self.ok = False


def cursor_pos():
    if IS_WIN:
        from ctypes import wintypes as wt
        pt = wt.POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    return None


if __name__ == "__main__":   # used by build_exe.bat to make the exe icon
    print(write_ico(sys.argv[1] if len(sys.argv) > 1 else "cupcake.ico"))
