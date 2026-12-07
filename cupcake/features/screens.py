# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Multi-monitor: which screens she uses, walking and hopping between them."""

import random

from cupcake.config import save_cfg
from cupcake.system.monitors import list_monitors


class ScreensMixin:
    """Part of Cat: multi-monitor: which screens she uses, walking and hopping between them."""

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
