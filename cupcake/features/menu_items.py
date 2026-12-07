# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""The tray icon, her right-click menu and the Customize window."""

import tkinter as tk

from cupcake.art import pets as ART
from cupcake.config import data_dir
from cupcake.config import save_cfg
from cupcake.system.layering import set_layer
from cupcake.ui import tray as TRAY
from cupcake.ui.customizer import Customizer
from cupcake.ui.gfx import to_photo
from cupcake.ui.menu import MenuCard
from cupcake.version import __version__


class MenuMixin:
    """Part of Cat: the tray icon, her right-click menu and the Customize window."""

    def tray_tick(self):
        if not self.tray or not self.tray.ok:
            return
        self.tray.poll()
        self.root.after(150, self.tray_tick)

    def tray_menu(self):
        if self.tray:
            self.tray.foreground()
        pos = TRAY.cursor_pos() or self.root.winfo_pointerxy()
        self.open_menu(pos[0], pos[1])

    def face_image(self):
        if not hasattr(self, "_face"):
            k = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
            with ART.styled(self.style):        # her own face (her friend looks different)
                g = TRAY._face(22)
            self._face = to_photo([[c or "#ffe1eb" for c in row] for row in g], max(2, round(2 * k)))
        return self._face

    def friend_menu_items(self):
        """The right-click menu on her friend."""
        host = self.host
        header = {"title": self.name, "subtitle": f"is visiting {host.name}", "img": self.face_image(), "bars": []}
        nap = self.wake if self.state == "sleep" else (lambda: self.set_state("sleep", 120))
        items = [
            {"type": "item", "icon": "heart", "label": f"Play with {host.name}", "action": self.play_together},
            {"type": "item", "icon": "dice", "label": "Surprise me!", "action": self.random_event},
            {"type": "sub", "icon": "games", "label": "Games", "items": self.game_menu_items},
            {"type": "item", "icon": "moon", "label": "Wake up" if self.state == "sleep" else "Take a nap", "action": nap},
            {"type": "sep"},
            {"type": "item", "icon": "palette", "label": f"Customize {self.name}...", "action": self.open_customizer},
            {"type": "item", "icon": "power", "label": f"Send {self.name} home", "action": self.send_friend_home},
        ]
        return items, header

    def menu_items(self):
        if self.host is not None:
            return self.friend_menu_items()
        busy = bool(self.job)
        st = self.stats
        bars = []
        if st.get("cpu") is not None: bars.append(("CPU", st["cpu"], "#ff9a5c" if st["cpu"] < 85 else "#e85a5a"))
        if st.get("ram") is not None: bars.append(("RAM", st["ram"], "#7fb8ff" if st["ram"] < 90 else "#e85a5a"))
        if st.get("batt"): bars.append(("BAT", st["batt"][0], "#3fb37f" if st["batt"][0] > 20 else "#e85a5a"))
        mood = ("asleep" if self.state == "sleep" else "working hard" if self.job else "playing" if (self.ball or self.bfly)
                else "hunting" if self.hunt else "hanging out")
        ver = f"v{__version__}" + (f"  ·  v{self.update_info['version']} is out!" if self.update_info else "")
        header = {"title": self.name, "subtitle": f"is {mood}  ·  {ver}", "img": self.face_image(), "bars": bars}

        def clip_items():
            if not self.clips:
                return [{"type": "item", "label": "Copy some text first", "disabled": True}]
            out = []
            for t in self.clips[:15]:
                short = " ".join(t.split())
                short = short[:38] + "..." if len(short) > 40 else short
                out.append({"type": "item", "label": short, "action": lambda t=t: self.paste_back(t)})
            out += [{"type": "sep"}, {"type": "item", "icon": "power", "label": "Clear history", "action": self.clear_clips}]
            return out

        def screen_items():
            off = set(self.cfg.get("screens_off", []))
            out = []
            for mon in self.monitors:
                l, t, r, b = mon["rect"]
                out.append({"type": "toggle", "icon": "screen", "value": mon["id"] not in off,
                            "label": f"Screen {mon['n']}{' (main)' if mon['primary'] else ''}  {r - l}x{b - t}",
                            "action": lambda i=mon["id"]: self.toggle_screen(i)})
            return out

        def size_items():
            return [{"type": "toggle", "icon": "size", "label": lab, "value": self.scale == sc,
                     "action": lambda sc=sc: self.set_scale(sc)} for lab, sc in (("Small", 2), ("Medium", 3), ("Large", 4))]

        nap = self.wake if self.state == "sleep" else (lambda: self.set_state("sleep", 120))
        items = [
            *([{"type": "item", "icon": "download", "label": f"Update to v{self.update_info['version']}", "hint": "new!",
                 "action": self.start_update, "disabled": busy or bool(self.dl_job)}, {"type": "sep"}] if self.update_info else []),
            {"type": "item", "icon": "broom", "label": "Clean my desktop", "action": lambda: self.start_clean("desktop"), "disabled": busy},
            {"type": "item", "icon": "download", "label": "Sort my Downloads", "action": lambda: self.start_clean("downloads"), "disabled": busy},
            {"type": "item", "icon": "undo", "label": "Undo last clean", "action": self.undo, "disabled": busy},
            {"type": "sep"},
            {"type": "sub", "icon": "clip", "label": "Clipboard history", "items": clip_items},
            {"type": "item", "icon": "dice", "label": "Surprise me!", "action": self.random_event, "disabled": busy},
            {"type": "sub", "icon": "games", "label": "Games", "items": self.game_menu_items},
            {"type": "toggle", "icon": "target", "label": "Hunt my cursor", "value": self.hunt, "action": self.toggle_hunt},
            {"type": "toggle", "icon": "spark", "label": "Random events", "value": self.cfg.get("events", True), "action": self.toggle_events},
            {"type": "item", "icon": "moon", "label": "Wake up" if self.state == "sleep" else "Take a nap", "action": nap, "disabled": busy},
            {"type": "sep"},
            *([{"type": "sub", "icon": "heart", "label": f"Friend: {self.friend.name}", "items": lambda: [
                {"type": "item", "icon": "heart", "label": "Play together", "action": self.play_together},
                {"type": "item", "icon": "palette", "label": f"Customize {self.friend.name}...", "action": self.friend.open_customizer},
                {"type": "item", "icon": "power", "label": f"Send {self.friend.name} home", "action": self.send_friend_home}]}]
              if self.friend else
              [{"type": "item", "icon": "heart", "label": "Invite a friend...", "action": self.invite_friend}]),
            {"type": "item", "icon": "palette", "label": f"Customize {self.name}...", "action": self.open_customizer},
            {"type": "sub", "icon": "screen", "label": "Screens", "items": screen_items},
            {"type": "sub", "icon": "size", "label": "Size", "items": size_items},
            {"type": "toggle", "icon": "pin", "label": "Always on top", "value": self.on_top, "action": self.toggle_on_top},
            {"type": "sub", "icon": "download", "label": "Updates", "items": lambda: [
                {"type": "item", "icon": "download", "label": "Check for updates now", "action": lambda: self.check_updates(True)},
                {"type": "toggle", "icon": "spark", "label": "Check automatically (daily)", "value": self.cfg.get("updates", True),
                 "action": self.toggle_updates},
                {"type": "item", "label": f"You have v{__version__}", "disabled": True}]},
            {"type": "item", "icon": "eye", "label": f"Show {self.name}" if self.hidden else f"Hide {self.name}", "action": self.toggle_hidden},
            {"type": "item", "icon": "power", "label": "Quit", "action": self.quit},
        ]
        return items, header

    def open_menu(self, x, y):
        if self.menu:
            self.menu.close_all()
        items, header = self.menu_items()
        self.menu_open = True
        self.menu = MenuCard(self, x, y, items, header=header)

    def open_customizer(self):
        if getattr(self, "custom_win", None) and self.custom_win.win.winfo_exists():
            self.custom_win.win.lift(); self.custom_win.win.focus_force()
            return
        self.custom_win = Customizer(self)

    def apply_style(self, style, name):
        """Give her a new look and/or name (from the Customize window)."""
        if self.host is not None:           # her friend: her own look, saved with Cupcake's settings
            self.style, self.name = dict(style), name
            self.atlas.style = self.style
            self.cache.clear()
            self.fx.clear()
            self.last_frame = None
            if hasattr(self, "_face"):
                del self._face
            self.cfg["friend"] = {"style": dict(style), "name": name}
            save_cfg(self.cfg)
            for _ in range(3):
                self.spawn(self.heart)
            self.say(f"I'm {name}! Do you like it?", 2.2)
            return
        self.style, self.name = style, name
        self.atlas.style = style
        self.cfg["style"], self.cfg["name"] = style, name
        save_cfg(self.cfg)
        ART.set_style(style)
        self.cache.clear()
        self.fx.clear()         # effects in the pet's colours (slime drops)
        self.last_frame = None
        if hasattr(self, "_face"):
            del self._face
        try:   # her tray icon and dialog icon wear the new look too
            self.ico = TRAY.write_ico(str(data_dir() / "cupcake.ico"))
            if self.tray:
                self.tray.set_icon(self.ico)
                self.tray.set_tip(name)
        except Exception:
            pass
        for _ in range(3):
            self.spawn(self.heart)
        self.say(f"I'm {name}! Do you like it?", 2.2)

    def toggle_events(self):
        self.cfg["events"] = not self.cfg.get("events", True)
        save_cfg(self.cfg)
        self.say("Surprises on!" if self.cfg["events"] else "I'll behave", 1.4)

    def toggle_hidden(self):
        self.hidden = not self.hidden
        wins = [self.root] + ([self.ball.win] if self.ball else []) + ([self.bfly.win] if self.bfly else []) \
            + [p.win for p in self.props if not p.gone]
        for w in wins:
            try:
                w.withdraw() if self.hidden else w.deiconify()
            except tk.TclError:
                pass
        if self.hidden:
            self.folder.hide()
        else:
            self.last_geo = None
            self.apply_layer()
            self.say("I'm back!", 1.3)
        if self.tray:
            self.tray.set_tip(f"{self.name} (hidden)" if self.hidden else self.name)
        if self.friend is not None:         # her friend hides and comes back with her
            self.friend.set_hidden(self.hidden)

    def toggle_on_top(self):
        self.on_top = not self.on_top
        self.cfg["on_top"] = self.on_top; save_cfg(self.cfg)
        self.apply_layer()
        self.say("On top of everything" if self.on_top else "Desktop only", 1.5)
        if self.friend is not None:
            self.friend.on_top = self.on_top
            self.friend.apply_layer()

    def apply_layer(self):
        set_layer(self.root, self.on_top)
        if self.folder and self.folder.visible:
            set_layer(self.folder.win, self.on_top)
        extra = ([self.ball.win] if self.ball else []) + ([self.bfly.win] if self.bfly else []) \
            + [g.win for g in self.gifts + self.props if not g.gone] \
            + ([th.win for th in self.game.things if not getattr(th, "gone", False)] if self.game else [])
        for w in extra:
            try:
                if w.winfo_exists():
                    set_layer(w, self.on_top)
            except tk.TclError:
                pass

    def set_scale(self, s):
        if s == self.scale or self.job:
            return
        if self.host is None:
            self.stop_game(quiet=True)
        self.scale = s
        self.cfg["scale"] = s; save_cfg(self.cfg)
        self.effects.clear(); self.bubble_items = None
        had_ball = self.ball is not None
        if self.host is None:
            self.put_yarn_away()
        self.build_window()
        self.last_geo = None
        self.y = self.floor
        if self.friend is not None:         # her friend grows or shrinks with her
            self.friend.set_scale(s)
        if had_ball: self.toggle_yarn()
