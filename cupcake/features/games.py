# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Games: football (she attacks one goal, you defend; or she plays her friend), tennis (a rally with her friend, or
against a wall), bubbles (she jumps to pop them) and catch the treats. Cupcake runs the game; her friend joins in."""

import math
import random

from cupcake.art import sprites as S
from cupcake.ui.props import Thing
from cupcake.ui.props import Yarn

GAMES = ("Football", "Tennis", "Bubbles", "Treats")
NAMES = {"Football": "Football", "Tennis": "Tennis", "Bubbles": "Bubbles", "Treats": "Catch the treats"}
ICONS = {"Football": "football", "Tennis": "tennis", "Bubbles": "bubble", "Treats": "treat"}


class GamesMixin:
    """Part of Cat: starting, running and stopping games."""

    def game_obj(self):
        host = self.host or self
        return getattr(host, "game", None)

    def in_game(self):
        g = self.game_obj()
        return g is not None and self in g.players

    def start_game(self, name):
        host = self.host or self
        if host.job:
            return
        host.stop_game(quiet=True)
        host.put_yarn_away()
        cls = {"Football": Football, "Tennis": Tennis, "Bubbles": Bubbles, "Treats": Treats}[name]
        players = [host]
        f = host.friend
        if f is not None and not f.hidden and f.cur is host.cur:
            players.append(f)
        for p in players:
            if p.state == "sleep":
                p.afk_sleep = False
            p.buddy = None
            p.gs = {}
        host.game = cls(host, players)
        for p in players:
            p.set_state("game", 1e9)

    def stop_game(self, quiet=False):
        host = self.host or self
        g = getattr(host, "game", None)
        if g is None:
            return
        host.game = None
        g.destroy()
        for p in g.players:
            if p is host or p is host.friend:
                if p.state == "game":
                    p.set_state("idle", 2)
        if not quiet:
            host.say("Game over!", 1.2)

    def game_frame(self, dt):
        """Called from her loop while she plays: the game moves her and says which frame to show."""
        g = self.game_obj()
        if self.state != "game":
            self.set_state("game", 1e9)
        return g.frame(self, dt)

    def game_menu_items(self):
        host = self.host or self
        g = host.game
        busy = bool(host.job)
        items = [{"type": "item", "icon": "yarn", "label": f"Put the {host.toy_name()} away" if host.ball
                  else f"Favourite toy ({host.toy_name()})", "action": host.toggle_yarn, "disabled": busy},
                 {"type": "sep"}]
        for name in GAMES:
            on = g is not None and g.NAME == name
            items.append({"type": "item", "icon": ICONS[name], "label": ("Stop " if on else "") + NAMES[name],
                          "action": (lambda: host.stop_game()) if on else (lambda n=name: host.start_game(n)),
                          "disabled": busy})
        return items


# ------------------------------------------------------------------ helpers
class Game:
    NAME = ""

    def __init__(self, host, players):
        self.host = host
        self.players = players
        self.s = host.scale
        self.area = host.cur
        self.l, self.r = host.span_at(host.x + host.W / 2)
        self.floor_y = host.wb                     # the taskbar line her feet stand on
        self.top_y = host.wt
        self.mid = (self.l + self.r) / 2
        self.things = []
        self.t = 0.0
        self.over = None                           # time left of the ending, once someone has won
        self.score = {}

    def add(self, thing):
        self.things.append(thing)
        return thing

    def destroy(self):
        for th in self.things:
            th.destroy()
        self.things = []

    def step(self, dt):
        """The world part of the game (balls, bubbles); Cupcake calls it once per frame."""
        self.t += dt
        if self.host.cur is not self.area or self.host.hidden:
            self.host.stop_game()
            return False
        if self.over is not None:
            self.over -= dt
            if self.over <= 0:
                self.host.stop_game(quiet=True)
            return False
        return True

    def finish(self, winner, words, loser_words=None):
        self.over = 3.0
        for p in self.players:
            p.gs["cheer"] = 3.0 if (p is winner or winner is None) else 0
            if p is winner or winner is None:
                for _ in range(3):
                    p.spawn(p.heart)
        (winner or self.host).say(words, 2.8)
        if loser_words:
            for p in self.players:
                if p is not winner:
                    p.root.after(900, lambda p=p: p.say(loser_words, 2.0))

    def confetti(self, x, y):
        h = self.host
        for _ in range(6):
            h.spawn(h.fximg("star"), life=24, vy=-random.uniform(0.6, 1.6), world=True,
                    at=(int(x - h.x + random.uniform(-20, 20) * self.s / 3), int(y - h.y)))

    # her body, not her mouth: the mouth swaps sides when she turns, which made her jitter
    @staticmethod
    def center(p):
        return p.x + p.W / 2

    def head_y(self, p):
        return p.y + p.H - 20 * self.s

    def go_to(self, p, cx, dt, mult=2.4, tol=None, lo=None, hi=None):
        """Walk her body centre to cx (clamped to lo..hi); True once she is within tol of it (no turning back)."""
        tol = 6 * self.s if tol is None else tol
        lo = self.l + p.W / 2 + 2 if lo is None else lo
        hi = self.r - p.W / 2 - 2 if hi is None else hi
        cx = min(max(cx, lo), hi)
        if abs(cx - self.center(p)) <= tol:
            return True
        p.walk_toward(cx - p.W / 2, dt, mult=mult)
        return abs(cx - self.center(p)) <= tol

    def run_frame(self, p):
        return f"walk{int(p.anim_t / 0.05) % p.atlas.walk_n}"

    def idle_frame(self, p):
        return "blink" if (p.anim_t % 2.4) < 0.15 else "sit"

    def common(self, p, dt):
        """Cheering and kicking poses that every game shares; a frame name, or None."""
        gs = p.gs
        if gs.get("cheer", 0) > 0:
            gs["cheer"] -= dt
            return "flap0" if int(gs["cheer"] / 0.16) % 2 == 0 else "flap1"
        if gs.get("kick", 0) > 0:
            gs["kick"] -= dt
            return "swat"
        if self.over is not None:
            return "sit"
        return None


# ------------------------------------------------------------------ football
class Football(Game):
    """Two goals on the taskbar. On her own she attacks the right goal and you defend by throwing the ball;
    with her friend, each attacks one goal. She dribbles with little touches, shoots low and hard near the goal
    (sometimes a chip), bumps the ball when she runs into it, and both line up for a kick-off after a goal. First to 3."""
    NAME = "Football"
    WIN = 3

    def __init__(self, host, players):
        super().__init__(host, players)
        s = self.s
        gw, gh = 18 * s, 20 * s
        self.gw, self.gh = gw, gh
        self.goal_l = self.add(Thing(host, [S.goal(1)], self.l + 2, self.floor_y - gh))
        self.goal_r = self.add(Thing(host, [S.goal(-1)], self.r - gw - 2, self.floor_y - gh))
        self.ball = Yarn(host, self.mid - 5.5 * s, self.floor_y - 11 * s, grids=(S.soccer_ball(0), S.soccer_ball(1)),
                         on_right=host.stop_game)
        self.things.append(self.ball)
        # who attacks which way: the one on the left attacks the right goal
        ps = sorted(players, key=self.center)
        self.dir = {ps[0]: 1}
        if len(ps) > 1:
            self.dir[ps[1]] = -1
        self.score = {p: 0 for p in players}
        if len(players) == 1:
            self.score[None] = 0                  # you
        self.pause = 2.0                          # walk to their halves first, then kick-off
        self.kickoff_side = 1
        host.say("Football! You're the goalie!" if len(players) == 1 else "Football! Me against you!", 2.0)
        if len(players) > 1:
            players[1].root.after(900, lambda: players[1].say("You're on!", 1.4))

    def scoreline(self):
        ps = sorted(self.players, key=lambda p: -self.dir[p])
        if len(ps) == 1:
            return f"{ps[0].name} {self.score[ps[0]]} - {self.score[None]} You"
        return f"{ps[0].name} {self.score[ps[0]]} - {self.score[ps[1]]} {ps[1].name}"

    def goal_line(self, d):
        """The x of the mouth of the goal a player attacking in direction d shoots at."""
        return self.r - 2 - self.gw * 0.7 if d > 0 else self.l + 2 + self.gw * 0.7

    def step(self, dt):
        if not super().step(dt):
            if self.over is not None:
                self.ball.step(dt)
            return
        b = self.ball
        if self.pause > 0:
            self.pause -= dt
            b.x, b.y, b.vx, b.vy = self.mid - b.size / 2, self.floor_y - b.size, 0.0, 0.0
            b.place()
            if self.pause <= 0 and self.over is None:
                self.host.say("Kick-off!", 0.9)
            return
        b.step(dt)
        # running into the ball bumps it along (that's how dribbling looks)
        if not b.held and b.y + b.size > self.floor_y - 14 * self.s:
            for p in self.players:
                if abs(self.center(p) - b.cx) < p.W * 0.28 and abs(b.vx) < 260 and p.state == "game":
                    b.vx = p.facing * random.uniform(170, 240)
        low = b.y + b.size > self.floor_y - self.gh * 0.85
        scorer = "none"
        if low and b.cx < self.l + 2 + self.gw * 0.7:                 # into the left goal
            scorer = next((p for p in self.players if self.dir[p] < 0), None)
        elif low and b.cx > self.r - 2 - self.gw * 0.7:                # into the right goal
            scorer = next((p for p in self.players if self.dir[p] > 0), None)
        if scorer == "none":
            return
        self.score[scorer] += 1
        self.confetti(b.cx, b.y)
        self.pause = 2.2
        if scorer is None:
            self.host.say(random.choice(["Hey!! You scored?!", "No fair!", "Own goal..."]), 1.6)
        else:
            scorer.gs["cheer"] = 1.5
            scorer.say("GOAL!!", 1.2)
        self.host.root.after(1300, lambda: self.over is None and self.host.say(self.scoreline(), 1.8))
        if self.score[scorer] >= self.WIN:
            self.pause = 99
            if scorer is None:
                self.finish(None, "You win! Rematch?")
                for p in self.players:
                    p.gs["cheer"] = 0
            else:
                self.finish(scorer, "I win!! " + self.scoreline(), "Good game!")

    def frame(self, p, dt):
        f = self.common(p, dt)
        if f:
            return f
        b = self.ball
        d = self.dir.get(p, 1)
        s = self.s
        me = self.center(p)
        if self.pause > 0 or b.held:                  # line up in her own half for the kick-off
            spot = self.mid - d * (p.W * 0.75)
            if self.go_to(p, spot, dt, 2.0):
                p.facing = d
                return "crouch0" if int(p.anim_t / 0.5) % 2 else "crouch1"
            return self.run_frame(p)
        p.gs["cool"] = p.gs.get("cool", 0) - dt
        ahead = (b.cx - me) * d                        # how far the ball is in front of her
        on_floor = b.y + b.size > self.floor_y - 30 * s
        if 0 < ahead < p.W * 0.55 and on_floor and p.gs["cool"] <= 0:
            p.facing = d
            to_goal = abs(self.goal_line(d) - b.cx)
            field = self.r - self.l
            if to_goal > field * 0.38:                # dribble: a little touch forward
                b.kick(d * random.uniform(210, 290), -random.uniform(30, 80))
                p.gs["cool"] = 0.45
                return self.run_frame(p)
            if random.random() < 0.25:                # a chip over the goalie
                b.kick(d * random.uniform(560, 680), -random.uniform(430, 540))
            else:                                     # a low, hard shot
                b.kick(d * random.uniform(820, 1080), -random.uniform(60, 240))
            p.gs["kick"], p.gs["cool"] = 0.3, 0.8
            if random.random() < 0.3:
                p.say(random.choice(["Shoot!", "Hiyaa!", "Take that!"]), 0.8)
            return "swat"
        # get behind the ball, between it and her own goal
        target = b.cx - d * p.W * 0.35
        if ahead < -p.W * 0.2:                         # she's on the wrong side: run round it, wide
            target = b.cx - d * p.W * 0.6
        if self.go_to(p, target, dt, 2.8, tol=4 * s):
            p.facing = d
            return "crouch0"
        return self.run_frame(p)


# ------------------------------------------------------------------ tennis
class Tennis(Game):
    """A rally over a little net between the two of them (first to 5 points), or on her own against a brick wall
    for her best streak. Each stays on her own side; click the ball to smash it."""
    NAME = "Tennis"
    WIN = 5

    def __init__(self, host, players):
        super().__init__(host, players)
        s = self.s
        W = host.W
        if len(players) > 1:
            a, b = sorted(players, key=self.center)    # the net goes between them: nobody walks through it
            gap = max(W * 2.6, self.center(b) - self.center(a))
            net = (self.center(a) + self.center(b)) / 2
            net = min(max(net, self.l + gap / 2 + W), self.r - gap / 2 - W)
            half = min(gap / 2, W * 2.2)
            self.side = {a: (self.l + W / 2, net - W * 0.7), b: (net + W * 0.7, self.r - W / 2)}
            self.spot = {a: net - half, b: net + half}
            self.wall = None
        else:
            me = self.center(host)
            go_right = me < self.mid                   # face the roomier side
            k = 1 if go_right else -1
            net = me + k * W * 1.6
            wall_x = net + k * W * 1.4
            self.side = {host: (self.l + W / 2, net - W * 0.7) if go_right else (net + W * 0.7, self.r - W / 2)}
            self.spot = {host: me}
            self.wall = self.add(Thing(host, [S.brick_wall()], wall_x - 4 * s, self.floor_y - 30 * s))
        self.net_x = net
        self.net = self.add(Thing(host, [S.tennis_net()], net - 2.5 * s, self.floor_y - 16 * s))
        self.ball = self.add(Thing(host, [S.toy("Dog", 0), S.toy("Dog", 1)], 0, 0, on_click=self.smash))
        self.score = {p: 0 for p in players}
        self.rally = 0
        self.best = 0
        self.misses = 0
        self.flight = None
        self.fall = None
        self.wait = 1.6
        self.server = host
        self.serve_pos()
        host.say("Tennis!" if len(players) > 1 else "Tennis practice!", 1.4)

    def facing_of(self, p):
        return 1 if self.spot[p] < self.net_x else -1

    def hit_point(self, who):
        """Where the ball meets her (in front of her face), or the wall."""
        b = self.ball
        if who is self.wall:
            k = 1 if self.wall.x > self.net_x else -1
            return (self.wall.x - b.w if k > 0 else self.wall.x + self.wall.w), self.floor_y - 18 * self.s
        return self.center(who) + self.facing_of(who) * who.W * 0.22 - b.w / 2, self.head_y(who) - 6 * self.s

    def serve_pos(self):
        self.ball.x, self.ball.y = self.hit_point(self.server)
        self.ball.place()

    def other(self, who):
        if who is self.wall:
            return self.host
        if self.wall is not None:
            return self.wall
        return self.players[1] if who is self.players[0] else self.players[0]

    def hit(self, frm, fast=False):
        to = self.other(frm)
        self.flight = {"x0": self.ball.x, "y0": self.ball.y, "to": to, "u": 0.0,
                       "dur": random.uniform(1.0, 1.3) * (0.55 if fast else 1.0),
                       "h": random.uniform(80, 150) * self.s / 2}
        if frm is not self.wall:
            frm.gs["kick"] = 0.28
            # the one receiving moves a little to meet it
            if to is not self.wall:
                lo, hi = self.side[to]
                self.spot[to] = min(max(self.spot[to] + random.uniform(-1, 1) * to.W * 0.5, lo), hi)

    def smash(self, _thing):
        if self.flight and self.over is None:
            frm = self.flight["to"]
            self.hit(self.other(frm), fast=True)
            self.flight["smashed"] = True
            self.host.say("Whoa!", 0.8)

    def step(self, dt):
        if not super().step(dt):
            return
        b = self.ball
        b.frame(int(self.t / 0.12))
        if self.fall:                              # a missed ball dropping to the floor
            f = self.fall
            f["vy"] += 1600 * dt
            b.x += f["vx"] * dt
            b.y += f["vy"] * dt
            if b.y + b.h >= self.floor_y:
                b.y = self.floor_y - b.h
                f["vy"] = -f["vy"] * 0.4
                f["vx"] *= 0.6
            b.place()
            f["t"] -= dt
            if f["t"] <= 0:
                self.fall = None
                self.wait = 1.0
            return
        if self.wait > 0:
            self.wait -= dt
            self.serve_pos()
            if self.wait <= 0 and self.over is None:
                self.hit(self.server)
            return
        fl = self.flight
        if not fl:
            return
        fl["u"] += dt / fl["dur"]
        u = min(1.0, fl["u"])
        x1, y1 = self.hit_point(fl["to"])
        b.x = fl["x0"] + (x1 - fl["x0"]) * u
        b.y = fl["y0"] + (y1 - fl["y0"]) * u - math.sin(u * math.pi) * fl["h"]
        b.place()
        if u < 1.0:
            return
        to = fl["to"]
        if to is self.wall:                        # the wall always sends it back
            self.rally += 1
            self.hit(self.wall)
            return
        miss = 0.05 + 0.012 * self.rally + (0.45 if fl.get("smashed") else 0)
        if random.random() < miss:
            self.missed(to)
        else:
            self.rally += 1
            if self.rally in (5, 10, 15, 20) and random.random() < 0.7:
                to.say(f"{self.rally} in a row!", 1.0)
            self.hit(to)

    def missed(self, who):
        self.flight = None
        self.fall = {"vx": -self.facing_of(who) * 120, "vy": -100, "t": 1.4}
        self.best = max(self.best, self.rally)
        who.say(random.choice(["Oops!", "Missed it!", "Nooo!"]), 1.1)
        if self.wall is not None:
            self.misses += 1
            if self.misses >= 3:
                self.finish(self.host, f"Best rally: {self.best} hits!")
            elif self.rally >= 3:
                n = self.rally
                self.host.root.after(1200, lambda: self.over is None and self.host.say(f"{n} hits! Again!", 1.4))
            self.rally = 0
            return
        winner = self.other(who)
        self.score[winner] += 1
        self.rally = 0
        self.server = winner
        winner.gs["cheer"] = 1.2
        a, c = sorted(self.players, key=lambda p: self.spot[p])
        self.host.root.after(1300, lambda: self.over is None and self.host.say(f"{a.name} {self.score[a]} - {self.score[c]} {c.name}", 1.6))
        if self.score[winner] >= self.WIN:
            self.finish(winner, "Game, set and match!", "Good game!")

    def frame(self, p, dt):
        f = self.common(p, dt)
        if f:
            return f
        lo, hi = self.side[p]
        if self.go_to(p, self.spot[p], dt, 1.8, tol=4 * self.s, lo=lo, hi=hi):
            p.facing = self.facing_of(p)
            coming = self.flight and self.flight["to"] is p and self.flight["u"] > 0.55
            return "crouch0" if coming else self.idle_frame(p)
        return self.run_frame(p)


# ------------------------------------------------------------------ bubbles
class Bubbles(Game):
    """Soap bubbles float up from the taskbar, away from the pets; once one is above her head she jumps to pop it.
    Click one to pop it yourself."""
    NAME = "Bubbles"
    TOTAL = 14

    def __init__(self, host, players):
        super().__init__(host, players)
        self.bubbles = []
        self.made = 0
        self.next = 1.0
        self.score = {p: 0 for p in players}
        self.score[None] = 0
        host.say("Bubbles!!", 1.2)

    def pop(self, bub, who):
        if bub not in self.bubbles:
            return
        self.bubbles.remove(bub)
        self.confetti(bub.cx, bub.cy)
        self.score[who] += 1
        bub.destroy()
        for p in self.players:
            if p.gs.get("aim") is bub:
                p.gs["aim"] = None
        if who is not None and random.random() < 0.4:
            who.say(random.choice(["Pop!", "Got it!", "Pop pop!"]), 0.7)

    def spawn_x(self):
        """Somewhere she can get to, but not right on top of a pet."""
        for _ in range(12):
            near = self.center(random.choice(self.players))
            x = near + random.choice((-1, 1)) * random.uniform(1.3, 4.0) * self.host.W
            if self.l + 40 < x < self.r - 40 and all(abs(x - self.center(p)) > p.W * 1.2 for p in self.players):
                return x
        return random.uniform(self.l + 60, self.r - 60)

    def step(self, dt):
        if not super().step(dt):
            return
        s = self.s
        self.next -= dt
        if self.made < self.TOTAL and self.next <= 0 and len(self.bubbles) < 4:
            self.next = random.uniform(1.0, 1.8)
            self.made += 1
            bub = self.add(Thing(self.host, [S.soap_bubble(0), S.soap_bubble(1)], self.spawn_x(), self.floor_y - 14 * s,
                                 on_click=lambda th: self.pop(th, None)))
            bub.x -= bub.w / 2
            bub.vy = -random.uniform(16, 26) * s / 2          # slow: you can watch them float
            bub.ph = random.uniform(0, 6)
            self.bubbles.append(bub)
        for bub in list(self.bubbles):
            bub.y += bub.vy * dt
            bub.x += math.sin(self.t * 1.6 + bub.ph) * 14 * dt
            bub.frame(int((self.t + bub.ph) / 0.4))
            bub.place()
            if bub.y < self.floor_y - 200 * s:     # floated too high: it pops by itself
                self.bubbles.remove(bub)
                self.confetti(bub.cx, bub.cy)
                bub.destroy()
                continue
            for p in self.players:
                if p.gs.get("air") and math.hypot(bub.cx - self.center(p), bub.cy - self.head_y(p)) < bub.w * 0.5 + 10 * s:
                    self.pop(bub, p)
                    break
        if self.made >= self.TOTAL and not self.bubbles:
            ps = self.players
            if len(ps) == 1:
                n = self.score[ps[0]]
                self.finish(ps[0], f"I popped {n} bubble{'s' if n != 1 else ''}!" + (" Yay!" if n >= 7 else ""))
            else:
                a, b = ps
                w = a if self.score[a] > self.score[b] else b if self.score[b] > self.score[a] else None
                self.finish(w, f"{a.name} {self.score[a]} - {self.score[b]} {b.name}!" if w else "It's a tie!", "So close!")

    def frame(self, p, dt):
        f = self.common(p, dt)
        if f:
            return f
        gs = p.gs
        s = self.s
        if gs.get("air"):                          # in the middle of a jump
            p.pvy += 1600 * dt
            p.x += p.pvx * dt
            p.y += p.pvy * dt
            if p.y >= p.floor and p.pvy > 0:
                p.y = p.floor
                gs["air"] = False
                gs["rest"] = 0.5
            return "pounce"
        if gs.get("rest", 0) > 0:
            gs["rest"] -= dt
            return "sit"
        aim = gs.get("aim")
        if aim not in self.bubbles:                # pick one nobody else is going for, and keep it
            others = [q.gs.get("aim") for q in self.players if q is not p]
            free = [b for b in self.bubbles if b not in others]
            aim = min(free, key=lambda b: abs(b.cx - self.center(p))) if free else None
            gs["aim"] = aim
        if aim is None:
            return self.idle_frame(p)
        under = self.go_to(p, aim.cx, dt, 2.4, tol=8 * s)
        rise = self.head_y(p) - aim.cy                # how far above her head it is
        if under and rise > 26 * s:                    # high enough to be worth the jump
            p.pvy = -min(1150, math.sqrt(2 * 1600 * (rise + 14 * s)))
            p.pvx = (aim.cx - self.center(p)) * 1.2
            gs["air"] = True
            return "pounce"
        if under:
            p.facing = 1 if aim.cx >= self.center(p) else -1
            return "crouch0" if int(p.anim_t / 0.4) % 2 else "crouch1"
        return self.run_frame(p)


# ------------------------------------------------------------------ catch the treats
class Treats(Game):
    """Her favourite food falls from the top of the screen; she runs to catch it before it lands."""
    NAME = "Treats"
    LENGTH = 24.0

    def __init__(self, host, players):
        super().__init__(host, players)
        self.treats = []
        self.next = 0.8
        self.score = {p: 0 for p in players}
        host.say("Treats from the sky!!", 1.5)

    def step(self, dt):
        if not super().step(dt):
            return
        s = self.s
        self.next -= dt
        if self.t < self.LENGTH and self.next <= 0:
            self.next = random.uniform(0.9, 1.5)
            food = S.GAME_FOOD.get(random.choice(self.players).pet_kind(), "kibble")
            near = self.center(random.choice(self.players))      # within reach, most of the time
            x = min(max(near + random.uniform(-220, 220) * s / 2, self.l + 40), self.r - 60)
            tr = self.add(Thing(self.host, [getattr(S, food)()], x, self.top_y - 10))
            tr.vy = random.uniform(40, 90)
            tr.landed = 0.0
            self.treats.append(tr)
        for tr in list(self.treats):
            if tr.landed:
                tr.landed -= dt
                if tr.landed <= 0:
                    self.treats.remove(tr)
                    tr.destroy()
                continue
            tr.vy = min(tr.vy + 240 * dt, 300)
            tr.y += tr.vy * dt
            for p in self.players:
                if abs(tr.cx - self.center(p)) < p.W * 0.34 and self.head_y(p) - 10 * s < tr.y + tr.h < p.y + p.H:
                    self.treats.remove(tr)
                    tr.destroy()
                    self.score[p] += 1
                    p.spawn(p.heart)
                    p.gs["munch"] = 0.35
                    if random.random() < 0.35:
                        p.say(random.choice(["Nom!", "Yum!", "Mine!", "*munch*"]), 0.7)
                    break
            else:
                if tr.y + tr.h >= self.floor_y:
                    tr.y = self.floor_y - tr.h
                    tr.landed = 0.6
                tr.place()
        if self.t >= self.LENGTH and not self.treats:
            ps = self.players
            if len(ps) == 1:
                n = self.score[ps[0]]
                self.finish(ps[0], f"I caught {n} treats! So full...")
            else:
                a, b = ps
                w = a if self.score[a] > self.score[b] else b if self.score[b] > self.score[a] else None
                self.finish(w, f"{a.name} {self.score[a]} - {self.score[b]} {b.name}!" if w else "It's a tie!", "My tummy...")

    def landing_in(self, tr):
        """Seconds until a treat reaches her head height."""
        dist = max(0.0, self.floor_y - 22 * self.s - (tr.y + tr.h))
        return dist / max(60.0, tr.vy)

    def frame(self, p, dt):
        f = self.common(p, dt)
        if f:
            return f
        if p.gs.get("munch", 0) > 0:
            p.gs["munch"] -= dt
            return "peck0" if int(p.gs["munch"] / 0.1) % 2 else "peck1"
        aim = p.gs.get("aim")
        if aim not in self.treats or aim.landed:     # choose one and stick with it until it's caught or lands
            speed = 75 * p.scale / 3 * 2.6
            others = [q.gs.get("aim") for q in self.players if q is not p]
            falling = [t for t in self.treats if not t.landed and t not in others]
            reachable = [t for t in falling if abs(t.cx - self.center(p)) / speed < self.landing_in(t) + 0.2]
            pool = reachable or falling
            aim = min(pool, key=self.landing_in) if pool else None
            p.gs["aim"] = aim
        if aim is None:
            return self.idle_frame(p)
        if self.go_to(p, aim.cx, dt, 2.6, tol=p.W * 0.15):
            return "sit"
        return self.run_frame(p)
