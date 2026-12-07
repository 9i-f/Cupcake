# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Her friend: a second pet on the desktop (any pet, her own look and name) and what the two do together:
saying hello with a boop, playing tag, napping side by side and bringing each other gifts."""

import random
import time

from cupcake.art import pets as ART
from cupcake.config import save_cfg

FRIEND_NAMES = ("Mochi", "Biscuit", "Pudding", "Waffles", "Muffin", "Cookie", "Peanut", "Bean", "Sprinkles", "Toffee",
                "Marshmallow", "Pancake", "Jellybean", "Noodle", "Dumpling")


class BuddyMixin:
    """Part of Cat: her friend, and playing together."""

    # ---------- inviting and sending home (Cupcake only)
    def invite_friend(self):
        if self.host is not None or self.friend is not None:
            return
        mine = self.pet_kind()
        pet = random.choice([p for p in ART.PETS if p != mine])
        style = {"pet": pet, "accessory": "None"}
        for key, _, table, _ in ART.ROWS[pet]:
            style[key] = random.choice(list(table))
        style["collar"] = random.choice([c for c in ART.COLLARS if c != "None"])
        name = random.choice([n for n in FRIEND_NAMES if n != self.name])
        self.add_friend(style, name)
        self.say("A friend!!", 1.6)
        # let them pick her look and name once she has landed
        self.root.after(1400, lambda: self.friend and self.friend.open_customizer())

    def add_friend(self, style, name):
        from cupcake.cat import Cat          # here, not at the top: cat.py imports this module
        self.friend = Cat(host=self, style=style, name=name)
        self.cfg["friend"] = {"style": dict(self.friend.style), "name": self.friend.name}
        save_cfg(self.cfg)
        if self.hidden:
            self.friend.set_hidden(True)
        self.buddy_next = time.monotonic() + random.uniform(6, 12)

    def restore_friend(self):
        f = self.cfg.get("friend")
        if f and self.friend is None and self.host is None:
            try:
                self.add_friend(f.get("style", {}), f.get("name", "Mochi"))
            except Exception:
                self.cfg.pop("friend", None)
                save_cfg(self.cfg)

    def send_friend_home(self):
        host = self.host or self
        f = host.friend
        if f is None:
            return
        host.friend = None
        host.cfg.pop("friend", None)
        save_cfg(host.cfg)
        f.say(random.choice(["Bye bye!", "See you soon!", "Thanks for having me!"]), 1.4)
        f.buddy = None
        host.say(f"Bye, {f.name}!", 1.5)
        host.root.after(1300, f.leave)

    def leave(self):
        """The friend goes home: her window and everything she left lying around go away."""
        for thing in list(self.gifts) + list(self.props) + ([self.bfly] if self.bfly else []):
            try:
                thing.destroy()
            except Exception:
                pass
        if getattr(self, "menu", None):
            try:
                self.menu.close_all()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass

    def set_hidden(self, hidden):
        if self.hidden != hidden:
            self.toggle_hidden()

    # ---------- playing together (Cupcake runs it for both of them)
    def free(self):
        """Not busy with anything else: a good moment to play with her friend."""
        return (not self.job and not self.hunt and not self.hidden and self.bfly is None and self.toy() is None
                and self.game_obj() is None
                and self.state in ("idle", "walk", "sleep") and self.state_t > 1.0 and self.y >= self.floor - 2)

    def buddy_tick(self, dt):
        f = self.friend
        now = time.monotonic()
        if f is None or f.hidden or now < self.buddy_next:
            return
        if not self.cfg.get("events", True):
            self.buddy_next = now + 10
            return
        if not (self.free() and f.free()) or self.cur is not f.cur:
            self.buddy_next = now + 2
            return
        self.buddy_next = now + random.uniform(35, 80)
        asleep = [p for p in (self, f) if p.state == "sleep"]
        if len(asleep) == 2:
            return
        if asleep:
            self.play_together("nap")
        else:
            self.play_together(random.choice(("greet", "greet", "tag", "tag", "gift")))

    def play_together(self, kind=None):
        """Start something the two pets do together (also from the menu: 'Play together')."""
        host = self.host or self
        f = host.friend
        if f is None:
            return
        a, b = host, f
        kind = kind or random.choice(("greet", "tag", "gift"))
        for p in (a, b):
            if p.state == "sleep" and kind != "nap":
                p.wake("Hm?")
            p.buddy = None
        if kind == "nap":
            sleeper = a if a.state == "sleep" else b
            mover = b if sleeper is a else a
            mover.buddy = {"kind": "nap", "with": sleeper}
            mover.set_state("meet", 15)
            return
        mover, stayer = random.sample((a, b), 2)
        if kind == "tag":
            runner, chaser = mover, stayer
            l, r = runner.span_at(runner.x + runner.W / 2)
            away = 1 if runner.x >= chaser.x else -1
            far = r - runner.W - 10 if away > 0 else l + 10
            if abs(far - runner.x) < runner.W * 2:          # no room that way: run the other way past her
                far = l + 10 if away > 0 else r - runner.W - 10
            runner.target, runner.zoom_dash, runner.zoom_end = far, False, "Hehe, can't catch me!"
            runner.say("Tag! You're it!", 1.3)
            runner.set_state("zoom")
            chaser.buddy = {"kind": "tag", "with": runner}
            chaser.root.after(500, lambda: chaser.say("Hey! Come back!", 1.2))
            chaser.set_state("follow", 12)
            return
        mover.buddy = {"kind": kind, "with": stayer}
        mover.set_state("meet", 15)
        stayer.set_state("idle", 15)

    def buddy_alive(self, other):
        return other is not None and (other is self.host or other is self.friend)

    def behave_buddy(self, dt):
        """The together-states: meet (walk over to her friend), greet (say hi, boop), follow (playing tag),
        fetch (a dog bringing her toy back to you)."""
        if self.state == "fetch":
            return self.behave_fetch(dt)
        bd = self.buddy or {}
        other = bd.get("with")
        if not self.buddy_alive(other) or self.state_t > self.dur:
            self.buddy = None
            self.set_state("idle", 1.5)
            return "sit"
        if self.state == "meet":
            side = 1 if other.x >= self.x else -1           # stand next to her, on this side
            l, r = self.span_at(self.x + self.W / 2)
            tx = min(max(other.x - side * self.W * 0.62, l + 4), r - self.W - 4)
            if self.walk_toward(tx, dt, mult=1.4):
                self.facing, other.facing = side, -side
                self.arrive(bd["kind"], other)
                return "sit"
            return self.walk_frame()
        if self.state == "follow":
            runner = other
            d = 1 if runner.x >= self.x else -1
            tx = runner.x - d * self.W * 0.55
            close = self.walk_toward(tx, dt, mult=3.3 if runner.state == "zoom" else 1.8)
            if runner.state != "zoom" and close:
                self.facing, runner.facing = d, -d
                self.say("Got you!", 1.2)
                runner.root.after(600, lambda: runner.say("Hehe!", 1.0))
                for p in (self, runner):
                    p.buddy = {"kind": "greet", "with": runner if p is self else self}
                    p.set_state("greet", 2.4)
                    p.spawn(p.heart)
                return "sit"
            return f"walk{int(self.anim_t / 0.045) % self.atlas.walk_n}"
        # greet: sit facing each other, blinking
        self.facing = 1 if other.x >= self.x else -1
        return "blink" if (self.anim_t % 1.3) < 0.15 else ("sit_tail" if self.state_t > 1.2 else "sit")

    def arrive(self, kind, other):
        if kind == "nap":
            self.buddy = None
            self.say("*yawn*", 1.2)
            self.set_state("sleep", max(15.0, other.dur - other.state_t))
            self.spawn(self.heart)
            return
        if kind == "gift":
            self.buddy = None
            self._gift_dropped = False
            self.set_state("gift", 1.4)
            other.root.after(1300, lambda: self.buddy_alive(other) and (other.spawn(other.heart), other.say("Thank you!!", 1.4)))
            return
        # greet: a boop and a hello from each of them
        for p, q in ((self, other), (other, self)):
            p.buddy = {"kind": "greet", "with": q}
            p.set_state("greet", 3.0)
        self.spawn(self.heart)
        other.spawn(other.heart)
        self.say(self.talk("hello"), 1.2)
        other.root.after(800, lambda: self.buddy_alive(other) and other.say(other.talk("hello"), 1.2))
        if random.random() < 0.5:
            self.root.after(1700, lambda: self.say("*boop*", 1.0))

    def behave_fetch(self, dt):
        """A dog bringing her toy back: carry it to where your mouse was, drop it, and wait for the next throw."""
        b = self.toy()
        if b is None or b.carried_by is not self:
            self.set_state("idle", 1.0)
            return "sit"
        if self.walk_toward(self.fetch_to, dt, mult=1.9) or self.state_t > self.dur:
            b.carried_by = None
            b.kick(self.facing * 90, -160)
            self.spawn(self.heart)
            self.say(random.choice(["Again! Again!", "Throw it!", "*wag wag*"]), 1.4)
            self.set_state("purr", 2.5)
            return "sit"
        return self.walk_frame()
