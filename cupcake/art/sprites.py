"""Small pixel-art effects for Cupcake (hearts, Zz, sparkles, check, folder, yarn, sweat). Pure Python.
Cupcake herself is drawn in cupcake/art/pets.py.

Each sprite is a 2D list (rows) of colour strings like "#rrggbb", or None for transparent.
"""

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
    "games": ["............", "............", "..KKKKKKKK..", ".KppppppppK.", "KppwppppyppK", "KpwwwppyppyK",
              "KppwppppyppK", "KppppppppppK", ".KppKKKKppK.", "..KK....KK..", "............", "............"],
    "football": ["....KKKK....", "..KKwwwwKK..", ".KwwwKKwwwK.", ".KwwKKKKwwK.", "KwwwKKKKwwwK", "KKwwwKKwwwKK",
                 "KKKwwwwwwKKK", "KwwwwwwwwwwK", ".KwwKwwKwwK.", ".KwKKwwKKwK.", "..KKwwwwKK..", "....KKKK...."],
    "tennis": ["....KKKK....", "..KKyyyyKK..", ".KwwyyyyyyK.", ".KyywyyyyyK.", "KyyyywyyyyyK", "KyyyyywyyyyK",
               "KyyyyyywyyyK", "KyyyyyyywyyK", ".KyyyyyyywK.", ".KyyyyyyyyK.", "..KKyyyywKK.", "....KKKK...."],
    "bubble": ["....KKKK....", "..KK....KK..", ".K..ww....K.", ".K.ww.....K.", "K.ww.......K", "K.w........K",
               "K..........K", "K.........BK", ".K.......BK.", ".K......BBK.", "..KKBBBBKK..", "....KKKK...."],
    "treat": ["............", "....KKKK....", "..KKccccKK..", ".KcKccccKcK.", ".KccccKcccK.", "KccKccccccK.",
              "KcccccKcccK.", ".KccKcccccK.", ".KcccccKcK..", "..KKccccKK..", "....KKKK....", "............"],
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


# ---------------------------------------------------------------- props and gifts for the other pets
def bone():
    """A dog bone: the dog's gift (she digs one up)."""
    return _from_rows([
        "KK.....KK.",
        "KwK...KwwK",
        ".KwKKKKwK.",
        ".KwwwwwsK.",
        ".KsKKKKsK.",
        "KssK...KsK",
        "KK.....KK.",
    ], {"K": "#8a7a68", "w": "#fffaf0", "s": "#e2d6c4"})


def kibble():
    """A dog treat."""
    return _from_rows([
        ".KKK.",
        "KbBbK",
        "KbbbK",
        ".KKK.",
    ], {"K": "#5a3018", "b": "#a8643a", "B": "#d0905a"})


def carrot():
    """A carrot for the bunny (12 x 6, lying on the floor)."""
    return _from_rows([
        "..........gg",
        "..KKKKKK.gg.",
        "KKooOoooKgg.",
        ".KKoooOooKg.",
        "...KKKKKK.g.",
        "............",
    ], {"K": "#a84a12", "o": "#f08a2c", "O": "#ffb860", "g": "#4caf50"})


def clover():
    """A four-leaf clover: the bunny's gift."""
    return _from_rows([
        ".KK.KK.",
        "KggKggK",
        "KgGKgGK",
        ".KKgKK.",
        "KggKggK",
        "KgGKgGK",
        ".KK.KKs",
        ".....s.",
    ], {"K": "#2e7a3a", "g": "#5cc46a", "G": "#9ae6a2", "s": "#3a8a44"})


def seed():
    """A sunflower seed for the hamster (also her gift)."""
    return _from_rows([
        ".KK.",
        "KwbK",
        "KbwK",
        "KwbK",
        ".KK.",
    ], {"K": "#2e2a30", "w": "#f2ecdc", "b": "#5a5460"})


def fish():
    """A little fish for the penguin."""
    return _from_rows([
        "...KKKK...",
        "KKKbbBBK..",
        "KbKbbbbwK.",
        "KKKbbbbbK.",
        "...KKKKK..",
    ], {"K": "#2a5a8c", "b": "#6aa8e0", "B": "#b4dcff", "w": "#ffffff"})


def pebble():
    """A smooth pebble: the penguin's gift (penguins give pebbles to the ones they love)."""
    return _from_rows([
        "..KKKK..",
        ".KwggggK",
        "KgwggggK",
        "KggggsgK",
        ".KKKKKK.",
    ], {"K": "#55525e", "g": "#a6a3b2", "w": "#e2e0ea", "s": "#83808f"})


def gem():
    """A shiny gem the slime found inside herself (her gift)."""
    return _from_rows([
        ".KKKKK.",
        "KcwccCK",
        "KccccCK",
        ".KcCCK.",
        "..KCK..",
        "...K...",
    ], {"K": "#2a5aa8", "c": "#8cd4ff", "w": "#ffffff", "C": "#4a96e0"})


def snowflake():
    return _from_rows([
        ".w.w.",
        "..w..",
        "wwWww",
        "..w..",
        ".w.w.",
    ], {"w": "#cfe6ff", "W": "#ffffff"})


def dirt():
    return _from_rows([
        ".dd.",
        "dDdd",
        ".dd.",
    ], {"d": "#8a5a32", "D": "#b07a4a"})


def _goo():
    from cupcake.art import pets      # load pets first: it imports the pet modules in the right order
    return pets.MODULES["Slime"].GOO


def minislime():
    """A tiny copy of the slime (when she splits in two), in her colour."""
    G = _goo()
    return _from_rows([
        "...KKKK...",
        "..KwbbbK..",
        ".KwbbbbbK.",
        ".KbebbebK.",
        "KbbbbbbbbK",
        "KdddddddK.",
        ".KKKKKKKK.",
    ], {"K": G[0], "w": "#ffffff", "b": G[2], "e": "#2a1b1f", "d": G[1]})


def goodrop():
    G = _goo()
    return _from_rows([
        ".b.",
        "bWb",
        ".b.",
    ], {"b": G[2], "W": G[4]})


def banana():
    """A banana: the monkey's food and her gift."""
    return _from_rows([
        "........KK",
        ".......KbK",
        "......KyyK",
        "....KKyyK.",
        "KKKKyyyyK.",
        "KyYYyyyK..",
        ".KKKKKK...",
    ], {"K": "#a8780e", "y": "#ffd23e", "Y": "#fff0a0", "b": "#6a4a1a"})


def leaves():
    """A leafy twig: the gorilla's food and her gift."""
    return _from_rows([
        "...LL.....",
        "..LllL.LL.",
        "..LlllLllL",
        "...LLlLlL.",
        ".LL..bLL..",
        "LllL.b....",
        "LlllbB....",
        ".LLb......",
        "..b.......",
    ], {"L": "#2e8a3e", "l": "#5cc46a", "b": "#8a5a2e", "B": "#6a4420"})


GIFTS = {"Cat": "flower", "Duck": "feather", "Dog": "bone", "Bunny": "clover", "Hamster": "seed",
         "Penguin": "pebble", "Slime": "gem", "Monkey": "banana", "Gorilla": "leaves"}


def gift(pet):
    return globals()[GIFTS.get(pet, "flower")]()


# ---------------------------------------------------------------- each pet's favourite toy (11x11, two roll frames)
def _ball(base, line, light, phase, seam="curve"):
    g = blank(11, 11)
    ellipse(g, 5.5, 5.5, 5.2, 5.2, base)
    if seam == "curve":       # a tennis-ball seam that turns as it rolls
        for x in range(1, 10):
            put(g, x, (3 if phase == 0 else 7) + int(abs(x - 5) * 0.5) * (1 if phase == 0 else -1), line)
    elif seam == "rainbow":   # three coloured bands that swap as it rolls
        bands = ["#ff6f9e", "#ffd34a", "#62a2ec"]
        if phase:
            bands = bands[1:] + bands[:1]
        for y in range(1, 10):
            for x in range(1, 10):
                if g[y][x]:
                    g[y][x] = bands[min(2, (y - 1) // 3)]
    elif seam == "dots":
        for (x, y) in ((3, 4), (7, 6), (5, 8)) if phase == 0 else ((4, 6), (7, 3), (6, 8)):
            put(g, x, y, line)
    put(g, 3, 2, light)
    put(g, 4, 2, light)
    return outline(g)


def toy(pet, phase=0):
    """Each pet's favourite toy, thrown from 'Play with...' in her menu."""
    if pet == "Dog":         # a tennis ball (she fetches it)
        return _ball("#d7f04a", "#ffffff", "#f4ffb0", phase)
    if pet == "Bunny":       # a fluffy pompom
        g = _ball("#ffb0c8", "#ff8fb0", "#ffe6ee", phase, "dots")
        for (x, y) in ((0, 5), (10, 5), (5, 0), (5, 10)):
            put(g, x, y, "#ffb0c8")
        return g
    if pet == "Hamster":     # a little wooden ball
        return _ball("#d09a5c", "#a8743c", "#f0c890", phase, "dots")
    if pet == "Penguin":     # a snowball
        return _ball("#eef4ff", "#c8d6ee", "#ffffff", phase, "dots")
    if pet == "Slime":       # a rainbow bouncy ball
        return _ball("#ff6f9e", "#ffffff", "#ffffff", phase, "rainbow")
    if pet == "Monkey":      # a coconut
        g = _ball("#7a4a2a", "#4a2a18", "#a87050", phase, "dots")
        return g
    if pet == "Gorilla":     # a watermelon, stripes turning as it rolls
        g = blank(11, 11)
        ellipse(g, 5.5, 5.5, 5.2, 5.2, "#4caa4a")
        for y in range(11):
            for x in range(11):
                if g[y][x] and (x + (1 if phase else 0)) % 3 == 0:
                    put(g, x, y, "#2a7a34")
        put(g, 3, 2, "#9ade8a"); put(g, 4, 2, "#9ade8a")
        return outline(g)
    if pet == "Duck":        # a rubber duck (it bobs instead of rolling)
        rows = (["...KKK.....", "..KyyyK....", ".KyyeyyKK..", ".KyyyyyooK.", "..KyyyyKK..", "KKKyyyyyKKK",
                 "KyyyyyyyyyK", "KyyyyyyyyyK", ".KyyyyyyyK.", "..KKKKKKK..", "..........."])
        if phase:
            rows = ["..........."] + rows[:-1]
        return _from_rows(rows, {"K": "#a8780e", "y": "#ffd23e", "e": "#2a1b1f", "o": "#f08a2c"})
    return yarn(phase)


TOY_NAMES = {"Cat": "yarn", "Duck": "rubber duck", "Dog": "ball", "Bunny": "pompom", "Hamster": "wooden ball",
             "Penguin": "snowball", "Slime": "bouncy ball", "Monkey": "coconut", "Gorilla": "watermelon"}


# ---------------------------------------------------------------- games: football, tennis, bubbles
def soccer_ball(phase=0):
    g = blank(11, 11)
    ellipse(g, 5.5, 5.5, 5.2, 5.2, "#ffffff")
    patches = ((5, 5), (2, 2), (8, 2), (2, 8), (8, 8)) if phase == 0 else ((5, 2), (2, 5), (8, 5), (5, 8))
    for (x, y) in patches:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            if g[y + dy][x + dx]:
                put(g, x + dx, y + dy, "#2a2230")
    put(g, 3, 2, "#e8e4ee")
    return outline(g)


def goal(side=1):
    """A football goal on the floor; side=1 opens to the right (it stands at the left edge)."""
    w, h = 18, 20
    g = blank(w, h)
    for y in range(2, h):            # the net, a little diamond mesh
        for x in range(1, w - 2):
            if (x + y) % 3 == 0 or (x - y) % 3 == 0:
                put(g, x, y, "#c8c4d4")
    for x in range(0, w):            # crossbar
        put(g, x, 0, "#ffffff"); put(g, x, 1, "#e2dcec")
    for y in range(0, h):            # back post and front post
        put(g, 0, y, "#e2dcec")
        put(g, w - 2, y, "#ffffff"); put(g, w - 1, y, "#e2dcec")
    g = outline(g)
    return g if side > 0 else flip(g)


def tennis_net():
    w, h = 5, 16
    g = blank(w, h)
    for y in range(2, h):
        for x in range(1, w - 1):
            put(g, x, y, "#e2e0ea" if (x + y) % 2 else "#a6a3b2")
    for x in range(w):
        put(g, x, 1, "#ffffff")
    for y in range(1, h):
        put(g, 0, y, "#55525e"); put(g, w - 1, y, "#55525e")
    return outline(g)


def brick_wall():
    w, h = 8, 30
    g = blank(w, h)
    for y in range(h):
        for x in range(w):
            mortar = y % 4 == 3 or (x + (2 if (y // 4) % 2 else 0)) % 4 == 3
            put(g, x, y, "#e8dccc" if mortar else ("#c8563c" if (x + y) % 5 else "#b0442c"))
    return outline(g)


def soap_bubble(phase=0):
    g = blank(11, 11)
    rx, ry = (5.0, 5.0) if phase == 0 else (5.3, 4.7)
    for y in range(11):
        for x in range(11):
            d = ((x + 0.5 - 5.5) / rx) ** 2 + ((y + 0.5 - 5.5) / ry) ** 2
            if 0.62 <= d <= 1.0:
                put(g, x, y, "#9ad8ff" if x + y > 10 else "#e0b8ff")
    put(g, 3, 3, "#ffffff"); put(g, 4, 3, "#ffffff"); put(g, 3, 4, "#ffffff"); put(g, 7, 8, "#ffffff")
    return g


GAME_FOOD = {"Cat": "fish", "Duck": "crumb", "Dog": "kibble", "Bunny": "carrot", "Hamster": "seed",
             "Penguin": "fish", "Slime": "gem", "Monkey": "banana", "Gorilla": "banana"}
