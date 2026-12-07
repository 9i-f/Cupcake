# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Random events for the cat and the duck (zoomies, butterflies, bread crumbs...)."""

import random
import time

from cupcake.art import sprites as S
from cupcake.ui.props import Butterfly
from cupcake.ui.props import Prop


class EventsMixin:
    """Part of Cat: random events for the cat and the duck (zoomies, butterflies, bread crumbs...)."""

    # ---------- random events
    EVENTS = ("zoomies", "tailchase", "groom", "stretch", "hop", "butterfly", "think", "gift", "groom", "think")

    DUCK_EVENTS = ("waddle", "flap", "crumbs", "splash", "sing", "groom", "stretch", "butterfly", "think", "gift",
                   "crumbs", "flap")

    THOUGHTS = ("Snack time?", "I love you!", "Pet me pls", "Who's a good cat? Me.", "Is it Friday?",
                "*stares at nothing*", "Mew.", "I'm a cupcake!", "Zoom zoom?", "Did you drink water?",
                "Stretch your back!", "That file looks messy...", "Purrr...")

    DUCK_THOUGHTS = ("Snack time?", "I love you!", "Pet me pls", "Who's a good duck? Me.", "Is it Friday?",
                     "*stares at nothing*", "Quack.", "I'm a cupcake!", "Zoom zoom?", "Did you drink water?",
                     "Stretch your back!", "That file looks messy...", "Bread?", "Pond time?")

    def is_duck(self):
        return self.style.get("pet") == "Duck"

    def random_event(self, name=None):
        if self.job or self.hidden or self.state in ("fall", "drag"):
            return
        if self.state == "sleep":
            self.afk_sleep = False
        name = name or random.choice(self.DUCK_EVENTS if self.is_duck() else self.EVENTS)
        if self.is_duck() and name in ("zoomies", "tailchase"):
            name = "waddle"
        if name == "butterfly" and self.bfly:
            name = "zoomies"
        l, r = self.span_at(self.x + self.W / 2)
        if name in ("zoomies", "waddle"):
            self.target = r - self.W - 10 if (self.x + self.W / 2) < (l + r) / 2 else l + 10
            self.say("WADDLE RUSH!" if name == "waddle" else "ZOOMIES!", 1.0)
            self.set_state("zoom")
        elif name == "flap":
            self.say("Flap flap flap!", 1.4)
            self.set_state("flap", 1.8)
        elif name == "sing":
            self.say(random.choice(["Quack quack ~", "La la quack ~", "Quaaaack ~"]), 2.4)
            self.set_state("sing", 2.6)
        elif name in ("crumbs", "splash"):
            self.start_duck_floor_event(name, l, r)
        elif name == "tailchase":
            self.set_state("spin", 2.2)
        elif name == "groom":
            self.say("preen preen" if self.is_duck() else "lick lick", 1.2)
            self.set_state("groom", 3.0)
        elif name == "stretch":
            self.set_state("stretch", 2.6)
        elif name == "hop":
            self.pvx, self.pvy = self.facing * random.uniform(60, 140), -random.uniform(380, 480)
            self.set_state("hop")
        elif name == "butterfly":
            self.bfly = Butterfly(self)
            self.say("!!", 0.8)
            self.set_state("chase", 30)
        elif name == "think":
            hour = time.localtime().tm_hour
            pool = list(self.DUCK_THOUGHTS if self.is_duck() else self.THOUGHTS) + (["Good morning!"] if 5 <= hour < 11 else ["It's late... sleep?"] if hour >= 23 or hour < 4 else [])
            self.say(random.choice(pool), 2.6)
            self.set_state("idle", 3.0)
        elif name == "gift":
            self._gift_dropped = False
            self.set_state("gift", 1.4)

    def start_duck_floor_event(self, name, l, r):
        """Put bread crumbs (or a puddle) on the floor ahead of her; she walks over to them."""
        for p in self.props:
            p.destroy()
        self.props = []
        s = self.scale
        floor_y = self.wb
        here = self.x + self.W / 2
        face = self.facing if l + 120 * s / 3 < here + self.facing * 160 * s / 3 < r - 40 else -self.facing
        if name == "crumbs":
            for i in range(3):
                cx = here + face * (45 + i * 38) * s / 3 + random.uniform(-6, 6)
                cx = min(max(cx, l + 20), r - 20)
                self.props.append(Prop(self, S.crumb(), cx, floor_y, 20000))
            self.say("Bread?! For me?", 1.6)
        else:
            cx = min(max(here + face * 70 * s / 3, l + 40), r - 40)
            self.props.append(Prop(self, S.puddle(), cx, floor_y + 1 * s, 9000))
            self.say("A puddle!!", 1.2)
        self.event_kind = name
        self.set_state("goprop", 15)
