# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Clipboard history: remembers what you copy and pastes it back."""

import tkinter as tk


class ClipboardMixin:
    """Part of Cat: clipboard history: remembers what you copy and pastes it back."""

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
