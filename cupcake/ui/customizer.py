"""The "Customize" window: pick a pet (cat, duck, dog, bunny, hamster, penguin, slime, monkey or gorilla), her colours,
an accessory (shared ones plus three of each pet's own) and her name, with a big live preview."""
import random
import tkinter as tk
import tkinter.font as tkfont

from cupcake.art import pets as ART

BG, PANEL, CARD, TEXT, SUB, ACCENT, LINE, SEP = ("#fff7f1", "#ffe1eb", "#ffffff", "#4a2a24", "#9a7468",
                                                 "#ff6f9e", "#5a3a33", "#f0dccf")
HOVER, ACCENT_D, SHADOW, STAGE_TOP, STAGE_BOT = "#fff0f5", "#e8558a", "#f6c3d3", "#fff3f7", "#ffe1eb"
GW, GH = 56, 40          # preview stage in sprite pixels
FEET = GH - 6            # the row her feet stand on
SHOWS = {                # what the preview plays
    "Walk": (["walk0", "walk1", "walk2", "walk3", "walk4", "walk5"] * 3 + ["sit"] * 8 + ["blink"] + ["sit"] * 6
             + ["groom0", "groom1"] * 4 + ["sit_tail"] * 4 + ["sit"] * 4),
    "Tricks": (["flap0", "flap1"] * 6 + ["sit"] * 4 + ["dash0", "dash1"] * 6 + ["sit"] * 4 + ["peck0", "peck1"] * 5
               + ["swat"] * 5 + ["crouch0", "crouch1"] * 4 + ["pounce"] * 4 + ["sit"] * 4),
    "Nap": ["yawn"] * 6 + ["stretch"] * 8 + ["sleep0"] * 9 + ["sleep1"] * 9 + ["sleep0"] * 9 + ["sleep1"] * 9,
}
PREVIEW_SEQ = SHOWS["Walk"]


class Customizer:
    def __init__(self, app):
        self.app = app
        self.style = dict(ART.DEFAULT_STYLE, **app.style)
        self.cache = {}         # preview frames
        self.icons = {}         # pet and accessory pictures (kept apart: tk drops an image nobody holds)
        self.boxes = {}
        self.i = 0
        self.show = "Walk"
        self.tab = "Colours"
        self.win = w = tk.Toplevel(app.root)
        w.title(f"Customize {app.name}")
        self.is_friend = getattr(app, "host", None) is not None
        w.configure(bg=BG)
        w.resizable(False, False)
        w.attributes("-topmost", True)
        try:
            if app.ico:
                w.iconbitmap(app.ico)
        except tk.TclError:
            pass
        self.f = tkfont.Font(family="Segoe UI", size=10)
        self.fs = tkfont.Font(family="Segoe UI", size=9)
        self.fb = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.fh = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        self.ft = tkfont.Font(family="Segoe UI", size=17, weight="bold")
        self.z = 5
        self.build_header()
        self.build_preview()
        self.build_controls()
        self.build_footer()
        self.refresh()
        self.tick()
        self.place_window()

    # ------------------------------------------------------------ small widgets
    def button(self, parent, text, cmd, main=False):
        b = tk.Label(parent, text=text, font=self.fb if main else self.f, padx=16, pady=6, cursor="hand2",
                     bg=ACCENT if main else CARD, fg="#ffffff" if main else TEXT,
                     highlightthickness=1, highlightbackground=ACCENT if main else SEP)
        b.bind("<Button-1>", lambda e: cmd())
        base = ACCENT if main else CARD
        b.bind("<Enter>", lambda e: b.config(bg=ACCENT_D if main else HOVER))
        b.bind("<Leave>", lambda e: b.config(bg=base))
        return b

    def hover(self, widgets, is_on):
        """Light up a card under the mouse (unless it is the chosen one)."""
        def enter(e):
            if not is_on():
                for wd in widgets:
                    wd.config(bg=HOVER)
        def leave(e):
            if not is_on():
                for wd in widgets:
                    wd.config(bg=CARD)
        for wd in widgets:
            wd.bind("<Enter>", enter, add="+")
            wd.bind("<Leave>", leave, add="+")

    def title(self, parent, text, row, pad=14):
        tk.Label(parent, text=text, font=self.fh, bg=BG, fg=TEXT).grid(row=row, column=0, sticky="w", pady=(pad, 6))

    # ------------------------------------------------------------ layout
    def build_header(self):
        top = tk.Frame(self.win, bg=ACCENT, padx=20, pady=10)
        top.grid(row=0, column=0, columnspan=2, sticky="we")
        tk.Label(top, text="Customize", font=self.ft, bg=ACCENT, fg="#ffffff").pack(side="left")
        tk.Label(top, text="Pick a pet, her colours and something to wear. The preview updates as you go.",
                 font=self.fs, bg=ACCENT, fg="#ffe8f0").pack(side="left", padx=(14, 0), pady=(6, 0))

    def build_preview(self):
        left = tk.Frame(self.win, bg=PANEL, padx=18, pady=16)
        left.grid(row=1, column=0, rowspan=2, sticky="nsew")
        stage = tk.Frame(left, bg=CARD, highlightthickness=1, highlightbackground=SHADOW, padx=6, pady=6)
        stage.pack()
        self.pv = tk.Canvas(stage, width=GW * self.z, height=GH * self.z, bg=STAGE_TOP, highlightthickness=0)
        self.pv.pack()
        self.pv_img = self.pv.create_image(0, 0, anchor="nw")
        # what to watch: walking, tricks or a nap
        bar = tk.Frame(left, bg=PANEL)
        bar.pack(pady=(8, 0))
        self.show_btns = {}
        for name in SHOWS:
            b = tk.Label(bar, text=name, font=self.fs, padx=12, pady=3, cursor="hand2", bg=CARD, fg=TEXT,
                         highlightthickness=1, highlightbackground=SEP)
            b.pack(side="left", padx=2)
            b.bind("<Button-1>", lambda e, n=name: self.set_show(n))
            self.show_btns[name] = b
        # her name
        tk.Label(left, text="NAME", font=self.fs, bg=PANEL, fg=SUB).pack(anchor="w", pady=(14, 2))
        self.name_var = tk.StringVar(value=self.app.name)
        e = tk.Entry(left, textvariable=self.name_var, font=self.fh, relief="flat", bg=CARD, fg=TEXT, justify="center",
                     highlightthickness=1, highlightbackground=SEP, highlightcolor=ACCENT, insertbackground=TEXT)
        e.pack(fill="x", ipady=5)
        self.name_lbl = tk.Label(left, text="", font=self.fb, bg=PANEL, fg=TEXT)   # kept for older callers
        self.summary = tk.Label(left, text="", font=self.fs, bg=PANEL, fg=SUB, wraplength=GW * self.z, justify="center")
        self.summary.pack(pady=(10, 0))

    def build_controls(self):
        right = tk.Frame(self.win, bg=BG, padx=20, pady=6)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)

        # pets: cards with a picture and a name, two rows (five, then four)
        self.title(right, "Choose your pet", 0)
        grid = tk.Frame(right, bg=BG)
        grid.grid(row=1, column=0, sticky="w")
        self.pet_cards = {}
        for i, pet in enumerate(ART.PETS):
            card = tk.Frame(grid, bg=CARD, highlightthickness=1, highlightbackground=SEP, cursor="hand2", padx=4, pady=4)
            card.grid(row=i // 5, column=i % 5, padx=3, pady=4)
            pic = tk.Label(card, bg=CARD, cursor="hand2")
            pic.pack()
            name = tk.Label(card, text=pet, font=self.fb, bg=CARD, fg=TEXT, width=9, cursor="hand2")
            name.pack()
            for wd in (card, pic, name):
                wd.bind("<Button-1>", lambda e, n=pet: self.pick_pet(n))
            self.hover((card, pic, name), lambda n=pet: self.style.get("pet") == n)
            self.pet_cards[pet] = (card, pic, name)

        # tabs: Colours | Accessories
        tabs = tk.Frame(right, bg=BG)
        tabs.grid(row=2, column=0, sticky="we", pady=(16, 0))
        self.tab_btns = {}
        for name in ("Colours", "Accessories"):
            f = tk.Frame(tabs, bg=BG)
            f.pack(side="left", padx=(0, 18))
            lbl = tk.Label(f, text=name, font=self.fh, bg=BG, fg=TEXT, cursor="hand2")
            lbl.pack()
            bar = tk.Frame(f, height=3, bg=BG)
            bar.pack(fill="x", pady=(3, 0))
            lbl.bind("<Button-1>", lambda e, n=name: self.set_tab(n))
            self.tab_btns[name] = (lbl, bar)
        tk.Frame(right, bg=SEP, height=1).grid(row=3, column=0, sticky="we")

        # the tab pages all share one cell, so the window never changes size
        body = tk.Frame(right, bg=CARD, highlightthickness=1, highlightbackground=SEP)
        body.grid(row=4, column=0, sticky="nsew", pady=(10, 0))
        body.columnconfigure(0, weight=1)
        self.pages = {}
        for pet, rows in ART.ROWS.items():         # colours, one page per pet
            fr = tk.Frame(body, bg=CARD, padx=14, pady=10)
            fr.grid(row=0, column=0, sticky="nsew")
            items = []
            for r, (key, label, table, colour) in enumerate(rows):
                tk.Label(fr, text=label, font=self.fb, bg=CARD, fg=TEXT, width=8, anchor="w").grid(row=r, column=0, sticky="w", pady=3)
                cv = self.swatches(fr, key, table, colour)
                cv.grid(row=r, column=1, sticky="w", pady=3)
                lbl = tk.Label(fr, text="", font=self.fs, bg=CARD, fg=SUB, width=10, anchor="w")
                lbl.grid(row=r, column=2, sticky="w", padx=(8, 0))
                items.append((key, cv, lbl))
            self.pages[("Colours", pet)] = (fr, items)
        self.acc_tiles = {}
        self.blank = tk.PhotoImage(width=48, height=48)    # keeps the tiles their full size before their pictures
        for pet in ART.PETS:                       # accessories, one page per pet
            fr = tk.Frame(body, bg=CARD, padx=10, pady=8)
            fr.grid(row=0, column=0, sticky="nsew")
            own = set(ART.EXTRA_ACCESSORIES.get(pet, []))
            for i, acc in enumerate(ART.accessories_for(pet)):
                t = tk.Frame(fr, bg=CARD, highlightthickness=1, highlightbackground=SEP, cursor="hand2", padx=2, pady=2)
                t.grid(row=i // 5, column=i % 5, padx=3, pady=3)
                pic = tk.Label(t, bg=CARD, cursor="hand2", image=self.blank)
                pic.pack()
                name = tk.Label(t, text=acc, font=self.fs, bg=CARD, fg=ACCENT_D if acc in own else TEXT, width=11,
                                cursor="hand2")
                name.pack()
                for wd in (t, pic, name):
                    wd.bind("<Button-1>", lambda e, n=acc: self.pick("accessory", n))
                self.hover((t, pic, name), lambda n=acc: self.style.get("accessory") == n)
                self.acc_tiles[(pet, acc)] = (t, pic, name)
            tk.Label(fr, text=f"Pink names are {pet.lower()}-only. The yellow hard hat still goes on while cleaning.",
                     font=self.fs, bg=CARD, fg=SUB).grid(row=2, column=0, columnspan=5, sticky="w", pady=(4, 0))
            self.pages[("Accessories", pet)] = (fr, [])

    def build_footer(self):
        bar = tk.Frame(self.win, bg=BG, padx=20, pady=14)
        bar.grid(row=2, column=1, sticky="we")
        for text, cmd in (("\U0001F3B2  Surprise me", self.randomize), ("Reset", self.reset)):
            self.button(bar, text, cmd).pack(side="left", padx=(0, 6))
        self.button(bar, "Save", self.save, main=True).pack(side="right")
        self.button(bar, "Cancel", self.win.destroy).pack(side="right", padx=6)

    def swatches(self, parent, key, table, colour):
        s, gap = 24, 6
        cv = tk.Canvas(parent, width=len(table) * (s + gap), height=s + 6, bg=CARD, highlightthickness=0)
        cv.items = {}
        for i, (name, val) in enumerate(table.items()):
            x = i * (s + gap) + 3
            c = colour(val)
            ring = cv.create_oval(x - 2, 1, x + s + 2, s + 5, outline="", width=3)
            if c:
                cv.create_oval(x + 2, 5, x + s - 2, s + 1, fill=c, outline=LINE)
            else:   # "none": a white disc with a slash
                cv.create_oval(x + 2, 5, x + s - 2, s + 1, fill="#ffffff", outline=LINE)
                cv.create_line(x + 6, s - 3, x + s - 6, 9, fill="#c9467a", width=2)
            hit = cv.create_rectangle(x - 2, 0, x + s + 2, s + 6, outline="", fill="")
            cv.tag_bind(hit, "<Button-1>", lambda e, n=name: self.pick(key, n))
            cv.tag_bind(hit, "<Enter>", lambda e: cv.config(cursor="hand2"))
            cv.items[name] = ring
        return cv

    def place_window(self):
        w = self.win
        w.update_idletasks()
        px, py = self.app.root.winfo_pointerxy()
        a = self.app.area_at(px)["work"]
        x = min(max(a[0], px - w.winfo_width() // 2), a[2] - w.winfo_width())
        y = min(max(a[1], py - w.winfo_height() - 20), a[3] - w.winfo_height())
        w.geometry(f"+{int(x)}+{int(y)}")
        w.focus_force()

    # ------------------------------------------------------------ choices
    def pick(self, key, name):
        self.style[key] = name
        self.refresh()

    def pick_pet(self, pet):
        self.style["pet"] = pet
        if self.style.get("accessory") not in ART.accessories_for(pet):   # another pet's own accessory
            self.style["accessory"] = "None"
        self.refresh()

    def set_tab(self, name):
        self.tab = name
        self.refresh()

    def set_show(self, name):
        self.show = name
        self.i = 0
        self.refresh()

    def refresh(self):
        if len(self.icons) > 600:      # let go of the old pictures first: tk errors on a label whose image is gone
            for _, pic, _ in list(self.pet_cards.values()) + list(self.acc_tiles.values()):
                pic.config(image="")
            self.icons.clear()     # every picture on screen is set again below
        st = self.style
        pet = st.get("pet", "Cat") if st.get("pet") in ART.PETS else "Cat"
        if st.get("accessory") not in ART.accessories_for(pet):
            st["accessory"] = "None"
        # the page for this tab and pet on top
        fr, items = self.pages[(self.tab, pet)]
        fr.tkraise()
        for key, cv, lbl in items:
            for name, ring in cv.items.items():
                cv.itemconfig(ring, outline=ACCENT if st[key] == name else "")
            lbl.config(text=st[key])
        for name, (lbl, bar) in self.tab_btns.items():
            on = name == self.tab
            lbl.config(fg=ACCENT_D if on else SUB)
            bar.config(bg=ACCENT if on else BG)
        for name, b in self.show_btns.items():
            on = name == self.show
            b.config(bg=ACCENT if on else CARD, fg="#ffffff" if on else TEXT, highlightbackground=ACCENT if on else SEP)
        for name, (card, pic, lbl) in self.pet_cards.items():
            on = pet == name
            bg = ACCENT if on else CARD
            for wd in (card, pic, lbl):
                wd.config(bg=bg)
            card.config(highlightbackground=ACCENT_D if on else SEP)
            lbl.config(fg="#ffffff" if on else TEXT, text=("✓ " if on else "") + name)
            pic.config(image=self.pet_icon(name, bg))
        if self.tab == "Accessories":
            for acc in ART.accessories_for(pet):
                t, pic, lbl = self.acc_tiles[(pet, acc)]
                on = st["accessory"] == acc
                bg = ACCENT if on else CARD
                for wd in (t, pic, lbl):
                    wd.config(bg=bg)
                t.config(highlightbackground=ACCENT_D if on else SEP)
                own = acc in ART.EXTRA_ACCESSORIES.get(pet, [])
                lbl.config(fg="#ffffff" if on else (ACCENT_D if own else TEXT))
                pic.config(image=self.acc_icon(acc, bg))
        self.summary.config(text=pet + " · " + ART.summary(st)[0].lower() + ART.summary(st)[1:])

    # ------------------------------------------------------------ little pictures
    def _picture(self, st, x0, y0, w, size, bg, z=2):
        """Part of her sitting frame in style st, as a size x size picture (zoomed z times)."""
        with ART.styled(st):
            g = ART.render("sit")
        rows = []
        for y in range(size):
            sy = y0 + int(y * w / size)
            row = []
            for x in range(size):
                sx = x0 + int(x * w / size)
                c = g[sy][sx] if 0 <= sy < ART.FH and 0 <= sx < ART.FW else None
                row.append(c or bg)
            rows.append("{" + " ".join(row) + "}")
        img = tk.PhotoImage(width=size, height=size)
        img.put(" ".join(rows))
        return img.zoom(z, z)

    def pet_icon(self, pet, bg):
        """A small picture of the pet in the current colours, for the pet cards."""
        st = dict(self.style, pet=pet)
        if st.get("accessory") not in ART.accessories_for(pet):
            st["accessory"] = "None"
        key = ("icon", bg) + tuple(sorted(st.items()))
        if key not in self.icons:
            with ART.styled(st):
                g = ART.render("sit")
            # a 32 px square around her, standing on its bottom edge (small pets are not lost in empty sky)
            w = 32
            xs = [x for row in g for x, c in enumerate(row) if c]
            ys = [y for y in range(ART.FH) if any(g[y])]
            x0 = (min(xs) + max(xs) + 1) // 2 - w // 2 if xs else ART.OX - w // 2
            y0 = max(0, max(ys) + 1 - w) if ys else 0
            self.icons[key] = self._picture(st, x0, y0, w, w, bg)
        return self.icons[key]

    def acc_icon(self, acc, bg):
        """Her face wearing an accessory, for the accessory tiles."""
        st = dict(self.style, accessory=acc)
        key = ("acc", bg) + tuple(sorted(st.items()))
        if key not in self.icons:
            x0, y0, w = ART.FACES.get(st["pet"], ART.FACES["Cat"])
            grow = 4                                   # room for hats above the head
            self.icons[key] = self._picture(st, x0 - grow // 2, max(0, y0 - grow), w + grow, 24, bg)
        return self.icons[key]

    def randomize(self):
        st = dict(self.style, pet=random.choice(ART.PETS))
        st["accessory"] = random.choice(ART.accessories_for(st["pet"]))
        for rows in ART.ROWS.values():
            for key, _, table, _ in rows:
                st[key] = random.choice(list(table))
        self.style = st
        self.refresh()

    def reset(self):
        self.style = dict(ART.DEFAULT_STYLE)
        self.name_var.set("Cupcake")
        self.refresh()

    # ------------------------------------------------------------ preview
    def grids(self):
        """Every preview frame in the current style, plus the box they all fit in (to centre her)."""
        key = tuple(sorted(self.style.items())) + (self.show,)
        if key not in self.boxes:
            with ART.styled(self.style):         # the pets on the desktop keep their looks until Save
                frames = {n: ART.render(n) for n in set(SHOWS[self.show])}
            xs = [x for g in frames.values() for row in g for x, c in enumerate(row) if c]
            self.boxes[key] = (frames, min(xs), max(xs))
            if len(self.boxes) > 12:
                self.boxes.pop(next(iter(self.boxes)))
        return key, self.boxes[key]

    def frame(self, name):
        key, (frames, x0, x1) = self.grids()
        if name not in frames:
            name = next(iter(frames))
        ck = (key, name)
        if ck not in self.cache:
            g = frames[name]
            ox = (GW - (x1 - x0 + 1)) // 2 - x0     # centre the widest pose horizontally
            oy = FEET - ART.OY                       # stand her on the stage floor
            rows = []
            for y in range(GH):
                t = y / GH
                sky = ART._mix(STAGE_TOP, STAGE_BOT, t)
                row = []
                for x in range(GW):
                    sx, sy = x - ox, y - oy
                    c = g[sy][sx] if 0 <= sy < ART.FH and 0 <= sx < ART.FW else None
                    if not c:   # a soft floor shadow under her, a floor line, then the sky
                        if ((x + 0.5 - GW / 2) / 15) ** 2 + ((y + 0.5 - FEET - 0.5) / 1.8) ** 2 <= 1:
                            c = SHADOW
                        elif y == FEET + 3:
                            c = "#f8d2de"
                        else:
                            c = sky
                    row.append(c)
                rows.append("{" + " ".join(row) + "}")
            img = tk.PhotoImage(width=GW, height=GH)
            img.put(" ".join(rows))
            self.cache[ck] = img.zoom(self.z, self.z)
            if len(self.cache) > 400:
                self.cache.clear()
        return self.cache[ck]

    def tick(self):
        if not self.win.winfo_exists():
            return
        seq = SHOWS[self.show]
        self.pv.itemconfig(self.pv_img, image=self.frame(seq[self.i % len(seq)]))
        self.i += 1
        self.win.after(110, self.tick)

    def save(self):
        name = self.name_var.get().strip()[:20] or "Cupcake"
        self.app.apply_style(dict(self.style), name)
        self.win.destroy()
