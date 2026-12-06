"""Small pixel-art effects for Cupcake (hearts, Zz, sparkles, check, folder, yarn, sweat). Pure Python.
Cupcake herself is drawn in cupcake_art.py.

Each sprite is a 2D list (rows) of colour strings like "#rrggbb", or None for transparent.
"""
import math

GW, GH = 40, 24  # cat frame grid

PAL = {
    "o": "#f29a3a",  # orange fur
    "d": "#d4702a",  # dark orange stripes
    "w": "#fff4e4",  # white fur
    "p": "#f4a0a8",  # pink (nose, inner ear)
    "e": "#1f1a17",  # eye
    "s": "#ffffff",  # eye shine
    "y": "#f7c531",  # hard hat
    "Y": "#cf9a16",  # hard hat shade
    "L": "#fff6b0",  # hat lamp
    "K": "#3a2418",  # outline
}
OUTLINE = PAL["K"]

DOC_COLORS = {
    "Images": "#4fb0ff", "Documents": "#5b8def", "Videos": "#ff6b6b", "Music": "#c77dff",
    "Archives": "#f4a261", "Code": "#2ec4b6", "Installers": "#8d99ae", "Others": "#adb5bd",
}


def blank(w=GW, h=GH):
    return [[None] * w for _ in range(h)]


def put(g, x, y, c):
    if 0 <= y < len(g) and 0 <= x < len(g[0]):
        g[y][x] = c


def ellipse(g, cx, cy, rx, ry, c, cond=None):
    for y in range(int(cy - ry - 1), int(cy + ry + 2)):
        for x in range(int(cx - rx - 1), int(cx + rx + 2)):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                if cond is None or cond(x, y):
                    put(g, x, y, c)


def rect(g, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(g, x, y, c)


def tri(g, pts, c):
    (x1, y1), (x2, y2), (x3, y3) = pts
    def side(px, py, ax, ay, bx, by):
        return (px - bx) * (ay - by) - (ax - bx) * (py - by)
    for y in range(min(y1, y2, y3), max(y1, y2, y3) + 1):
        for x in range(min(x1, x2, x3), max(x1, x2, x3) + 1):
            d1 = side(x + .5, y + .5, x1, y1, x2, y2)
            d2 = side(x + .5, y + .5, x2, y2, x3, y3)
            d3 = side(x + .5, y + .5, x3, y3, x1, y1)
            neg = d1 < 0 or d2 < 0 or d3 < 0
            pos = d1 > 0 or d2 > 0 or d3 > 0
            if not (neg and pos):
                put(g, x, y, c)


def thick_path(g, pts, c, r=1.0):
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = int(max(abs(bx - ax), abs(by - ay)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            ellipse(g, ax + (bx - ax) * t, ay + (by - ay) * t, r, r, c)


def outline(g):
    h, w = len(g), len(g[0])
    out = [row[:] for row in g]
    for y in range(h):
        for x in range(w):
            if g[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and g[ny][nx] not in (None, OUTLINE):
                        out[y][x] = OUTLINE
                        break
    return out


def flip(g):
    return [row[::-1] for row in g]


def folder(color="#f6c445", shade="#e0a92a"):
    g = blank(18, 15)
    rect(g, 1, 2, 7, 3, shade)
    rect(g, 1, 3, 16, 13, shade)
    rect(g, 1, 5, 16, 13, color)
    rect(g, 2, 6, 15, 6, "#ffe08a")
    return outline(g)


# ---------------------------------------------------------------- small effects

def _from_rows(rows, pal):
    return [[pal.get(ch) for ch in r] for r in rows]


def heart():
    return _from_rows([
        ".KK.KK.",
        "KppKppK",
        "KpppppK",
        ".KpppK.",
        "..KpK..",
        "...K...",
    ], {"K": OUTLINE, "p": "#ff6b8b"})


def star():
    return _from_rows([
        "..y..",
        "..y..",
        "yyWyy",
        "..y..",
        "..y..",
    ], {"y": "#ffd23f", "W": "#ffffff"})


def check():
    return _from_rows([
        "..KKKKK..",
        ".KgggggK.",
        "KgggggWgK",
        "KggggWWgK",
        "KgWgWWggK",
        "KgWWWgggK",
        "KggWggggK",
        ".KgggggK.",
        "..KKKKK..",
    ], {"K": "#145a32", "g": "#2ecc71", "W": "#ffffff"})


def zz():
    return _from_rows([
        "KKKK",
        "..K.",
        ".K..",
        "KKKK",
    ], {"K": "#e8f1ff"})


def sweat():
    return _from_rows([
        ".b.",
        "bbb",
        "bWb",
        ".b.",
    ], {"b": "#7cc7ff", "W": "#e8f6ff"})


def yarn(phase=0):
    """11x11 ball of yarn, two rotation frames."""
    g = blank(11, 11)
    ellipse(g, 5.5, 5.5, 5.2, 5.2, "#ff7aa8")
    line = "#d94f80"
    if phase == 0:
        for x in range(1, 10):
            put(g, x, 3 + (x // 4), line)
            put(g, x, 7 - (x // 5), line)
    else:
        for y in range(1, 10):
            put(g, 3 + (y // 4), y, line)
            put(g, 7 - (y // 5), y, line)
    put(g, 3, 2, "#ffc2d6")
    g = outline(g)
    return g


def butterfly(phase=0):
    """9x7 butterfly, wings open (0) or closed (1)."""
    pal = {"K": "#3a2a4a", "p": "#ff8fc2", "P": "#ffd0e6", "y": "#ffd34a", "b": "#2a1e33"}
    rows = ([
        "KK..b..KK",
        "KppKbKppK",
        "KpPpbpPpK",
        ".KppbppK.",
        ".KyKbKyK.",
        "..K.b.K..",
        ".........",
    ] if phase == 0 else [
        "...KbK...",
        "...KbK...",
        "..KpbpK..",
        "..KPbPK..",
        "...KbK...",
        "....b....",
        ".........",
    ])
    return _from_rows(rows, pal)


def puff():
    return _from_rows([
        ".ww.",
        "wWWw",
        "wWWw",
        ".ww.",
    ], {"w": "#d9d2e0", "W": "#f6f2fa"})


def flower():
    """A little gift: a pink flower on a stem."""
    return _from_rows([
        "..K.K..",
        ".KpKpK.",
        "KppyppK",
        ".KpKpK.",
        "..KgK..",
        "...g...",
        "..gg...",
        "...g...",
    ], {"K": "#8a3a5a", "p": "#ff9db8", "y": "#ffd34a", "g": "#4caf50"})


def feather():
    """A small falling feather (the duck's gift and flap effect)."""
    return _from_rows([
        ".....KK",
        "....KWK",
        "...KWsK",
        "..KWsK.",
        ".KWsK..",
        ".KsK...",
        "q.K....",
    ], {"K": "#b89a5a", "W": "#fffdf2", "s": "#ecd9a4", "q": "#9a7a3a"})


def crumb():
    """A bread crumb for the duck to peck."""
    return _from_rows([
        ".KKK.",
        "KbBbK",
        "KbbbK",
        ".KKK.",
    ], {"K": "#8a5a2a", "b": "#e6b56a", "B": "#f6dca0"})


def puddle():
    """A little rain puddle (18 x 4)."""
    return _from_rows([
        "....KKKKKKKKKK....",
        "..KKbbWWbbbbbbKK..",
        "KKbbbbbbbbWWbbbbKK",
        "..KKKKKKKKKKKKKK..",
    ], {"K": "#4f86c6", "b": "#8cc4ff", "W": "#e2f2ff"})


def drop():
    return _from_rows([
        ".b.",
        "bWb",
        ".b.",
    ], {"b": "#6fb6ff", "W": "#e2f2ff"})


def note():
    """A music note for the quack song."""
    return _from_rows([
        "..KKK",
        "..K.K",
        "..K.K",
        "KKK.K",
        "KKKKK",
        "KK...",
    ], {"K": "#7a4ad0"})


# ---------------------------------------------------------------- 12x12 menu icons
_ICON_PAL = {"K": "#5a3a33", "p": "#ff6f9e", "P": "#ffb7c9", "y": "#ffc93c", "b": "#5b8def", "B": "#a9c8ff",
             "g": "#3fb37f", "w": "#ffffff", "c": "#f0b46f", "r": "#e85a5a", "s": "#9aa3b2"}
_ICONS = {
    "broom": ["......KK....", ".....KcK....", "....KcK.....", "...KcK......", "..KyyK......", ".KyyyyK.....",
              "KyKyKyK.....", "KyKyKyK.....", ".K.K.K......", "............", "............", "............"],
    "download": ["....KbbK....", "....KbbK....", "....KbbK....", "..KKKbbKKK..", "...KbbbbK...", "....KbbK....",
                 ".....KK.....", "............", "KK......KK..", "KbKKKKKKbK..", ".KbbbbbbK...", "..KKKKKK...."],
    "undo": ["...K........", "..KbK.......", ".KbbKKKKK...", "KbbbbbbbbK..", ".KbbKKKKbbK.", "..KbK...KbK.",
             "...K....KbK.", "........KbK.", "......KKbK..", ".....KbbK...", ".....KKK....", "............"],
    "clip": ["...KKKKK....", "..KsKwwKsK..", ".KKKKKKKKKK.", ".KwwwwwwwwK.", ".KwKKKKKKwK.", ".KwwwwwwwwK.",
             ".KwKKKKKwwK.", ".KwwwwwwwwK.", ".KwKKKKKKwK.", ".KwwwwwwwwK.", ".KKKKKKKKKK.", "............"],
    "yarn": ["....KKKK....", "..KKPPPPKK..", ".KPpPPpPPpK.", ".KPPpPPpPPK.", "KPpPPpPPpPPK", "KPPpPPpPPpPK",
             "KPpPPpPPpPPK", ".KPPpPPpPPK.", ".KpPPpPPpPK.", "..KKPPPPKK..", "....KKKK..KK", "..........Kp"],
    "target": ["....KKKK....", "..KKrrrrKK..", ".KrrwwwwrrK.", ".KrwwrrwwrK.", "KrwwrKKrwwrK", "KrwrKwwKrwrK",
               "KrwrKwwKrwrK", "KrwwrKKrwwrK", ".KrwwrrwwrK.", ".KrrwwwwrrK.", "..KKrrrrKK..", "....KKKK...."],
    "moon": ["....KKKK....", "..KKyyyK....", ".KyyyyK.....", ".KyyyK......", "KyyyyK......", "KyyyyK......",
             "KyyyyK......", "KyyyyyK.....", ".KyyyyyKKKK.", ".KyyyyyyyyK.", "..KKyyyyKK..", "....KKKK...."],
    "screen": ["KKKKKKKKKKKK", "KBBBBBBBBBBK", "KBbbbbbbbBBK", "KBbBBBBBBbBK", "KBbBBBBBBbBK", "KBbbbbbbbbBK",
               "KBBBBBBBBBBK", "KKKKKKKKKKKK", ".....KK.....", "....KssK....", "...KKKKKK...", "............"],
    "pin": [".....KKK....", "....KpppK...", "....KpPpK...", "....KpppK...", "...KKpppKK..", "..KpppppppK.",
            "..KKKKKKKKK.", ".....KsK....", ".....KsK....", ".....KsK....", "......K.....", "............"],
    "size": ["KKKK........", "KbbK........", "KbK.........", "KK.K........", "....K.......", ".....K......",
             "......K.....", ".......K.KK.", "........KbK.", "........KbbK", "........KKKK", "............"],
    "eye": ["............", "............", "...KKKKKK...", "..KwwwwwwK..", ".KwwKKKKwwK.", "KwwKbbbbKwwK",
            "KwwKbKKbKwwK", ".KwwKKKKwwK.", "..KwwwwwwK..", "...KKKKKK...", "............", "............"],
    "power": [".....KK.....", ".....KK.....", "..K..KK..K..", ".KrK.KK.KrK.", "KrK..KK..KrK", "KrK......KrK",
              "KrK......KrK", "KrK......KrK", ".KrK....KrK.", "..KrKKKKrK..", "...KrrrrK...", "....KKKK...."],
    "dice": ["KKKKKKKKKKK.", "KwwwwwwwwwK.", "KwKKwwwKKwK.", "KwKKwwwKKwK.", "KwwwwKwwwwK.", "KwwwKKKwwwK.",
             "KwwwwKwwwwK.", "KwKKwwwKKwK.", "KwKKwwwKKwK.", "KwwwwwwwwwK.", "KKKKKKKKKKK.", "............"],
    "spark": [".....K......", ".....y......", ".....y......", "..K.yyy.K...", "...yyWyy....", "KyyyWWWyyyK.",
              "...yyWyy....", "..K.yyy.K...", ".....y......", ".....y......", ".....K......", "............"],
    "palette": ["...KKKKK....", ".KKwwwwwKK..", "KwwrrwwwwwK.", "KwwrrwwbbwK.", "KwwwwwwbbwwK", "KwyywwwwwwwK",
                "KwyywwwKKwK.", "KwwwwwKwwK..", ".KwggwKwwK..", ".KwggwwKKwK.", "..KKwwwwwK..", "....KKKKK..."],
    "heart": ["............", ".KKK...KKK..", "KpppK.KpppK.", "KpPppKpppppK", "KpPpppppppK.", "KppppppppppK",
              ".KppppppppK.", "..KppppppK..", "...KppppK...", "....KppK....", ".....KK.....", "............"],
}


def icon(name):
    return _from_rows(_ICONS[name], dict(_ICON_PAL, W="#ffffff"))
