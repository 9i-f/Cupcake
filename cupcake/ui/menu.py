"""Cupcake's own pop-up menu: a rounded, pastel card drawn on a tk Canvas, with pixel icons, toggle
switches and fly-out sub-menus. Used for the right-click on the cat and for the tray icon."""
import sys
import tkinter as tk
import tkinter.font as tkfont

from cupcake.art import sprites as S

IS_WIN = sys.platform == "win32"
KEY = "#ff00fe"
TH = dict(bg="#fff7f1", head="#ffe1eb", head2="#ffd0de", line="#5a3a33", text="#4a2a24", sub="#9a7468",
          hover="#ffdbe6", accent="#ff6f9e", sep="#f0dccf", off="#dccbc2", dis="#c6b2a8", bar="#f3e3da")


def _rounded(cv, x0, y0, x1, y1, r, **kw):
    """A rounded rectangle as one polygon of hard pixels (no anti-aliasing, so no fringe on the colour key)."""
    import math
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(0, 91, 10):
            a = math.radians(a0 + i)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return cv.create_polygon(pts, **kw)


class MenuCard:
    def __init__(self, app, x, y, items, parent=None, header=None):
        self.app, self.items, self.parent, self.header = app, items, parent, header
        self.child = None
        self.hover = -1
        self.open_after = None
        root = app.root
        try:
            k = root.winfo_fpixels("1i") / 96.0
        except tk.TclError:
            k = 1.0
        self.k = k = max(1.0, k)
        self.iz = max(1, round(1.6 * k))                  # icon zoom
        self.font = tkfont.Font(family="Segoe UI", size=10)
        self.bold = tkfont.Font(family="Segoe UI", size=12, weight="bold")
        self.small = tkfont.Font(family="Segoe UI", size=8)
        self.row_h = int(30 * k)
        self.pad = int(8 * k)
        self.head_h = int(64 * k) if header else 0
        widest = max([self.font.measure(it.get("label", "")) for it in items] + [self.bold.measure(header["title"]) + int(60 * k) if header else 0])
        self.w = max(int(200 * k), widest + int(100 * k))
        self.rows = []
        yy = self.head_h + self.pad
        for it in items:
            h = int(9 * k) if it["type"] == "sep" else self.row_h
            self.rows.append((yy, yy + h))
            yy += h
        self.h = yy + self.pad

        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        try:
            self.win.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        self.win.config(bg=KEY)
        self.cv = tk.Canvas(self.win, width=self.w, height=self.h, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.imgs = []
        self.place(x, y)
        self.draw()
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<Leave>", self.on_leave)
        self.cv.bind("<ButtonRelease-1>", self.on_click)
        self.win.bind("<Escape>", lambda e: self.close_all())
        if parent is None:
            self.win.focus_force()
            self.poll()

    # ---------------------------------------------------------------- layout
    def place(self, x, y):
        l, t, r, b = self.app.area_at(x)["work"]
        if x + self.w > r:
            x = (x - self.w) if self.parent is None else (self.parent.x - self.w + int(6 * self.k))
        if y + self.h > b:
            y = max(t, b - self.h) if self.parent is not None else max(t, y - self.h)
        self.x, self.y = int(max(l, x)), int(max(t, y))
        self.win.geometry(f"{self.w}x{self.h}+{self.x}+{self.y}")

    def draw(self):
        cv, k, T = self.cv, self.k, TH
        r = int(12 * k)
        self.bg_id = _rounded(cv, 0, 0, self.w - 1, self.h - 1, r, fill=T["bg"], outline=T["line"], width=max(1, int(2 * k)))
        if self.header:
            hd = self.header
            _rounded(cv, int(3 * k), int(3 * k), self.w - int(4 * k), self.head_h, r - 2, fill=T["head"], outline="")
            if hd.get("img"):
                cv.create_image(int(12 * k), self.head_h // 2 + int(2 * k), image=hd["img"], anchor="w")
            tx = int(12 * k) + (hd["img"].width() + int(10 * k) if hd.get("img") else 0)
            cv.create_text(tx, int(16 * k), text=hd["title"], font=self.bold, fill=T["text"], anchor="w")
            # little live bars: CPU / RAM / battery
            bx, by = tx, int(30 * k)
            for lab, val, col in hd.get("bars", []):
                cv.create_text(bx, by + int(5 * k), text=lab, font=self.small, fill=T["sub"], anchor="w")
                x0 = bx + int(30 * k); w = int(56 * k)
                cv.create_rectangle(x0, by + int(2 * k), x0 + w, by + int(8 * k), fill=T["bar"], outline="")
                cv.create_rectangle(x0, by + int(2 * k), x0 + int(w * max(0, min(1, val / 100))), by + int(8 * k), fill=col, outline="")
                cv.create_text(x0 + w + int(4 * k), by + int(5 * k), text=f"{val:.0f}%", font=self.small, fill=T["sub"], anchor="w")
                by += int(11 * k)
            if not hd.get("bars"):
                cv.create_text(tx, int(38 * k), text=hd.get("subtitle", ""), font=self.small, fill=T["sub"], anchor="w")
        self.hl = _rounded(cv, int(5 * k), 0, self.w - int(6 * k), 10, int(7 * k), fill=T["hover"], outline="", state="hidden")
        for it, (y0, y1) in zip(self.items, self.rows):
            if it["type"] == "sep":
                ym = (y0 + y1) // 2
                cv.create_line(int(14 * k), ym, self.w - int(14 * k), ym, fill=T["sep"], width=max(1, int(k)))
                continue
            dis = it.get("disabled")
            ym = (y0 + y1) // 2
            if it.get("icon"):
                img = S.icon(it["icon"])
                ph = tk.PhotoImage(width=12, height=12)
                ph.put(" ".join("{" + " ".join(c or T["bg"] for c in row) + "}" for row in img))
                ph = ph.zoom(self.iz, self.iz)
                self.imgs.append(ph)
                cv.create_image(int(14 * k), ym, image=ph, anchor="w")
            cv.create_text(int(14 * k) + 12 * self.iz + int(10 * k), ym, text=it["label"], font=self.font,
                           fill=T["dis"] if dis else T["text"], anchor="w")
            rx = self.w - int(14 * k)
            if it["type"] == "toggle":
                on = bool(it.get("value"))
                sw, sh = int(28 * k), int(14 * k)
                _rounded(cv, rx - sw, ym - sh // 2, rx, ym + sh // 2, sh // 2, fill=T["accent"] if on else T["off"], outline="")
                kx = rx - sh // 2 - 1 if on else rx - sw + sh // 2 + 1
                cv.create_oval(kx - sh // 2 + 2, ym - sh // 2 + 2, kx + sh // 2 - 2, ym + sh // 2 - 2, fill="#ffffff", outline="")
            elif it["type"] == "sub":
                cv.create_text(rx, ym, text="›", font=self.bold, fill=T["sub"], anchor="e")
            elif it.get("hint"):
                cv.create_text(rx, ym, text=it["hint"], font=self.small, fill=T["sub"], anchor="e")
        cv.tag_raise(self.hl, self.bg_id)  # just above the card, under the text and icons

    # ---------------------------------------------------------------- interaction
    def row_at(self, y):
        for i, (y0, y1) in enumerate(self.rows):
            if y0 <= y < y1 and self.items[i]["type"] != "sep":
                return i
        return -1

    def set_hover(self, i):
        if i == self.hover:
            return
        self.hover = i
        k = self.k
        if i < 0 or self.items[i].get("disabled"):
            self.cv.itemconfig(self.hl, state="hidden")
        else:
            y0, y1 = self.rows[i]
            self.cv.delete(self.hl)
            self.hl = _rounded(self.cv, int(5 * k), y0 + 1, self.w - int(6 * k), y1 - 1, int(7 * k), fill=TH["hover"], outline="")
            self.cv.tag_raise(self.hl, self.bg_id)
        if self.open_after:
            self.win.after_cancel(self.open_after); self.open_after = None
        if i >= 0 and self.items[i]["type"] == "sub" and not self.items[i].get("disabled"):
            self.open_after = self.win.after(160, lambda: self.open_sub(i))
        elif self.child and i >= 0:
            self.child.close()
            self.child = None

    def open_sub(self, i):
        self.open_after = None
        if self.child:
            self.child.close()
        it = self.items[i]
        sub = it["items"]() if callable(it["items"]) else it["items"]
        y0, _ = self.rows[i]
        self.child = MenuCard(self.app, self.x + self.w - int(6 * self.k), self.y + y0 - self.pad, sub, parent=self)

    def on_motion(self, e):
        self.set_hover(self.row_at(e.y))

    def on_leave(self, e):
        if not self.child:
            self.set_hover(-1)

    def on_click(self, e):
        i = self.row_at(e.y)
        if i < 0:
            return
        it = self.items[i]
        if it.get("disabled"):
            return
        if it["type"] == "sub":
            self.open_sub(i)
            return
        act = it.get("action")
        self.close_all()
        if act:
            self.app.root.after(10, act)

    # ---------------------------------------------------------------- closing
    def cards(self):
        c, out = self, []
        while c:
            out.append(c); c = c.child
        return out

    def inside(self, px, py):
        return any(c.x <= px < c.x + c.w and c.y <= py < c.y + c.h for c in self.cards())

    def poll(self):
        """Close when the user clicks anywhere outside the menu (works even though the card can't keep focus)."""
        if not self.win.winfo_exists():
            return
        try:
            px, py = self.app.root.winfo_pointerxy()
            down = False
            if IS_WIN:
                import ctypes
                gks = ctypes.windll.user32.GetAsyncKeyState
                down = any(gks(v) & 0x8000 for v in (0x01, 0x02, 0x04))
            if down and not self.inside(px, py):
                self.close_all(); return
        except Exception:
            pass
        self.win.after(60, self.poll)

    def close(self):
        if self.child:
            self.child.close(); self.child = None
        try:
            self.win.destroy()
        except tk.TclError:
            pass

    def close_all(self):
        top = self
        while top.parent:
            top = top.parent
        top.close()
        if getattr(self.app, "menu", None) is top:
            self.app.menu = None
            self.app.menu_open = False
