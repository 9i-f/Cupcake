"""Cupcake: a cream-and-caramel chibi cat (or a duck, dog, bunny, hamster, penguin, slime, monkey or gorilla, if you pick one),
drawn in plain Python (no image files, no libraries).

Every frame is built from shaded parts (ellipses, tubes, polygons) on a small grid, lit from the top left,
then given a 1 px outline that is softer on the lit side. Frames are made on demand and cached.
Coordinates are local: (0, 0) is between her feet, x to the right (she faces right), y down.
"""
import math
from contextlib import contextmanager

FW, FH = 48, 32          # frame size in pixels
OX, OY = 24, 30          # where local (0, 0) sits inside the frame
MOUTH = (13, -10)        # where a carried file / grabbed icon goes (local, facing right)
WALK_N = 6
WALK_D = 0.6             # walk cycle length in seconds (frames are evenly spaced through it)


def _hex(c):
    return c.lower()


def _mix(a, b, t):
    a = int(a[1:], 16); b = int(b[1:], 16)
    r = round(((a >> 16) & 255) * (1 - t) + ((b >> 16) & 255) * t)
    g = round(((a >> 8) & 255) * (1 - t) + ((b >> 8) & 255) * t)
    bl = round((a & 255) * (1 - t) + (b & 255) * t)
    return f"#{r:02x}{g:02x}{bl:02x}"


# ---------------------------------------------------------------- palette
CREAM = ["#a8755c", "#dcb08e", "#f3d8bb", "#fff0dc", "#fffaf3"]   # shadow .. highlight
CARAMEL = ["#7d4423", "#b86c38", "#dc9150", "#f0b46f"]
LINE_LIT, LINE_DARK = "#8c5a46", "#4a2a24"
PINK, PINK_D, BLUSH = "#ff9db8", "#e0708e", "#ffb7c9"
EYE, EYE_LOW, WHITE = "#2a1b1f", "#6a4a92", "#ffffff"
EYE_HI2 = "#d8c8ff"
COLLAR, COLLAR_D, BELL, BELL_D = "#ff6f9e", "#c9467a", "#ffd34a", "#c99418"
HAT = ["#8a5c0a", "#dca418", "#ffd23e", "#fff3a6"]
ACCESSORY = "none"

# ---------------------------------------------------------------- customization
FUR = {          # shadow .. highlight
    "Cream":    ["#a8755c", "#dcb08e", "#f3d8bb", "#fff0dc", "#fffaf3"],
    "Ginger":   ["#9a4a1c", "#d0712f", "#ee9248", "#f8b26c", "#ffd3a0"],
    "Snow":     ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
    "Smoky":    ["#4d4a58", "#6f6b7c", "#8f8b9c", "#aeaabb", "#cbc8d6"],
    "Midnight": ["#17141c", "#25212c", "#363040", "#4b4458", "#655d74"],
    "Chocolate":["#4a2a1c", "#6e402a", "#8f573a", "#ad7250", "#c99070"],
    "Strawberry":["#c46a8a", "#e890ad", "#f7b4c9", "#ffd3e0", "#ffeef4"],
    "Mint":     ["#5e9e8c", "#86c2ae", "#acdccb", "#cdeee2", "#ecfbf5"],
}
PATCHES = {     # dark .. light; None = no patches (same as the fur)
    "Caramel":  ["#7d4423", "#b86c38", "#dc9150", "#f0b46f"],
    "Chocolate":["#3e2216", "#5f3522", "#7f4a30", "#9c6244"],
    "Ginger":   ["#8c3f14", "#c2621f", "#e5803a", "#f4a05c"],
    "Grey":     ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa"],
    "Black":    ["#141118", "#221e28", "#322c39", "#463f50"],
    "Cream":    ["#c9a080", "#e6c4a2", "#f5dcc0", "#fff0dc"],
    "None":     None,
}
EYES = {        # pupil, lower iris, small sparkle
    "Violet":  ("#2a1b1f", "#6a4a92", "#d8c8ff"),
    "Green":   ("#16241a", "#3f9a4a", "#c6f2b8"),
    "Blue":    ("#141c2e", "#3f78d0", "#c4dcff"),
    "Amber":   ("#2a1a08", "#d08a1c", "#ffe2a0"),
    "Brown":   ("#1e1410", "#7a4a2a", "#e8c8a8"),
    "Pink":    ("#2a141c", "#d0508a", "#ffc8e0"),
}
COLLARS = {     # main, shade; None = no collar
    "Pink":   ("#ff6f9e", "#c9467a"),
    "Red":    ("#e84a4a", "#a82c2c"),
    "Blue":   ("#4f8ef0", "#2c5cb0"),
    "Green":  ("#3fb37f", "#24805a"),
    "Purple": ("#a46ae8", "#7040b0"),
    "Gold":   ("#f0c040", "#b08818"),
    "None":   None,
}
ACCESSORIES = ["None", "Bow", "Party hat", "Crown", "Beanie", "Flower", "Glasses"]    # every pet can wear these
EXTRA_ACCESSORIES = {       # and each pet has three of her own
    "Cat": ["Headphones", "Fish clip", "Sleep mask"],
    "Duck": ["Sailor hat", "Lily pad", "Rain hat"],
    "Dog": ["Bandana", "Cap", "Sunglasses"],
    "Bunny": ["Flower crown", "Carrot clip", "Ear bow"],
    "Hamster": ["Top hat", "Nightcap", "Sunflower"],
    "Penguin": ["Earmuffs", "Top hat", "Santa hat"],
    "Slime": ["Leaf sprout", "Wizard hat", "Halo"],
    "Monkey": ["Fez", "Banana clip", "Headband"],
    "Gorilla": ["Safari hat", "Gold chain", "Viking helmet"],
}


def accessories_for(pet):
    """The accessories this pet can wear: the shared ones, then her own."""
    return ACCESSORIES + EXTRA_ACCESSORIES.get(pet, [])
PETS = ["Cat", "Duck", "Dog", "Bunny", "Hamster", "Penguin", "Slime", "Monkey", "Gorilla"]
FEATHERS = {     # duck body, shadow .. highlight
    "Sunny":   ["#c98a12", "#eeb52a", "#ffd64a", "#ffe98a", "#fff8cf"],
    "Snow":    ["#a9a6b8", "#d6d4e0", "#eeedf4", "#f9f8fc", "#ffffff"],
    "Mallard": ["#5e4630", "#86684a", "#a88a68", "#c7aa88", "#e2cba9"],
    "Grey":    ["#5e5c68", "#83808f", "#a6a3b2", "#c6c3d0", "#e2e0ea"],
    "Midnight":["#141218", "#24212b", "#36323f", "#4b4656", "#666070"],
    "Strawberry":["#c46a8a", "#e890ad", "#f7b4c9", "#ffd3e0", "#ffeef4"],
    "Sky":     ["#4f79b0", "#78a2d6", "#a2c6ef", "#c8e0fb", "#eaf4ff"],
    "Mint":    ["#5e9e8c", "#86c2ae", "#acdccb", "#cdeee2", "#ecfbf5"],
}
HEADS = {        # duck head, dark .. light; None = same as the body
    "Same":    None,
    "Green":   ["#174a2c", "#246c40", "#348f55", "#56b274"],
    "Teal":    ["#14504e", "#1f716d", "#2f948e", "#55b6ae"],
    "Brown":   ["#4a2e1a", "#6c4428", "#8f5d3a", "#ad7a52"],
    "Grey":    ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa"],
    "White":   ["#b8b5c4", "#dddbe6", "#f2f1f6", "#ffffff"],
}
BEAKS = {        # duck beak and feet: shade, main, light
    "Orange":  ("#c2561a", "#f0842c", "#ffb357"),
    "Yellow":  ("#c48c0e", "#f0bd2a", "#ffe175"),
    "Pink":    ("#c45a80", "#f088aa", "#ffb8cc"),
    "Red":     ("#a82c2c", "#e04a3c", "#ff8070"),
    "Black":   ("#141218", "#2e2b34", "#55515e"),
}
DEFAULT_STYLE = {"pet": "Cat", "fur": "Cream", "patches": "Caramel", "eyes": "Violet", "collar": "Pink",
                 "accessory": "None", "feathers": "Sunny", "head": "Same", "beak": "Orange"}
PET = "Cat"
FEATH = FEATHERS["Sunny"]
HEADC = None
BEAK = BEAKS["Orange"]


CURRENT = {}         # the style the drawing functions use right now


@contextmanager
def styled(style):
    """Draw with `style` for a moment (her friend has her own look), then go back to the style before."""
    before = dict(CURRENT)
    set_style(style)
    try:
        yield
    finally:
        set_style(before)


def set_style(style):
    """Recolour Cupcake. style: {'fur', 'patches', 'eyes', 'collar', 'accessory'} (names from the tables above)."""
    global CREAM, CARAMEL, LINE_LIT, LINE_DARK, EYE, EYE_LOW, EYE_HI2, COLLAR, COLLAR_D, ACCESSORY
    global PET, FEATH, HEADC, BEAK, CURRENT
    st = dict(DEFAULT_STYLE, **(style or {}))
    CURRENT = st
    CREAM = FUR.get(st["fur"], FUR["Cream"])
    p = PATCHES.get(st["patches"], PATCHES["Caramel"]) if st["patches"] in PATCHES else PATCHES["Caramel"]
    CARAMEL = p if p else CREAM[:4]
    # outline follows the fur so a black or grey cat still reads cleanly
    LINE_DARK = _mix(CREAM[0], "#000000", 0.62) if st["fur"] != "Midnight" else "#07060a"
    LINE_LIT = _mix(CREAM[0], "#000000", 0.25) if st["fur"] != "Midnight" else "#5a5268"
    if st["fur"] == "Cream":
        LINE_LIT, LINE_DARK = "#8c5a46", "#4a2a24"
    EYE, EYE_LOW, EYE_HI2 = EYES.get(st["eyes"], EYES["Violet"])
    c = COLLARS.get(st["collar"], COLLARS["Pink"]) if st["collar"] in COLLARS else COLLARS["Pink"]
    COLLAR, COLLAR_D = c if c else (None, None)
    PET = st["pet"] if st["pet"] in PETS else "Cat"
    ACCESSORY = st["accessory"] if st["accessory"] in accessories_for(PET) else "None"
    FEATH = FEATHERS.get(st["feathers"], FEATHERS["Sunny"])
    HEADC = HEADS.get(st["head"]) if st["head"] in HEADS else None
    BEAK = BEAKS.get(st["beak"], BEAKS["Orange"])
    if PET == "Duck":   # outline follows the feathers
        if st["feathers"] == "Midnight":
            LINE_LIT, LINE_DARK = "#5a5268", "#07060a"
        else:
            LINE_DARK = _mix(FEATH[0], "#000000", 0.6)
            LINE_LIT = _mix(FEATH[0], "#000000", 0.22)
    elif PET in MODULES:   # the other pets keep their colours in their own module
        LINE_LIT, LINE_DARK = MODULES[PET].set_style(st)


def outline_for(base, very_dark=False):
    """Outline colours (lit side, dark side) that follow a pet's darkest body colour."""
    if very_dark:
        return "#5a5268", "#07060a"
    return _mix(base, "#000000", 0.22), _mix(base, "#000000", 0.6)


def hard_hat(g, cx, cy, k=1.0):
    """The yellow hard hat she wears while cleaning, on a head centred at (cx, cy); k scales it."""
    def hf(nx, ny):
        if ny > 0.15:
            return None
        l = -nx * 0.6 - ny * 0.8
        return HAT[3] if l > 0.75 else HAT[2] if l > 0.2 else HAT[1]
    g.ellipse(cx, cy - 4.4 * k, 8.0 * k, 5.4 * k, hf)
    for i in range(int(-8.6 * k), int(9.6 * k)):
        g.set(cx + i, cy - 3.5 * k, HAT[1] if i < 1 else HAT[0])
    g.set(cx - 1, cy - 9.6 * k, HAT[3]); g.set(cx, cy - 9.6 * k, HAT[3])
    g.set(cx + 4 * k, cy - 6.3 * k, "#fffbe0"); g.set(cx + 5 * k, cy - 6.3 * k, HAT[3])


def eyes(g, ex0, ex1, y, open_=True, h=4):
    """The big sparkly eyes every pet shares (open), or happy closed arcs. y is the eye row of the bottom sparkle."""
    if open_:
        for ex in (ex0, ex1):
            for dy in range(-(h - 2), 2):
                for dx in (0, 1):
                    g.set(ex + dx, y + dy, EYE_LOW if dy == 1 else EYE)
            g.set(ex, y - (h - 2), WHITE)
            g.set(ex + 1, y, EYE_HI2)
    else:
        for ex in (ex0, ex1):
            g.set(ex - 0.5, y, EYE); g.set(ex + 0.5, y - 1, EYE); g.set(ex + 1.5, y - 1, EYE); g.set(ex + 2.5, y, EYE)
PAPER = ["#9aa3b2", "#e6eaf0", "#ffffff"]
DOC_COLORS = {
    "Images": "#4fb0ff", "Documents": "#5b8def", "Videos": "#ff6b6b", "Music": "#c77dff",
    "Archives": "#f4a261", "Code": "#2ec4b6", "Installers": "#8d99ae", "Others": "#adb5bd",
}


class Grid:
    def __init__(self):
        self.c = [[None] * FW for _ in range(FH)]

    def set(self, x, y, col):
        ix, iy = math.floor(x) + OX, math.floor(y) + OY
        if col and 0 <= ix < FW and 0 <= iy < FH:
            self.c[iy][ix] = col

    def shade(self, x0, y0, x1, y1, fn):
        for y in range(math.floor(y0), math.floor(y1) + 1):
            for x in range(math.floor(x0), math.floor(x1) + 1):
                col = fn(x + 0.5, y + 0.5)
                if col:
                    self.set(x, y, col)

    def ellipse(self, cx, cy, rx, ry, fn):
        def f(x, y):
            nx, ny = (x - cx) / rx, (y - cy) / ry
            if nx * nx + ny * ny > 1:
                return None
            return fn(nx, ny) if callable(fn) else fn
        self.shade(cx - rx, cy - ry, cx + rx, cy + ry, f)

    def tube(self, pts, r, fn):
        n = len(pts) - 1
        for k in range(1, len(pts)):
            (ax, ay), (bx, by) = pts[k - 1], pts[k]
            L = max(1.0, math.hypot(bx - ax, by - ay))
            s = 0.0
            while s <= L:
                u = (k - 1 + s / L) / n
                rr = r(u) if callable(r) else r
                x, y = ax + (bx - ax) * s / L, ay + (by - ay) * s / L
                def f(px, py, x=x, y=y, rr=rr, u=u):
                    d = math.hypot(px - x, py - y) / rr
                    return None if d > 1 else (fn(u, d) if callable(fn) else fn)
                self.shade(x - rr, y - rr, x + rr, y + rr, f)
                s += 0.5

    def poly(self, pts, fn):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        def f(x, y):
            inside = False
            j = len(pts) - 1
            for i in range(len(pts)):
                (xi, yi), (xj, yj) = pts[i], pts[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            return (fn(x, y) if callable(fn) else fn) if inside else None
        self.shade(min(xs), min(ys), max(xs), max(ys), f)

    def outline(self):
        src = [row[:] for row in self.c]
        for y in range(FH):
            for x in range(FW):
                if src[y][x]:
                    continue
                l = x > 0 and src[y][x - 1]; r = x < FW - 1 and src[y][x + 1]
                u = y > 0 and src[y - 1][x]; d = y < FH - 1 and src[y + 1][x]
                if l or r or u or d:
                    # empty pixel above / left of the shape is on the lit side
                    self.c[y][x] = LINE_LIT if (d or r) and not (u or l) else LINE_DARK


# ---------------------------------------------------------------- shading helpers
def tone(R, nx, ny, lift=0.0):
    """Pick a step of ramp R (dark .. light) for a point on a rounded part lit from the top left."""
    l = -nx * 0.55 - ny * 0.85 + lift
    n = len(R)
    if l > 0.6:
        return R[n - 1]
    if l > 0.1:
        return R[n - 2]
    if ny > 0.55:
        return R[0]
    return R[n - 3] if n > 3 else R[1]


def fur(nx, ny, saddle=None):
    """Cream fur with an optional caramel saddle patch on the back."""
    if saddle and saddle(nx, ny):
        return tone(CARAMEL, nx, ny)
    return tone(CREAM, nx, ny)


# ---------------------------------------------------------------- parts
def leg(g, x0, y0, x1, y1, far=False):
    R = [CREAM[0], CREAM[1], CREAM[1]] if far else [CREAM[1], CREAM[2], CREAM[3]]
    g.tube([(x0, y0), (x1, y1 - 1)], lambda u: 1.6 - 0.4 * u, lambda u, v: R[0] if v > 0.6 else (R[2] if u < 0.35 else R[1]))
    paw = CREAM[1] if far else CREAM[3]
    for dx in (-1, 0, 1):
        g.set(x1 + dx, y1 - 1, paw)


def tail(g, pts):
    # fluffy caramel tail with a cream tip
    g.tube(pts, lambda u: 2.2 - 0.5 * u + math.sin(u * math.pi) * 0.3,
           lambda u, v: (CREAM[3] if v < 0.6 else CREAM[1]) if u > 0.8 else (CARAMEL[1] if v > 0.6 else CARAMEL[3] if u < 0.4 else CARAMEL[2]))


def body(g, cx, cy, rx, ry, belly=0.45, lift=0.0):
    def f(nx, ny):
        if ny > belly:
            return tone(CREAM, nx, (ny - belly) / (1 - belly), 0.5)
        if -0.75 < nx < 0.25 and ny < 0.05 - 0.2 * abs(nx + 0.25):
            return tone(CARAMEL, nx, ny, lift)
        return tone(CREAM, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def collar(g, cx, cy, w=6):
    if not COLLAR:
        return
    for i in range(-w // 2, w // 2 + 1):
        g.set(cx + i, cy, COLLAR if i < w // 3 else COLLAR_D)
    g.set(cx + 1, cy + 1, BELL); g.set(cx + 2, cy + 1, BELL_D); g.set(cx + 1, cy + 2, BELL_D)


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False):
    R, RY = 8.4, 7.2
    # caramel ears with pink insides
    g.poly([(cx - 8, cy - 2), (cx - 6.5, cy - 11.5), (cx - 1.5, cy - 6.2)], lambda x, y: CARAMEL[3] if x < cx - 5.5 else CARAMEL[2])
    g.poly([(cx + 1.5, cy - 6.2), (cx + 6.5, cy - 11.5), (cx + 8, cy - 2)], lambda x, y: CARAMEL[2] if x < cx + 5 else CARAMEL[1])
    g.poly([(cx - 6.2, cy - 5), (cx - 5.8, cy - 9.6), (cx - 3, cy - 6.4)], PINK)
    g.poly([(cx + 3, cy - 6.4), (cx + 5.8, cy - 9.6), (cx + 6.2, cy - 5)], PINK_D)

    def f(nx, ny):
        x, y = cx + nx * R, cy + ny * RY
        # caramel cap over the top of the head, dipping into a point on the forehead (like frosting, upside down)
        if ny < -0.28 and not (abs(x - cx - look) < 1.6 and ny > -0.62):
            return tone(CARAMEL, nx, ny)
        return tone(CREAM, nx, ny, 0.15)
    g.ellipse(cx, cy, R, RY, f)
    # fluffy cheek tufts
    for sx in (-1, 1):
        g.set(cx + sx * (R + 0.5), cy + 2, CREAM[3] if sx < 0 else CREAM[2])
        g.set(cx + sx * (R + 0.5), cy + 3.5, CREAM[3] if sx < 0 else CREAM[2])
    ex0, ex1 = cx - 4 + look, cx + 2.5 + look
    if eyes == "open":
        # big round eyes: dark with a violet bottom and two sparkles
        for ex in (ex0, ex1):
            for dy in (-2, -1, 0, 1):
                for dx in (0, 1):
                    g.set(ex + dx, cy + dy, EYE_LOW if dy == 1 else EYE)
            g.set(ex, cy - 2, WHITE)
            g.set(ex + 1, cy, EYE_HI2)
    else:
        # happy closed eyes: upturned arcs
        for ex in (ex0, ex1):
            g.set(ex - 0.5, cy, EYE); g.set(ex + 0.5, cy - 1, EYE); g.set(ex + 1.5, cy - 1, EYE); g.set(ex + 2.5, cy, EYE)
    # rosy cheeks
    for bx in (ex0 - 1.5, ex0 - 0.5, ex1 + 2, ex1 + 3):
        g.set(bx, cy + 2, BLUSH)
    # tiny nose and a "w" mouth
    nx0 = cx + 0.3 + look
    g.set(nx0, cy + 2, PINK); g.set(nx0 + 1, cy + 2, PINK_D)
    if yawn:
        g.ellipse(nx0 + 0.5, cy + 4.2, 1.8, 1.6, lambda a, b: PINK_D if b > 0.1 else "#7a2c40")
    else:
        g.set(nx0 - 1, cy + 3.2, LINE_DARK); g.set(nx0 + 0.5, cy + 3.6, LINE_DARK); g.set(nx0 + 2, cy + 3.2, LINE_DARK)
    if not hat and ACCESSORY != "None":
        accessory(g, cx, cy, ex0, ex1)
    if hat:
        def hf(nx, ny):
            if ny > 0.15:
                return None
            l = -nx * 0.6 - ny * 0.8
            return HAT[3] if l > 0.75 else HAT[2] if l > 0.2 else HAT[1]
        g.ellipse(cx, cy - 4.6, 8.2, 5.6, hf)
        for i in range(-9, 11):
            g.set(cx + i, cy - 3.6, HAT[1] if i < 1 else HAT[0])
        g.set(cx - 1, cy - 10, HAT[3]); g.set(cx, cy - 10, HAT[3])
        g.set(cx + 4, cy - 6.5, "#fffbe0"); g.set(cx + 5, cy - 6.5, HAT[3])


def accessory(g, cx, cy, ex0, ex1, k=1.0):
    """Draw the chosen accessory on a head centred at (cx, cy); k scales it for smaller heads (the duck)."""
    a = ACCESSORY
    tint = COLLAR or "#ff6f9e"
    tint_d = COLLAR_D or "#c9467a"
    if a == "Bow":                      # a bow on the right side of the head
        bx, by = cx + 5 * k, cy - 7 * k
        for dx, dy in ((-2, -1), (-2, 0), (-2, 1), (-1, 0), (1, 0), (2, -1), (2, 0), (2, 1)):
            g.set(bx + dx, by + dy, tint)
        g.set(bx, by, tint_d); g.set(bx - 2, by + 1, tint_d); g.set(bx + 2, by + 1, tint_d)
    elif a == "Party hat":              # a striped cone with a pompom
        n = 7 if k >= 1 else 6
        for i in range(n):
            w = (n - 1 - i) * 0.55
            y = cy - 6 * k - i
            for x in range(int(-w), int(w) + 1):
                g.set(cx + 1 + x, y, "#ffd34a" if (i // 2) % 2 == 0 else tint)
        top = cy - 6 * k - n
        g.set(cx + 1, top, "#ffffff"); g.set(cx, top, "#ffffff"); g.set(cx + 1, top - 1, "#ffffff")
    elif a == "Crown":
        w = 4 if k >= 1 else 3
        y = cy - 7 * k
        for i in range(-w, w + 1):
            g.set(cx + i, y, "#e0a418"); g.set(cx + i, y - 1, "#ffd23e")
        for px in (-w, 0, w):
            g.set(cx + px, y - 2, "#ffd23e"); g.set(cx + px, y - 3, "#fff3a6")
        for px in (-2, 2):
            g.set(cx + px, y - 2, "#ffd23e")
        g.set(cx, y - 1, "#e84a4a"); g.set(cx - w + 1, y - 1, "#4f8ef0"); g.set(cx + w - 1, y - 1, "#3fb37f")
    elif a == "Beanie":                 # a knitted cap with a pompom
        def bf(nx, ny):
            if ny > 0.2:
                return None
            if ny > -0.05:
                return tint_d
            return tint if int((nx + 1) * 6) % 2 == 0 else _mix(tint, "#ffffff", 0.25)
        g.ellipse(cx, cy - 4.4 * k, 8.6 * k, 5.4 * k, bf)
        g.ellipse(cx, cy - 10.6 * k, 1.8, 1.6, "#ffffff")
    elif a == "Flower":                 # a flower tucked behind the left side of the head
        fx, fy = cx - 5 * k, cy - 7 * k
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            g.set(fx + dx, fy + dy, tint)
        g.set(fx - 1, fy - 1, _mix(tint, "#ffffff", 0.4)); g.set(fx + 1, fy + 1, tint_d)
        g.set(fx, fy, "#ffd34a")
    elif a in EXTRA_DRAW:               # the pets' own accessories
        EXTRA_DRAW[a](g, cx, cy, ex0, ex1, k, tint, tint_d)
    elif a == "Glasses":                # round glasses over the eyes
        for ex in (ex0, ex1):
            for dx, dy in ((-1, -2), (-1, -1), (-1, 0), (-1, 1), (2, -2), (2, -1), (2, 0), (2, 1),
                           (0, -3), (1, -3), (0, 2), (1, 2)):
                g.set(ex + dx, cy + dy, "#2a2230")
        for x in range(int(ex0 + 2), int(ex1)):
            g.set(x, cy - 1, "#2a2230")


# ---------------------------------------------------------------- the pets' own accessories
# Each draws on a head centred at (cx, cy) whose top is about cy - 7k; tint is her collar colour.
INK, GOLD, GOLD_D, WHITE2, LEAF, LEAF_D = "#2a2230", "#ffd23e", "#c99418", "#fffaf0", "#5cc46a", "#2e8a3e"


def _arc(g, cx, cy, rx, ry, a0, a1, col, step=0.05):
    a = a0
    while a <= a1:
        g.set(cx + math.cos(a) * rx, cy + math.sin(a) * ry, col)
        a += step


def _flower(g, x, y, petal, mid="#ffd34a"):
    for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
        g.set(x + dx, y + dy, petal)
    g.set(x, y, mid)


def acc_headphones(g, cx, cy, ex0, ex1, k, tint, tint_d):
    _arc(g, cx, cy - 1, 8.6 * k, 7.6 * k, math.pi * 1.08, math.pi * 1.92, INK)
    _arc(g, cx, cy - 1, 7.8 * k, 6.8 * k, math.pi * 1.12, math.pi * 1.88, "#5a5268")
    for sx, c in ((-1, tint), (1, tint_d)):
        g.ellipse(cx + sx * 8.3 * k, cy - 0.5, 1.8, 2.6 * k, lambda nx, ny, c=c: c if nx * sx < 0.3 else INK)


def acc_fish_clip(g, cx, cy, ex0, ex1, k, tint, tint_d):
    x, y = cx + 4.5 * k, cy - 6.4 * k
    g.ellipse(x, y, 2.4, 1.2, lambda nx, ny: "#8cc4ff" if ny < 0 else "#4f86c6")
    g.set(x + 1.2, y - 0.3, INK)
    for dy in (-1, 0, 1):
        g.set(x - 2.8, y + dy, "#4f86c6")
    g.set(x - 3.6, y - 1, "#4f86c6"); g.set(x - 3.6, y + 1, "#4f86c6")


def acc_sleep_mask(g, cx, cy, ex0, ex1, k, tint, tint_d):
    y = cy - 4.4 * k
    for x in range(int(cx - 8.2 * k), int(cx + 8.6 * k)):
        g.set(x, y, tint); g.set(x, y + 1, tint_d)
    for ex in (ex0, ex1):        # sleepy eyes printed on the mask
        g.set(ex - 0.5, y + 0.4, INK); g.set(ex + 0.5, y + 1, INK); g.set(ex + 1.5, y + 1, INK); g.set(ex + 2.5, y + 0.4, INK)


def acc_sailor_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 7 * k
    g.ellipse(cx, top + 0.6, 5.2 * k, 2.2, lambda nx, ny: WHITE2 if ny < 0.3 else "#d8d4e2")
    for x in range(int(cx - 5 * k), int(cx + 5.6 * k)):
        g.set(x, top + 2, "#3f5ab8")
    g.set(cx - 5 * k - 1, top + 3, "#3f5ab8"); g.set(cx - 5 * k - 1.5, top + 4, "#3f5ab8")
    g.set(cx, top - 1.4, "#e84a4a")


def acc_lily_pad(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 7 * k
    g.ellipse(cx, top + 0.8, 5.6 * k, 1.6, lambda nx, ny: None if (0 < nx < 0.5 and ny < -0.2) else LEAF if ny < 0.3 else LEAF_D)
    _flower(g, cx - 2 * k, top - 0.8, "#ff9db8")


def acc_rain_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 7 * k
    g.ellipse(cx, top + 2, 5.6 * k, 3.2 * k, lambda nx, ny: None if ny > 0.25 else GOLD if nx + ny < -0.2 else "#f0b820")
    for x in range(int(cx - 8.6 * k), int(cx + 9.6 * k)):
        g.set(x, top + 2.6, GOLD_D if x > cx else "#f0b820")


def acc_bandana(g, cx, cy, ex0, ex1, k, tint, tint_d):
    y = cy + 6.2 * k
    g.poly([(cx - 4.5 * k, y), (cx + 5.5 * k, y), (cx + 0.8 * k, y + 4.6 * k)], lambda x, yy: tint if (int(x) + int(yy)) % 3 else WHITE2)
    for x in range(int(cx - 5 * k), int(cx + 6 * k)):
        g.set(x, y, tint_d)


def acc_cap(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 7 * k
    g.ellipse(cx - 0.5, top + 3.2, 7.4 * k, 4 * k, lambda nx, ny: None if ny > 0.1 else (tint if nx + ny < 0 else tint_d))
    for x in range(int(cx + 3 * k), int(cx + 10.5 * k)):    # visor pointing forward
        g.set(x, top + 3.4, tint_d)
    g.set(cx - 0.5, top - 0.8, WHITE2)


def acc_sunglasses(g, cx, cy, ex0, ex1, k, tint, tint_d):
    for ex in (ex0, ex1):
        for dx in (-1, 0, 1, 2):
            for dy in (-2, -1, 0, 1):
                g.set(ex + dx, cy + dy, INK)
        g.set(ex - 1, cy - 2, "#8a8496"); g.set(ex, cy - 1, "#6a6476")
    for x in range(int(ex0 + 2), int(ex1)):
        g.set(x, cy - 1.5, INK)


def acc_flower_crown(g, cx, cy, ex0, ex1, k, tint, tint_d):
    cols = ("#ff9db8", "#fffaf0", "#ffd34a", tint)
    for i, a in enumerate((1.15, 1.32, 1.5, 1.68, 1.85)):
        x, y = cx + math.cos(a * math.pi) * 6.6 * k, cy - 0.6 + math.sin(a * math.pi) * 6.4 * k
        g.set(x - 1.5, y + 0.6, LEAF)
        _flower(g, x, y, cols[i % 4], "#ffd34a" if cols[i % 4] != "#ffd34a" else "#f08a2c")


def acc_carrot_clip(g, cx, cy, ex0, ex1, k, tint, tint_d):
    x, y = cx + 4 * k, cy - 6.6 * k
    for i in range(4):
        g.set(x + i, y + i * 0.6, "#f08a2c"); g.set(x + i, y + 1 + i * 0.6, "#c2561a" if i > 1 else "#f08a2c")
    g.set(x - 1, y - 0.5, LEAF); g.set(x - 1.5, y - 1.5, LEAF); g.set(x - 0.2, y - 1.4, LEAF_D)


def acc_ear_bow(g, cx, cy, ex0, ex1, k, tint, tint_d):
    bx, by = cx - 3.2 * k, cy - 6.6 * k
    for dx, dy in ((-2, -1), (-2, 0), (-2, 1), (-1, 0), (1, 0), (2, -1), (2, 0), (2, 1)):
        g.set(bx + dx, by + dy, tint)
    g.set(bx, by, tint_d); g.set(bx - 1, by + 2, tint_d); g.set(bx + 1, by + 2, tint_d)


def acc_top_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 6.4 * k
    for x in range(int(cx - 5.5 * k), int(cx + 6.5 * k)):
        g.set(x, top, INK)
    for y in range(1, 6):
        for x in range(int(cx - 3 * k), int(cx + 4 * k)):
            g.set(x, top - y, tint if y == 1 else ("#4a4256" if x < cx - 1 else INK))


def acc_nightcap(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 6.6 * k
    g.poly([(cx - 6.5 * k, top + 1.5), (cx + 6.5 * k, top + 1.5), (cx + 1 * k, top - 3.5), (cx - 7 * k, top - 2),
            (cx - 10 * k, top + 3)],
           lambda x, y: tint if int(x - y) % 4 < 2 else WHITE2)
    for x in range(int(cx - 6.5 * k), int(cx + 7 * k)):
        g.set(x, top + 1.5, WHITE2)
    g.ellipse(cx - 10 * k, top + 3.6, 1.4, 1.3, WHITE2)


def acc_sunflower(g, cx, cy, ex0, ex1, k, tint, tint_d):
    x, y = cx + 4.2 * k, cy - 6.4 * k
    g.ellipse(x, y, 2.9, 2.9, lambda nx, ny: GOLD if nx * nx + ny * ny > 0.3 else None)
    g.ellipse(x, y, 1.3, 1.3, lambda nx, ny: "#6a3a1a" if nx + ny > 0 else "#8a5a2a")
    g.set(x - 3.2, y + 2, LEAF)


def acc_earmuffs(g, cx, cy, ex0, ex1, k, tint, tint_d):
    _arc(g, cx, cy - 1, 8.2 * k, 7.4 * k, math.pi * 1.08, math.pi * 1.92, tint_d)
    for sx in (-1, 1):
        g.ellipse(cx + sx * 7.8 * k, cy - 0.6, 1.9, 2.2, lambda nx, ny: WHITE2 if nx + ny < 0.3 else "#e2dcec")


def acc_santa_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 7.6 * k
    g.poly([(cx - 6.5 * k, top + 1.5), (cx + 6.5 * k, top + 1.5), (cx + 2 * k, top - 4.8), (cx + 9.5 * k, top + 1)],
           lambda x, y: "#e84a4a" if y < top - 0.5 or x < cx + 4 * k else "#b82c2c")
    for x in range(int(cx - 7 * k), int(cx + 7.5 * k)):
        g.set(x, top + 1.5, WHITE2); g.set(x, top + 2.3, "#e8e4ee" if x % 2 else WHITE2)
    g.ellipse(cx + 9.8 * k, top + 1.6, 1.4, 1.3, WHITE2)


def acc_leaf_sprout(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 6.8 * k
    for i in range(3):
        g.set(cx, top - i, LEAF_D)
    g.ellipse(cx - 2, top - 3, 2, 1.1, lambda nx, ny: LEAF if ny < 0.2 else LEAF_D)
    g.ellipse(cx + 2, top - 3.6, 2, 1.1, lambda nx, ny: LEAF if ny < 0.2 else LEAF_D)


def acc_wizard_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 6.6 * k
    g.poly([(cx - 5 * k, top + 1), (cx + 5 * k, top + 1), (cx - 2 * k, top - 8 * k)],
           lambda x, y: "#7a54c4" if x < cx - 1 else "#5a3a9a")
    for x in range(int(cx - 7.5 * k), int(cx + 8 * k)):
        g.set(x, top + 1, "#4a2e86")
    g.set(cx - 1, top - 3, GOLD); g.set(cx + 1.5, top - 1, GOLD); g.set(cx - 2.5, top - 0.5, "#fff3a6")


def acc_halo(g, cx, cy, ex0, ex1, k, tint, tint_d):
    _arc(g, cx, cy - 9.2 * k, 4.6 * k, 1.3, 0, math.tau, GOLD, 0.08)
    for a in (3.6, 3.9):
        g.set(cx + math.cos(a) * 4.6 * k, cy - 9.2 * k + math.sin(a) * 1.3, "#fff3a6")


def acc_fez(g, cx, cy, ex0, ex1, k, tint, tint_d):
    top = cy - 6.6 * k
    for y in range(0, 5):
        w = 3.4 * k - y * 0.25
        for x in range(int(cx + 0.5 - w), int(cx + 0.5 + w) + 1):
            g.set(x, top - y, "#d8343a" if x < cx + 1.5 else "#a82428")
    for i in range(3):
        g.set(cx + 0.5 - i, top - 4 - (0 if i else 0.6), INK)
    g.set(cx - 2.5, top - 3, GOLD); g.set(cx - 2.5, top - 2, GOLD)


def acc_banana_clip(g, cx, cy, ex0, ex1, k, tint, tint_d):
    x, y = cx + 3.5 * k, cy - 6.4 * k
    for i in range(5):
        g.set(x + i, y + abs(i - 2) * -0.6 + 1, GOLD)
        g.set(x + i, y + abs(i - 2) * -0.6 + 2, GOLD_D if i in (0, 4) else "#f0b820")
    g.set(x + 4.6, y - 0.4, "#6a4a1a")


def acc_headband(g, cx, cy, ex0, ex1, k, tint, tint_d):
    y = cy - 4.6 * k
    for x in range(int(cx - 7.8 * k), int(cx + 8.2 * k)):
        g.set(x, y, tint); g.set(x, y + 1, WHITE2 if (x - cx) % 3 else tint_d)
    g.set(cx - 8.6 * k, y + 1.5, tint); g.set(cx - 9.4 * k, y + 2.5, tint_d); g.set(cx - 8.8 * k, y + 3, tint)


def acc_safari_hat(g, cx, cy, ex0, ex1, k, tint, tint_d):
    """A khaki explorer's hat with a wide brim and a coloured band."""
    top = cy - 6.2 * k
    g.ellipse(cx + 0.5, top - 1.6, 5.2 * k, 3.2 * k,
              lambda nx, ny: None if ny > 0.45 else ("#e8d6a4" if nx < -0.1 and ny < 0 else "#cdb47e"))
    for x in range(int(cx - 8.6 * k), int(cx + 9.6 * k)):
        g.set(x, top + 0.6, "#a88e5a" if x > cx + 3 else "#bba070")
    for x in range(int(cx - 4.4 * k), int(cx + 5.6 * k)):
        g.set(x, top - 0.6, tint)
    g.set(cx - 1.5, top - 3.6, "#f6ead0")


def acc_gold_chain(g, cx, cy, ex0, ex1, k, tint, tint_d):
    """A big gold chain round her neck, with a round medal."""
    y = cy + 7.2 * k
    for i, x in enumerate(range(int(cx - 5 * k), int(cx + 6 * k))):
        dy = abs(x - cx - 0.5) * 0.14
        g.set(x, y - dy, GOLD if i % 2 else GOLD_D)
    g.ellipse(cx + 0.5, y + 1.8, 1.6, 1.6, lambda nx, ny: "#fff3a6" if nx + ny < -0.4 else GOLD)
    g.set(cx + 0.5, y + 1.8, GOLD_D)


def acc_viking_helmet(g, cx, cy, ex0, ex1, k, tint, tint_d):
    """A round steel helmet with two curved horns."""
    def hf(nx, ny):
        if ny > 0.15:
            return None
        if ny > -0.12:
            return "#8a7a52"
        return "#d8dce6" if nx < -0.2 and ny < -0.5 else "#a8aebc" if nx < 0.35 else "#7e8494"
    g.ellipse(cx, cy - 4.6 * k, 7.4 * k, 4.8 * k, hf)
    g.set(cx, cy - 8.6 * k, "#7e8494"); g.set(cx, cy - 7.6 * k, "#7e8494")
    for sx in (-1, 1):            # horns curving up and out from the sides
        ox = cx + (0.5 if sx > 0 else 0)
        pts = [(ox + sx * 5.8 * k, cy - 5.6 * k), (ox + sx * 7.8 * k, cy - 6.4 * k),
               (ox + sx * 9.0 * k, cy - 7.8 * k), (ox + sx * 9.2 * k, cy - 9.4 * k)]
        g.tube(pts, lambda u: 1.3 - 0.8 * u, lambda u, v: "#fff8e6" if v < 0.45 and u < 0.7 else "#e2d0a6")


EXTRA_DRAW = {
    "Headphones": acc_headphones, "Fish clip": acc_fish_clip, "Sleep mask": acc_sleep_mask,
    "Sailor hat": acc_sailor_hat, "Lily pad": acc_lily_pad, "Rain hat": acc_rain_hat,
    "Bandana": acc_bandana, "Cap": acc_cap, "Sunglasses": acc_sunglasses,
    "Flower crown": acc_flower_crown, "Carrot clip": acc_carrot_clip, "Ear bow": acc_ear_bow,
    "Top hat": acc_top_hat, "Nightcap": acc_nightcap, "Sunflower": acc_sunflower,
    "Earmuffs": acc_earmuffs, "Santa hat": acc_santa_hat,
    "Leaf sprout": acc_leaf_sprout, "Wizard hat": acc_wizard_hat, "Halo": acc_halo,
    "Fez": acc_fez, "Banana clip": acc_banana_clip, "Headband": acc_headband,
    "Safari hat": acc_safari_hat, "Gold chain": acc_gold_chain, "Viking helmet": acc_viking_helmet,
}


def paper(g, x, y, band):
    dark = _mix(band, "#000000", 0.35)
    def f(px, py):
        u, v = px - x - 0.5, py - y - 0.5
        if u > 4.5 and v < 1.5 and u - v > 3.5:
            return None
        if u > 4 and v < 2.5 and u - v > 2.5:
            return PAPER[0]
        if 3 <= v <= 4 and 1 <= u <= 5:
            return band if v < 4 else dark
        if v == 6 and 1 <= u <= 4:
            return PAPER[0]
        return PAPER[2] if u < 2 and v < 3 else PAPER[1]
    g.shade(x, y, x + 6, y + 8, f)


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    ph = (t / WALK_D) * math.tau
    bob = max(0.0, math.sin(ph * 2)) * 0.8
    def step(off):
        return math.sin(ph + off) * 2.4, max(0.0, math.cos(ph + off)) * 1.4
    legs = [(-7, math.pi, True), (5, 0, True), (-5, 0, False), (7, math.pi, False)]
    for x, off, far in legs:
        if far:
            dx, lift = step(off); leg(g, x, -7 - bob, x + dx, -lift, True)
    sw = math.sin(ph) * 1.6
    tail(g, [(-9, -10 - bob), (-13, -12), (-15 + sw * 0.4, -17), (-13 + sw, -21)])
    body(g, -1.5, -9.5 - bob, 9.5, 5.6)
    for x, off, far in legs:
        if not far:
            dx, lift = step(off); leg(g, x, -7 - bob, x + dx, -lift, False)
    hy = -16.5 - bob * 1.2 + math.sin(ph * 2 + 0.6) * 0.4
    head(g, 9.5, hy, hat=hat)
    collar(g, 9.5, hy + 7.2)
    if carry:
        paper(g, MOUTH[0] - 2, MOUTH[1] - 2 - round(bob), DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    tw = math.sin(t * math.tau) * flick
    tail(g, [(-8, -3), (-2, -0.8), (6, -0.8), (10 + tw * 0.5, -2.5 - abs(tw))])
    g.ellipse(-4.5, -5.5, 6.5, 5.5, lambda nx, ny: tone(CREAM, nx, ny, 0.1))                 # haunch
    body(g, 0, -9, 7, 7.5, belly=2)                                                           # body, no belly band
    g.ellipse(2.5, -8.5, 3.6, 6.0, lambda nx, ny: tone(CREAM, nx, ny, 0.6))                  # fluffy chest
    leg(g, 2, -7, 2, 0, True)
    if paw:
        g.tube([(5, -9), (8, -13), (10, -16)], 1.4, lambda u, v: CREAM[1] if v > 0.6 else CREAM[3])
        g.set(10, -17, CREAM[4]); g.set(11, -16, CREAM[3])
    elif not groom:
        leg(g, 5, -7, 5, 0, False)
    head(g, 1.5, -20, eyes="closed" if (blink or groom or yawn) else "open", hat=hat, yawn=yawn)
    collar(g, 1.5, -12.8)
    if groom:  # paw up at the mouth, licking it
        g.tube([(5, -9), (5, -13), (3, -15)], 1.5, lambda u, v: CREAM[1] if v > 0.6 else CREAM[3])
        g.set(2, -16, CREAM[4]); g.set(3, -16, CREAM[4]); g.set(4, -17, PINK)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    body(g, -1.5, -5 - br * 0.5, 13, 5 + br * 0.5, belly=2, lift=0.05)
    tail(g, [(-13, -2), (-6, 0.2), (4, 0.2), (11, -1.5)])
    for dx in (8, 9, 10):
        g.set(dx, -0.5, CREAM[3])
    head(g, 10, -7.5, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 1.2
    tail(g, [(-10, -8), (-14, -10 + wig * 0.5), (-16 + wig, -15)])
    leg(g, -8 + wig * 0.5, -7, -9 + wig * 0.5, 0, True)
    body(g, -1 + wig * 0.3, -6.5, 11, 4.4, belly=0.55)
    leg(g, -5 + wig * 0.5, -6, -6 + wig * 0.5, 0, False)
    g.tube([(7, -3), (12, -1)], 1.3, lambda u, v: CREAM[1] if v > 0.6 else CREAM[2])
    g.set(13, -1, CREAM[4]); g.set(12, -0.5, CREAM[3])
    head(g, 12, -9, hat=hat)


def pounce(g, t, hat):
    tail(g, [(-11, -14), (-17, -15), (-22, -14)])
    g.tube([(-8, -12), (-14, -9), (-20, -7)], lambda u: 1.8 - 0.6 * u, lambda u, v: CREAM[1] if v > 0.6 else CREAM[2])
    g.set(-21, -7, CREAM[3]); g.set(-21, -6, CREAM[1])
    body(g, -1, -14, 12, 4.2, belly=0.5)
    g.tube([(7, -13), (14, -12), (20, -13)], lambda u: 1.6 - 0.4 * u, lambda u, v: CREAM[1] if v > 0.6 else CREAM[3])
    g.set(21, -13, CREAM[4]); g.set(21, -12, CREAM[3])
    head(g, 12, -18, hat=hat, look=1)


def stretch(g, t, hat):
    tail(g, [(-9, -14), (-12, -18), (-11, -23), (-8, -25)])
    leg(g, -7, -11, -8, 0, True)
    g.tube([(4, -4), (10, -1.5), (15, -1)], 1.3, lambda u, v: CREAM[1] if v > 0.6 else CREAM[2])
    g.ellipse(-2, -9, 9.5, 4.6, lambda nx, ny: tone(CREAM, nx, ny + 0.0))
    body(g, -2.5, -10.5, 8, 4.4, belly=0.5)
    leg(g, -5, -11, -5, 0, False)
    g.tube([(5, -4), (12, -1), (17, -1)], 1.3, lambda u, v: CREAM[1] if v > 0.6 else CREAM[3])
    g.set(18, -1, CREAM[4]); g.set(17, -0.5, CREAM[3])
    head(g, 9, -7, eyes="closed", hat=hat, yawn=True)


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.5
    tail(g, [(-2, -8), (-4 - sw, -3), (-3 - sw * 1.4, 1)])
    for x, far in ((-3, True), (3, True), (-1.5, False), (4.5, False)):
        leg(g, x, -10, x + sw * (0.6 if far else 1), -1, far)
    body(g, 0.5, -12, 6, 7, belly=0.3)
    head(g, 0.5, -23, hat=hat)
    collar(g, 0.5, -16, 4)


def pick(g, t, hat, carry):
    tail(g, [(-9, -10), (-13, -13), (-14, -18), (-12, -22)])
    leg(g, -7, -7, -7, 0, True); leg(g, 5, -7, 6, 0, True)
    body(g, -1.5, -9.5, 9.5, 5.4)
    leg(g, -5, -7, -5, 0, False); leg(g, 7, -7, 8, 0, False)
    head(g, 11, -10, hat=hat)
    if carry:
        paper(g, MOUTH[0] - 1, -7, DOC_COLORS.get(carry, "#adb5bd"))



# ---------------------------------------------------------------- the duck
DUCK_R, DUCK_RY = 6.4, 5.8


def d_body(g, cx, cy, rx, ry, lift=0.0):
    def f(nx, ny):
        if ny > 0.35:
            return tone(FEATH, nx, (ny - 0.35) / 0.65, 0.45)
        return tone(FEATH, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def d_wing(g, cx, cy, rx, ry):
    W = FEATH[:4]
    def f(nx, ny):
        if nx < -0.55 and int((ny + 1) * 3) % 2 == 0:     # feather tips at the back
            return W[0]
        return tone(W, nx, ny, 0.1)
    g.ellipse(cx, cy, rx, ry, f)


def d_wing_up(g, pts):
    W = FEATH[:4]
    g.poly(pts, lambda x, y: W[2] if y < pts[1][1] + 4 else W[1])


def d_tail(g, x, y, wag=0.0):
    g.poly([(x + 3, y + 1), (x - 3 + wag, y - 5), (x - 2 + wag * 0.5, y - 1), (x + 1, y + 3)],
           lambda px, py: FEATH[3] if py < y - 2 else FEATH[2])


def d_foot(g, x, y=0.0, far=False, lift=0.0):
    sh, main, light = BEAK
    c = sh if far else main
    for yy in (y - 3 - lift, y - 2 - lift):
        g.set(x + 1, yy, c)
    for dx in range(0, 4):
        g.set(x + dx, y - 1 - lift, c if dx else sh)
    if not far:
        g.set(x + 2, y - 1 - lift, light)


def d_neck(g, a, b, r=2.7):
    g.tube([a, b], r, lambda u, v: tone(HEADC or FEATH, -0.3, -0.2 + u * 0.3) if u > 0.6 and HEADC
           else (FEATH[1] if v > 0.7 else FEATH[3]))


def bowtie(g, cx, cy):
    if not COLLAR:
        return
    for dx, dy in ((-2, -1), (-2, 0), (-2, 1), (-1, 0), (1, 0), (2, -1), (2, 0), (2, 1)):
        g.set(cx + dx, cy + dy, COLLAR)
    g.set(cx, cy, COLLAR_D); g.set(cx - 2, cy + 1, COLLAR_D); g.set(cx + 2, cy + 1, COLLAR_D)


def d_head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False):
    R, RY = DUCK_R, DUCK_RY
    H = HEADC or FEATH
    g.ellipse(cx, cy, R, RY, lambda nx, ny: tone(H, nx, ny, 0.15))
    # a little tuft on top
    g.set(cx - 1, cy - RY - 0.5, H[-1]); g.set(cx, cy - RY - 1.5, H[-1]); g.set(cx + 1, cy - RY - 0.5, H[-2])
    ex0, ex1 = cx - 3 + look, cx + 1.5 + look
    # rosy cheeks (under the beak)
    for bx in (ex0 - 1.5, ex0 - 0.5):
        g.set(bx, cy + 1.5, BLUSH)
    if eyes == "open":
        for ex in (ex0, ex1):
            for dy in (-2, -1, 0):
                for dx in (0, 1):
                    g.set(ex + dx, cy + dy, EYE_LOW if dy == 0 else EYE)
            g.set(ex, cy - 2, WHITE)
            g.set(ex + 1, cy - 1, EYE_HI2)
    else:
        for ex in (ex0, ex1):
            g.set(ex - 0.5, cy - 0.5, EYE); g.set(ex + 0.5, cy - 1.5, EYE); g.set(ex + 1.5, cy - 1.5, EYE); g.set(ex + 2.5, cy - 0.5, EYE)
    # the beak, poking out to the right (3/4 view)
    sh, main, light = BEAK
    bx, by = cx + 3.4 + look, cy + 2.4
    if yawn:
        g.ellipse(bx, by - 0.6, 3.8, 1.3, lambda a, b: light if b < -0.2 else main)
        g.ellipse(bx - 0.4, by + 1.2, 2.2, 1.0, "#7a2c40")
        g.ellipse(bx - 0.2, by + 2.2, 3.2, 1.0, lambda a, b: main if b < 0 else sh)
    else:
        g.ellipse(bx, by, 3.9, 1.7, lambda a, b: light if b < -0.35 else (sh if b > 0.45 else main))
        for x in range(int(bx - 2), int(bx + 3)):
            g.set(x, by + 0.4, sh)
        g.set(bx + 1.5, by - 0.8, sh)
    k = R / 8.4
    if not hat and ACCESSORY != "None":
        accessory(g, cx, cy + 0.6, ex0, ex1, k)
    if hat:
        def hf(nx, ny):
            if ny > 0.15:
                return None
            l = -nx * 0.6 - ny * 0.8
            return HAT[3] if l > 0.75 else HAT[2] if l > 0.2 else HAT[1]
        g.ellipse(cx, cy - 3.4, 6.4, 4.4, hf)
        for i in range(-7, 9):
            g.set(cx + i, cy - 2.6, HAT[1] if i < 1 else HAT[0])
        g.set(cx - 1, cy - 7.6, HAT[3]); g.set(cx, cy - 7.6, HAT[3])
        g.set(cx + 3, cy - 5.2, "#fffbe0")


def d_walk(g, t, hat, carry):
    ph = (t / WALK_D) * math.tau
    bob = abs(math.sin(ph)) * 0.9
    tilt = math.sin(ph) * 0.5
    for x, off, far in ((-4, math.pi, True), (1, 0, False)):
        if far:
            d_foot(g, x + math.sin(ph + off) * 2, 0, True, max(0.0, math.cos(ph + off)) * 1.2)
    d_tail(g, -9, -9 - bob, math.sin(ph * 2) * 1.2)
    d_body(g, -1, -7.5 - bob, 9, 6)
    d_wing(g, -2.5 + tilt, -8 - bob, 5.6, 3.4)
    for x, off, far in ((-4, math.pi, True), (1, 0, False)):
        if not far:
            d_foot(g, x + math.sin(ph + off) * 2, 0, False, max(0.0, math.cos(ph + off)) * 1.2)
    hy = -16.5 - bob * 1.1
    d_neck(g, (5, -10 - bob), (8, hy + 3))
    d_head(g, 9, hy, hat=hat)
    bowtie(g, 7, -10.5 - bob)
    if carry:
        paper(g, MOUTH[0] - 2, MOUTH[1] - 4 - round(bob), DOC_COLORS.get(carry, "#adb5bd"))


def d_sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    tw = math.sin(t * math.tau) * flick
    d_tail(g, -9, -7, tw * 0.6)
    d_body(g, -0.5, -5.6, 9.5, 5.6)
    g.set(5, -0.5, BEAK[1]); g.set(6, -0.5, BEAK[1]); g.set(7, -0.5, BEAK[0])     # toes peeking out
    if paw:     # wing raised, waving
        d_wing_up(g, [(-4, -7), (1, -17), (5, -16), (2, -7)])
    elif groom:
        d_wing(g, -2, -7 + tw * 0.3, 5.8, 3.6)
    else:
        d_wing(g, -2, -6.2, 5.6, 3.3)
    if groom:   # head bent down, nibbling the wing
        d_neck(g, (1, -9), (0, -12))
        d_head(g, 0.5, -13.5, eyes="closed", hat=hat, look=-1)
        bowtie(g, 2, -9)
    else:
        d_neck(g, (1.5, -9), (1.5, -13))
        d_head(g, 1.5, -16, eyes="closed" if (blink or yawn) else "open", hat=hat, yawn=yawn)
        bowtie(g, 2, -10)


def d_sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    d_tail(g, -10, -5)
    d_body(g, -1, -4.6 - br * 0.4, 10.5, 4.6 + br * 0.4)
    d_wing(g, -2.5, -5 - br * 0.4, 6, 3)
    d_head(g, 6.5, -7.5 - br * 0.3, eyes="closed", hat=hat)


def d_crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 1.2
    d_tail(g, -10, -6, wig)
    d_foot(g, -4, 0, True)
    d_body(g, -1 + wig * 0.2, -5, 10, 4.3)
    d_wing(g, -3 + wig * 0.2, -5.4, 5.6, 2.8)
    d_foot(g, 1, 0, False)
    d_neck(g, (6, -6), (9, -7.5), 2.4)
    d_head(g, 11, -8.5, hat=hat)


def d_pounce(g, t, hat):
    d_tail(g, -10, -14)
    g.tube([(-7, -11), (-12, -9)], 0.8, BEAK[0]); g.tube([(-6, -10), (-11, -7)], 0.8, BEAK[1])
    d_wing_up(g, [(-5, -14), (-8, -24), (-2, -23), (2, -14)])
    d_body(g, -1, -13, 11, 4.5)
    d_wing_up(g, [(-2, -14), (2, -25), (6, -23), (4, -14)])
    d_neck(g, (7, -14), (10, -16), 2.4)
    d_head(g, 12, -17.5, hat=hat, look=1)


def d_stretch(g, t, hat):
    d_tail(g, -8, -9, 1)
    d_foot(g, -4, 0, True)
    d_wing_up(g, [(-4, -9), (-10, -21), (-5, -21), (0, -10)])
    d_body(g, -1, -7.5, 8.5, 6)
    d_foot(g, 1, 0, False)
    d_wing_up(g, [(-1, -10), (2, -23), (6, -21), (3, -9)])
    d_neck(g, (4, -11), (6, -14))
    d_head(g, 7, -16.5, eyes="closed", hat=hat, yawn=True)


def d_hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.5
    d_foot(g, -3 + sw * 0.6, 0, True)
    d_foot(g, 1 + sw, 0, False)
    d_tail(g, -4, -5, -sw)
    d_wing_up(g, [(-5, -14), (-10 - sw, -9), (-7 - sw, -6), (-4, -9)])
    d_body(g, 0.5, -10.5, 6.5, 7.5)
    d_wing_up(g, [(5, -14), (11 + sw, -10), (8 + sw, -7), (5, -9)])
    d_neck(g, (0.5, -16), (0.5, -18))
    d_head(g, 0.5, -22, hat=hat)
    bowtie(g, 0.5, -16.5)


def d_pick(g, t, hat, carry):
    d_tail(g, -9, -11, 1)
    d_foot(g, -4, 0, True)
    d_body(g, -1.5, -7.5, 9, 5.6)
    d_wing(g, -3, -8, 5.6, 3.3)
    d_foot(g, 1, 0, False)
    d_neck(g, (5, -9), (8, -9))
    d_head(g, 10, -9.5, hat=hat)
    if carry:
        paper(g, MOUTH[0] - 1, -7, DOC_COLORS.get(carry, "#adb5bd"))


def d_flap(g, t, hat):
    """Standing, flapping both wings: t=0 wings up, t=0.5 wings down."""
    up = t < 0.25
    d_tail(g, -8, -9, 1.5 if up else -0.5)
    d_foot(g, -4, 0, True)
    if up:
        d_wing_up(g, [(-4, -9), (-11, -20), (-6, -21), (0, -10)])
    else:
        d_wing_up(g, [(-4, -8), (-13, -6), (-11, -3), (-2, -6)])
    d_body(g, -1, -7.5, 8.5, 6)
    d_foot(g, 1, 0, False)
    if up:
        d_wing_up(g, [(-1, -10), (3, -23), (7, -21), (3, -9)])
    else:
        d_wing_up(g, [(0, -8), (6, -4), (3, -2), (-2, -5)])
    d_neck(g, (4, -11), (6, -14))
    d_head(g, 7, -16.5 + (0.5 if up else 0), hat=hat, yawn=up)
    bowtie(g, 5.5, -10.5)


def d_peck(g, t, hat):
    """Leaning forward with the beak on the ground: t=0 down, t=0.5 halfway up."""
    down = t < 0.25
    d_tail(g, -10, -11, 1)
    d_foot(g, -5, 0, True)
    d_body(g, -2, -7.5, 8.5, 5.4)
    d_wing(g, -3.5, -8, 5.4, 3.2)
    d_foot(g, 0, 0, False)
    hy = -5.2 if down else -8.5
    d_neck(g, (4, -9), (8, hy - 1), 2.4)
    d_head(g, 9.5, hy, eyes="closed" if down else "open", hat=hat)


def flap(g, t, hat):        # the cat has no wings: she just sits
    sit(g, t, hat)


def peck(g, t, hat):        # the cat crouches instead
    crouch(g, t, hat)


def dash(g, t, hat):        # running flat out: the cat and the duck just walk fast
    (DUCK[walk] if PET == "Duck" else walk)(g, t * WALK_D, hat, None)


# ---------------------------------------------------------------- frame table
def _specs():
    sp = {}
    for hat in (False, True):
        hs = "_hat" if hat else ""
        for i in range(WALK_N):
            sp[f"walk{i}{hs}"] = (walk, i / WALK_N * WALK_D, hat, None)
        for i in range(4):
            sp[f"hang{i}{hs}"] = (hang, i / 4, hat, None)
        sp[f"sit{hs}"] = (sit, 0.0, hat, {})
        sp[f"sit_tail{hs}"] = (sit, 0.25, hat, {"flick": 3})
        sp[f"blink{hs}"] = (sit, 0.0, hat, {"blink": True})
        sp[f"swat{hs}"] = (sit, 0.0, hat, {"paw": True})
        sp[f"sleep0{hs}"] = (sleep, 0.75, hat, None)
        sp[f"sleep1{hs}"] = (sleep, 0.25, hat, None)
        sp[f"crouch0{hs}"] = (crouch, 0.0, hat, None)
        sp[f"crouch1{hs}"] = (crouch, 0.125, hat, None)
        sp[f"pounce{hs}"] = (pounce, 0.0, hat, None)
        sp[f"groom0{hs}"] = (sit, 0.0, hat, {"groom": True})
        sp[f"groom1{hs}"] = (sit, 0.0, hat, {"groom": True, "flick": 1})
        sp[f"yawn{hs}"] = (sit, 0.0, hat, {"yawn": True})
        sp[f"stretch{hs}"] = (stretch, 0.0, hat, None)
        sp[f"flap0{hs}"] = (flap, 0.0, hat, None)
        sp[f"flap1{hs}"] = (flap, 0.5, hat, None)
        sp[f"peck0{hs}"] = (peck, 0.0, hat, None)
        sp[f"peck1{hs}"] = (peck, 0.5, hat, None)
        sp[f"dash0{hs}"] = (dash, 0.0, hat, None)
        sp[f"dash1{hs}"] = (dash, 0.5, hat, None)
    sp["pick"] = (pick, 0.0, True, "")
    for cat in DOC_COLORS:
        for i in range(WALK_N):
            sp[f"carry{i}_{cat}"] = (walk, i / WALK_N * WALK_D, True, cat)
        sp[f"pick_{cat}"] = (pick, 0.0, True, cat)
    return sp


SPECS = _specs()
DUCK = {walk: d_walk, sit: d_sit, sleep: d_sleep, crouch: d_crouch, pounce: d_pounce,
        stretch: d_stretch, hang: d_hang, pick: d_pick, flap: d_flap, peck: d_peck}
NAMES = set(SPECS)


def render(name):
    """The frame `name` as rows of '#rrggbb' or None, facing right."""
    fn, t, hat, extra = SPECS.get(name, SPECS["sit"])
    g = Grid()
    if PET == "Duck":
        f = DUCK.get(fn, fn)
    elif PET in MODULES:
        f = MODULES[PET].POSES.get(fn.__name__, fn)
    else:
        f = fn
    if fn is walk or fn is pick:
        f(g, t, hat, extra)
    elif fn is sit:
        f(g, t, hat, **(extra or {}))
    else:
        f(g, t, hat)
    g.outline()
    return g.c


# ---------------------------------------------------------------- the other pets
# Each lives in its own module with its colours (ROWS, DEFAULTS), its poses (POSES, by the cat's pose names),
# set_style(style) -> (outline lit, outline dark), summary(style) -> words for the customizer, and FACE for the icon.
from cupcake.art import dog, bunny, hamster, penguin, slime, monkey, gorilla     # noqa: E402  (they use the helpers above)

MODULES = {m.NAME: m for m in (dog, bunny, hamster, penguin, slime, monkey, gorilla)}
for _m in MODULES.values():
    DEFAULT_STYLE.update(_m.DEFAULTS)

# colour rows for the customizer: (style key, label, table, swatch colour)
ROWS = {
    "Cat": (("fur", "Fur", FUR, lambda v: v[2]),
            ("patches", "Patches", PATCHES, lambda v: v[2] if v else None),
            ("eyes", "Eyes", EYES, lambda v: v[1]),
            ("collar", "Collar", COLLARS, lambda v: v[0] if v else None)),
    "Duck": (("feathers", "Feathers", FEATHERS, lambda v: v[2]),
             ("head", "Head", HEADS, lambda v: v[2] if v else None),
             ("beak", "Beak", BEAKS, lambda v: v[1]),
             ("eyes", "Eyes", EYES, lambda v: v[1]),
             ("collar", "Bow tie", COLLARS, lambda v: v[0] if v else None)),
}
ROWS.update({n: m.ROWS for n, m in MODULES.items()})

# where the face sits in the sitting frame (x0, y0, size), for the tray and window icon
FACES = {"Cat": (OX + 1 - 11, 0, 23), "Duck": (OX + 2 - 9, 4, 19)}
FACES.update({n: m.FACE for n, m in MODULES.items()})


def summary(style):
    """A few words about the look, for the customizer ("Golden coat · brown ears · ...")."""
    st = dict(DEFAULT_STYLE, **style)
    pet = st.get("pet", "Cat")
    if pet == "Duck":
        bits = [st["feathers"] + " feathers", "" if st["head"] == "Same" else st["head"].lower() + " head",
                st["beak"].lower() + " beak", st["eyes"].lower() + " eyes",
                "" if st["collar"] == "None" else st["collar"].lower() + " bow tie"]
    elif pet in MODULES:
        bits = MODULES[pet].summary(st)
    else:
        bits = [st["fur"] + " fur", "no patches" if st["patches"] == "None" else st["patches"].lower() + " patches",
                st["eyes"].lower() + " eyes", "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar"]
    if st["accessory"] != "None":
        bits.append(st["accessory"].lower())
    return " · ".join(b for b in bits if b)
