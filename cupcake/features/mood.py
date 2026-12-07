# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""PC mood: reacts to CPU, RAM, battery and idle time."""

import time


class MoodMixin:
    """Part of Cat: pC mood: reacts to CPU, RAM, battery and idle time."""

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
