"""The "Customize Cupcake" window: pet (cat or duck), colours, an accessory and her name, with a live preview."""
import random
import tkinter as tk
import tkinter.font as tkfont

from cupcake.art import pets as ART

BG, PANEL, CARD, TEXT, SUB, ACCENT, LINE, SEP = ("#fff7f1", "#ffe1eb", "#ffffff", "#4a2a24", "#9a7468",
                                                 "#ff6f9e", "#5a3a33", "#f0dccf")
SHADOW = "#f6c3d3"
PREVIEW_SEQ = (["walk0", "walk1", "walk2", "walk3", "walk4", "walk5"] * 3 + ["sit"] * 8 + ["blink"] + ["sit"] * 6
               + ["groom0", "groom1"] * 4 + ["sit_tail"] * 4 + ["sit"] * 4)
GW, GH = 56, 40          # preview stage in sprite pixels
FEET = GH - 6            # the row her feet stand on


class Customizer:
    def __init__(self, app):
        self.app = app
        self.style = dict(ART.DEFAULT_STYLE, **app.style)
        self.cache = {}
        self.boxes = {}
        self.i = 0
        self.win = w = tk.Toplevel(app.root)
        w.title(f"Customize {app.name}")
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
        self.ft = tkfont.Font(family="Segoe UI", size=16, weight="bold")
        self.z = 4
        self.build_preview()
        self.build_controls()
        self.refresh()
        self.tick()
        self.place_window()

    # ------------------------------------------------------------ layout
    def build_preview(self):
        left = tk.Frame(self.win, bg=PANEL, padx=18, pady=18)
        left.grid(row=0, column=0, sticky="nsew")
        tk.Label(left, text="PREVIEW", font=self.fs, bg=PANEL, fg=SUB).pack()
        self.pv = tk.Canvas(left, width=GW * self.z, height=GH * self.z, bg=PANEL, highlightthickness=0)
        self.pv.pack(pady=(6, 4))
        self.pv_img = self.pv.create_image(0, 0, anchor="nw")
        self.name_lbl = tk.Label(left, text=self.app.name, font=self.ft, bg=PANEL, fg=TEXT)
        self.name_lbl.pack()
        self.summary = tk.Label(left, text="", font=self.fs, bg=PANEL, fg=SUB, wraplength=GW * self.z, justify="center")
        self.summary.pack(pady=(2, 0))

    def section(self, parent, row, title):
        tk.Label(parent, text=title, font=self.fh, bg=BG, fg=TEXT).grid(row=row, column=0, columnspan=3, sticky="w",
                                                                         pady=(12 if row else 0, 6))
        card = tk.Frame(parent, bg=CARD, padx=12, pady=8, highlightthickness=1, highlightbackground=SEP)
        card.grid(row=row + 1, column=0, columnspan=3, sticky="we")
        return card

    def build_controls(self):
        right = tk.Frame(self.win, bg=BG, padx=20, pady=16)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)

        # name
        card = self.section(right, 0, "Name")
        self.name_var = tk.StringVar(value=self.app.name)
        e = tk.Entry(card, textvariable=self.name_var, font=self.f, width=30, relief="flat", bg="#fff4f7",
                     highlightthickness=1, highlightbackground=SEP, highlightcolor=ACCENT)
        e.grid(row=0, column=0, sticky="we", ipady=4)
        self.name_var.trace_add("write", lambda *a: self.name_lbl.config(text=self.name_var.get().strip()[:20] or "Cupcake"))

        # pet
        card = self.section(right, 2, "Pet")
        self.pet_btns = {}
        for i, pet in enumerate(ART.PETS):
            b = tk.Label(card, text=pet, font=self.fb, bg=CARD, fg=TEXT, width=118, pady=4, cursor="hand2",
                         compound="left", padx=8, highlightthickness=1, highlightbackground=SEP)
            b.grid(row=0, column=i, padx=3, pady=2, sticky="w")
            b.bind("<Button-1>", lambda e, n=pet: self.pick("pet", n))
            self.pet_btns[pet] = b

        # colours: one set of rows per pet, only the chosen pet's set is shown
        card = self.section(right, 4, "Colours")
        self.colour_card = card
        self.rowsets = {}
        sets = {
            "Cat": (("fur", "Fur", ART.FUR, lambda v: v[2]),
                    ("patches", "Patches", ART.PATCHES, lambda v: v[2] if v else None),
                    ("eyes", "Eyes", ART.EYES, lambda v: v[1]),
                    ("collar", "Collar", ART.COLLARS, lambda v: v[0] if v else None)),
            "Duck": (("feathers", "Feathers", ART.FEATHERS, lambda v: v[2]),
                     ("head", "Head", ART.HEADS, lambda v: v[2] if v else None),
                     ("beak", "Beak", ART.BEAKS, lambda v: v[1]),
                     ("eyes", "Eyes", ART.EYES, lambda v: v[1]),
                     ("collar", "Bow tie", ART.COLLARS, lambda v: v[0] if v else None)),
        }
        for pet, rows in sets.items():
            fr = tk.Frame(card, bg=CARD)
            fr.grid(row=0, column=0, sticky="w")
            items = []
            for r, (key, label, table, colour) in enumerate(rows):
                tk.Label(fr, text=label, font=self.fb, bg=CARD, fg=TEXT, width=8, anchor="w").grid(row=r, column=0, sticky="w", pady=3)
                cv = self.swatches(fr, key, table, colour)
                cv.grid(row=r, column=1, sticky="w", pady=3)
                lbl = tk.Label(fr, text="", font=self.fs, bg=CARD, fg=SUB, width=10, anchor="w")
                lbl.grid(row=r, column=2, sticky="w", padx=(8, 0))
                items.append((key, cv, lbl))
            self.rowsets[pet] = (fr, items)

        # accessory
        card = self.section(right, 6, "Accessory")
        self.acc_btns = {}
        for i, name in enumerate(ART.ACCESSORIES):
            b = tk.Label(card, text=name, font=self.f, bg=CARD, fg=TEXT, width=10, pady=4, cursor="hand2",
                         highlightthickness=1, highlightbackground=SEP)
            b.grid(row=i // 4, column=i % 4, padx=3, pady=3, sticky="we")
            b.bind("<Button-1>", lambda e, n=name: self.pick("accessory", n))
            self.acc_btns[name] = b
        tk.Label(card, text="The yellow hard hat still goes on while cleaning.", font=self.fs, bg=CARD, fg=SUB).grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(6, 0))

        # footer
        tk.Frame(right, bg=SEP, height=1).grid(row=8, column=0, columnspan=3, sticky="we", pady=(16, 10))
        bar = tk.Frame(right, bg=BG)
        bar.grid(row=9, column=0, columnspan=3, sticky="we")
        for text, cmd in (("Surprise me", self.randomize), ("Reset", self.reset)):
            self.button(bar, text, cmd).pack(side="left", padx=(0, 6))
        self.button(bar, "Save", self.save, main=True).pack(side="right")
        self.button(bar, "Cancel", self.win.destroy).pack(side="right", padx=6)

    def button(self, parent, text, cmd, main=False):
        b = tk.Label(parent, text=text, font=self.fb if main else self.f, padx=16, pady=6, cursor="hand2",
                     bg=ACCENT if main else CARD, fg="#ffffff" if main else TEXT,
                     highlightthickness=1, highlightbackground=ACCENT if main else SEP)
        b.bind("<Button-1>", lambda e: cmd())
        return b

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

    def refresh(self):
        st = self.style
        pet = st.get("pet", "Cat")
        for p, (fr, items) in self.rowsets.items():
            if p == pet:
                fr.grid()
            else:
                fr.grid_remove()
            for key, cv, lbl in items:
                for name, ring in cv.items.items():
                    cv.itemconfig(ring, outline=ACCENT if st[key] == name else "")
                lbl.config(text=st[key])
        for name, b in self.acc_btns.items():
            on = st["accessory"] == name
            b.config(bg=ACCENT if on else CARD, fg="#ffffff" if on else TEXT,
                     highlightbackground=ACCENT if on else SEP)
        for name, b in self.pet_btns.items():
            on = pet == name
            b.config(image=self.pet_icon(name, ACCENT if on else CARD), bg=ACCENT if on else CARD, fg="#ffffff" if on else TEXT,
                     highlightbackground=ACCENT if on else SEP)
        if pet == "Duck":
            bits = [st["feathers"] + " feathers", "" if st["head"] == "Same" else st["head"].lower() + " head",
                    st["beak"].lower() + " beak", st["eyes"].lower() + " eyes",
                    "" if st["collar"] == "None" else st["collar"].lower() + " bow tie"]
        else:
            bits = [st["fur"] + " fur", "no patches" if st["patches"] == "None" else st["patches"].lower() + " patches",
                    st["eyes"].lower() + " eyes", "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar"]
        if st["accessory"] != "None":
            bits.append(st["accessory"].lower())
        self.summary.config(text=" · ".join(b for b in bits if b))

    def pet_icon(self, pet, bg):
        """A small picture of the cat or the duck in the current colours, for the Pet buttons."""
        st = dict(self.style, pet=pet)
        key = ("icon", bg) + tuple(sorted(st.items()))
        if key not in self.cache:
            ART.set_style(st)
            try:
                g = ART.render("sit")
            finally:
                ART.set_style(self.app.style)
            x0, y0, w = ART.OX - 16, 0, 32
            rows = ["{" + " ".join((g[y][x] if 0 <= y < ART.FH and 0 <= x < ART.FW and g[y][x] else bg)
                                   for x in range(x0, x0 + w)) + "}" for y in range(y0, y0 + w)]
            img = tk.PhotoImage(width=w, height=w)
            img.put(" ".join(rows))
            self.cache[key] = img.zoom(2, 2)
        return self.cache[key]

    def randomize(self):
        pet = random.choice(ART.PETS)
        self.style = {"pet": pet, "fur": random.choice(list(ART.FUR)), "patches": random.choice(list(ART.PATCHES)),
                      "eyes": random.choice(list(ART.EYES)), "collar": random.choice(list(ART.COLLARS)),
                      "accessory": random.choice(ART.ACCESSORIES), "feathers": random.choice(list(ART.FEATHERS)),
                      "head": random.choice(list(ART.HEADS)), "beak": random.choice(list(ART.BEAKS))}
        self.refresh()

    def reset(self):
        self.style = dict(ART.DEFAULT_STYLE)
        self.name_var.set("Cupcake")
        self.refresh()

    # ------------------------------------------------------------ preview
    def grids(self):
        """Every preview frame in the current style, plus the box they all fit in (to centre her)."""
        key = tuple(sorted(self.style.items()))
        if key not in self.boxes:
            ART.set_style(self.style)
            try:
                frames = {n: ART.render(n) for n in set(PREVIEW_SEQ)}
            finally:
                ART.set_style(self.app.style)      # the cat on the desktop keeps her look until Save
            xs = [x for g in frames.values() for row in g for x, c in enumerate(row) if c]
            self.boxes[key] = (frames, min(xs), max(xs))
            if len(self.boxes) > 12:
                self.boxes.pop(next(iter(self.boxes)))
        return key, self.boxes[key]

    def frame(self, name):
        key, (frames, x0, x1) = self.grids()
        ck = (key, name)
        if ck not in self.cache:
            g = frames[name]
            ox = (GW - (x1 - x0 + 1)) // 2 - x0     # centre the widest pose horizontally
            oy = FEET - ART.OY                       # stand her on the stage floor
            rows = []
            for y in range(GH):
                row = []
                for x in range(GW):
                    sx, sy = x - ox, y - oy
                    c = g[sy][sx] if 0 <= sy < ART.FH and 0 <= sx < ART.FW else None
                    if not c:   # a soft floor shadow under her
                        c = SHADOW if ((x + 0.5 - GW / 2) / 15) ** 2 + ((y + 0.5 - FEET - 0.5) / 1.8) ** 2 <= 1 else PANEL
                    row.append(c)
                rows.append("{" + " ".join(row) + "}")
            img = tk.PhotoImage(width=GW, height=GH)
            img.put(" ".join(rows))
            self.cache[ck] = img.zoom(self.z, self.z)
            if len(self.cache) > 300:
                self.cache.clear()
        return self.cache[ck]

    def tick(self):
        if not self.win.winfo_exists():
            return
        self.pv.itemconfig(self.pv_img, image=self.frame(PREVIEW_SEQ[self.i % len(PREVIEW_SEQ)]))
        self.i += 1
        self.win.after(110, self.tick)

    def save(self):
        name = self.name_var.get().strip()[:20] or "Cupcake"
        self.app.apply_style(dict(self.style), name)
        self.win.destroy()
