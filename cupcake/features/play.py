# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Playing: her favourite toy (yarn, a ball she fetches, a snowball...) and hunting your cursor."""

import random

from cupcake.art import sprites as S
from cupcake.ui.props import Yarn


class PlayMixin:
    """Part of Cat: playing: her favourite toy and hunting your cursor."""

    # ---------- her toy
    def toy(self):
        """The toy in play: hers, or Cupcake's when she is the friend (they share one)."""
        return self.host.ball if self.host is not None else self.ball

    def toy_name(self):
        return S.TOY_NAMES.get(self.pet_kind(), "yarn")

    def toggle_yarn(self):
        if self.host is not None:           # the friend asks Cupcake to bring hers out
            return self.host.toggle_yarn()
        if self.ball:
            self.put_yarn_away()
        else:
            self.stop_game(quiet=True)
            mx, _ = self.mouth_local()
            self.ball = Yarn(self, self.x + mx + self.facing * 60, self.wt + 40)
            name = self.toy_name()
            for p in (self, self.friend):
                if p is None:
                    continue
                if p.state == "sleep":
                    p.wake(name.capitalize() + "?!")
                elif p is self:
                    p.say("Ball!! Ball!!" if p.pet_kind() == "Dog" else name.capitalize() + "!!", 1.2)

    def put_yarn_away(self):
        if self.host is not None:
            return self.host.put_yarn_away()
        if self.ball:
            self.ball.destroy()
            self.ball = None
            for p in (self, self.friend):
                if p is not None and p.state in ("play", "fetch"):
                    p.set_state("idle", 2)

    def toggle_hunt(self, value=None):
        self.hunt = (not self.hunt) if value is None else value
        if value is None:
            self.say("Hunting time!" if self.hunt else "Okay, free roam", 1.5)
        self.hunt_done = self.hunt_walk = False
        if not self.hunt and self.state in ("stalk", "crouch", "watch"):
            self.set_state("idle", 1.5)
        if self.friend is not None:     # her friend joins the hunt
            self.friend.toggle_hunt(self.hunt)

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
        """Chase the toy and bat it around. A dog picks it up and brings it back to you instead."""
        b = self.toy()
        if self.state == "swat":
            return "swat"
        if b.carried_by is not None and b.carried_by is not self:     # her friend has it: tag along behind
            c = b.carried_by
            dx = (c.x - c.facing * self.W * 0.55) - self.x
            if abs(dx) > 12:
                self.walk_toward(self.x + dx, dt, mult=1.6)
                return self.walk_frame()
            self.facing = 1 if c.x > self.x else -1
            return "sit"
        dx = b.cx - self.mouth_x()
        if abs(dx) > 18:
            speed_boost = 1.9
            self.facing = 1 if dx > 0 else -1
            step = 75 * self.scale / 3 * speed_boost * dt
            self.x += self.facing * min(step, abs(dx))
            return self.walk_frame()
        if (self.pet_kind() == "Dog" and b.y >= b.floor - 2 and abs(b.vx) < 160 and not b.held
                and b.carried_by is None):                         # fetch: on the floor and slow enough to grab
            b.carried_by = self
            px, _ = self.root.winfo_pointerxy()
            l, r = self.span_at(self.x + self.W / 2)
            self.fetch_to = max(l + 10, min(px - self.W / 2, r - self.W - 10))
            self.say("Got it!", 0.9)
            self.set_state("fetch", 12)
            return self.walk_frame()
        if b.y > self.wb - self.H * 0.9 and not b.held:   # ball within paw reach
            self.set_state("swat", 0.35)
            b.kick(self.facing * random.uniform(350, 750), -random.uniform(250, 650))
            if random.random() < 0.3: self.spawn(self.heart)
            return "swat"
        return "sit"
