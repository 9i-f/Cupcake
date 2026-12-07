# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Playing: the yarn ball and hunting your cursor."""

import random

from cupcake.ui.props import Yarn


class PlayMixin:
    """Part of Cat: playing: the yarn ball and hunting your cursor."""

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
