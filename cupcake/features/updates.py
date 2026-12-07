# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Checking GitHub for a new version, downloading and installing it."""

from tkinter import messagebox
import ctypes
import subprocess
import sys
import time

from cupcake.config import APP
from cupcake.config import IS_WIN
from cupcake.config import REPO
from cupcake.config import save_cfg
from cupcake.system import updater as UPD
from cupcake.version import __version__


class UpdatesMixin:
    """Part of Cat: checking GitHub for a new version, downloading and installing it."""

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
        from cupcake import app as _app      # the single-instance mutex lives in app.py
        try:
            if _app._MUTEX:
                ctypes.windll.kernel32.CloseHandle(_app._MUTEX)   # let the installer see she's gone
                _app._MUTEX = None
            subprocess.Popen([path, "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], close_fds=True)
        except Exception as ex:
            messagebox.showerror(APP, f"The installer couldn't start:\n{ex}", parent=self.root)
            return
        self.quit()
