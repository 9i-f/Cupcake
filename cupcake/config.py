# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Constants, settings file and the folders Cupcake uses."""

from pathlib import Path
import ctypes
import json
import os
import sys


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


def load_cfg():
    try:
        return json.loads((data_dir() / "config.json").read_text("utf-8"))
    except Exception:
        return {}


def save_cfg(cfg):
    (data_dir() / "config.json").write_text(json.dumps(cfg, indent=1), "utf-8")
