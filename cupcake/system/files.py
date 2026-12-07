# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Sorting files into folders: categories, safe destination names, the plan, undo history."""

from pathlib import Path
import json
import os
import time

from cupcake.config import CATEGORIES
from cupcake.config import SKIP_EXT
from cupcake.config import data_dir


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
