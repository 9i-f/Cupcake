"""The slime: a wobbly jelly dome with a glossy shine and little bubbles inside. Every pose is the same blob,
squashed, stretched and leaned. Same grid, lighting and coordinates as the cat in pets.py."""
import math

from cupcake.art import pets as P

NAME = "Slime"
GOOS = {         # shadow .. highlight
    "Lime":      ["#3e8a2a", "#5cb43a", "#82d452", "#aaea7e", "#d6f8b8"],
    "Berry":     ["#a83a6e", "#d25a92", "#ee82b2", "#f8aaca", "#ffd6e6"],
    "Ocean":     ["#2a5aa8", "#3e7ed0", "#62a2ec", "#8cc2f8", "#c0e0ff"],
    "Grape":     ["#5a3a9a", "#7a54c4", "#9c7ae0", "#bea2f0", "#e0d0fc"],
    "Orange":    ["#b8561a", "#e27a2c", "#f6a04e", "#fcc27e", "#ffe2b8"],
    "Mint":      ["#3a9a86", "#58bea6", "#80dcc4", "#aaeedc", "#d8fbf2"],
    "Honey":     ["#b07e10", "#daa422", "#f2c444", "#fadc7a", "#fff0b8"],
    "Shadow":    ["#1a1622", "#2c2638", "#3e364e", "#544a68", "#6e6484"],
}
SHINES = {"Glossy": 2, "Soft": 1, "Matte": 0}
DEFAULTS = {"goo": "Lime", "shine": "Glossy"}
ROWS = (("goo", "Goo", GOOS, lambda v: v[2]),
        ("shine", "Shine", SHINES, lambda v: ("#ffffff", "#e6e2f0", "#b8b4c4")[2 - v]),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Bow", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX - 10, 11, 21)

GOO = GOOS["Lime"]
SHINE = 2


def set_style(st):
    global GOO, SHINE
    GOO = GOOS.get(st.get("goo"), GOOS["Lime"])
    SHINE = SHINES.get(st.get("shine"), 2)
    return P.outline_for(GOO[0], st.get("goo") == "Shadow")


def summary(st):
    return [st["goo"] + " goo", st["shine"].lower() + " shine", st["eyes"].lower() + " eyes",
            "" if st["collar"] == "None" else st["collar"].lower() + " bow"]


# ---------------------------------------------------------------- the blob
def blob(g, cx, w, h, lean=0.0, base=0.0, eyes="open", mouth="smile", hat=False, look=0, drip=0.0, bow=True):
    """A jelly dome standing on y=base: w half-width, h height, lean shifts the top forward (+ = right).
    Returns where the face is."""
    top = base - h
    def inside(x, y):
        v = (base - y) / h                      # 0 at the floor, 1 at the top
        if v < 0 or v > 1:
            return None
        sx = x - cx - lean * v
        # rounder on top, nearly flat sides near the floor
        hw = (w * math.sqrt(max(0.0, 1 - ((v - 0.3) / 0.7) ** 2)) if v > 0.3 else w * (1.0 - 0.08 * (0.3 - v) / 0.3))
        if abs(sx) > hw:
            return None
        return sx / max(hw, 0.1), 1 - 2 * v
    def f(x, y):
        r = inside(x, y)
        if not r:
            return None
        nx, ny = r
        # jelly: light inside, darker rim, extra dark along the floor
        if ny > 0.82:
            return GOO[0] if abs(nx) > 0.4 else GOO[1]
        rim = max(abs(nx), (ny + 1) / 2 if ny < -0.6 else 0)
        if rim > 0.86:
            return GOO[1] if nx > 0 or ny > 0 else GOO[2]
        return P.tone(GOO[1:], nx * 0.8, ny * 0.8, 0.25)
    g.shade(cx - w - abs(lean) - 1, top - 1, cx + w + abs(lean) + 1, base, f)
    if drip:     # a drop hanging off the bottom
        g.ellipse(cx + lean * 0.1, base + drip * 0.6, 1.5, drip * 0.6 + 0.5, lambda a, b: GOO[2] if a < 0 else GOO[1])
    # bubbles inside and the glossy shine
    tx = lambda v: cx + lean * v
    for bx, by, c in ((-0.45, 0.35, 3), (0.5, 0.55, 3), (-0.15, 0.2, 4)):
        g.set(tx(by) + bx * w, base - by * h, GOO[c])
    if SHINE:
        sx0, sy0 = tx(0.8) - w * 0.45, top + h * 0.2
        g.set(sx0, sy0, "#ffffff"); g.set(sx0 + 1, sy0, "#ffffff" if SHINE > 1 else GOO[4])
        g.set(sx0 - 1, sy0 + 1, "#ffffff" if SHINE > 1 else GOO[4]); g.set(sx0 - 1, sy0 + 2, GOO[4])
    # the face, a bit forward (she faces right)
    fx, fy = round(tx(0.45) + w * 0.15 + look), round(base - h * 0.42)
    ex0, ex1 = fx - 3.5, fx + 2
    P.eyes(g, ex0, ex1, fy, eyes == "open")
    for bx in (ex0 - 1.5, ex0 - 0.5, ex1 + 2, ex1 + 3):
        g.set(bx, fy + 2, P.BLUSH)
    mx = fx - 0.2
    if mouth == "open":
        g.ellipse(mx + 0.5, fy + 3.2, 1.5, 1.3, lambda a, b: "#7a2c40" if b > -0.4 else GOO[0])
    elif mouth == "wide":
        g.ellipse(mx + 0.5, fy + 3, 2.6, 1.5, lambda a, b: "#7a2c40" if b > -0.4 else GOO[0])
    else:
        g.set(mx - 1, fy + 2.4, P.LINE_DARK); g.set(mx, fy + 3, P.LINE_DARK); g.set(mx + 1, fy + 3, P.LINE_DARK)
        g.set(mx + 2, fy + 2.4, P.LINE_DARK)
    if hat:
        P.hard_hat(g, tx(1) - 0.5, top + 5.2, 0.85)
    else:
        if P.ACCESSORY != "None":
            P.accessory(g, tx(1) + 0.5, top + 6.6, ex0, ex1, 0.85)
        if bow:
            P.bowtie(g, tx(0.9) + w * 0.55, top + 2.5)
    return fx, fy


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    ph = (t / P.WALK_D) * math.tau
    s = math.sin(ph)
    blob(g, -1, 10.5 + s * 1.2, 15 - s * 1.8, lean=2 + s * 0.9, hat=hat)
    if carry:      # stuck to the front of her
        P.paper(g, P.MOUTH[0] - 4, P.MOUTH[1] + 1 + round(s * 0.5), P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    wob = math.sin(t * math.tau) * (flick * 0.35)
    if paw:       # a little goo arm reaching up
        g.tube([(6, -8), (10, -13), (11, -18)], lambda u: 1.8 - 0.5 * u, lambda u, v: GOO[1] if v > 0.6 else GOO[3])
    if groom:     # jiggling herself shiny
        k = 1 if flick else -1
        blob(g, 0, 10.8 + k * 0.5, 14.6 - k * 0.6, lean=k * 0.8, eyes="closed", hat=hat)
        return
    blob(g, 0, 10.5 + wob, 15 - wob, eyes="closed" if (blink or yawn) else "open",
         mouth="open" if yawn else "smile", hat=hat)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    blob(g, 0, 13 + br * 0.4, 9 + br * 0.6, lean=0.5, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2)
    blob(g, 0, 12.5 + wig * 0.4, 10 - wig * 0.4, lean=1.5 + wig * 0.5, hat=hat)


def pounce(g, t, hat):
    blob(g, 0, 8.5, 16, lean=4.5, base=-5, hat=hat, mouth="open", drip=2.5)


def stretch(g, t, hat):
    blob(g, 0, 8.5, 20, lean=0.5, eyes="closed", mouth="open", hat=hat)


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.2
    blob(g, 0, 9, 17, lean=-sw, base=-3, hat=hat, drip=2 + abs(sw))


def pick(g, t, hat, carry):
    blob(g, 0, 10.5, 13, lean=4.5, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Wobbling like jelly: wide and short (t=0), tall and thin (t=0.5)."""
    if t < 0.25:
        blob(g, 0, 12.8, 11.5, eyes="closed", mouth="open", hat=hat)
    else:
        blob(g, 0, 9, 18.5, mouth="open", hat=hat)


def peck(g, t, hat):
    """Absorbing something: leaning over it with a big open mouth (t=0) / gulping (t=0.5)."""
    if t < 0.25:
        blob(g, 0, 11, 12, lean=5, mouth="wide", hat=hat)
    else:
        blob(g, 0, 11.3, 13, lean=2.5, eyes="closed", hat=hat)


def dash(g, t, hat):
    """Zooming along as a flat smear, leaving little drops behind."""
    k = 1 if t < 0.25 else -1
    blob(g, 0, 13, 10, lean=4 + k * 0.5, mouth="open", hat=hat)
    for i, (dx, dy) in enumerate(((-15, -1.5), (-18, -2.5 + k), (-20.5, -1))):
        g.ellipse(dx, dy, 1.3 - i * 0.25, 1.1 - i * 0.2, GOO[2])


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
