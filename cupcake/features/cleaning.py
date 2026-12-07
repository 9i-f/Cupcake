# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Tidying the desktop and Downloads: carrying files to folders, and undo."""

from pathlib import Path
from tkinter import messagebox
import random
import shutil
import time

from cupcake.config import APP
from cupcake.config import TOP
from cupcake.config import desktop_dir
from cupcake.config import downloads_dir
from cupcake.system.desktop_icons import DesktopIcons
from cupcake.system.files import build_plan
from cupcake.system.files import unique_dest


class CleaningMixin:
    """Part of Cat: tidying the desktop and Downloads: carrying files to folders, and undo."""

    # ---------- cleaning
    def start_clean(self, where="desktop"):
        folder = desktop_dir() if where == "desktop" else downloads_dir()
        place = "desktop" if where == "desktop" else "Downloads folder"
        if not folder.exists():
            messagebox.showerror(APP, f"Folder not found:\n{folder}"); return
        self.stop_game(quiet=True)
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
