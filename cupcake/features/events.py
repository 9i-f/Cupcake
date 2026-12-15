# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Random events for every pet (zoomies, butterflies, bread crumbs, digging, belly slides, cartwheels, chest beats...)
and what each pet says."""

import random
import time

from cupcake.art import sprites as S
from cupcake.ui.props import Butterfly
from cupcake.ui.props import Prop

_COMMON = ("Snack time?", "I love you!", "Pet me pls", "Is it Friday?", "*stares at nothing*", "I'm a cupcake!",
           "Did you drink water?", "Stretch your back!", "That file looks messy...")

# Everything that differs between the pets. Events pick from "events"; the rest are their lines.
# food: (sprite, how many, start line, eating lines, end line); splash: the line after a puddle.
TALK = {
    "Cat": dict(
        events=("zoomies", "tailchase", "groom", "stretch", "hop", "butterfly", "think", "gift", "groom", "think"),
        thoughts=_COMMON + ("Who's a good cat? Me.", "Mew.", "Zoom zoom?", "Purrr..."),
        hello=("Meow!", "Purrr", "Mrrp!", "Nya~"), wake="...mrrp?", petted=("Purrr~", "More!", "Hehe", "Purr purr"),
        pet_sleep="purr... zZ", rush="ZOOMIES!", pant="*pant pant*", groom="lick lick", gift="For you!"),
    "Duck": dict(
        events=("waddle", "flap", "crumbs", "splash", "sing", "groom", "stretch", "butterfly", "think", "gift",
                "crumbs", "flap"),
        thoughts=_COMMON + ("Who's a good duck? Me.", "Quack.", "Zoom zoom?", "Bread?", "Pond time?"),
        hello=("Quack!", "Quack quack!", "Wak!", "Honk?"), wake="...quack?", petted=("Quack~", "More!", "Hehe", "Happy quack!"),
        pet_sleep="quack... zZ", rush="WADDLE RUSH!", pant="*quack pant*", groom="preen preen", gift="A feather for you!",
        flap=("Flap flap flap!", "feather", True), sing=(("Quack quack ~", "La la quack ~", "Quaaaack ~"), "Thank you, thank you!"),
        food=("crumb", 3, "Bread?! For me?", ("nom", "nom nom", "*peck*"), "Yum! More bread?"),
        splash="Ahh, so fresh!"),
    "Dog": dict(
        events=("zoomies", "tailchase", "bark", "howl", "dig", "treats", "splash", "groom", "stretch", "butterfly",
                "think", "gift", "zoomies", "dig"),
        thoughts=_COMMON + ("Who's a good dog? ME!", "Woof.", "Walk? WALK?!", "Ball?", "Is that a squirrel?",
                            "I love you SO much!"),
        hello=("Woof!", "Arf arf!", "Bork!", "Wruff?"), wake="...wuff?", petted=("Good dog? Me?", "More!", "Hehe", "*wag wag*"),
        pet_sleep="*tail thump* zZ", rush="ZOOMIES!", pant="*pant pant*", groom="scratch scratch", gift="I brought you a bone!",
        flap=("Woof! Woof!", None, False), sing=(("Awoooo ~", "Aroo roo ~", "Ow ow owooo ~"), "Did you like my song?"),
        food=("kibble", 3, "Treats?! TREATS!", ("crunch", "crunch crunch", "*munch*"), "Best. Treats. Ever."),
        splash="*shake shake*", dig=("Dig dig dig!", "I found a bone!")),
    "Bunny": dict(
        events=("binky", "carrot", "groom", "stretch", "flop", "hop", "butterfly", "think", "gift", "binky", "zoomies",
                "carrot"),
        thoughts=_COMMON + ("Who's a good bunny? Me.", "*nose twitch*", "Carrot?", "Hop hop?", "Some hay would be nice."),
        hello=("*nose wiggle*", "Hi hi!", "Squeak!", "Boop!"), wake="...hm?", petted=("*tooth purr*", "More!", "Hehe", "So soft~"),
        pet_sleep="*tooth purr* zZ", rush="BUNNY ZOOMIES!", pant="*huff huff*", groom="wash wash", gift="A lucky clover for you!",
        food=("carrot", 1, "A carrot!!", ("nibble", "nom nom"), "Mmm, crunchy!"), flop="*flop*"),
    "Hamster": dict(
        events=("roll", "seeds", "sniff", "groom", "stretch", "zoomies", "butterfly", "think", "gift", "seeds", "roll"),
        thoughts=_COMMON + ("Who's a good hamster? Me.", "Seeds?", "My cheeks are empty...", "Wheel time?", "*sniff sniff*"),
        hello=("Squeak!", "Eep!", "Hi hi!", "*squeak squeak*"), wake="...eep?", petted=("Squeak~", "More!", "Hehe", "So fluffy~"),
        pet_sleep="squeak... zZ", rush="SCURRY!", pant="*huff huff*", groom="wash wash", gift="A seed for you! I saved it.",
        flap=("*sniff sniff*", None, False, "Smells like seeds!"),
        food=("seed", 3, "Seeds!! Mine!", ("*stuff*", "*stuff stuff*", "One more..."), "My cheeks are FULL!"),
        roll=("Roll roll roll!", "Wheee! Dizzy..."),
    ),
    "Penguin": dict(
        events=("slide", "flap", "fish", "splash", "snow", "waddle", "groom", "stretch", "butterfly", "think", "gift",
                "slide", "fish"),
        thoughts=_COMMON + ("Who's a good penguin? Me.", "Fish?", "Is it cold in here? Good.", "Slide time?", "Noot noot."),
        hello=("Noot!", "Noot noot!", "Hi hi!", "*happy flap*"), wake="...noot?", petted=("Noot~", "More!", "Hehe", "*happy flap*"),
        pet_sleep="noot... zZ", rush="WADDLE RUSH!", pant="*huff huff*", groom="preen preen",
        gift="A pebble for you! The best one.",
        flap=("Flap flap flap!", None, False, "I can't fly... but I tried!"),
        food=("fish", 1, "A fish!!", ("gulp", "*gulp*"), "Yum! Fresh fish!"),
        splash="Just like home!", slide=("Wheee!", "Belly slide!"), snow=("Snow!!", "I love snow!")),
    "Slime": dict(
        events=("bounce", "wobble", "split", "slurp", "sing", "groom", "stretch", "butterfly", "think", "gift", "bounce",
                "split"),
        thoughts=_COMMON + ("Who's a good slime? Me.", "Blub.", "I'm 90% jelly.", "Squish me?", "Am I sticky? A little."),
        hello=("Blub!", "Bloop!", "*squish*", "Hiii!"), wake="...blub?", petted=("*jiggle*", "More!", "Hehe", "Squishy~"),
        pet_sleep="blub... zZ", rush="ZOOM SLURP!", pant="*wobble*", groom="shine shine", gift="I found this inside me!",
        flap=("Wobble wobble!", "goodrop", True), sing=(("Blub blub ~", "Bloop bloop ~", "La la blub ~"), "Thank you, thank you!"),
        food=("minislime", 1, "I split in two!", ("*slurp*",), "Back together!"),
        slurp=("Slurp slurp!", "Zoom slurp!"),
    ),
    "Monkey": dict(
        events=("cartwheel", "banana", "cheer", "drum", "groom", "zoomies", "hop", "stretch", "butterfly", "think", "gift",
                "banana", "cartwheel"),
        thoughts=_COMMON + ("Who's a good monkey? Me.", "Banana?", "Ooh ooh?", "Swing time?", "*scratches head*",
                            "Is that a banana? No? Oh."),
        hello=("Ooh ooh!", "Eee!", "Hehe!", "*waves*"), wake="...ooh?", petted=("Eee~", "More!", "Hehe", "Ooh ooh~"),
        pet_sleep="ooh... zZ", rush="MONKEY ZOOMIES!", pant="*huff huff*", groom="scratch scratch",
        gift="A banana for you!",
        flap=("Ooh ooh aah aah!", None, True), sing=(("Boom boom boom!", "*drums chest*", "Ooh ooh BOOM!"), "Ta-da!"),
        food=("banana", 1, "BANANA!!", ("*peel*", "nom nom"), "Best banana ever!"),
        cartwheel=("Cartwheel!", "Ta-da!"),
    ),
    "Gorilla": dict(
        events=("drum", "leaves", "roar", "zoomies", "flop", "groom", "stretch", "butterfly", "think", "gift",
                "drum", "leaves"),
        thoughts=_COMMON + ("Who's a good gorilla? Me.", "Hoo hoo?", "Leaves?", "I'm big but I'm gentle.",
                            "*thinking deeply*", "Nap on my back? Yes."),
        hello=("Hoo hoo!", "*grunt*", "Hello, friend!", "*waves big hand*"), wake="...hoo?",
        petted=("*happy grunt*", "More!", "Hehe", "Hoo~"),
        pet_sleep="hoo... zZ", rush="GORILLA ZOOMIES!", pant="*huff huff*", groom="pick pick",
        gift="Leaves for you!",
        flap=("ROAAAR!", None, False, "...I'm gentle, really."),
        sing=(("BOOM BOOM BOOM!", "*beats chest*", "Hoo hoo BOOM!"), "I'm the king!"),
        food=("leaves", 1, "LEAVES!!", ("*munch*", "nom nom"), "So leafy!"),
        flop="Time to lie on my back...",
    ),
}


class EventsMixin:
    """Part of Cat: random events for every pet and what each pet says."""

    # kept for anything that still reads them
    EVENTS = TALK["Cat"]["events"]
    DUCK_EVENTS = TALK["Duck"]["events"]
    THOUGHTS = TALK["Cat"]["thoughts"]
    DUCK_THOUGHTS = TALK["Duck"]["thoughts"]

    def pet_kind(self):
        p = self.style.get("pet", "Cat")
        return p if p in TALK else "Cat"

    def is_duck(self):
        return self.pet_kind() == "Duck"

    def talk(self, key):
        """A line for the current pet (a random one when there are several)."""
        v = TALK[self.pet_kind()].get(key, TALK["Cat"].get(key))
        return random.choice(v) if isinstance(v, tuple) else v

    def fximg(self, name):
        """A small effect image (feather, drop, snowflake...) at the effect scale, made on first use."""
        if name not in self.fx:
            from cupcake.art import pets as ART
            from cupcake.ui.gfx import to_photo
            with ART.styled(self.style):          # in her own colours (a slime's drops)
                self.fx[name] = to_photo(getattr(S, name)(), max(2, self.scale - 1))
        return self.fx[name]

    def random_event(self, name=None):
        if self.job or self.hidden or self.state in ("fall", "drag"):
            return
        if self.state == "sleep":
            self.afk_sleep = False
        T = TALK[self.pet_kind()]
        name = name or random.choice(T["events"])
        # an event another pet has: swap it for the closest one this pet can do
        if name not in T["events"] and name not in ("hop", "butterfly", "think", "gift", "groom", "stretch"):
            name = self.closest_event(name, T)
        if name == "butterfly" and self.bfly:
            name = next((n for n in ("zoomies", "waddle", "slide", "slurp") if n in T["events"]), "hop")
        l, r = self.span_at(self.x + self.W / 2)
        self.zoom_dash = False
        if name in ("zoomies", "waddle", "slide", "roll", "slurp", "cartwheel"):
            self.target = r - self.W - 10 if (self.x + self.W / 2) < (l + r) / 2 else l + 10
            if name in ("slide", "roll", "slurp", "cartwheel"):   # on the belly / curled up / flat / head over heels
                self.zoom_dash = True
                start, self.zoom_end = T[name]
                self.say(start, 1.0)
            else:
                self.zoom_end = None
                self.say(T["rush"], 1.0)
            self.set_state("zoom")
        elif name in ("flap", "bark", "wobble", "sniff", "cheer", "roar"):
            fl = T.get("flap", TALK["Duck"]["flap"])
            self.flap_fx, self.flap_hop = fl[1], fl[2]
            self.flap_end = fl[3] if len(fl) > 3 else None
            self.say(fl[0], 1.4)
            self.set_state("flap", 1.8 if fl[2] else 2.4)
        elif name in ("sing", "howl", "drum"):
            self.say(random.choice(T["sing"][0]), 2.4)
            self.set_state("sing", 2.6)
        elif name in ("crumbs", "treats", "carrot", "seeds", "fish", "split", "banana", "leaves", "splash"):
            self.start_floor_event("splash" if name == "splash" else "food", l, r)
        elif name == "tailchase":
            self.set_state("spin", 2.2)
        elif name == "groom":
            self.say(T["groom"], 1.2)
            self.set_state("groom", 3.0)
        elif name == "stretch":
            self.set_state("stretch", 2.6)
        elif name in ("hop", "bounce", "binky"):
            self.pvx, self.pvy = self.facing * random.uniform(60, 140), -random.uniform(380, 480)
            if name == "binky":
                self.say(random.choice(["Binky!", "Hoppy hop!", "Wheee!"]), 1.0)
            elif name == "bounce":
                self.say(random.choice(["Boing!", "Boing boing!"]), 1.0)
            self.set_state("binky" if name == "binky" else "hop")
        elif name == "dig":
            self.say(T["dig"][0], 1.4)
            self.set_state("dig", 2.6)
        elif name == "snow":
            self.say(T["snow"][0], 1.4)
            self.set_state("snow", 4.0)
        elif name == "flop":
            self.say(T["flop"], 1.4)
            self.set_state("sleep", random.uniform(6, 10))
        elif name == "butterfly":
            self.bfly = Butterfly(self)
            self.say("!!", 0.8)
            self.set_state("chase", 30)
        elif name == "think":
            hour = time.localtime().tm_hour
            pool = list(T["thoughts"]) + (["Good morning!"] if 5 <= hour < 11 else ["It's late... sleep?"] if hour >= 23 or hour < 4 else [])
            self.say(random.choice(pool), 2.6)
            self.set_state("idle", 3.0)
        elif name == "gift":
            self._gift_dropped = False
            self.set_state("gift", 1.4)

    def closest_event(self, name, T):
        """What this pet does instead of another pet's event (the duck's song for a bunny, say)."""
        own = T["events"]
        alike = {"run": ("zoomies", "waddle", "slide", "slurp", "roll", "cartwheel"),
                 "food": ("crumbs", "treats", "carrot", "seeds", "fish", "split", "banana", "leaves"),
                 "show": ("flap", "bark", "wobble", "sniff", "binky", "bounce", "cheer", "roar"),
                 "song": ("sing", "howl", "drum")}
        for group in alike.values():
            if name in group or (name == "tailchase" and group is alike["run"]):
                pick = next((n for n in group if n in own), None)
                if pick:
                    return pick
        return "think" if name in alike["song"] else "hop" if name in alike["show"] else random.choice(own)

    def start_floor_event(self, name, l, r):
        """Put food (bread crumbs, treats, a carrot, seeds, a fish, a mini slime) or a puddle on the floor
        ahead of her; she walks over to it."""
        for p in self.props:
            p.destroy()
        self.props = []
        s = self.scale
        floor_y = self.wb
        here = self.x + self.W / 2
        face = self.facing if l + 120 * s / 3 < here + self.facing * 160 * s / 3 < r - 40 else -self.facing
        if name == "food":
            sprite, n, start, _, _ = TALK[self.pet_kind()]["food"]
            from cupcake.art import pets as ART
            for i in range(n):
                cx = here + face * (45 + i * 38 + (20 if n == 1 else 0)) * s / 3 + (random.uniform(-6, 6) if n > 1 else 0)
                cx = min(max(cx, l + 20), r - 20)
                with ART.styled(self.style):      # a mini slime in her own colour
                    grid = getattr(S, sprite)()
                self.props.append(Prop(self, grid, cx, floor_y, 20000))
            self.say(start, 1.6)
        else:
            cx = min(max(here + face * 70 * s / 3, l + 40), r - 40)
            self.props.append(Prop(self, S.puddle(), cx, floor_y + 1 * s, 9000))
            self.say("A puddle!!", 1.2)
        self.event_kind = name
        self.set_state("goprop", 15)

    def start_duck_floor_event(self, name, l, r):      # the old name
        self.start_floor_event("food" if name == "crumbs" else name, l, r)
