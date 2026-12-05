"""Read and move the real Windows desktop icons (the shell's SysListView32).

Item text, positions and rects live in Explorer's process, so reads go through a small
buffer allocated inside explorer.exe (VirtualAllocEx + ReadProcessMemory). Everything is
wrapped so that on any failure `available` is False and the app falls back to fake icons.
"""
import ctypes
import sys
from ctypes import wintypes as wt

IS_WIN = sys.platform == "win32"

LVM_FIRST = 0x1000
LVM_GETITEMCOUNT = LVM_FIRST + 4
LVM_GETITEMRECT = LVM_FIRST + 14
LVM_SETITEMPOSITION = LVM_FIRST + 15
LVM_GETITEMPOSITION = LVM_FIRST + 16
LVM_GETEXTENDEDLISTVIEWSTYLE = LVM_FIRST + 55
LVM_SETEXTENDEDLISTVIEWSTYLE = LVM_FIRST + 54
LVM_GETITEMTEXTW = LVM_FIRST + 115
LVM_REDRAWITEMS = LVM_FIRST + 21
LVS_AUTOARRANGE = 0x0100
LVS_EX_SNAPTOGRID = 0x00080000
LVIR_ICON = 1
LVIF_TEXT = 1
GWL_STYLE = -16

PROCESS_VM_OPERATION = 0x0008
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_QUERY_INFORMATION = 0x0400
MEM_COMMIT, MEM_RESERVE, MEM_RELEASE = 0x1000, 0x2000, 0x8000
PAGE_READWRITE = 0x04

BUF = 4096
TEXT_OFF = 1024  # text buffer offset inside the remote block


class LVITEMW(ctypes.Structure):
    _fields_ = [
        ("mask", wt.UINT), ("iItem", ctypes.c_int), ("iSubItem", ctypes.c_int),
        ("state", wt.UINT), ("stateMask", wt.UINT), ("pszText", ctypes.c_void_p),
        ("cchTextMax", ctypes.c_int), ("iImage", ctypes.c_int), ("lParam", ctypes.c_void_p),
        ("iIndent", ctypes.c_int), ("iGroupId", ctypes.c_int), ("cColumns", wt.UINT),
        ("puColumns", ctypes.c_void_p), ("piColFmt", ctypes.c_void_p), ("iGroup", ctypes.c_int),
    ]


class DesktopIcons:
    def __init__(self):
        self.available = False
        self.reason = ""
        self.lv = None
        self.hproc = None
        self.remote = None
        self.saved_ex = None
        if not IS_WIN:
            self.reason = "not Windows"
            return
        try:
            self._setup()
        except Exception as ex:  # pragma: no cover
            self.reason = f"setup failed: {ex}"
            self.available = False

    # ------------------------------------------------------------ setup
    def _setup(self):
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        self.u, self.k = u, k
        u.FindWindowW.restype = wt.HWND
        u.FindWindowExW.restype = wt.HWND
        u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
        u.SendMessageW.restype = ctypes.c_ssize_t
        u.SendMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
        u.GetWindowLongW.restype = ctypes.c_long
        k.OpenProcess.restype = wt.HANDLE
        k.VirtualAllocEx.restype = ctypes.c_void_p
        k.VirtualAllocEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD, wt.DWORD]
        k.VirtualFreeEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wt.DWORD]
        k.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k.WriteProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

        self.lv = self._find_listview()
        if not self.lv:
            self.reason = "desktop list view not found"
            return
        pid = wt.DWORD()
        u.GetWindowThreadProcessId(self.lv, ctypes.byref(pid))
        self.hproc = k.OpenProcess(PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_QUERY_INFORMATION,
                                   False, pid.value)
        if not self.hproc:
            self.reason = "cannot open explorer process"
            return
        self.remote = k.VirtualAllocEx(self.hproc, None, BUF, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE)
        if not self.remote:
            self.reason = "cannot allocate in explorer"
            return
        self.available = True

    def _find_listview(self):
        u = self.u
        progman = u.FindWindowW("Progman", None)
        defview = u.FindWindowExW(progman, None, "SHELLDLL_DefView", None) if progman else None
        if not defview:
            w = None
            while True:  # icons can live under a WorkerW window instead
                w = u.FindWindowExW(None, w, "WorkerW", None)
                if not w:
                    break
                defview = u.FindWindowExW(w, None, "SHELLDLL_DefView", None)
                if defview:
                    break
        if not defview:
            return None
        return u.FindWindowExW(defview, None, "SysListView32", None)

    def close(self):
        self.restore_snap()
        if self.remote and self.hproc:
            try:
                self.k.VirtualFreeEx(self.hproc, self.remote, 0, MEM_RELEASE)
            except Exception:
                pass
        if self.hproc:
            try:
                self.k.CloseHandle(self.hproc)
            except Exception:
                pass
        self.remote = self.hproc = None
        self.available = False

    # ------------------------------------------------------------ remote memory
    def _write(self, off, data: bytes):
        n = ctypes.c_size_t()
        buf = ctypes.create_string_buffer(data, len(data))
        self.k.WriteProcessMemory(self.hproc, self.remote + off, buf, len(data), ctypes.byref(n))

    def _read(self, off, size):
        n = ctypes.c_size_t()
        buf = ctypes.create_string_buffer(size)
        self.k.ReadProcessMemory(self.hproc, self.remote + off, buf, size, ctypes.byref(n))
        return buf.raw

    def _send(self, msg, wparam=0, lparam=0):
        return self.u.SendMessageW(self.lv, msg, wparam, lparam)

    # ------------------------------------------------------------ queries
    @property
    def auto_arrange(self):
        return bool(self.u.GetWindowLongW(self.lv, GWL_STYLE) & LVS_AUTOARRANGE)

    def count(self):
        return int(self._send(LVM_GETITEMCOUNT))

    def text(self, i):
        item = LVITEMW()
        item.mask = LVIF_TEXT
        item.iItem = i
        item.pszText = self.remote + TEXT_OFF
        item.cchTextMax = (BUF - TEXT_OFF) // 2 - 1
        self._write(0, bytes(item))
        n = int(self._send(LVM_GETITEMTEXTW, i, self.remote))
        raw = self._read(TEXT_OFF, max(0, n) * 2)
        return raw.decode("utf-16-le", "ignore")

    def names(self):
        return [self.text(i) for i in range(self.count())]

    def find(self, candidates):
        """Index of the first item whose label matches one of the candidate names (case-insensitive)."""
        cands = [c.lower() for c in candidates if c]
        labels = [n.lower() for n in self.names()]
        for c in cands:
            if c in labels:
                return labels.index(c)
        return None

    def _origin(self):
        pt = wt.POINT(0, 0)
        self.u.ClientToScreen(self.lv, ctypes.byref(pt))
        return pt.x, pt.y

    def position(self, i):
        """Item top-left in screen coordinates."""
        self._write(0, bytes(8))
        self._send(LVM_GETITEMPOSITION, i, self.remote)
        pt = wt.POINT.from_buffer_copy(self._read(0, 8))
        ox, oy = self._origin()
        return pt.x + ox, pt.y + oy

    def icon_center(self, i):
        """(screen center of the icon image, offset from item top-left to that center)."""
        rc = wt.RECT(LVIR_ICON, 0, 0, 0)
        self._write(0, bytes(rc))
        self._send(LVM_GETITEMRECT, i, self.remote)
        rc = wt.RECT.from_buffer_copy(self._read(0, 16))
        ox, oy = self._origin()
        cx, cy = (rc.left + rc.right) / 2 + ox, (rc.top + rc.bottom) / 2 + oy
        px, py = self.position(i)
        return (cx, cy), (cx - px, cy - py)

    def set_position(self, i, sx, sy):
        """Move item so its top-left is at screen (sx, sy)."""
        ox, oy = self._origin()
        x, y = int(sx - ox), int(sy - oy)
        lp = (x & 0xFFFF) | ((y & 0xFFFF) << 16)
        self._send(LVM_SETITEMPOSITION, i, lp)

    # ------------------------------------------------------------ snap-to-grid (makes carried icons jump)
    def disable_snap(self):
        try:
            ex = int(self._send(LVM_GETEXTENDEDLISTVIEWSTYLE))
            if ex & LVS_EX_SNAPTOGRID:
                self.saved_ex = ex
                self._send(LVM_SETEXTENDEDLISTVIEWSTYLE, LVS_EX_SNAPTOGRID, 0)
        except Exception:
            pass

    def restore_snap(self):
        if self.saved_ex is not None and self.lv:
            try:
                self._send(LVM_SETEXTENDEDLISTVIEWSTYLE, LVS_EX_SNAPTOGRID, LVS_EX_SNAPTOGRID)
            except Exception:
                pass
            self.saved_ex = None
