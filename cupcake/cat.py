# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""The pet herself: her window, drawing, input, movement and the main loop.
Each feature lives in cupcake/features/ as a mixin that Cat inherits."""

import ctypes
import random
import time
import tkinter as tk

from cupcake.art import pets as ART
from cupcake.art import sprites as S
from cupcake.config import APP
from cupcake.config import FPS
from cupcake.config import IS_WIN
from cupcake.config import KEY
from cupcake.config import TOP
from cupcake.config import data_dir
from cupcake.config import load_cfg
from cupcake.system.files import History
from cupcake.system.monitors import list_monitors
from cupcake.system.syswatch import SysWatch
from cupcake.ui import tray as TRAY
from cupcake.ui.gfx import CatArt
from cupcake.ui.gfx import bubble
from cupcake.ui.gfx import to_photo
from cupcake.ui.props import FolderWin
from cupcake.ui.props import Gift
from cupcake.features.menu_items import MenuMixin
from cupcake.features.updates import UpdatesMixin
from cupcake.features.clipboard import ClipboardMixin
from cupcake.features.mood import MoodMixin
from cupcake.features.play import PlayMixin
from cupcake.features.cleaning import CleaningMixin
from cupcake.features.screens import ScreensMixin
from cupcake.features import events as EV
from cupcake.features.events import EventsMixin
from cupcake.features.buddy import BuddyMixin
from cupcake.features.games import GamesMixin


class _NoFolder:
    """Her friend never cleans, so she has no folder window: this stands in for it."""
    visible = False
    fx_items = ()
    w = 0

    def tick(self, k): pass
    def hide(self): pass
    def destroy(self): pass
    def place(self, *a): pass


class Cat(MenuMixin, UpdatesMixin, ClipboardMixin, MoodMixin, PlayMixin, CleaningMixin, ScreensMixin, EventsMixin,
          BuddyMixin, GamesMixin):
    def __init__(self, host=None, style=None, name=None):
        """Cupcake herself (host=None), or her friend: a second pet who shares her settings and screens,
        with her own look and name, and who leaves the cleaning, tray and updates to Cupcake."""
        self.host = host
        self.friend = None
        self.cfg = host.cfg if host else load_cfg()
        if host:
            self.style = dict(ART.DEFAULT_STYLE, **(style or {}))
            self.name = (name or "Friend")[:20]
        else:
            self.style = dict(ART.DEFAULT_STYLE, **self.cfg.get("style", {}))
            ART.set_style(self.style)
            self.name = (self.cfg.get("name") or APP)[:20]
        self.scale = int(self.cfg.get("scale", 2))
        self.on_top = bool(self.cfg.get("on_top", False))   # default: lives on the desktop only
        self.root = None
        self.history = host.history if host else History()
        self.atlas = CatArt(self.style)
        self.build_window()
        self.state = "fall"
        self.vy = 0.0
        self.use_area(random.choice(self.enabled()))
        self.x = random.randint(self.wl + 50, max(self.wl + 60, self.wr - self.W - 50))
        self.y = self.wt - self.H
        self.facing = 1
        self.anim_t = 0.0
        self.state_t = 0.0
        self.dur = 0.0
        self.target = self.x
        self.hat = False
        self.carry = None
        self.job = None
        self.cmd = None
        self.hunt = False
        self.hunt_done = False
        self.hunt_walk = False
        self.ball = None
        self.sysw = SysWatch()
        self.clips = []             # clipboard history, kept in memory only (never written to disk)
        self.clip_seq = None
        self.clip_last = None
        self.afk_sleep = False
        self.low_batt_warned = 0
        self.next_talk = 0.0        # earliest time the cat may complain about the PC again
        self.stats = {}
        self.ptr = (0, 0)
        self.still_t = 0.0
        self.pvx = self.pvy = 0.0
        self.z_t = 0.0
        self.layer_t = 0.0
        self.last_tick = time.monotonic()
        self.last_geo = None
        self.icons = None
        self.menu_open = False
        self.carry_icon = None   # (list-view index, offset from item top-left to icon centre)
        self.drag_off = None
        self.press = None
        self.effects = []
        self.bubble_items = None
        self.bubble_until = 0
        self.last_frame = None
        self.root.after(int(1000 / FPS), self.loop)
        if not host:
            self.root.after(1000, self.clip_tick)
            self.root.after(3000, self.sys_tick)
        self.hidden = False
        self.menu = None
        self.bfly = None
        self.gifts = []
        self.props = []             # food / a puddle for the floor events
        self.zoom_dash = False      # zoom on the belly / curled up instead of running
        self.zoom_end = None
        self.flap_fx, self.flap_hop, self.flap_end = "feather", True, None
        self.pet = 0.0
        self.pet_ptr = None
        self.puff_t = 0.0
        self.resume = None
        self.ico = None
        self.tray = None
        self.update_info = None
        self.update_job = None
        self.dl_job = None
        self.buddy_next = time.monotonic() + random.uniform(12, 25)   # when the two pets may next play together
        self.buddy = None           # what she is doing with her friend right now
        self.game = None            # a game in progress (Cupcake runs it; her friend joins in)
        self.gs = {}                # her part in the game (jumping, kicking, cheering...)
        if host:                    # the friend: she falls in from the top of the screen
            self.ico = host.ico
            self.root.after(500, lambda: self.say(f"Hi! I'm {self.name}!", 2.2))
            return
        try:
            self.ico = TRAY.write_ico(str(data_dir() / "cupcake.ico"))
            if IS_WIN:
                self.root.iconbitmap(default=self.ico)   # dialogs get Cupcake's face too
        except Exception:
            pass
        self.tray = TRAY.Tray(self.ico, self.name, on_left=self.toggle_hidden, on_right=self.tray_menu) if self.ico else None
        if self.tray and self.tray.ok:
            self.root.after(150, self.tray_tick)
        self.root.after(1200, lambda: self.say(f"Hi, I'm {self.name}!", 2.2))
        self.root.after(20000, self.update_tick)
        if self.cfg.get("friend"):  # her friend comes back too
            self.root.after(2500, self.restore_friend)

    # ---------- window / images
    def build_window(self):
        s = self.scale
        if not hasattr(self, "atlas"):
            self.atlas = CatArt(self.style)
        A = self.atlas
        self.W, self.H = A.fw * s, A.fh * s + TOP
        if self.root is None and self.host is not None:      # her friend: a window of her own in the same app
            self.root = tk.Toplevel(self.host.root)
            self.root.overrideredirect(True)
            try: self.root.attributes("-transparentcolor", KEY)
            except tk.TclError: pass
            self.root.config(bg=KEY)
            self.cv = tk.Canvas(self.root, bg=KEY, highlightthickness=0, bd=0)
            self.cv.pack()
            self.cv.bind("<ButtonPress-1>", self.on_press)
            self.cv.bind("<B1-Motion>", self.on_motion)
            self.cv.bind("<ButtonRelease-1>", self.on_release)
            self.cv.bind("<Button-3>", self.on_menu)
            self.folder = None
        if self.root is None:
            if IS_WIN:
                try: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
                except Exception:
                    try: ctypes.windll.shcore.SetProcessDpiAwareness(2)
                    except Exception: pass
            self.root = tk.Tk()
            self.root.title(APP)
            self.root.overrideredirect(True)
            try: self.root.attributes("-transparentcolor", KEY)
            except tk.TclError: pass
            self.root.config(bg=KEY)
            self.cv = tk.Canvas(self.root, bg=KEY, highlightthickness=0, bd=0)
            self.cv.pack()
            self.cv.bind("<ButtonPress-1>", self.on_press)
            self.cv.bind("<B1-Motion>", self.on_motion)
            self.cv.bind("<ButtonRelease-1>", self.on_release)
            self.cv.bind("<Button-3>", self.on_menu)
            self.folder = None
        self.cv.delete("all")
        self.cv.config(width=self.W, height=self.H)
        self.frames = A.names
        self.cache = {}
        self.heart = to_photo(S.heart(), max(2, s - 1))
        self.zimg = to_photo(S.zz(), max(2, s - 1))
        self.sweat = to_photo(S.sweat(), max(2, s - 1))
        self.puffimg = to_photo(S.puff(), max(2, s))
        self.featherimg = to_photo(S.feather(), max(2, s - 1))
        self.dropimg = to_photo(S.drop(), max(2, s - 1))
        self.noteimg = to_photo(S.note(), max(2, s - 1))
        self.fx = {}                # other effect images, made on first use (see fximg)
        self.sprite = self.cv.create_image(0, self.H, anchor="sw")
        self.last_frame = None
        if self.folder: self.folder.destroy()
        self.folder = _NoFolder() if self.host else FolderWin(self)
        if self.host:
            self.monitors = self.host.monitors
            self.cur = self.host.cur
        elif not hasattr(self, "monitors"):
            self.monitors = list_monitors(self.root)
            self.cur = self.enabled()[0]
        self.use_area(self.cur)
        self.folder.place(self.wr - self.folder.w - 30, self.wb)

    def img(self, name):
        key = (name, self.facing)
        if key not in self.cache:
            self.cache[key] = self.atlas.frame(name, self.facing, self.scale)
        return self.cache[key]

    @property
    def floor(self):
        return self.wb - self.H + (self.atlas.fh - self.atlas.oy) * self.scale

    # ---------- speech / effects
    def say(self, text, secs=2.0):
        self.clear_bubble()
        self.bubble_items = bubble(self.cv, self.W // 2, 2, text, max_w=self.W)
        self.bubble_until = time.time() + secs

    def clear_bubble(self):
        if self.bubble_items:
            for i in self.bubble_items: self.cv.delete(i)
        self.bubble_items = None

    def spawn(self, img, life=28, vy=-1.0, at=None, world=False):
        """life is in 30 fps frames, vy in px per 30 fps frame (scaled by real time in loop).
        world=True keeps the effect fixed on screen while the cat window moves away from it."""
        if at is None:
            at = (self.W // 2 + self.facing * 6 * self.scale + random.randint(-8, 8), TOP + 6 * self.scale)
        it = self.cv.create_image(at[0], at[1], image=img)
        self.effects.append([it, random.uniform(-0.4, 0.4), vy, life] + ([True] if world else []))

    # ---------- input
    def on_press(self, e):
        self.press = (e.x_root, e.y_root, self.x, self.y)

    def on_motion(self, e):
        if not self.press or self.job:
            return
        px, py, ox, oy = self.press
        if self.state != "drag" and abs(e.x_root - px) + abs(e.y_root - py) > 4:
            self.set_state("drag")
        if self.state == "drag":
            self.x = ox + (e.x_root - px)
            self.y = oy + (e.y_root - py)

    def on_release(self, e):
        if self.state == "drag":
            self.vy = 0
            self.set_state("fall")
        elif self.press:
            self.on_click()
        self.press = None

    def on_click(self):
        if self.job:
            self.say("Busy!", 1.2); return
        if self.state == "sleep":
            self.say(self.talk("wake"), 1.5); self.set_state("idle", 2.5); return
        for _ in range(2):
            self.spawn(self.heart)
        self.say(self.talk("hello"), 1.4)
        self.set_state("idle", 2.0)

    def on_menu(self, e):
        self.open_menu(e.x_root, e.y_root)

    def wake(self, text=None):
        self.afk_sleep = False
        self.say(text or self.talk("wake"), 1.5)
        self.set_state("idle", 2.5)

    def quit(self):
        if self.job:
            try: self.job.close()
            except Exception: pass
        if self.icons:
            self.icons.close()
        if getattr(self, "tray", None):
            self.tray.remove()
        if getattr(self, "menu", None):
            self.menu.close_all()
        self.root.destroy()

    # ---------- state machine
    def set_state(self, st, dur=None):
        self.state = st
        self.state_t = 0.0
        self.dur = dur if dur is not None else random.uniform(2.5, 6.0)

    def update_pet(self, dt):
        """Rub the mouse back and forth over her to pet her."""
        px, py = self.root.winfo_pointerxy()
        inside = self.x + self.W * 0.15 <= px <= self.x + self.W * 0.85 and self.y + TOP <= py <= self.y + self.H
        if inside and self.pet_ptr:
            self.pet += abs(px - self.pet_ptr[0]) + abs(py - self.pet_ptr[1])
        self.pet = max(0.0, self.pet - 120 * dt)
        self.pet_ptr = (px, py)
        if self.pet > 260:
            self.pet = 0.0
            for _ in range(2): self.spawn(self.heart)
            if self.state == "sleep":
                self.say(self.talk("pet_sleep"), 1.4)
            elif not self.hunt:
                self.say(self.talk("petted"), 1.3)
                self.set_state("purr", 1.6)

    def pick_next(self):
        r = random.random()
        if self.hunt:
            return
        if self.cfg.get("events", True) and random.random() < 0.3:
            self.random_event()
            return
        if r < 0.55:
            on = self.enabled()
            # usually stay on this screen, sometimes wander to another one
            m = self.cur if (len(on) == 1 or random.random() < 0.7) else random.choice([o for o in on if o is not self.cur] or on)
            l, t, rr, b = m["work"]
            tx = random.randint(l + 5, max(l + 6, rr - self.W - 5))
            if self.reachable(self.x + self.W / 2, tx + self.W / 2):
                self.target = tx
                self.set_state("walk")
            else:
                self.say("Brb!", 0.8)
                self.hop_to(m, tx)
        elif r < 0.62 and not self.job:
            self.set_state("sleep", random.uniform(20, 50))
        else:
            self.set_state("idle")

    def walk_toward(self, tx, dt, mult=None):
        speed = 75 * self.scale / 3 * (mult if mult else (2.3 if self.job else 1.0))
        d = tx - self.x
        if abs(d) <= speed * dt:
            self.x = tx
            return True
        self.facing = 1 if d > 0 else -1
        self.x += self.facing * speed * dt
        return False

    def walk2d(self, tx, ty, dt):
        speed = 75 * self.scale / 3 * 2.3
        dx, dy = tx - self.x, ty - self.y
        dist = (dx * dx + dy * dy) ** 0.5
        if dist <= speed * dt:
            self.x, self.y = tx, ty
            return True
        self.x += dx / dist * speed * dt
        self.y += dy / dist * speed * dt
        return False

    def walk_frame(self):
        p = int(self.anim_t / 0.1) % self.atlas.walk_n
        if self.carry:
            return f"carry{p}_{self.carry}"
        return f"walk{p}"

    def mouth_x(self):
        return self.x + self.mouth_local()[0]

    def update_pointer(self, dt):
        px, py = self.root.winfo_pointerxy()
        ox, oy = self.ptr
        moved = abs(px - ox) + abs(py - oy)
        self.ptr = (px, py)
        self.still_t = 0.0 if moved > 2 else self.still_t + dt
        return px, py

    def loop(self):
        if self.host is not None:
            if not self.root.winfo_exists():
                return
            self.monitors = self.host.monitors     # screens plugged in or out: she follows Cupcake's list
        if self.state != "drag":
            m = self.area_at(self.x + self.W / 2)
            if m is not self.cur:
                self.use_area(m)
        now = time.monotonic()
        dt = min(0.1, now - self.last_tick)
        self.last_tick = now
        k = dt * 30            # effects were tuned in "30 fps frames"
        self.anim_t += dt
        self.state_t += dt
        hs = "_hat" if self.hat else ""
        frame = None
        if self.hidden:
            self.root.after(400, self.loop)
            return
        if self.bfly:
            if self.bfly.gone:
                self.bfly = None
            else:
                self.bfly.step(dt)
        self.gifts = [g for g in self.gifts if not g.gone]
        if not self.job and self.state not in ("drag", "fall"):
            self.update_pet(dt)
        ball = self.toy()
        if ball and self.host is None:             # the toy is Cupcake's: only she moves it (her friend just plays)
            ball.step(dt)
            if time.time() - ball.last_touch > 60 and ball.resting() and not ball.carried_by:
                self.put_yarn_away(); ball = None
        if self.friend is not None and not self.hidden:
            self.buddy_tick(dt)
        if self.game is not None:
            self.game.step(dt)

        if self.state == "fall":
            self.vy += 1600 * dt
            self.y += self.vy * dt
            frame = f"hang{int(self.anim_t / 0.1) % 4}"
            if self.y >= self.floor:
                self.y = self.floor
                if getattr(self, "resume", None) is not None:
                    self.target, self.resume = self.resume, None
                    self.set_state("walk")
                else:
                    self.set_state("idle", 1.5)
        elif self.state == "drag":
            frame = f"hang{int(self.anim_t / 0.12) % 4}"
        elif self.job:
            frame = self.run_job(dt)
            if self.job is None and self.y < self.floor - 2:
                self.vy = 0; self.set_state("fall")
        elif self.in_game():
            frame = self.game_frame(dt)
        elif self.state in ("meet", "greet", "follow", "fetch"):
            frame = self.behave_buddy(dt)
        elif self.state in ("pounce", "hop", "binky"):
            self.pvy += 1600 * dt
            self.x += self.pvx * dt
            self.y += self.pvy * dt
            frame = ("flap0" if int(self.state_t / 0.16) % 2 == 0 else "flap1") if self.state == "binky" else "pounce"
            if self.bfly and abs(self.bfly.cx - self.mouth_x()) < 40 and abs(self.bfly.y - (self.y + self.mouth_local()[1])) < 40:
                self.bfly.scare()
            if self.y >= self.floor and self.pvy > 0:
                self.y = self.floor
                if self.state == "pounce" and self.hunt:
                    px, py = self.ptr
                    if abs(px - self.mouth_x()) < 60:
                        self.spawn(self.heart); self.say("Got it!", 1.0)
                for i in range(2):
                    self.spawn(self.puffimg, life=14, vy=-0.2, world=True,
                               at=(self.W // 2 + (i * 2 - 1) * 8 * self.scale, self.H - 2 * self.scale))
                if self.bfly:
                    self.set_state("chase", 30)
                else:
                    self.set_state("idle", 1.2)
        elif self.state == "zoom":
            if self.walk_toward(self.target, dt, mult=3.4):
                self.set_state("idle", 1.5)
                self.say(self.zoom_end or self.talk("pant"), 1.2)
                self.zoom_dash = False
            if self.zoom_dash:
                frame = f"dash{int(self.anim_t / 0.12) % 2}"
            else:
                frame = f"walk{int(self.anim_t / 0.045) % self.atlas.walk_n}"
            self.puff_t += dt
            if self.puff_t > 0.09:
                self.puff_t = 0.0
                bx = self.W // 2 - self.facing * 12 * self.scale
                self.spawn(self.puffimg, life=12, vy=-0.3, world=True, at=(bx, self.H - 3 * self.scale))
        elif self.state == "spin":
            self.facing = 1 if int(self.state_t / 0.14) % 2 == 0 else -1
            frame = self.walk_frame()
            if self.state_t > self.dur:
                self.say("@_@ dizzy", 1.4)
                self.set_state("idle", 2)
        elif self.state == "groom":
            frame = "groom0" if int(self.state_t / 0.3) % 2 == 0 else "groom1"
            if self.state_t > self.dur:
                self.set_state("idle", 1.5)
        elif self.state == "stretch":
            frame = "stretch" if self.state_t < 1.4 else "yawn"
            if self.state_t > self.dur:
                self.set_state("idle", 1.5)
        elif self.state == "flap":
            frame = "flap0" if int(self.state_t / (0.09 if self.flap_hop else 0.18)) % 2 == 0 else "flap1"
            self.puff_t += dt
            if self.flap_fx and self.puff_t > 0.3:
                self.puff_t = 0.0
                img = self.featherimg if self.flap_fx == "feather" else self.fximg(self.flap_fx)
                self.spawn(img, life=40, vy=0.5, world=True,
                           at=(self.W // 2 + random.randint(-14, 14) * self.scale // 3, self.H - 18 * self.scale))
            if self.state_t > self.dur:
                if self.flap_hop:
                    self.pvx, self.pvy = self.facing * random.uniform(40, 90), -random.uniform(300, 380)
                    self.say("Wheee!", 0.9)
                    self.set_state("hop")
                else:
                    if self.flap_end:
                        self.say(self.flap_end, 1.6)
                    self.set_state("idle", 2)
        elif self.state == "sing":
            frame = "yawn" if int(self.state_t / 0.28) % 2 == 0 else "sit"
            self.puff_t += dt
            if self.puff_t > 0.45:
                self.puff_t = 0.0
                self.spawn(self.noteimg, life=34, vy=-0.8,
                           at=(self.W // 2 + self.facing * 10 * self.scale + random.randint(-6, 6), self.H - 22 * self.scale))
            if self.state_t > self.dur:
                self.say(EV.TALK[self.pet_kind()].get("sing", EV.TALK["Duck"]["sing"])[1], 1.4)
                self.set_state("idle", 1.5)
        elif self.state == "dig":
            frame = "peck0" if int(self.state_t / 0.14) % 2 == 0 else "peck1"
            self.puff_t += dt
            if self.puff_t > 0.12:
                self.puff_t = 0.0
                self.spawn(self.fximg("dirt"), life=14, vy=-1.2, world=True,
                           at=(self.W // 2 + self.facing * random.randint(4, 14) * self.scale // 3, self.H - 3 * self.scale))
            if self.state_t > self.dur:
                mx, _ = self.mouth_local()
                self.gifts.append(Gift(self, self.x + mx - 3 * self.scale,
                                       self.y + self.H - (self.atlas.fh - self.atlas.oy) * self.scale))
                self.say(EV.TALK[self.pet_kind()].get("dig", ("", "I found something!"))[1], 1.8)
                self.set_state("idle", 2)
        elif self.state == "snow":
            frame = "blink" if int(self.state_t / 0.7) % 3 == 0 else ("sit_tail" if self.state_t > 2 else "sit")
            self.puff_t += dt
            if self.puff_t > 0.18 and self.state_t < self.dur - 0.8:
                self.puff_t = 0.0
                self.spawn(self.fximg("snowflake"), life=50, vy=0.7, at=(random.randint(4, self.W - 4), TOP + 2))
            if self.state_t > self.dur:
                self.say(EV.TALK[self.pet_kind()].get("snow", ("", "Snow!"))[1], 1.6)
                self.set_state("idle", 2)
        elif self.state == "goprop":
            self.props = [p for p in self.props if not p.gone]
            if not self.props or self.state_t > self.dur:
                self.set_state("idle", 1.5)
                frame = "sit"
            else:
                p = self.props[0]
                if self.event_kind in ("food", "crumbs"):
                    face = 1 if p.cx >= self.x + self.W / 2 else -1
                    mx, _ = self.mouth_local(face)
                    tx = p.cx - mx
                else:
                    tx = p.cx - self.W / 2
                if self.walk_toward(tx, dt):
                    food = self.event_kind in ("food", "crumbs")
                    if food:
                        self.facing = 1 if p.cx >= self.x + self.W / 2 else -1
                    big = food and EV.TALK[self.pet_kind()]["food"][1] == 1     # one big thing takes longer
                    self.set_state("eat" if food else "splash", (2.0 if big else 0.9) if food else 2.6)
                    if self.event_kind == "splash":
                        self.say("Splish splash!", 1.6)
                frame = self.walk_frame()
        elif self.state == "eat":
            frame = "peck0" if int(self.state_t / 0.15) % 2 == 0 else "peck1"
            if self.state_t > self.dur:
                if self.props:
                    self.props.pop(0).destroy()
                self.props = [p for p in self.props if not p.gone]
                food = EV.TALK[self.pet_kind()].get("food", EV.TALK["Duck"]["food"])
                if self.props:
                    self.say(random.choice(food[3]), 0.6)
                    self.set_state("goprop", 15)
                else:
                    self.spawn(self.heart)
                    self.say(food[4], 1.6)
                    self.set_state("idle", 2)
        elif self.state == "splash":
            frame = ("flap0" if int(self.state_t / 0.12) % 2 == 0 else "flap1") if self.state_t < 1.6 else "blink"
            self.puff_t += dt
            if self.puff_t > 0.1 and self.state_t < 1.8:
                self.puff_t = 0.0
                for side in (-1, 1):
                    self.spawn(self.dropimg, life=12, vy=-1.4, world=True,
                               at=(self.W // 2 + side * random.randint(8, 18) * self.scale // 3, self.H - 3 * self.scale))
            if self.state_t > self.dur:
                self.say(EV.TALK[self.pet_kind()].get("splash", "Ahh, so fresh!"), 1.4)
                self.set_state("idle", 2)
        elif self.state == "purr":
            frame = "blink"
            if self.state_t > self.dur:
                self.set_state("idle", 1.0)
        elif self.state == "gift":
            frame = "pick"
            if self.state_t > 0.7 and not getattr(self, "_gift_dropped", False):
                self._gift_dropped = True
                mx, _ = self.mouth_local()
                self.gifts.append(Gift(self, self.x + mx - 3 * self.scale, self.y + self.H - (self.atlas.fh - self.atlas.oy) * self.scale))
                self.say(self.talk("gift"), 1.6)
            if self.state_t > self.dur:
                self.set_state("idle", 2)
        elif self.state == "chase":
            b = self.bfly
            if not b or b.gone:
                self.bfly = None
                self.say("Bye bye...", 1.2)
                self.set_state("idle", 2)
                frame = "sit"
            else:
                dx = b.cx - self.mouth_x()
                low = b.y > self.wb - 200
                if abs(dx) > 60:
                    self.walk_toward(self.x + dx - (40 if dx > 0 else -40), dt, mult=1.6)
                    frame = self.walk_frame()
                elif low and self.state_t > 1.0:
                    self.facing = 1 if dx > 0 else -1
                    mx, my = self.mouth_local()
                    T = 0.45
                    tx, ty = b.cx - mx, min(self.floor, b.y - my)
                    self.pvx = (tx - self.x) / T
                    self.pvy = (ty - self.y - 0.5 * 1600 * T * T) / T
                    self.set_state("pounce")
                    frame = "pounce"
                else:
                    self.facing = 1 if dx > 0 else -1
                    frame = f"crouch{int(self.anim_t / 0.12) % 2}"

        elif self.state == "swat":
            frame = "swat"
            if self.state_t > self.dur:
                self.set_state("play" if ball else "idle", 1.0)
        elif self.state == "sleep":
            frame = f"sleep{int(self.anim_t / 0.9) % 2}"
            self.z_t += dt
            if self.z_t > 2.0:
                self.z_t = 0.0
                self.spawn(self.zimg, life=45, vy=-0.5)
            if self.state_t > self.dur:
                self.set_state("idle", 2)
        elif ball and self.state != "sleep":
            if self.state not in ("play", "swat"):
                self.set_state("play")
            frame = self.behave_play(dt)
        elif self.hunt and (self.state in ("idle", "walk") and self.state_t > 0.5 or self.state in ("stalk", "crouch", "watch")):
            frame = self.behave_hunt(dt)
        elif self.state == "walk":
            if self.walk_toward(self.target, dt):
                self.set_state("idle")
            frame = self.walk_frame()
        else:  # idle / play leftovers
            if self.state not in ("idle",):
                self.set_state("idle")
            cyc = self.anim_t % 4.0
            frame = "blink" if cyc < 0.15 else ("sit_tail" if int(self.anim_t / 0.6) % 4 == 0 else "sit")
            if self.state_t > self.dur:
                self.pick_next()

        name = f"{frame}{hs}" if f"{frame}{hs}" in self.frames else (frame if frame in self.frames else "sit")
        key = (name, self.facing)
        if key != self.last_frame:
            self.cv.itemconfig(self.sprite, image=self.img(name))
            self.last_frame = key

        gdx = gdy = 0
        if self.last_geo is not None:
            gdx, gdy = int(self.x) - self.last_geo[0], int(self.y) - self.last_geo[1]
        for fx in self.effects[:]:
            it, vx, vy, life = fx[:4]
            wx, wy = (-gdx, -gdy) if len(fx) > 4 else (0, 0)
            self.cv.move(it, vx * k + wx, vy * k + wy)
            fx[3] -= k
            if fx[3] <= 0:
                self.cv.delete(it); self.effects.remove(fx)
        if self.bubble_items and time.time() > self.bubble_until:
            self.clear_bubble()

        if self.state != "drag":
            self.clamp_x()
            # walked onto a screen whose taskbar is lower: drop; higher: step up
            if not self.job and self.state not in ("fall", "pounce") and not (self.state == "game" and self.gs.get("air")):
                if self.y < self.floor - 3:
                    resume = self.target if self.state == "walk" else None
                    self.vy = 0; self.set_state("fall")
                    self.resume = resume          # keep walking after the little drop
                elif self.y > self.floor:
                    self.y = self.floor
        geo = (int(self.x), int(self.y))
        if geo != self.last_geo:                      # only move the window when it actually moved
            self.root.geometry(f"{self.W}x{self.H}+{geo[0]}+{geo[1]}")
            self.last_geo = geo
        if self.carry_icon and self.icons:
            idx, off = self.carry_icon
            mx, my = self.mouth_local()
            try:
                self.icons.set_position(idx, self.x + mx - off[0], self.y + my - off[1])
            except Exception:
                self.carry_icon = None
        if self.folder.visible or self.folder.fx_items:
            self.folder.tick(k)
        self.layer_t += dt
        # a quick layering check 4 times a second: keeps her on the desktop under apps,
        # and brings her back right away after Win+D ("Show desktop")
        if self.layer_t > 0.25 and not self.menu_open and not self.hidden:
            self.layer_t = 0.0
            self.apply_layer()

        # adaptive frame rate: smooth when moving, almost free when sitting or asleep
        moving = (self.job or ball or self.bfly or self.effects or (self.hunt and self.state != "watch") or self.folder.fx_items
                  or self.state in ("zoom", "spin", "hop", "chase", "groom", "purr", "flap", "sing", "goprop", "eat", "splash",
                                    "binky", "dig", "snow", "meet", "greet", "follow", "fetch", "game")
                  or self.game is not None
                  or (self.friend is not None and self.friend.state in ("meet", "follow", "zoom"))
                  or self.state in ("fall", "drag", "walk", "pounce", "swat", "stalk", "crouch", "play"))
        delay = 33 if moving else (250 if self.state == "sleep" else 66 if self.state == "watch" else 100)
        self.root.after(delay, self.loop)
