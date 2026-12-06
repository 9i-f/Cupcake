# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Cupcake — a pixel cat that lives on your Windows desktop (on any of your screens) and tidies it up.

Run:  pythonw deskcat.py      (no dependencies beyond the Python standard library)
Right-click the cat for the menu. Drag her around. Click her for love.
"""
import ctypes
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

import sprites as S
from version import __version__
import cupcake_art as ART
import tray as TRAY
import updater as UPD
from menu_ui import MenuCard
from customizer import Customizer
from desktop_icons import DesktopIcons
from syswatch import SysWatch

APP = "Cupcake"          # the cat's name: window titles, dialogs, menu
REPO = "9i-f/cupcake"    # where releases (and updates) come from
DATA_NAME = "DesktopCat"  # settings / history folder (kept so old undo history still works)
KEY = "#ff00fe"          # transparent colour key (never used in sprites)
FPS = 30
TOP = 50                 # space above the cat for bubbles (up to 3 short lines) / effects
IS_WIN = sys.platform == "win32"

CATEGORIES = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".ico", ".tif", ".tiff", ".heic", ".psd", ".raw"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".csv", ".ppt", ".pptx", ".md", ".epub"},
    "Videos": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".wmv", ".flv", ".m4v"},
    "Music": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".wma"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".java", ".c", ".cpp", ".h", ".cs", ".rs", ".go",
             ".php", ".sh", ".bat", ".ps1", ".yml", ".yaml", ".xml", ".sql", ".ipynb"},
    "Installers": {".exe", ".msi", ".msix", ".appx"},
}
SKIP_EXT = {".lnk", ".url", ".ini", ".tmp", ".crdownload", ".part"}


# ------------------------------------------------------------------ system helpers

def data_dir():
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    d = Path(base) / DATA_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def desktop_dir():
    if IS_WIN:
        try:
            class GUID(ctypes.Structure):
                _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]
            fid = GUID(0xB4BFCC3A, 0xDB2C, 0x424C, (ctypes.c_ubyte * 8)(0xB0, 0x29, 0x7F, 0xE9, 0x9A, 0x87, 0xC6, 0x41))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(p)) == 0:
                path = Path(p.value)
                ctypes.windll.ole32.CoTaskMemFree(p)
                return path
        except Exception:
            pass
    return Path.home() / "Desktop"


def downloads_dir():
    if IS_WIN:
        try:
            class GUID(ctypes.Structure):
                _fields_ = [("a", ctypes.c_ulong), ("b", ctypes.c_ushort), ("c", ctypes.c_ushort), ("d", ctypes.c_ubyte * 8)]
            fid = GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(p)) == 0:
                path = Path(p.value)
                ctypes.windll.ole32.CoTaskMemFree(p)
                return path
        except Exception:
            pass
    return Path.home() / "Downloads"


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


def is_hidden(p: Path):
    if p.name.startswith("."):
        return True
    try:
        return bool(os.stat(p).st_file_attributes & 0x6)  # hidden | system
    except AttributeError:
        return False
    except OSError:
        return True


def category_of(p: Path):
    ext = p.suffix.lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return "Others"


def unique_dest(folder: Path, name: str):
    dest = folder / name
    stem, suf = Path(name).stem, Path(name).suffix
    n = 2
    while dest.exists():
        dest = folder / f"{stem} ({n}){suf}"
        n += 1
    return dest


def build_plan(desktop: Path, include_others=True):
    plan = []
    cat_names = set(CATEGORIES) | {"Others"}
    for p in sorted(desktop.iterdir(), key=lambda q: q.name.lower()):
        try:
            if not p.is_file() or is_hidden(p):
                continue
        except OSError:
            continue
        if p.suffix.lower() in SKIP_EXT or p.name.lower() == "desktop.ini":
            continue
        try:
            if time.time() - p.stat().st_mtime < 15:  # probably still downloading / being saved
                continue
        except OSError:
            continue
        cat = category_of(p)
        if cat == "Others" and not include_others:
            continue
        plan.append((p, cat))
    return plan


class History:
    def __init__(self):
        self.path = data_dir() / "history.json"

    def load(self):
        try:
            return json.loads(self.path.read_text("utf-8"))
        except Exception:
            return []

    def save(self, runs):
        self.path.write_text(json.dumps(runs[-20:], indent=1), "utf-8")

    def add(self, run):
        runs = self.load(); runs.append(run); self.save(runs)

    def pop(self):
        runs = self.load()
        if not runs:
            return None
        run = runs.pop(); self.save(runs)
        return run


def load_cfg():
    try:
        return json.loads((data_dir() / "config.json").read_text("utf-8"))
    except Exception:
        return {}


def save_cfg(cfg):
    (data_dir() / "config.json").write_text(json.dumps(cfg, indent=1), "utf-8")


# ------------------------------------------------------------------ imaging

def resource(*parts):
    """Path to a bundled file, both when run from source and from a PyInstaller exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


class CatArt:
    """Cupcake's frames, drawn in code by cupcake_art.py and turned into tk images on first use."""
    def __init__(self):
        self.fw, self.fh = ART.FW, ART.FH
        self.ox, self.oy = ART.OX, ART.OY
        self.mouth = ART.MOUTH
        self.walk_n = ART.WALK_N
        self.names = ART.NAMES

    def frame(self, name, facing, scale):
        g = ART.render(name)
        return to_photo(g if facing > 0 else S.flip(g), scale)


def to_photo(grid, scale):
    h, w = len(grid), len(grid[0])
    img = tk.PhotoImage(width=w, height=h)
    img.put(" ".join("{" + " ".join(c or KEY for c in row) + "}" for row in grid))
    return img.zoom(scale, scale) if scale > 1 else img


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


def make_overlay_window(root, w, h):
    win = tk.Toplevel(root) if root is not None else tk.Tk()
    win.overrideredirect(True)
    try:
        win.attributes("-transparentcolor", KEY)
    except tk.TclError:
        pass  # non-Windows: no colour-key transparency
    win.config(bg=KEY)
    cv = tk.Canvas(win, width=w, height=h, bg=KEY, highlightthickness=0, bd=0)
    cv.pack()
    return win, cv


def bubble(cv, cx, top, text, fill="#ffffff", fg="#2b2b2b", max_w=None):
    """Opaque speech bubble (opaque so text anti-aliasing never touches the colour key).
    With max_w the text wraps onto more lines and the bubble is kept inside the window."""
    size = 9 if len(text) <= 14 or not max_w else 8
    kw = {"width": max_w - 14, "justify": "center"} if max_w else {}
    t = cv.create_text(cx, top + 3, text=text, font=("Segoe UI", size, "bold"), fill=fg, anchor="n", **kw)
    x0, y0, x1, y1 = cv.bbox(t)
    if max_w:   # nudge back inside the window if it pokes out at a side
        dx = max(0, 3 - (x0 - 5)) - max(0, (x1 + 5) - (max_w - 3))
        if dx:
            cv.move(t, dx, 0)
            x0, x1 = x0 + dx, x1 + dx
    r = cv.create_rectangle(x0 - 5, y0 - 2, x1 + 5, y1 + 2, fill=fill, outline="#3a2418", width=2)
    cv.tag_raise(t)
    return (r, t)


# ------------------------------------------------------------------ folder target window

class FolderWin:
    def __init__(self, app):
        self.app = app
        self.build()

    def build(self):
        s = self.app.scale
        self.w = max(18 * s + 40, 110)
        self.h = 15 * s + 60
        self.win, self.cv = make_overlay_window(self.app.root, self.w, self.h)
        self.win.withdraw()
        self.img = to_photo(S.folder(), s)
        self.check = to_photo(S.check(), max(2, s - 1))
        self.star = to_photo(S.star(), max(2, s - 1))
        self.fx = self.w // 2
        self.fy = self.h - 22
        self.item = self.cv.create_image(self.fx, self.fy, image=self.img, anchor="s")
        self.label = None
        self.fx_items = []  # (item, vx, vy, life)
        self.bounce = 0
        self.visible = False
        self.x = self.y = 0

    def destroy(self):
        self.win.destroy()

    def place(self, x, floor_bottom):
        self.x, self.y = int(x), int(floor_bottom - self.h + 22 - 2)
        self.win.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")

    def show(self, cat):
        if self.label:
            for i in self.label: self.cv.delete(i)
        self.label = bubble(self.cv, self.fx, self.h - 20, cat)
        if not self.visible:
            self.win.deiconify(); set_layer(self.win, self.app.on_top)
            self.visible = True

    def hide(self):
        self.win.withdraw(); self.visible = False

    def mouth_target(self):
        """Screen x where the cat's mouth should be to drop into the folder."""
        return self.x + self.fx - 4

    def burst_at(self, sx, sy):
        """Show only the check + sparkles centred on a screen point (real desktop folder icon)."""
        self.cv.itemconfig(self.item, state="hidden")
        if self.label:
            for i in self.label: self.cv.delete(i)
            self.label = None
        self.x, self.y = int(sx - self.fx), int(sy - self.fy + 7 * self.app.scale)
        self.win.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")
        if not self.visible:
            self.win.deiconify(); set_layer(self.win, self.app.on_top); self.visible = True
        self.celebrate()

    def reset(self):
        self.cv.itemconfig(self.item, state="normal")

    def celebrate(self):
        self.bounce = 8
        top = self.fy - 15 * self.app.scale
        it = self.cv.create_image(self.fx, top - 4, image=self.check, anchor="s")
        self.fx_items.append([it, 0, -0.6, 30])
        for _ in range(3):
            it = self.cv.create_image(self.fx + random.randint(-30, 30), top + random.randint(0, 20), image=self.star)
            self.fx_items.append([it, random.uniform(-0.6, 0.6), random.uniform(-1.4, -0.6), random.randint(18, 30)])

    def tick(self, k=1.0):
        if self.bounce:
            self.bounce -= 1
            dy = -[0, 1, 2, 3, 4, 3, 2, 1, 0][self.bounce]
            self.cv.coords(self.item, self.fx, self.fy + dy)
        for fx in self.fx_items[:]:
            it, vx, vy, life = fx
            self.cv.move(it, vx * k, vy * k)
            fx[3] -= k
            if fx[3] <= 0:
                self.cv.delete(it); self.fx_items.remove(fx)


# ------------------------------------------------------------------ yarn ball

class Yarn:
    G = 1700.0

    def __init__(self, app, x, y):
        self.app = app
        s = app.scale
        self.size = 11 * s
        self.win, self.cv = make_overlay_window(app.root, self.size, self.size)
        self.imgs = [to_photo(S.yarn(0), s), to_photo(S.yarn(1), s)]
        self.item = self.cv.create_image(0, 0, anchor="nw", image=self.imgs[0])
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = 0.0, 0.0
        self.roll = 0.0
        self.held = None
        self.trail = []
        self.last_touch = time.time()
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_motion)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        self.cv.bind("<Button-3>", lambda e: app.put_yarn_away())
        set_layer(self.win, app.on_top)
        self.geo = None
        self.place()

    @property
    def floor(self):
        return self.app.area_at(self.cx)["work"][3] - self.size

    @property
    def cx(self):
        return self.x + self.size / 2

    def resting(self):
        return self.y >= self.floor - 1 and abs(self.vx) < 40 and abs(self.vy) < 40

    def on_press(self, e):
        self.held = (e.x_root - self.x, e.y_root - self.y)
        self.trail = [(time.time(), e.x_root, e.y_root)]

    def on_motion(self, e):
        if self.held:
            self.x, self.y = e.x_root - self.held[0], e.y_root - self.held[1]
            self.trail = (self.trail + [(time.time(), e.x_root, e.y_root)])[-6:]
            self.place()

    def on_release(self, e):
        if not self.held:
            return
        self.held = None
        self.last_touch = time.time()
        if len(self.trail) >= 2:  # throw with the speed of the last bit of the drag
            (t0, x0, y0), (t1, x1, y1) = self.trail[0], self.trail[-1]
            dt = max(0.016, t1 - t0)
            self.vx = max(-2500, min(2500, (x1 - x0) / dt))
            self.vy = max(-2500, min(2500, (y1 - y0) / dt))

    def kick(self, vx, vy):
        self.vx, self.vy = vx, vy
        self.last_touch = time.time()

    def step(self, dt):
        if self.held:
            return
        a = self.app
        self.vy += self.G * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= self.floor:
            self.y = self.floor
            self.vy = -self.vy * 0.5 if abs(self.vy) > 120 else 0.0
            self.vx *= 0.25 ** dt  # rolling friction
            if abs(self.vx) < 8:
                self.vx = 0.0
        l, r = a.span_at(self.cx)
        if self.x < l:
            self.x, self.vx = l, abs(self.vx) * 0.7
        if self.x > r - self.size:
            self.x, self.vx = r - self.size, -abs(self.vx) * 0.7
        self.roll += abs(self.vx) * dt
        self.place()

    def place(self):
        geo = (int(self.x), int(self.y))
        if geo != self.geo:
            self.win.geometry(f"{self.size}x{self.size}+{geo[0]}+{geo[1]}")
            self.cv.itemconfig(self.item, image=self.imgs[int(self.roll / 18) % 2])
            self.geo = geo

    def destroy(self):
        self.win.destroy()


# ------------------------------------------------------------------ little visitors

class Butterfly:
    """A butterfly that flutters around near the taskbar for a while; Cupcake chases it."""
    def __init__(self, app):
        self.app = app
        s = app.scale
        self.w, self.h = 9 * s, 7 * s
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.imgs = [to_photo(S.butterfly(0), s), to_photo(S.butterfly(1), s)]
        self.item = self.cv.create_image(0, 0, anchor="nw", image=self.imgs[0])
        l, t, r, b = app.cur["work"]
        side = random.choice((-1, 1))
        self.x = (l - self.w) if side > 0 else r
        self.y = b - random.randint(120, 220)
        self.vx = self.vy = 0.0
        self.age = 0.0
        self.life = random.uniform(12, 18)
        self.goal = None
        self.flee = 0.0
        self.gone = False
        set_layer(self.win, app.on_top)

    @property
    def cx(self):
        return self.x + self.w / 2

    def scare(self):
        self.flee = 0.9

    def step(self, dt):
        a = self.app
        self.age += dt
        l, r = a.span_at(a.x + a.W / 2)
        b = a.wb
        leaving = self.age > self.life
        if self.goal is None or random.random() < dt * 0.6:
            self.goal = (random.uniform(l + 40, r - 40), b - random.uniform(50, 230))
        gx, gy = self.goal
        if leaving:
            gy = a.wt - 80
        if self.flee > 0:
            self.flee -= dt
            gy = b - 320
        ax, ay = (gx - self.x) * 1.2, (gy - self.y) * 1.2
        self.vx += (ax - self.vx) * min(1, dt * 2)
        self.vy += (ay - self.vy) * min(1, dt * 2)
        flap = math.sin(self.age * 22)
        self.x += max(-140, min(140, self.vx)) * dt
        self.y += max(-160, min(160, self.vy)) * dt + flap * 0.6
        self.cv.itemconfig(self.item, image=self.imgs[0 if flap > 0 else 1])
        self.win.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")
        if leaving and self.y < a.wt - 40:
            self.destroy()

    def destroy(self):
        if not self.gone:
            self.gone = True
            self.win.destroy()


class Gift:
    """A flower Cupcake leaves for you. Click it for a thank-you; it disappears after a while."""
    def __init__(self, app, x, floor_y):
        self.app = app
        s = app.scale
        duck = app.is_duck()
        grid = S.feather() if duck else S.flower()
        self.w, self.h = len(grid[0]) * s, len(grid) * s
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.img = to_photo(grid, s)
        self.cv.create_image(0, 0, anchor="nw", image=self.img)
        self.win.geometry(f"{self.w}x{self.h}+{int(x)}+{int(floor_y - self.h)}")
        self.cv.bind("<Button-1>", self.picked)
        set_layer(self.win, app.on_top)
        self.gone = False
        self.win.after(15000, self.destroy)

    def picked(self, e=None):
        a = self.app
        for _ in range(3): a.spawn(a.heart)
        a.say("You like it?!", 1.6)
        self.destroy()

    def destroy(self):
        if not self.gone:
            self.gone = True
            try: self.win.destroy()
            except tk.TclError: pass


class Prop:
    """Something lying on the floor for a moment: a bread crumb or a puddle (duck events)."""
    def __init__(self, app, grid, cx, floor_y, life_ms=15000):
        s = app.scale
        self.w, self.h = len(grid[0]) * s, len(grid) * s
        self.cx = cx
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.img = to_photo(grid, s)
        self.cv.create_image(0, 0, anchor="nw", image=self.img)
        self.win.geometry(f"{self.w}x{self.h}+{int(cx - self.w / 2)}+{int(floor_y - self.h)}")
        set_layer(self.win, app.on_top)
        self.gone = False
        self.win.after(life_ms, self.destroy)

    def destroy(self):
        if not self.gone:
            self.gone = True
            try: self.win.destroy()
            except tk.TclError: pass


# ------------------------------------------------------------------ the cat

class Cat:
    def __init__(self):
        self.cfg = load_cfg()
        self.style = dict(ART.DEFAULT_STYLE, **self.cfg.get("style", {}))
        ART.set_style(self.style)
        self.name = (self.cfg.get("name") or APP)[:20]
        self.scale = int(self.cfg.get("scale", 2))
        self.on_top = bool(self.cfg.get("on_top", False))   # default: lives on the desktop only
        self.root = None
        self.history = History()
        self.build_window()
        self.state = "fall"
        self.vy = 0.0
        self.use_area(random.choice(self.enabled()))
        self.x = random.randint(self.wl + 50, max(self.wl + 60, self.wr - self.W - 50))
        self.y = self.wt - self.H
        self.facing = 1
        self.anim_t = 0.0
        self.state_t = 0.0
        self.dur = 0.0
        self.target = self.x
        self.hat = False
        self.carry = None
        self.job = None
        self.cmd = None
        self.hunt = False
        self.hunt_done = False
        self.hunt_walk = False
        self.ball = None
        self.sysw = SysWatch()
        self.clips = []             # clipboard history, kept in memory only (never written to disk)
        self.clip_seq = None
        self.clip_last = None
        self.afk_sleep = False
        self.low_batt_warned = 0
        self.next_talk = 0.0        # earliest time the cat may complain about the PC again
        self.stats = {}
        self.ptr = (0, 0)
        self.still_t = 0.0
        self.pvx = self.pvy = 0.0
        self.z_t = 0.0
        self.layer_t = 0.0
        self.last_tick = time.monotonic()
        self.last_geo = None
        self.icons = None
        self.menu_open = False
        self.carry_icon = None   # (list-view index, offset from item top-left to icon centre)
        self.drag_off = None
        self.press = None
        self.effects = []
        self.bubble_items = None
        self.bubble_until = 0
        self.last_frame = None
        self.root.after(int(1000 / FPS), self.loop)
        self.root.after(1000, self.clip_tick)
        self.root.after(3000, self.sys_tick)
        self.hidden = False
        self.menu = None
        self.bfly = None
        self.gifts = []
        self.props = []             # crumbs / puddle for the duck's events
        self.pet = 0.0
        self.pet_ptr = None
        self.puff_t = 0.0
        self.resume = None
        self.ico = None
        try:
            self.ico = TRAY.write_ico(str(data_dir() / "cupcake.ico"))
            if IS_WIN:
                self.root.iconbitmap(default=self.ico)   # dialogs get Cupcake's face too
        except Exception:
            pass
        self.tray = TRAY.Tray(self.ico, self.name, on_left=self.toggle_hidden, on_right=self.tray_menu) if self.ico else None
        if self.tray and self.tray.ok:
            self.root.after(150, self.tray_tick)
        self.root.after(1200, lambda: self.say(f"Hi, I'm {self.name}!", 2.2))
        self.update_info = None
        self.update_job = None
        self.dl_job = None
        self.root.after(20000, self.update_tick)

    # ---------- window / images
    def build_window(self):
        s = self.scale
        if not hasattr(self, "atlas"):
            self.atlas = CatArt()
        A = self.atlas
        self.W, self.H = A.fw * s, A.fh * s + TOP
        if self.root is None:
            if IS_WIN:
                try: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
                except Exception:
                    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
                    except Exception: pass
            self.root = tk.Tk()
            self.root.title(APP)
            self.root.overrideredirect(True)
            try: self.root.attributes("-transparentcolor", KEY)
            except tk.TclError: pass
            self.root.config(bg=KEY)
            self.cv = tk.Canvas(self.root, bg=KEY, highlightthickness=0, bd=0)
            self.cv.pack()
            self.cv.bind("<ButtonPress-1>", self.on_press)
            self.cv.bind("<B1-Motion>", self.on_motion)
            self.cv.bind("<ButtonRelease-1>", self.on_release)
            self.cv.bind("<Button-3>", self.on_menu)
            self.folder = None
        self.cv.delete("all")
        self.cv.config(width=self.W, height=self.H)
        self.frames = A.names
        self.cache = {}
        self.heart = to_photo(S.heart(), max(2, s - 1))
        self.zimg = to_photo(S.zz(), max(2, s - 1))
        self.sweat = to_photo(S.sweat(), max(2, s - 1))
        self.puffimg = to_photo(S.puff(), max(2, s))
        self.featherimg = to_photo(S.feather(), max(2, s - 1))
        self.dropimg = to_photo(S.drop(), max(2, s - 1))
        self.noteimg = to_photo(S.note(), max(2, s - 1))
        self.sprite = self.cv.create_image(0, self.H, anchor="sw")
        self.last_frame = None
        if self.folder: self.folder.destroy()
        self.folder = FolderWin(self)
        if not hasattr(self, "monitors"):
            self.monitors = list_monitors(self.root)
            self.cur = self.enabled()[0]
        self.use_area(self.cur)
        self.folder.place(self.wr - self.folder.w - 30, self.wb)

    def img(self, name):
        key = (name, self.facing)
        if key not in self.cache:
            self.cache[key] = self.atlas.frame(name, self.facing, self.scale)
        return self.cache[key]

    @property
    def floor(self):
        return self.wb - self.H + (self.atlas.fh - self.atlas.oy) * self.scale

    # ---------- speech / effects
    def say(self, text, secs=2.0):
        self.clear_bubble()
        self.bubble_items = bubble(self.cv, self.W // 2, 2, text, max_w=self.W)
        self.bubble_until = time.time() + secs

    def clear_bubble(self):
        if self.bubble_items:
            for i in self.bubble_items: self.cv.delete(i)
        self.bubble_items = None

    def spawn(self, img, life=28, vy=-1.0, at=None, world=False):
        """life is in 30 fps frames, vy in px per 30 fps frame (scaled by real time in loop).
        world=True keeps the effect fixed on screen while the cat window moves away from it."""
        if at is None:
            at = (self.W // 2 + self.facing * 6 * self.scale + random.randint(-8, 8), TOP + 6 * self.scale)
        it = self.cv.create_image(at[0], at[1], image=img)
        self.effects.append([it, random.uniform(-0.4, 0.4), vy, life] + ([True] if world else []))

    # ---------- input
    def on_press(self, e):
        self.press = (e.x_root, e.y_root, self.x, self.y)

    def on_motion(self, e):
        if not self.press or self.job:
            return
        px, py, ox, oy = self.press
        if self.state != "drag" and abs(e.x_root - px) + abs(e.y_root - py) > 4:
            self.set_state("drag")
        if self.state == "drag":
            self.x = ox + (e.x_root - px)
            self.y = oy + (e.y_root - py)

    def on_release(self, e):
        if self.state == "drag":
            self.vy = 0
            self.set_state("fall")
        elif self.press:
            self.on_click()
        self.press = None

    def on_click(self):
        if self.job:
            self.say("Busy!", 1.2); return
        if self.state == "sleep":
            self.say("...quack?" if self.is_duck() else "...mrrp?", 1.5); self.set_state("idle", 2.5); return
        for _ in range(2):
            self.spawn(self.heart)
        self.say(random.choice(["Quack!", "Quack quack!", "Wak!", "Honk?"] if self.is_duck()
                               else ["Meow!", "Purrr", "Mrrp!", "Nya~"]), 1.4)
        self.set_state("idle", 2.0)

    def on_menu(self, e):
        self.open_menu(e.x_root, e.y_root)

    def tray_tick(self):
        if not self.tray or not self.tray.ok:
            return
        self.tray.poll()
        self.root.after(150, self.tray_tick)

    def tray_menu(self):
        if self.tray:
            self.tray.foreground()
        pos = TRAY.cursor_pos() or self.root.winfo_pointerxy()
        self.open_menu(pos[0], pos[1])

    def face_image(self):
        if not hasattr(self, "_face"):
            k = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
            g = TRAY._face(22)
            self._face = to_photo([[c or "#ffe1eb" for c in row] for row in g], max(2, round(2 * k)))
        return self._face

    def menu_items(self):
        busy = bool(self.job)
        st = self.stats
        bars = []
        if st.get("cpu") is not None: bars.append(("CPU", st["cpu"], "#ff9a5c" if st["cpu"] < 85 else "#e85a5a"))
        if st.get("ram") is not None: bars.append(("RAM", st["ram"], "#7fb8ff" if st["ram"] < 90 else "#e85a5a"))
        if st.get("batt"): bars.append(("BAT", st["batt"][0], "#3fb37f" if st["batt"][0] > 20 else "#e85a5a"))
        mood = ("asleep" if self.state == "sleep" else "working hard" if self.job else "playing" if (self.ball or self.bfly)
                else "hunting" if self.hunt else "hanging out")
        ver = f"v{__version__}" + (f"  ·  v{self.update_info['version']} is out!" if self.update_info else "")
        header = {"title": self.name, "subtitle": f"is {mood}  ·  {ver}", "img": self.face_image(), "bars": bars}

        def clip_items():
            if not self.clips:
                return [{"type": "item", "label": "Copy some text first", "disabled": True}]
            out = []
            for t in self.clips[:15]:
                short = " ".join(t.split())
                short = short[:38] + "..." if len(short) > 40 else short
                out.append({"type": "item", "label": short, "action": lambda t=t: self.paste_back(t)})
            out += [{"type": "sep"}, {"type": "item", "icon": "power", "label": "Clear history", "action": self.clear_clips}]
            return out

        def screen_items():
            off = set(self.cfg.get("screens_off", []))
            out = []
            for mon in self.monitors:
                l, t, r, b = mon["rect"]
                out.append({"type": "toggle", "icon": "screen", "value": mon["id"] not in off,
                            "label": f"Screen {mon['n']}{' (main)' if mon['primary'] else ''}  {r - l}x{b - t}",
                            "action": lambda i=mon["id"]: self.toggle_screen(i)})
            return out

        def size_items():
            return [{"type": "toggle", "icon": "size", "label": lab, "value": self.scale == sc,
                     "action": lambda sc=sc: self.set_scale(sc)} for lab, sc in (("Small", 2), ("Medium", 3), ("Large", 4))]

        nap = self.wake if self.state == "sleep" else (lambda: self.set_state("sleep", 120))
        items = [
            *([{"type": "item", "icon": "download", "label": f"Update to v{self.update_info['version']}", "hint": "new!",
                 "action": self.start_update, "disabled": busy or bool(self.dl_job)}, {"type": "sep"}] if self.update_info else []),
            {"type": "item", "icon": "broom", "label": "Clean my desktop", "action": lambda: self.start_clean("desktop"), "disabled": busy},
            {"type": "item", "icon": "download", "label": "Sort my Downloads", "action": lambda: self.start_clean("downloads"), "disabled": busy},
            {"type": "item", "icon": "undo", "label": "Undo last clean", "action": self.undo, "disabled": busy},
            {"type": "sep"},
            {"type": "sub", "icon": "clip", "label": "Clipboard history", "items": clip_items},
            {"type": "item", "icon": "dice", "label": "Surprise me!", "action": self.random_event, "disabled": busy},
            {"type": "item", "icon": "yarn", "label": "Put the yarn away" if self.ball else "Play with yarn", "action": self.toggle_yarn, "disabled": busy},
            {"type": "toggle", "icon": "target", "label": "Hunt my cursor", "value": self.hunt, "action": self.toggle_hunt},
            {"type": "toggle", "icon": "spark", "label": "Random events", "value": self.cfg.get("events", True), "action": self.toggle_events},
            {"type": "item", "icon": "moon", "label": "Wake up" if self.state == "sleep" else "Take a nap", "action": nap, "disabled": busy},
            {"type": "sep"},
            {"type": "item", "icon": "palette", "label": f"Customize {self.name}...", "action": self.open_customizer},
            {"type": "sub", "icon": "screen", "label": "Screens", "items": screen_items},
            {"type": "sub", "icon": "size", "label": "Size", "items": size_items},
            {"type": "toggle", "icon": "pin", "label": "Always on top", "value": self.on_top, "action": self.toggle_on_top},
            {"type": "sub", "icon": "download", "label": "Updates", "items": lambda: [
                {"type": "item", "icon": "download", "label": "Check for updates now", "action": lambda: self.check_updates(True)},
                {"type": "toggle", "icon": "spark", "label": "Check automatically (daily)", "value": self.cfg.get("updates", True),
                 "action": self.toggle_updates},
                {"type": "item", "label": f"You have v{__version__}", "disabled": True}]},
            {"type": "item", "icon": "eye", "label": f"Show {self.name}" if self.hidden else f"Hide {self.name}", "action": self.toggle_hidden},
            {"type": "item", "icon": "power", "label": "Quit", "action": self.quit},
        ]
        return items, header

    def open_menu(self, x, y):
        if self.menu:
            self.menu.close_all()
        items, header = self.menu_items()
        self.menu_open = True
        self.menu = MenuCard(self, x, y, items, header=header)

    def open_customizer(self):
        if getattr(self, "custom_win", None) and self.custom_win.win.winfo_exists():
            self.custom_win.win.lift(); self.custom_win.win.focus_force()
            return
        self.custom_win = Customizer(self)

    def apply_style(self, style, name):
        """Give her a new look and/or name (from the Customize window)."""
        self.style, self.name = style, name
        self.cfg["style"], self.cfg["name"] = style, name
        save_cfg(self.cfg)
        ART.set_style(style)
        self.cache.clear()
        self.last_frame = None
        if hasattr(self, "_face"):
            del self._face
        try:   # her tray icon and dialog icon wear the new look too
            self.ico = TRAY.write_ico(str(data_dir() / "cupcake.ico"))
            if self.tray:
                self.tray.set_icon(self.ico)
                self.tray.set_tip(name)
        except Exception:
            pass
        for _ in range(3):
            self.spawn(self.heart)
        self.say(f"I'm {name}! Do you like it?", 2.2)

    # ---------- updates from GitHub
    def toggle_updates(self):
        self.cfg["updates"] = not self.cfg.get("updates", True)
        save_cfg(self.cfg)
        self.say("I'll check for updates" if self.cfg["updates"] else "No more update checks", 1.6)

    def update_tick(self):
        """Once a day (if allowed), ask GitHub whether there's a newer Cupcake."""
        if self.cfg.get("updates", True) and time.time() - self.cfg.get("last_update_check", 0) > 20 * 3600:
            self.check_updates(False)
        self.root.after(3600 * 1000, self.update_tick)

    def check_updates(self, manual=False):
        if self.update_job and not self.update_job.done:
            return
        if manual:
            self.say("Checking GitHub...", 1.5)
        self.update_job = UPD.Job(UPD.check, REPO, __version__)
        self.root.after(400, lambda: self.poll_update(manual))

    def poll_update(self, manual):
        job = self.update_job
        if not job.done:
            self.root.after(400, lambda: self.poll_update(manual))
            return
        self.cfg["last_update_check"] = time.time()
        save_cfg(self.cfg)
        if job.error:
            if manual:
                if job.error == "no-release":
                    self.say("No release on GitHub yet", 2.5)
                    messagebox.showinfo(APP, f"GitHub has no published release of {REPO} yet, or the repository is private.\n\n"
                                             "Make the repository public and publish a release (run release.bat), "
                                             "then check again.", parent=self.root)
                else:
                    self.say("Couldn't reach GitHub", 2)
                    busy = "403" in job.error or "429" in job.error
                    messagebox.showinfo(APP, f"Couldn't check for updates:\n{job.error}\n\n" + (
                        "GitHub is limiting requests from your network for a while. Try again in an hour."
                        if busy else "Check your internet connection and try again."), parent=self.root)
            return
        if job.result:
            self.update_info = job.result
            self.say(f"v{job.result['version']} is out! Right-click me", 5)
            if self.tray:
                self.tray.set_tip(f"{self.name}: update v{job.result['version']} available")
        elif manual:
            self.say("I'm up to date!", 2)

    def start_update(self):
        info = self.update_info
        if not info:
            return
        frozen = getattr(sys, "frozen", False)
        if not info.get("setup") or not frozen or not IS_WIN:
            # running from source (or the release has no installer): just show the release page
            import webbrowser
            webbrowser.open(info["page"])
            return
        notes = info["notes"][:700] + ("..." if len(info["notes"]) > 700 else "")
        ok = messagebox.askyesno(
            APP, f"{self.name} v{info['version']} is available (you have v{__version__}).\n\n"
                 + (f"What's new:\n{notes}\n\n" if notes else "")
                 + f"Download and install it now? {self.name} closes for a moment and comes back updated.", parent=self.root)
        if not ok:
            return
        self.dl_job = UPD.Job(UPD.download, info)
        self.say("Downloading 0%", 99)
        self.root.after(300, self.poll_download)

    def poll_download(self):
        job = self.dl_job
        if not job.done:
            self.say(f"Downloading {int(job.progress * 100)}%", 99)
            self.root.after(300, self.poll_download)
            return
        self.dl_job = None
        self.clear_bubble()
        if job.error:
            messagebox.showerror(APP, f"The update couldn't be downloaded:\n{job.error}\n\n"
                                      f"You can get it from {self.update_info['page']}", parent=self.root)
            return
        self.say("See you in a sec!", 1.5)
        self.root.after(900, lambda: self.run_installer(job.result))

    def run_installer(self, path):
        """Start the new installer quietly and step aside so it can replace her files."""
        global _MUTEX
        try:
            if _MUTEX:
                ctypes.windll.kernel32.CloseHandle(_MUTEX)   # let the installer see she's gone
                _MUTEX = None
            subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], close_fds=True)
        except Exception as ex:
            messagebox.showerror(APP, f"The installer couldn't start:\n{ex}", parent=self.root)
            return
        self.quit()

    def toggle_events(self):
        self.cfg["events"] = not self.cfg.get("events", True)
        save_cfg(self.cfg)
        self.say("Surprises on!" if self.cfg["events"] else "I'll behave", 1.4)

    def toggle_hidden(self):
        self.hidden = not self.hidden
        wins = [self.root] + ([self.ball.win] if self.ball else []) + ([self.bfly.win] if self.bfly else []) \
            + [p.win for p in self.props if not p.gone]
        for w in wins:
            try:
                w.withdraw() if self.hidden else w.deiconify()
            except tk.TclError:
                pass
        if self.hidden:
            self.folder.hide()
        else:
            self.last_geo = None
            self.apply_layer()
            self.say("I'm back!", 1.3)
        if self.tray:
            self.tray.set_tip(f"{self.name} (hidden)" if self.hidden else self.name)

    def wake(self, text="...mrrp?"):
        self.afk_sleep = False
        self.say(text, 1.5)
        self.set_state("idle", 2.5)

    # ---------- clipboard keeper
    def clip_tick(self):
        try:
            seq = self.sysw.clipboard_seq()
            if seq is None or seq != self.clip_seq:  # on Windows: only read when it actually changed
                self.clip_seq = seq
                if not self.sysw.clipboard_private():
                    try:
                        t = self.root.clipboard_get()
                    except tk.TclError:
                        t = None
                    if isinstance(t, str) and t.strip() and len(t) <= 10000 and t != self.clip_last:
                        first = getattr(self, "clip_ready", False)
                        self.clip_last = t
                        if t in self.clips:
                            self.clips.remove(t)
                        self.clips.insert(0, t)
                        del self.clips[20:]
                        if first and not self.job and self.state in ("idle", "walk"):
                            self.set_state("swat", 0.45)  # she "catches" the copy
        except Exception:
            pass
        self.clip_ready = True
        self.root.after(1000, self.clip_tick)

    def paste_back(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.clip_last = text
        if text in self.clips:
            self.clips.remove(text)
        self.clips.insert(0, text)
        self.say("Copied! Ctrl+V", 1.6)

    def clear_clips(self):
        self.clips.clear()
        self.say("Forgot it all", 1.4)

    # ---------- PC mood
    def status_line(self):
        st = self.stats
        parts = []
        if st.get("cpu") is not None: parts.append(f"CPU {st['cpu']:.0f}%")
        if st.get("ram") is not None: parts.append(f"RAM {st['ram']}%")
        if st.get("batt"):
            p, ch = st["batt"]
            parts.append(f"Battery {p}%" + (" (charging)" if ch else ""))
        return "  ·  ".join(parts)

    def complain(self, text, secs=2.5, gap=90):
        now = time.time()
        if now >= self.next_talk and not self.job:
            self.next_talk = now + gap
            self.say(text, secs)
            return True
        return False

    def sys_tick(self):
        try:
            w = self.sysw
            cpu, ram, batt, idle = w.cpu(), w.ram(), w.battery(), w.idle_seconds()
            prev_batt = self.stats.get("batt")
            self.stats = {"cpu": cpu, "ram": ram, "batt": batt}
            asleep = self.state == "sleep"
            # you walked away -> she naps; you came back -> she wakes up
            if idle is not None:
                if idle > 300 and not self.job and self.state in ("idle", "walk", "sit"):
                    self.afk_sleep = True
                    self.set_state("sleep", 10 ** 6)
                elif idle < 3 and self.afk_sleep:
                    self.wake("You're back!")
            if not asleep and not self.job:
                if batt:
                    p, charging = batt
                    if prev_batt and not prev_batt[1] and charging and p < 30:
                        for _ in range(2): self.spawn(self.heart)
                        self.say("Yum, power!", 2)
                    elif not charging and p <= 10:
                        self.complain(f"Battery {p}%! Charger!", 3, gap=60)
                    elif not charging and p <= 20:
                        self.complain("I'm hungry... plug me in", 3, gap=180)
                if cpu is not None and cpu > 85:
                    for _ in range(2): self.spawn(self.sweat, life=25, vy=0.8)
                    self.complain("So hot... CPU busy!", 2.5)
                elif ram is not None and ram > 90:
                    self.complain("My head is full! (RAM)", 2.5)
        except Exception:
            pass
        try:
            self.refresh_monitors()   # a screen plugged in or out
        except Exception:
            pass
        self.root.after(5000, self.sys_tick)

    # ---------- yarn
    def toggle_yarn(self):
        if self.ball:
            self.put_yarn_away()
        else:
            mx, _ = self.mouth_local()
            self.ball = Yarn(self, self.x + mx + self.facing * 60, self.wt + 40)
            if self.state == "sleep":
                self.wake("Yarn?!")
            self.say("Yarn!!", 1.2)

    def put_yarn_away(self):
        if self.ball:
            self.ball.destroy()
            self.ball = None
            if self.state == "play":
                self.set_state("idle", 2)

    def toggle_hunt(self):
        self.hunt = not self.hunt
        self.say("Hunting time!" if self.hunt else "Okay, free roam", 1.5)
        self.hunt_done = self.hunt_walk = False
        if not self.hunt and self.state in ("stalk", "crouch", "watch"):
            self.set_state("idle", 1.5)

    def toggle_on_top(self):
        self.on_top = not self.on_top
        self.cfg["on_top"] = self.on_top; save_cfg(self.cfg)
        self.apply_layer()
        self.say("On top of everything" if self.on_top else "Desktop only", 1.5)

    def apply_layer(self):
        set_layer(self.root, self.on_top)
        if self.folder and self.folder.visible:
            set_layer(self.folder.win, self.on_top)
        extra = ([self.ball.win] if self.ball else []) + ([self.bfly.win] if self.bfly else []) \
            + [g.win for g in self.gifts + self.props if not g.gone]
        for w in extra:
            try:
                if w.winfo_exists():
                    set_layer(w, self.on_top)
            except tk.TclError:
                pass

    def set_scale(self, s):
        if s == self.scale or self.job:
            return
        self.scale = s
        self.cfg["scale"] = s; save_cfg(self.cfg)
        self.effects.clear(); self.bubble_items = None
        had_ball = self.ball is not None
        self.put_yarn_away()
        self.build_window()
        self.last_geo = None
        if had_ball: self.toggle_yarn()
        self.y = self.floor

    # ---------- cleaning
    def start_clean(self, where="desktop"):
        folder = desktop_dir() if where == "desktop" else downloads_dir()
        place = "desktop" if where == "desktop" else "Downloads folder"
        if not folder.exists():
            messagebox.showerror(APP, f"Folder not found:\n{folder}"); return
        plan = build_plan(folder)
        if not plan:
            self.say("Already tidy!", 2); return
        counts = {}
        for _, c in plan: counts[c] = counts.get(c, 0) + 1
        summary = "\n".join(f"  • {c}: {n} file{'s' * (n > 1)}" for c, n in sorted(counts.items()))
        ok = messagebox.askyesno(
            APP, f"Move {len(plan)} file{'s' * (len(plan) > 1)} in your {place} into folders?\n\n{summary}\n\n"
                 f"Folders are created inside your {place}. Shortcuts and folders are left alone.\n"
                 f"You can undo this from the menu.", parent=self.root)
        if not ok:
            return
        if self.state == "sleep": self.afk_sleep = False
        self.set_state("idle", 1)
        self.job = self.clean_job(folder, plan, real_icons=(where == "desktop"))
        self.cmd = None

    def do_move(self, items, desk, run):
        for src, cat in items:
            folder = desk / cat
            if not folder.exists():
                folder.mkdir(); run["created"].append(str(folder))
            dest = unique_dest(folder, src.name)
            try:
                shutil.move(str(src), str(dest))
                run["moves"].append([str(src), str(dest)])
            except Exception as ex:  # file in use, permissions, vanished...
                run["errors"].append(f"{src.name}: {ex}")

    # ----- helpers for real desktop icons
    def mouth_local(self, facing=None):
        f = self.facing if facing is None else facing
        A = self.atlas
        mx = (A.ox + A.mouth[0]) if f > 0 else (A.ox - A.mouth[0])
        return mx * self.scale, TOP + (A.oy + A.mouth[1]) * self.scale

    def quit(self):
        if self.job:
            try: self.job.close()
            except Exception: pass
        if self.icons:
            self.icons.close()
        if getattr(self, "tray", None):
            self.tray.remove()
        if getattr(self, "menu", None):
            self.menu.close_all()
        self.root.destroy()

    def clean_job(self, desk, plan, real_icons=True):
        run = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "moves": [], "created": [], "errors": []}
        self.hat = True
        icons = DesktopIcons() if real_icons else None
        use_icons = bool(icons) and icons.available and not icons.auto_arrange
        self.icons = icons if use_icons else None
        try:
            if icons and icons.available and icons.auto_arrange:
                yield ("say", "Auto arrange is on", 2.2)
                yield ("say", "I'll use paper files", 1.8)
            else:
                yield ("say", "Cleaning time!" if real_icons else "Sorting Downloads!", 1.4)
            yield ("pose", "sit", 0.6)
            if use_icons:
                icons.disable_snap()
                # create the folders first so their icons exist before we start carrying things
                for cat in dict.fromkeys(c for _, c in plan):
                    f = desk / cat
                    if not f.exists():
                        f.mkdir(); run["created"].append(str(f))
                for _ in range(20):
                    if all(icons.find([c]) is not None for c in {c for _, c in plan}):
                        break
                    yield ("pose", "sit", 0.2)
                single, rest = plan[:12], plan[12:]
                for item in single:
                    yield from self.icon_trip(icons, desk, [item], item[0].name, run)
                groups = {}
                for item in rest: groups.setdefault(item[1], []).append(item)
                for cat, items in groups.items():
                    yield from self.icon_trip(icons, desk, items, f"+{len(items)} {cat.lower()}", run)
            else:
                yield from self.paper_trips(desk, plan, run)
        finally:
            self.carry_icon = None
            self.carry = None
            if icons: icons.close()
            self.icons = None
        if run["moves"] or run["created"]:
            self.history.add(run)
        self.folder.hide(); self.folder.reset()
        moved = len(run["moves"])
        yield ("say", f"All clean! {moved} moved" if not run["errors"] else f"{moved} moved, {len(run['errors'])} skipped", 2.5)
        if run["errors"]:
            messagebox.showwarning(APP, "Some files were skipped:\n\n" + "\n".join(run["errors"][:15]), parent=self.root)
        self.hat = False
        yield ("pose", "sit", 1.0)

    def icon_trip(self, icons, desk, items, label, run):
        """Walk to the real file icon, carry it in the mouth to the real folder icon, then move the file."""
        cat = items[0][1]
        short = label if len(label) <= 16 else label[:14] + "..."
        orig = None
        if len(items) == 1:
            src = items[0][0]
            idx = icons.find([src.name, src.stem])
            if idx is not None:
                (icx, icy), off = icons.icon_center(idx)
                if self.on_screen(icx, icy):
                    yield ("walkp", icx, icy)
                    yield ("pose", "pick", 0.4)
                    idx = icons.find([src.name, src.stem])  # re-check, the desktop may have refreshed
                    if idx is not None:
                        orig = icons.position(idx)
                        self.carry_icon = (idx, off)
        if self.carry_icon is None:  # icon not found / batch: carry a paper file instead
            px = random.randint(self.wl + 20, max(self.wl + 21, self.wr - self.W - 20))
            yield ("walkp", px + self.mouth_local(1)[0], self.wb - 30)
            yield ("pose", "pick", 0.4)
            self.carry = cat
        yield ("say", short, 0)
        yield ("pose", "pick", 0.25)
        fidx = icons.find([cat])
        target = None
        if fidx is not None:
            (fcx, fcy), _ = icons.icon_center(fidx)
            if self.on_screen(fcx, fcy):
                target = (fcx, fcy)
        if target:
            yield ("walkp", target[0], target[1])
        else:  # folder icon not visible: use the floating folder near the taskbar
            self.folder.reset(); self.folder.place(self.wr - self.folder.w - 30, self.wb); self.folder.show(cat)
            yield ("walkp", self.folder.mouth_target(), self.wb - 30)
        yield ("pose", "pick", 0.3)
        before = len(run["errors"])
        self.do_move(items, desk, run)
        carried, self.carry_icon, self.carry = self.carry_icon, None, None
        if carried and len(run["errors"]) > before and orig:
            try:
                idx = icons.find([items[0][0].name, items[0][0].stem])
                if idx is not None: icons.set_position(idx, *orig)  # move failed: put the icon back
            except Exception:
                pass
        if target:
            self.folder.burst_at(*target)
        else:
            self.folder.celebrate()
        self.clear_bubble()
        yield ("pose", "sit", 0.6)

    def paper_trips(self, desk, plan, run):
        """Fallback when real icons can't be moved: carry drawn paper files along the taskbar."""
        if len(plan) <= 6:
            trips = [([item], item[0].name) for item in plan]
        else:
            groups = {}
            for item in plan: groups.setdefault(item[1], []).append(item)
            trips = [(items, f"{len(items)} {cat.lower()}") for cat, items in groups.items()]
        fol = self.folder
        fol.reset(); fol.place(self.wr - fol.w - 30, self.wb)
        for items, label in trips:
            cat = items[0][1]
            hi = max(self.wl + 10, fol.x - self.W - 100)
            lo = max(self.wl + 10, hi - 550)
            yield ("walk", random.randint(lo, max(lo + 1, hi)))
            self.facing = 1
            yield ("pose", "pick", 0.45)
            self.carry = cat
            yield ("say", label if len(label) <= 16 else label[:14] + "...", 0)
            yield ("pose", f"pick_{cat}", 0.35)
            fol.show(cat)
            yield ("walk", fol.mouth_target() - self.mouth_local(1)[0])
            self.facing = 1
            yield ("pose", f"pick_{cat}", 0.3)
            self.do_move(items, desk, run)
            self.carry = None
            fol.celebrate()
            self.clear_bubble()
            yield ("pose", "sit", 0.7)

    def undo(self):
        run = self.history.pop()
        if not run:
            self.say("Nothing to undo", 1.8); return
        back, fail = 0, 0
        for src, dest in reversed(run["moves"]):
            s, d = Path(src), Path(dest)
            if d.exists() and not s.exists():
                try:
                    shutil.move(str(d), str(s)); back += 1
                except Exception:
                    fail += 1
            else:
                fail += 1
        for f in run.get("created", []):
            try: Path(f).rmdir()  # only if empty
            except OSError: pass
        self.say(f"Put back {back}" + (f", {fail} missing" if fail else ""), 2.5)

    # ---------- screens
    def enabled(self):
        off = set(self.cfg.get("screens_off", []))
        on = [m for m in self.monitors if m["id"] not in off]
        return on or self.monitors[:1]

    def use_area(self, m):
        self.cur = m
        self.wl, self.wt, self.wr, self.wb = m["work"]

    def area_at(self, x):
        """The enabled screen under screen-x, or the nearest enabled one."""
        on = self.enabled()
        for m in on:
            if m["work"][0] <= x < m["work"][2]:
                return m
        return min(on, key=lambda m: min(abs(x - m["work"][0]), abs(x - m["work"][2])))

    def spans(self):
        """Enabled screens merged into continuous horizontal stretches she can walk along."""
        iv = sorted((m["work"][0], m["work"][2]) for m in self.enabled())
        out = []
        for l, r in iv:
            if out and l <= out[-1][1] + 2:
                out[-1][1] = max(out[-1][1], r)
            else:
                out.append([l, r])
        return out

    def span_at(self, x):
        for l, r in self.spans():
            if l <= x < r:
                return l, r
        a = self.area_at(x)["work"]
        return a[0], a[2]

    def reachable(self, x0, x1):
        """Can she walk from x0 to x1 without leaving the enabled screens?"""
        return self.span_at(x0) == self.span_at(x1)

    def on_screen(self, x, y):
        return any(m["work"][0] + 20 <= x <= m["work"][2] - 20 and m["work"][1] + 10 <= y <= m["work"][3] - 10
                   for m in self.enabled())

    def hop_to(self, m, x=None):
        """Jump to another screen she can't walk to: she drops in from the top of it."""
        self.use_area(m)
        l, t, r, b = m["work"]
        self.x = x if x is not None else random.randint(l + 20, max(l + 21, r - self.W - 20))
        self.y = t - self.H
        self.vy = 0
        self.resume = None
        self.set_state("fall")
        self.last_geo = None

    def toggle_screen(self, mid):
        off = set(self.cfg.get("screens_off", []))
        if mid in off:
            off.discard(mid)
        else:
            if len([m for m in self.monitors if m["id"] not in off]) <= 1:
                self.say("I need one screen!", 1.8)
                return
            off.add(mid)
        self.cfg["screens_off"] = sorted(off)
        save_cfg(self.cfg)
        if self.cur["id"] in off and not self.job:
            self.hop_to(self.enabled()[0])
        self.say("Screens updated", 1.2)

    def refresh_monitors(self):
        new = list_monitors(self.root)
        if [(m["id"], m["work"]) for m in new] != [(m["id"], m["work"]) for m in self.monitors]:
            self.monitors = new
            if self.cur["id"] not in [m["id"] for m in self.enabled()] and not self.job:
                self.hop_to(self.enabled()[0])

    def clamp_x(self):
        """Keep her middle on an enabled screen."""
        cx = self.x + self.W / 2
        for l, r in self.spans():
            if l <= cx < r:
                self.x = max(l - self.W / 3, min(self.x, r - self.W * 2 / 3))
                return
        l, r = self.span_at(cx)
        self.x = (l + 4 - self.W / 2) if cx < l else (r - 4 - self.W / 2)

    # ---------- state machine
    def set_state(self, st, dur=None):
        self.state = st
        self.state_t = 0.0
        self.dur = dur if dur is not None else random.uniform(2.5, 6.0)

    # ---------- random events
    EVENTS = ("zoomies", "tailchase", "groom", "stretch", "hop", "butterfly", "think", "gift", "groom", "think")
    DUCK_EVENTS = ("waddle", "flap", "crumbs", "splash", "sing", "groom", "stretch", "butterfly", "think", "gift",
                   "crumbs", "flap")
    THOUGHTS = ("Snack time?", "I love you!", "Pet me pls", "Who's a good cat? Me.", "Is it Friday?",
                "*stares at nothing*", "Mew.", "I'm a cupcake!", "Zoom zoom?", "Did you drink water?",
                "Stretch your back!", "That file looks messy...", "Purrr...")
    DUCK_THOUGHTS = ("Snack time?", "I love you!", "Pet me pls", "Who's a good duck? Me.", "Is it Friday?",
                     "*stares at nothing*", "Quack.", "I'm a cupcake!", "Zoom zoom?", "Did you drink water?",
                     "Stretch your back!", "That file looks messy...", "Bread?", "Pond time?")

    def is_duck(self):
        return self.style.get("pet") == "Duck"

    def random_event(self, name=None):
        if self.job or self.hidden or self.state in ("fall", "drag"):
            return
        if self.state == "sleep":
            self.afk_sleep = False
        name = name or random.choice(self.DUCK_EVENTS if self.is_duck() else self.EVENTS)
        if self.is_duck() and name in ("zoomies", "tailchase"):
            name = "waddle"
        if name == "butterfly" and self.bfly:
            name = "zoomies"
        l, r = self.span_at(self.x + self.W / 2)
        if name in ("zoomies", "waddle"):
            self.target = r - self.W - 10 if (self.x + self.W / 2) < (l + r) / 2 else l + 10
            self.say("WADDLE RUSH!" if name == "waddle" else "ZOOMIES!", 1.0)
            self.set_state("zoom")
        elif name == "flap":
            self.say("Flap flap flap!", 1.4)
            self.set_state("flap", 1.8)
        elif name == "sing":
            self.say(random.choice(["Quack quack ~", "La la quack ~", "Quaaaack ~"]), 2.4)
            self.set_state("sing", 2.6)
        elif name in ("crumbs", "splash"):
            self.start_duck_floor_event(name, l, r)
        elif name == "tailchase":
            self.set_state("spin", 2.2)
        elif name == "groom":
            self.say("preen preen" if self.is_duck() else "lick lick", 1.2)
            self.set_state("groom", 3.0)
        elif name == "stretch":
            self.set_state("stretch", 2.6)
        elif name == "hop":
            self.pvx, self.pvy = self.facing * random.uniform(60, 140), -random.uniform(380, 480)
            self.set_state("hop")
        elif name == "butterfly":
            self.bfly = Butterfly(self)
            self.say("!!", 0.8)
            self.set_state("chase", 30)
        elif name == "think":
            hour = time.localtime().tm_hour
            pool = list(self.DUCK_THOUGHTS if self.is_duck() else self.THOUGHTS) + (["Good morning!"] if 5 <= hour < 11 else ["It's late... sleep?"] if hour >= 23 or hour < 4 else [])
            self.say(random.choice(pool), 2.6)
            self.set_state("idle", 3.0)
        elif name == "gift":
            self._gift_dropped = False
            self.set_state("gift", 1.4)

    def start_duck_floor_event(self, name, l, r):
        """Put bread crumbs (or a puddle) on the floor ahead of her; she walks over to them."""
        for p in self.props:
            p.destroy()
        self.props = []
        s = self.scale
        floor_y = self.wb
        here = self.x + self.W / 2
        face = self.facing if l + 120 * s / 3 < here + self.facing * 160 * s / 3 < r - 40 else -self.facing
        if name == "crumbs":
            for i in range(3):
                cx = here + face * (45 + i * 38) * s / 3 + random.uniform(-6, 6)
                cx = min(max(cx, l + 20), r - 20)
                self.props.append(Prop(self, S.crumb(), cx, floor_y, 20000))
            self.say("Bread?! For me?", 1.6)
        else:
            cx = min(max(here + face * 70 * s / 3, l + 40), r - 40)
            self.props.append(Prop(self, S.puddle(), cx, floor_y + 1 * s, 9000))
            self.say("A puddle!!", 1.2)
        self.event_kind = name
        self.set_state("goprop", 15)

    def update_pet(self, dt):
        """Rub the mouse back and forth over her to pet her."""
        px, py = self.root.winfo_pointerxy()
        inside = self.x + self.W * 0.15 <= px <= self.x + self.W * 0.85 and self.y + TOP <= py <= self.y + self.H
        if inside and self.pet_ptr:
            self.pet += abs(px - self.pet_ptr[0]) + abs(py - self.pet_ptr[1])
        self.pet = max(0.0, self.pet - 120 * dt)
        self.pet_ptr = (px, py)
        if self.pet > 260:
            self.pet = 0.0
            for _ in range(2): self.spawn(self.heart)
            if self.state == "sleep":
                self.say("quack... zZ" if self.is_duck() else "purr... zZ", 1.4)
            elif not self.hunt:
                self.say(random.choice(["Quack~", "More!", "Hehe", "Happy quack!"] if self.is_duck()
                                       else ["Purrr~", "More!", "Hehe", "Purr purr"]), 1.3)
                self.set_state("purr", 1.6)

    def pick_next(self):
        r = random.random()
        if self.hunt:
            return
        if self.cfg.get("events", True) and random.random() < 0.3:
            self.random_event()
            return
        if r < 0.55:
            on = self.enabled()
            # usually stay on this screen, sometimes wander to another one
            m = self.cur if (len(on) == 1 or random.random() < 0.7) else random.choice([o for o in on if o is not self.cur] or on)
            l, t, rr, b = m["work"]
            tx = random.randint(l + 5, max(l + 6, rr - self.W - 5))
            if self.reachable(self.x + self.W / 2, tx + self.W / 2):
                self.target = tx
                self.set_state("walk")
            else:
                self.say("Brb!", 0.8)
                self.hop_to(m, tx)
        elif r < 0.62 and not self.job:
            self.set_state("sleep", random.uniform(20, 50))
        else:
            self.set_state("idle")

    def walk_toward(self, tx, dt, mult=None):
        speed = 75 * self.scale / 3 * (mult if mult else (2.3 if self.job else 1.0))
        d = tx - self.x
        if abs(d) <= speed * dt:
            self.x = tx
            return True
        self.facing = 1 if d > 0 else -1
        self.x += self.facing * speed * dt
        return False

    def walk2d(self, tx, ty, dt):
        speed = 75 * self.scale / 3 * 2.3
        dx, dy = tx - self.x, ty - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist <= speed * dt:
            self.x, self.y = tx, ty
            return True
        self.x += dx / dist * speed * dt
        self.y += dy / dist * speed * dt
        return False

    def run_job(self, dt):
        if self.cmd is None:
            try:
                self.cmd = list(next(self.job)) + [0.0]
            except StopIteration:
                self.job = None; self.cmd = None
                self.set_state("idle")
                return "sit"
        kind = self.cmd[0]
        self.cmd[-1] += dt
        frame = "sit"
        if kind == "walk":
            self.y = min(self.floor, self.y + 600 * dt)
            if self.walk_toward(self.cmd[1], dt) and self.y >= self.floor:
                self.cmd = None
            frame = self.walk_frame()
        elif kind == "walkp":  # walk (in 2D) until the mouth is on a screen point
            px, py = self.cmd[1], self.cmd[2]
            if len(self.cmd) == 4:  # first tick: choose facing once, so we never flip-flop
                face = 1 if px >= self.x + self.W / 2 else -1
                self.cmd.insert(3, face)
            face = self.cmd[3]
            mx, my = self.mouth_local(face)
            self.facing = face
            if self.walk2d(px - mx, min(self.floor, py - my), dt):
                self.cmd = None
            frame = self.walk_frame()
        elif kind == "pose":
            frame = self.cmd[1]
            if self.cmd[-1] >= self.cmd[2]:
                self.cmd = None
        elif kind == "say":
            self.say(self.cmd[1], self.cmd[2] if self.cmd[2] else 999)
            if self.cmd[2] == 0:
                self.cmd = None
            else:
                frame = "sit"
                if self.cmd[-1] >= self.cmd[2]:
                    self.cmd = None
        return frame

    def walk_frame(self):
        p = int(self.anim_t / 0.1) % self.atlas.walk_n
        if self.carry:
            return f"carry{p}_{self.carry}"
        return f"walk{p}"

    def mouth_x(self):
        return self.x + self.mouth_local()[0]

    def update_pointer(self, dt):
        px, py = self.root.winfo_pointerxy()
        ox, oy = self.ptr
        moved = abs(px - ox) + abs(py - oy)
        self.ptr = (px, py)
        self.still_t = 0.0 if moved > 2 else self.still_t + dt
        return px, py

    def behave_hunt(self, dt):
        """Stalk the cursor along the floor, crouch when it stops, pounce once, then sit and watch it
        until it moves again."""
        px, py = self.update_pointer(dt)
        if self.still_t < 0.05:
            self.hunt_done = False                     # it moved: the hunt is back on
        here = self.x + self.W / 2
        pm = self.area_at(px)
        if not (pm["work"][0] <= px < pm["work"][2]) or not self.reachable(here, px):
            # the cursor is on a screen she's not allowed on, or one she can't walk to
            if pm["work"][0] <= px < pm["work"][2] and self.still_t > 1.2 and self.state != "crouch":
                self.hop_to(pm, px - self.W / 2)       # an enabled screen she can't walk to: hop over
                return "hang0"
            l, r = self.span_at(here)
            px = max(l + 10, min(px, r - 10))         # otherwise wait at the edge of her screens
        dx = px - (self.x + self.W / 2)
        # turn with a dead zone around her middle, so she never flips back and forth every frame
        want = 1 if dx > 28 else -1 if dx < -28 else self.facing
        if self.state == "crouch":
            if self.still_t < 0.05:
                self.set_state("stalk")
            elif self.state_t > 0.7:                   # pounce! a ballistic jump through the cursor
                T = 0.5
                self.facing = want
                mx, my = self.mouth_local(want)
                tx, ty = px - mx, min(self.floor, py - my)
                self.pvx = (tx - self.x) / T
                self.pvy = (ty - self.y - 0.5 * 1600 * T * T) / T
                self.hunt_done = True                  # one pounce per stop
                self.set_state("pounce")
                return "pounce"
            return f"crouch{int(self.anim_t / 0.12) % 2}"
        if self.hunt_done:                             # caught it; it hasn't moved since: sit and watch
            if self.state != "watch":
                self.set_state("watch")
            self.facing = want
            return "blink" if self.anim_t % 3.5 < 0.15 else "sit"
        near_floor = py > self.wb - 420
        if self.still_t > 1.0 and abs(dx) < 380 and near_floor and self.state_t > 0.8 and not self.hunt_walk:
            self.facing = want
            self.set_state("crouch")
            return "crouch0"
        if self.state != "stalk":
            self.set_state("stalk")
        # walk with hysteresis: start when it is far, stop when it is close, stand a little short of it
        if abs(dx) > 110 or (self.hunt_walk and abs(dx) > 55):
            self.hunt_walk = True
            self.walk_toward(px - self.W / 2 - want * 45, dt)
            return self.walk_frame()
        self.hunt_walk = False
        self.facing = want
        return "crouch0"

    def behave_play(self, dt):
        """Chase the yarn ball and bat it around."""
        b = self.ball
        if self.state == "swat":
            return "swat"
        dx = b.cx - self.mouth_x()
        if abs(dx) > 18:
            speed_boost = 1.9
            self.facing = 1 if dx > 0 else -1
            step = 75 * self.scale / 3 * speed_boost * dt
            self.x += self.facing * min(step, abs(dx))
            return self.walk_frame()
        if b.y > self.wb - self.H * 0.9 and not b.held:   # ball within paw reach
            self.set_state("swat", 0.35)
            b.kick(self.facing * random.uniform(350, 750), -random.uniform(250, 650))
            if random.random() < 0.3: self.spawn(self.heart)
            return "swat"
        return "sit"

    def loop(self):
        if self.state != "drag":
            m = self.area_at(self.x + self.W / 2)
            if m is not self.cur:
                self.use_area(m)
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        k = dt * 30            # effects were tuned in "30 fps frames"
        self.anim_t += dt
        self.state_t += dt
        hs = "_hat" if self.hat else ""
        frame = None
        if self.hidden:
            self.root.after(400, self.loop)
            return
        if self.bfly:
            if self.bfly.gone:
                self.bfly = None
            else:
                self.bfly.step(dt)
        self.gifts = [g for g in self.gifts if not g.gone]
        if not self.job and self.state not in ("drag", "fall"):
            self.update_pet(dt)
        ball = self.ball
        if ball:
            ball.step(dt)
            if time.time() - ball.last_touch > 60 and ball.resting():
                self.put_yarn_away(); ball = None

        if self.state == "fall":
            self.vy += 1600 * dt
            self.y += self.vy * dt
            frame = f"hang{int(self.anim_t / 0.1) % 4}"
            if self.y >= self.floor:
                self.y = self.floor
                if getattr(self, "resume", None) is not None:
                    self.target, self.resume = self.resume, None
                    self.set_state("walk")
                else:
                    self.set_state("idle", 1.5)
        elif self.state == "drag":
            frame = f"hang{int(self.anim_t / 0.12) % 4}"
        elif self.job:
            frame = self.run_job(dt)
            if self.job is None and self.y < self.floor - 2:
                self.vy = 0; self.set_state("fall")
        elif self.state in ("pounce", "hop"):
            self.pvy += 1600 * dt
            self.x += self.pvx * dt
            self.y += self.pvy * dt
            frame = "pounce"
            if self.bfly and abs(self.bfly.cx - self.mouth_x()) < 40 and abs(self.bfly.y - (self.y + self.mouth_local()[1])) < 40:
                self.bfly.scare()
            if self.y >= self.floor and self.pvy > 0:
                self.y = self.floor
                if self.state == "pounce" and self.hunt:
                    px, py = self.ptr
                    if abs(px - self.mouth_x()) < 60:
                        self.spawn(self.heart); self.say("Got it!", 1.0)
                for i in range(2):
                    self.spawn(self.puffimg, life=14, vy=-0.2, world=True,
                               at=(self.W // 2 + (i * 2 - 1) * 8 * self.scale, self.H - 2 * self.scale))
                if self.bfly:
                    self.set_state("chase", 30)
                else:
                    self.set_state("idle", 1.2)
        elif self.state == "zoom":
            if self.walk_toward(self.target, dt, mult=3.4):
                self.set_state("idle", 1.5)
                self.say("*quack pant*" if self.is_duck() else "*pant pant*", 1.2)
            frame = f"walk{int(self.anim_t / 0.045) % self.atlas.walk_n}"
            self.puff_t += dt
            if self.puff_t > 0.09:
                self.puff_t = 0.0
                bx = self.W // 2 - self.facing * 12 * self.scale
                self.spawn(self.puffimg, life=12, vy=-0.3, world=True, at=(bx, self.H - 3 * self.scale))
        elif self.state == "spin":
            self.facing = 1 if int(self.state_t / 0.14) % 2 == 0 else -1
            frame = self.walk_frame()
            if self.state_t > self.dur:
                self.say("@_@ dizzy", 1.4)
                self.set_state("idle", 2)
        elif self.state == "groom":
            frame = "groom0" if int(self.state_t / 0.3) % 2 == 0 else "groom1"
            if self.state_t > self.dur:
                self.set_state("idle", 1.5)
        elif self.state == "stretch":
            frame = "stretch" if self.state_t < 1.4 else "yawn"
            if self.state_t > self.dur:
                self.set_state("idle", 1.5)
        elif self.state == "flap":
            frame = "flap0" if int(self.state_t / 0.09) % 2 == 0 else "flap1"
            self.puff_t += dt
            if self.puff_t > 0.3:
                self.puff_t = 0.0
                self.spawn(self.featherimg, life=40, vy=0.5, world=True,
                           at=(self.W // 2 + random.randint(-14, 14) * self.scale // 3, self.H - 18 * self.scale))
            if self.state_t > self.dur:
                self.pvx, self.pvy = self.facing * random.uniform(40, 90), -random.uniform(300, 380)
                self.say("Wheee!", 0.9)
                self.set_state("hop")
        elif self.state == "sing":
            frame = "yawn" if int(self.state_t / 0.28) % 2 == 0 else "sit"
            self.puff_t += dt
            if self.puff_t > 0.45:
                self.puff_t = 0.0
                self.spawn(self.noteimg, life=34, vy=-0.8,
                           at=(self.W // 2 + self.facing * 10 * self.scale + random.randint(-6, 6), self.H - 22 * self.scale))
            if self.state_t > self.dur:
                self.say("Thank you, thank you!", 1.4)
                self.set_state("idle", 1.5)
        elif self.state == "goprop":
            self.props = [p for p in self.props if not p.gone]
            if not self.props or self.state_t > self.dur:
                self.set_state("idle", 1.5)
                frame = "sit"
            else:
                p = self.props[0]
                if self.event_kind == "crumbs":
                    face = 1 if p.cx >= self.x + self.W / 2 else -1
                    mx, _ = self.mouth_local(face)
                    tx = p.cx - mx
                else:
                    tx = p.cx - self.W / 2
                if self.walk_toward(tx, dt):
                    if self.event_kind == "crumbs":
                        self.facing = 1 if p.cx >= self.x + self.W / 2 else -1
                    self.set_state("eat" if self.event_kind == "crumbs" else "splash",
                                   0.9 if self.event_kind == "crumbs" else 2.6)
                    if self.event_kind == "splash":
                        self.say("Splish splash!", 1.6)
                frame = self.walk_frame()
        elif self.state == "eat":
            frame = "peck0" if int(self.state_t / 0.15) % 2 == 0 else "peck1"
            if self.state_t > self.dur:
                if self.props:
                    self.props.pop(0).destroy()
                self.props = [p for p in self.props if not p.gone]
                if self.props:
                    self.say(random.choice(["nom", "nom nom", "*peck*"]), 0.6)
                    self.set_state("goprop", 15)
                else:
                    self.spawn(self.heart)
                    self.say("Yum! More bread?", 1.6)
                    self.set_state("idle", 2)
        elif self.state == "splash":
            frame = ("flap0" if int(self.state_t / 0.12) % 2 == 0 else "flap1") if self.state_t < 1.6 else "blink"
            self.puff_t += dt
            if self.puff_t > 0.1 and self.state_t < 1.8:
                self.puff_t = 0.0
                for side in (-1, 1):
                    self.spawn(self.dropimg, life=12, vy=-1.4, world=True,
                               at=(self.W // 2 + side * random.randint(8, 18) * self.scale // 3, self.H - 3 * self.scale))
            if self.state_t > self.dur:
                self.say("Ahh, so fresh!", 1.4)
                self.set_state("idle", 2)
        elif self.state == "purr":
            frame = "blink"
            if self.state_t > self.dur:
                self.set_state("idle", 1.0)
        elif self.state == "gift":
            frame = "pick"
            if self.state_t > 0.7 and not getattr(self, "_gift_dropped", False):
                self._gift_dropped = True
                mx, _ = self.mouth_local()
                self.gifts.append(Gift(self, self.x + mx - 3 * self.scale, self.y + self.H - (self.atlas.fh - self.atlas.oy) * self.scale))
                self.say("A feather for you!" if self.is_duck() else "For you!", 1.6)
            if self.state_t > self.dur:
                self.set_state("idle", 2)
        elif self.state == "chase":
            b = self.bfly
            if not b or b.gone:
                self.bfly = None
                self.say("Bye bye...", 1.2)
                self.set_state("idle", 2)
                frame = "sit"
            else:
                dx = b.cx - self.mouth_x()
                low = b.y > self.wb - 200
                if abs(dx) > 60:
                    self.walk_toward(self.x + dx - (40 if dx > 0 else -40), dt, mult=1.6)
                    frame = self.walk_frame()
                elif low and self.state_t > 1.0:
                    self.facing = 1 if dx > 0 else -1
                    mx, my = self.mouth_local()
                    T = 0.45
                    tx, ty = b.cx - mx, min(self.floor, b.y - my)
                    self.pvx = (tx - self.x) / T
                    self.pvy = (ty - self.y - 0.5 * 1600 * T * T) / T
                    self.set_state("pounce")
                    frame = "pounce"
                else:
                    self.facing = 1 if dx > 0 else -1
                    frame = f"crouch{int(self.anim_t / 0.12) % 2}"

        elif self.state == "swat":
            frame = "swat"
            if self.state_t > self.dur:
                self.set_state("play" if ball else "idle", 1.0)
        elif self.state == "sleep":
            frame = f"sleep{int(self.anim_t / 0.9) % 2}"
            self.z_t += dt
            if self.z_t > 2.0:
                self.z_t = 0.0
                self.spawn(self.zimg, life=45, vy=-0.5)
            if self.state_t > self.dur:
                self.set_state("idle", 2)
        elif ball and self.state != "sleep":
            if self.state not in ("play", "swat"):
                self.set_state("play")
            frame = self.behave_play(dt)
        elif self.hunt and (self.state in ("idle", "walk") and self.state_t > 0.5 or self.state in ("stalk", "crouch", "watch")):
            frame = self.behave_hunt(dt)
        elif self.state == "walk":
            if self.walk_toward(self.target, dt):
                self.set_state("idle")
            frame = self.walk_frame()
        else:  # idle / play leftovers
            if self.state not in ("idle",):
                self.set_state("idle")
            cyc = self.anim_t % 4.0
            frame = "blink" if cyc < 0.15 else ("sit_tail" if int(self.anim_t / 0.6) % 4 == 0 else "sit")
            if self.state_t > self.dur:
                self.pick_next()

        name = f"{frame}{hs}" if f"{frame}{hs}" in self.frames else (frame if frame in self.frames else "sit")
        key = (name, self.facing)
        if key != self.last_frame:
            self.cv.itemconfig(self.sprite, image=self.img(name))
            self.last_frame = key

        gdx = gdy = 0
        if self.last_geo is not None:
            gdx, gdy = int(self.x) - self.last_geo[0], int(self.y) - self.last_geo[1]
        for fx in self.effects[:]:
            it, vx, vy, life = fx[:4]
            wx, wy = (-gdx, -gdy) if len(fx) > 4 else (0, 0)
            self.cv.move(it, vx * k + wx, vy * k + wy)
            fx[3] -= k
            if fx[3] <= 0:
                self.cv.delete(it); self.effects.remove(fx)
        if self.bubble_items and time.time() > self.bubble_until:
            self.clear_bubble()

        if self.state != "drag":
            self.clamp_x()
            # walked onto a screen whose taskbar is lower: drop; higher: step up
            if not self.job and self.state not in ("fall", "pounce"):
                if self.y < self.floor - 3:
                    resume = self.target if self.state == "walk" else None
                    self.vy = 0; self.set_state("fall")
                    self.resume = resume          # keep walking after the little drop
                elif self.y > self.floor:
                    self.y = self.floor
        geo = (int(self.x), int(self.y))
        if geo != self.last_geo:                      # only move the window when it actually moved
            self.root.geometry(f"{self.W}x{self.H}+{geo[0]}+{geo[1]}")
            self.last_geo = geo
        if self.carry_icon and self.icons:
            idx, off = self.carry_icon
            mx, my = self.mouth_local()
            try:
                self.icons.set_position(idx, self.x + mx - off[0], self.y + my - off[1])
            except Exception:
                self.carry_icon = None
        if self.folder.visible or self.folder.fx_items:
            self.folder.tick(k)
        self.layer_t += dt
        # a quick layering check 4 times a second: keeps her on the desktop under apps,
        # and brings her back right away after Win+D ("Show desktop")
        if self.layer_t > 0.25 and not self.menu_open and not self.hidden:
            self.layer_t = 0.0
            self.apply_layer()

        # adaptive frame rate: smooth when moving, almost free when sitting or asleep
        moving = (self.job or ball or self.bfly or self.effects or (self.hunt and self.state != "watch") or self.folder.fx_items
                  or self.state in ("zoom", "spin", "hop", "chase", "groom", "purr", "flap", "sing", "goprop", "eat", "splash")
                  or self.state in ("fall", "drag", "walk", "pounce", "swat", "stalk", "crouch", "play"))
        delay = 33 if moving else (250 if self.state == "sleep" else 66 if self.state == "watch" else 100)
        self.root.after(delay, self.loop)


_MUTEX = None


def single_instance():
    """Only one Cupcake at a time. The installer also uses this mutex to see if she's running."""
    global _MUTEX
    if not IS_WIN:
        return True
    _MUTEX = ctypes.windll.kernel32.CreateMutexW(None, False, "CupcakeSingleInstance")
    return ctypes.windll.kernel32.GetLastError() != 183   # ERROR_ALREADY_EXISTS


def main():
    if not single_instance():
        return
    app = Cat()
    app.root.mainloop()


if __name__ == "__main__":
    main()
