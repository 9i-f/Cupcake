# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Little windows that live next to her: the folder, the yarn ball, the butterfly, gifts and floor props."""

import math
import random
import time
import tkinter as tk

from cupcake.art import sprites as S
from cupcake.system.layering import set_layer
from cupcake.ui.gfx import bubble
from cupcake.ui.gfx import make_overlay_window
from cupcake.ui.gfx import to_photo


# ------------------------------------------------------------------ folder target window

class FolderWin:
    def __init__(self, app):
        self.app = app
        self.build()

    def build(self):
        s = self.app.scale
        self.w = max(18 * s + 40, 110)
        self.h = 15 * s + 60
        self.win, self.cv = make_overlay_window(self.app.root, self.w, self.h)
        self.win.withdraw()
        self.img = to_photo(S.folder(), s)
        self.check = to_photo(S.check(), max(2, s - 1))
        self.star = to_photo(S.star(), max(2, s - 1))
        self.fx = self.w // 2
        self.fy = self.h - 22
        self.item = self.cv.create_image(self.fx, self.fy, image=self.img, anchor="s")
        self.label = None
        self.fx_items = []  # (item, vx, vy, life)
        self.bounce = 0
        self.visible = False
        self.x = self.y = 0

    def destroy(self):
        self.win.destroy()

    def place(self, x, floor_bottom):
        self.x, self.y = int(x), int(floor_bottom - self.h + 22 - 2)
        self.win.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")

    def show(self, cat):
        if self.label:
            for i in self.label: self.cv.delete(i)
        self.label = bubble(self.cv, self.fx, self.h - 20, cat)
        if not self.visible:
            self.win.deiconify(); set_layer(self.win, self.app.on_top)
            self.visible = True

    def hide(self):
        self.win.withdraw(); self.visible = False

    def mouth_target(self):
        """Screen x where the cat's mouth should be to drop into the folder."""
        return self.x + self.fx - 4

    def burst_at(self, sx, sy):
        """Show only the check + sparkles centred on a screen point (real desktop folder icon)."""
        self.cv.itemconfig(self.item, state="hidden")
        if self.label:
            for i in self.label: self.cv.delete(i)
            self.label = None
        self.x, self.y = int(sx - self.fx), int(sy - self.fy + 7 * self.app.scale)
        self.win.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")
        if not self.visible:
            self.win.deiconify(); set_layer(self.win, self.app.on_top); self.visible = True
        self.celebrate()

    def reset(self):
        self.cv.itemconfig(self.item, state="normal")

    def celebrate(self):
        self.bounce = 8
        top = self.fy - 15 * self.app.scale
        it = self.cv.create_image(self.fx, top - 4, image=self.check, anchor="s")
        self.fx_items.append([it, 0, -0.6, 30])
        for _ in range(3):
            it = self.cv.create_image(self.fx + random.randint(-30, 30), top + random.randint(0, 20), image=self.star)
            self.fx_items.append([it, random.uniform(-0.6, 0.6), random.uniform(-1.4, -0.6), random.randint(18, 30)])

    def tick(self, k=1.0):
        if self.bounce:
            self.bounce -= 1
            dy = -[0, 1, 2, 3, 4, 3, 2, 1, 0][self.bounce]
            self.cv.coords(self.item, self.fx, self.fy + dy)
        for fx in self.fx_items[:]:
            it, vx, vy, life = fx
            self.cv.move(it, vx * k, vy * k)
            fx[3] -= k
            if fx[3] <= 0:
                self.cv.delete(it); self.fx_items.remove(fx)


# ------------------------------------------------------------------ yarn ball

class Yarn:
    """Her favourite toy (yarn for the cat, a ball for the dog...): throw it with the mouse and she chases it."""
    G = 1700.0

    def __init__(self, app, x, y, grids=None, on_right=None):
        self.app = app
        s = app.scale
        self.size = 11 * s
        self.win, self.cv = make_overlay_window(app.root, self.size, self.size)
        pet = app.pet_kind()
        grids = grids or (S.toy(pet, 0), S.toy(pet, 1))      # a game passes its own ball (a football)
        self.imgs = [to_photo(g, s) for g in grids]
        self.carried_by = None      # a dog fetching it carries it in her mouth
        self.item = self.cv.create_image(0, 0, anchor="nw", image=self.imgs[0])
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = 0.0, 0.0
        self.roll = 0.0
        self.held = None
        self.trail = []
        self.last_touch = time.time()
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_motion)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        self.cv.bind("<Button-3>", lambda e: (on_right or app.put_yarn_away)())
        set_layer(self.win, app.on_top)
        self.geo = None
        self.place()

    @property
    def floor(self):
        return self.app.area_at(self.cx)["work"][3] - self.size

    @property
    def cx(self):
        return self.x + self.size / 2

    def resting(self):
        return self.y >= self.floor - 1 and abs(self.vx) < 40 and abs(self.vy) < 40

    def on_press(self, e):
        self.carried_by = None
        self.held = (e.x_root - self.x, e.y_root - self.y)
        self.trail = [(time.time(), e.x_root, e.y_root)]

    def on_motion(self, e):
        if self.held:
            self.x, self.y = e.x_root - self.held[0], e.y_root - self.held[1]
            self.trail = (self.trail + [(time.time(), e.x_root, e.y_root)])[-6:]
            self.place()

    def on_release(self, e):
        if not self.held:
            return
        self.held = None
        self.last_touch = time.time()
        if len(self.trail) >= 2:  # throw with the speed of the last bit of the drag
            (t0, x0, y0), (t1, x1, y1) = self.trail[0], self.trail[-1]
            dt = max(0.016, t1 - t0)
            self.vx = max(-2500, min(2500, (x1 - x0) / dt))
            self.vy = max(-2500, min(2500, (y1 - y0) / dt))

    def kick(self, vx, vy):
        self.vx, self.vy = vx, vy
        self.last_touch = time.time()

    def step(self, dt):
        if self.held:
            return
        if self.carried_by:         # in a fetching dog's mouth
            p = self.carried_by
            mx, my = p.mouth_local()
            self.x, self.y = p.x + mx - self.size / 2, p.y + my - self.size / 2
            self.vx = self.vy = 0.0
            self.place()
            return
        a = self.app
        self.vy += self.G * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= self.floor:
            self.y = self.floor
            self.vy = -self.vy * 0.5 if abs(self.vy) > 120 else 0.0
            self.vx *= 0.25 ** dt  # rolling friction
            if abs(self.vx) < 8:
                self.vx = 0.0
        l, r = a.span_at(self.cx)
        if self.x < l:
            self.x, self.vx = l, abs(self.vx) * 0.7
        if self.x > r - self.size:
            self.x, self.vx = r - self.size, -abs(self.vx) * 0.7
        self.roll += abs(self.vx) * dt
        self.place()

    def place(self):
        geo = (int(self.x), int(self.y))
        if geo != self.geo:
            self.win.geometry(f"{self.size}x{self.size}+{geo[0]}+{geo[1]}")
            self.cv.itemconfig(self.item, image=self.imgs[int(self.roll / 18) % 2])
            self.geo = geo

    def destroy(self):
        self.win.destroy()


class Thing:
    """A little picture on its own window, moved by a game: a goal, a net, a bubble, a falling treat."""
    def __init__(self, app, grids, x, y, on_click=None):
        self.app = app
        s = app.scale
        self.imgs = [to_photo(g, s) for g in grids]
        self.w, self.h = len(grids[0][0]) * s, len(grids[0]) * s
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.item = self.cv.create_image(0, 0, anchor="nw", image=self.imgs[0])
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.i = 0
        self.geo = None
        self.gone = False
        if on_click:
            self.cv.bind("<Button-1>", lambda e: on_click(self))
        set_layer(self.win, app.on_top)
        self.place()

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2

    def frame(self, i):
        i %= len(self.imgs)
        if i != self.i:
            self.i = i
            self.cv.itemconfig(self.item, image=self.imgs[i])

    def place(self):
        geo = (int(self.x), int(self.y))
        if geo != self.geo:
            self.win.geometry(f"{self.w}x{self.h}+{geo[0]}+{geo[1]}")
            self.geo = geo

    def destroy(self):
        if not self.gone:
            self.gone = True
            self.win.destroy()


# ------------------------------------------------------------------ little visitors

class Butterfly:
    """A butterfly that flutters around near the taskbar for a while; Cupcake chases it."""
    def __init__(self, app):
        self.app = app
        s = app.scale
        self.w, self.h = 9 * s, 7 * s
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.imgs = [to_photo(S.butterfly(0), s), to_photo(S.butterfly(1), s)]
        self.item = self.cv.create_image(0, 0, anchor="nw", image=self.imgs[0])
        l, t, r, b = app.cur["work"]
        side = random.choice((-1, 1))
        self.x = (l - self.w) if side > 0 else r
        self.y = b - random.randint(120, 220)
        self.vx = self.vy = 0.0
        self.age = 0.0
        self.life = random.uniform(12, 18)
        self.goal = None
        self.flee = 0.0
        self.gone = False
        set_layer(self.win, app.on_top)

    @property
    def cx(self):
        return self.x + self.w / 2

    def scare(self):
        self.flee = 0.9

    def step(self, dt):
        a = self.app
        self.age += dt
        l, r = a.span_at(a.x + a.W / 2)
        b = a.wb
        leaving = self.age > self.life
        if self.goal is None or random.random() < dt * 0.6:
            self.goal = (random.uniform(l + 40, r - 40), b - random.uniform(50, 230))
        gx, gy = self.goal
        if leaving:
            gy = a.wt - 80
        if self.flee > 0:
            self.flee -= dt
            gy = b - 320
        ax, ay = (gx - self.x) * 1.2, (gy - self.y) * 1.2
        self.vx += (ax - self.vx) * min(1, dt * 2)
        self.vy += (ay - self.vy) * min(1, dt * 2)
        flap = math.sin(self.age * 22)
        self.x += max(-140, min(140, self.vx)) * dt
        self.y += max(-160, min(160, self.vy)) * dt + flap * 0.6
        self.cv.itemconfig(self.item, image=self.imgs[0 if flap > 0 else 1])
        self.win.geometry(f"{self.w}x{self.h}+{int(self.x)}+{int(self.y)}")
        if leaving and self.y < a.wt - 40:
            self.destroy()

    def destroy(self):
        if not self.gone:
            self.gone = True
            self.win.destroy()


class Gift:
    """A little gift Cupcake leaves for you (a flower, a feather, a bone...). Click it for a thank-you;
    it disappears after a while."""
    def __init__(self, app, x, floor_y):
        self.app = app
        s = app.scale
        grid = S.gift(app.pet_kind())
        self.w, self.h = len(grid[0]) * s, len(grid) * s
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.img = to_photo(grid, s)
        self.cv.create_image(0, 0, anchor="nw", image=self.img)
        self.win.geometry(f"{self.w}x{self.h}+{int(x)}+{int(floor_y - self.h)}")
        self.cv.bind("<Button-1>", self.picked)
        set_layer(self.win, app.on_top)
        self.gone = False
        self.win.after(15000, self.destroy)

    def picked(self, e=None):
        a = self.app
        for _ in range(3): a.spawn(a.heart)
        a.say("You like it?!", 1.6)
        self.destroy()

    def destroy(self):
        if not self.gone:
            self.gone = True
            try: self.win.destroy()
            except tk.TclError: pass


class Prop:
    """Something lying on the floor for a moment: food or a puddle (floor events)."""
    def __init__(self, app, grid, cx, floor_y, life_ms=15000):
        s = app.scale
        self.w, self.h = len(grid[0]) * s, len(grid) * s
        self.cx = cx
        self.win, self.cv = make_overlay_window(app.root, self.w, self.h)
        self.img = to_photo(grid, s)
        self.cv.create_image(0, 0, anchor="nw", image=self.img)
        self.win.geometry(f"{self.w}x{self.h}+{int(cx - self.w / 2)}+{int(floor_y - self.h)}")
        set_layer(self.win, app.on_top)
        self.gone = False
        self.win.after(life_ms, self.destroy)

    def destroy(self):
        if not self.gone:
            self.gone = True
            try: self.win.destroy()
            except tk.TclError: pass
