# Cupcake, a desktop cat for Windows.
# Copyright (C) 2026 Mohammed. Made with AI (Claude by Anthropic).
# This program is free software under the GNU General Public License v2.0 or later; see LICENSE.
"""Drawing helpers: tk images from the pixel grids, borderless see-through windows, speech bubbles."""

import tkinter as tk

from cupcake.art import pets as ART
from cupcake.art import sprites as S
from cupcake.config import KEY


class CatArt:
    """A pet's frames, drawn in code by cupcake/art/ and turned into tk images on first use.
    Each pet keeps her own style, so Cupcake and her friend can look different."""
    def __init__(self, style=None):
        self.fw, self.fh = ART.FW, ART.FH
        self.ox, self.oy = ART.OX, ART.OY
        self.mouth = ART.MOUTH
        self.walk_n = ART.WALK_N
        self.names = ART.NAMES
        self.style = style

    def frame(self, name, facing, scale):
        if self.style is None:
            g = ART.render(name)
        else:
            with ART.styled(self.style):
                g = ART.render(name)
        return to_photo(g if facing > 0 else S.flip(g), scale)


def to_photo(grid, scale):
    h, w = len(grid), len(grid[0])
    img = tk.PhotoImage(width=w, height=h)
    img.put(" ".join("{" + " ".join(c or KEY for c in row) + "}" for row in grid))
    return img.zoom(scale, scale) if scale > 1 else img


def make_overlay_window(root, w, h):
    win = tk.Toplevel(root) if root is not None else tk.Tk()
    win.overrideredirect(True)
    try:
        win.attributes("-transparentcolor", KEY)
    except tk.TclError:
        pass  # non-Windows: no colour-key transparency
    win.config(bg=KEY)
    cv = tk.Canvas(win, width=w, height=h, bg=KEY, highlightthickness=0, bd=0)
    cv.pack()
    return win, cv


def bubble(cv, cx, top, text, fill="#ffffff", fg="#2b2b2b", max_w=None):
    """Opaque speech bubble (opaque so text anti-aliasing never touches the colour key).
    With max_w the text wraps onto more lines and the bubble is kept inside the window."""
    size = 9 if len(text) <= 14 or not max_w else 8
    kw = {"width": max_w - 14, "justify": "center"} if max_w else {}
    t = cv.create_text(cx, top + 3, text=text, font=("Segoe UI", size, "bold"), fill=fg, anchor="n", **kw)
    x0, y0, x1, y1 = cv.bbox(t)
    if max_w:   # nudge back inside the window if it pokes out at a side
        dx = max(0, 3 - (x0 - 5)) - max(0, (x1 + 5) - (max_w - 3))
        if dx:
            cv.move(t, dx, 0)
            x0, x1 = x0 + dx, x1 + dx
    r = cv.create_rectangle(x0 - 5, y0 - 2, x1 + 5, y1 + 2, fill=fill, outline="#3a2418", width=2)
    cv.tag_raise(t)
    return (r, t)
