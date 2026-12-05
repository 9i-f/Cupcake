"""Cupcake: a cream-and-caramel chibi cat, drawn in plain Python (no image files, no libraries).

Every frame is built from shaded parts (ellipses, tubes, polygons) on a small grid, lit from the top left,
then given a 1 px outline that is softer on the lit side. Frames are made on demand and cached.
Coordinates are local: (0, 0) is between her feet, x to the right (she faces right), y down.
"""
import math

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
ACCESSORIES = ["None", "Bow", "Party hat", "Crown", "Beanie", "Flower", "Glasses"]
DEFAULT_STYLE = {"fur": "Cream", "patches": "Caramel", "eyes": "Violet", "collar": "Pink", "accessory": "None"}


def set_style(style):
    """Recolour Cupcake. style: {'fur', 'patches', 'eyes', 'collar', 'accessory'} (names from the tables above)."""
    global CREAM, CARAMEL, LINE_LIT, LINE_DARK, EYE, EYE_LOW, EYE_HI2, COLLAR, COLLAR_D, ACCESSORY
    st = dict(DEFAULT_STYLE, **(style or {}))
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
    ACCESSORY = st["accessory"] if st["accessory"] in ACCESSORIES else "None"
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


def accessory(g, cx, cy, ex0, ex1):
    a = ACCESSORY
    tint = COLLAR or "#ff6f9e"
    tint_d = COLLAR_D or "#c9467a"
    if a == "Bow":                      # a bow on her right ear
        bx, by = cx + 5, cy - 7
        for dx, dy in ((-2, -1), (-2, 0), (-2, 1), (-1, 0), (1, 0), (2, -1), (2, 0), (2, 1)):
            g.set(bx + dx, by + dy, tint)
        g.set(bx, by, tint_d); g.set(bx - 2, by + 1, tint_d); g.set(bx + 2, by + 1, tint_d)
    elif a == "Party hat":              # a striped cone with a pompom
        for i in range(7):
            w = (6 - i) * 0.55
            y = cy - 6 - i
            for x in range(int(-w), int(w) + 1):
                g.set(cx + 1 + x, y, "#ffd34a" if (i // 2) % 2 == 0 else tint)
        g.set(cx + 1, cy - 13, "#ffffff"); g.set(cx, cy - 13, "#ffffff"); g.set(cx + 1, cy - 14, "#ffffff")
    elif a == "Crown":
        for i in range(-4, 5):
            g.set(cx + i, cy - 7, "#e0a418"); g.set(cx + i, cy - 8, "#ffd23e")
        for px in (-4, 0, 4):
            g.set(cx + px, cy - 9, "#ffd23e"); g.set(cx + px, cy - 10, "#fff3a6")
        for px in (-2, 2):
            g.set(cx + px, cy - 9, "#ffd23e")
        g.set(cx, cy - 8, "#e84a4a"); g.set(cx - 3, cy - 8, "#4f8ef0"); g.set(cx + 3, cy - 8, "#3fb37f")
    elif a == "Beanie":                 # a knitted cap with a pompom
        def bf(nx, ny):
            if ny > 0.2:
                return None
            if ny > -0.05:
                return tint_d
            return tint if int((nx + 1) * 6) % 2 == 0 else _mix(tint, "#ffffff", 0.25)
        g.ellipse(cx, cy - 4.4, 8.6, 5.4, bf)
        g.ellipse(cx, cy - 10.6, 1.8, 1.6, "#ffffff")
    elif a == "Flower":                 # a flower tucked behind her left ear
        fx, fy = cx - 5, cy - 7
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            g.set(fx + dx, fy + dy, tint)
        g.set(fx - 1, fy - 1, _mix(tint, "#ffffff", 0.4)); g.set(fx + 1, fy + 1, tint_d)
        g.set(fx, fy, "#ffd34a")
    elif a == "Glasses":                # round glasses over her eyes
        for ex in (ex0, ex1):
            for dx, dy in ((-1, -2), (-1, -1), (-1, 0), (-1, 1), (2, -2), (2, -1), (2, 0), (2, 1),
                           (0, -3), (1, -3), (0, 2), (1, 2)):
                g.set(ex + dx, cy + dy, "#2a2230")
        for x in range(int(ex0 + 2), int(ex1)):
            g.set(x, cy - 1, "#2a2230")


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
    sp["pick"] = (pick, 0.0, True, "")
    for cat in DOC_COLORS:
        for i in range(WALK_N):
            sp[f"carry{i}_{cat}"] = (walk, i / WALK_N * WALK_D, True, cat)
        sp[f"pick_{cat}"] = (pick, 0.0, True, cat)
    return sp


SPECS = _specs()
NAMES = set(SPECS)


def render(name):
    """The frame `name` as rows of '#rrggbb' or None, facing right."""
    fn, t, hat, extra = SPECS.get(name, SPECS["sit"])
    g = Grid()
    if fn is walk:
        walk(g, t, hat, extra)
    elif fn is pick:
        pick(g, t, hat, extra)
    elif fn is sit:
        sit(g, t, hat, **(extra or {}))
    else:
        fn(g, t, hat)
    g.outline()
    return g.c
