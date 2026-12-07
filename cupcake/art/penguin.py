"""The penguin: a round egg with a white tummy and face, little flippers, orange feet and a cosy scarf.
She waddles and slides on her belly. Same grid, lighting and coordinates as the cat in pets.py."""
import math

from cupcake.art import pets as P

NAME = "Penguin"
BACKS = {        # back, head and flippers, shadow .. highlight
    "Classic":   ["#0f0e16", "#1e1c2a", "#2e2b3e", "#433f56", "#5c5872"],
    "Navy":      ["#141c3a", "#1f2c58", "#2c3e78", "#405698", "#5a72b4"],
    "Grey":      ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa", "#bcb8c8"],
    "Chick":     ["#6a6470", "#8a8492", "#aaa4b2", "#c6c0ce", "#dedae4"],
    "Sky":       ["#2e5a8c", "#4a7cb0", "#6a9cd0", "#8cbae6", "#b4d6f6"],
    "Pink":      ["#a04a6e", "#c86a90", "#e28cae", "#f2aec8", "#fcd0e0"],
}
BELLIES = {      # tummy and face, shadow .. light
    "White":     ["#c8c4d4", "#e6e4ee", "#f6f5fa", "#ffffff"],
    "Cream":     ["#d6c0a0", "#efdcc0", "#faf0de", "#fffaf0"],
    "Yellow":    ["#d8b040", "#f0d070", "#fae6a0", "#fff6d0"],
}
FEETS = {        # beak and feet: shade, main, light
    "Orange":    ("#c2561a", "#f0842c", "#ffb357"),
    "Yellow":    ("#c48c0e", "#f0bd2a", "#ffe175"),
    "Pink":      ("#c45a80", "#f088aa", "#ffb8cc"),
    "Black":     ("#141218", "#2e2b34", "#55515e"),
}
DEFAULTS = {"back": "Classic", "pbelly": "White", "pfeet": "Orange"}
ROWS = (("back", "Back", BACKS, lambda v: v[3]),
        ("pbelly", "Tummy", BELLIES, lambda v: v[2]),
        ("pfeet", "Beak", FEETS, lambda v: v[1]),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Scarf", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 1 - 8, 5, 17)

BACK = BACKS["Classic"]
BEL = BELLIES["White"]
FT = FEETS["Orange"]


def set_style(st):
    global BACK, BEL, FT
    BACK = BACKS.get(st.get("back"), BACKS["Classic"])
    BEL = BELLIES.get(st.get("pbelly"), BELLIES["White"])
    FT = FEETS.get(st.get("pfeet"), FEETS["Orange"])
    return P.outline_for(BACK[0], st.get("back") in ("Classic", "Navy"))


def summary(st):
    return [st["back"] + " back", st["pbelly"].lower() + " tummy", st["pfeet"].lower() + " beak",
            st["eyes"].lower() + " eyes", "no scarf" if st["collar"] == "None" else st["collar"].lower() + " scarf"]


# ---------------------------------------------------------------- parts
def egg(g, cx, cy, rx, ry, bx=1.5, brx=0.68, bry=0.82, lift=0.0):
    """The body: dark back with a big white tummy on the front."""
    def f(nx, ny):
        u, v = (nx - bx / rx) / brx, (ny - 0.12) / bry
        if u * u + v * v < 1:
            return P.tone(BEL, nx, ny, 0.9)
        return P.tone(BACK, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def foot(g, x, far=False, lift=0.0, y=0.0):
    c = FT[0] if far else FT[1]
    for dx in range(0, 3):
        g.set(x + dx, y - 1 - lift, c)
    if not far:
        g.set(x + 2, y - 1 - lift, FT[2])


def flipper(g, pts, far=False):
    g.tube(pts, lambda u: 1.6 - 0.8 * u, lambda u, v: BACK[0] if far else (BACK[1] if v > 0.5 else BACK[3]))


def scarf(g, cx, cy, w=6, flutter=0.0):
    if not P.COLLAR:
        return
    for i in range(-w // 2 - 1, w // 2 + 2):
        g.set(cx + i, cy, P.COLLAR if i < w // 3 else P.COLLAR_D)
        g.set(cx + i, cy + 1, P.COLLAR_D if i % 2 else P.COLLAR)
    # the two ends hanging down at the back
    for k in range(3):
        g.set(cx - w // 2 - 1 - flutter * k, cy + 2 + k, P.COLLAR if k % 2 == 0 else P.COLLAR_D)
        g.set(cx - w // 2 - flutter * k, cy + 2 + k, P.COLLAR_D)


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False):
    R, RY = 7.0, 6.2
    def f(nx, ny):
        # a heart-shaped white face under the dark cap
        x = nx - look / R
        if ny > -0.45 + 0.55 * max(0.0, 0.25 - abs(x)) and abs(x) < 0.78 - 0.25 * max(0.0, ny):
            return P.tone(BEL, nx, ny, 0.9)
        return P.tone(BACK, nx, ny, 0.15)
    g.ellipse(cx, cy, R, RY, f)
    ex0, ex1 = cx - 3.6 + look, cx + 2.1 + look
    P.eyes(g, ex0, ex1, cy, eyes == "open")
    for bx in (ex0 - 1.3, ex0 - 0.3, ex1 + 1.8, ex1 + 2.8):
        g.set(bx, cy + 2, P.BLUSH)
    bx = cx + 0.3 + look
    sh, main, light = FT
    if yawn:
        for dx in (-1, 0, 1, 2):
            g.set(bx + dx, cy + 1.8, light if dx < 1 else main)
        g.set(bx, cy + 2.8, "#7a2c40"); g.set(bx + 1, cy + 2.8, "#7a2c40")
        for dx in (-1, 0, 1, 2):
            g.set(bx + dx, cy + 3.8, sh if dx > 0 else main)
    else:
        for dx in (-1, 0, 1, 2):
            g.set(bx + dx, cy + 2.2, light if dx < 1 else main)
        g.set(bx, cy + 3.2, main); g.set(bx + 1, cy + 3.2, sh)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy, ex0, ex1, 0.85)
    if hat:
        P.hard_hat(g, cx, cy, 0.86)


# ---------------------------------------------------------------- poses
def stand(g, sx=0.0, lf=(0.0, 0.0), fl=((-9, -6), (9, -6)), head_y=-17.5, hat=False, eyes="open",
          yawn=False, look=0, flut=0.0):
    foot(g, -3 + sx * 0.3, True, lf[0])
    flipper(g, [(-4 + sx, -12), (fl[0][0] + sx, fl[0][1])], True)
    egg(g, sx, -8.5, 7, 8.2)
    foot(g, 1.5 + sx * 0.3, False, lf[1])
    flipper(g, [(5 + sx, -12), (fl[1][0] + sx, fl[1][1])])
    head(g, 0.8 + sx * 1.3, head_y, eyes=eyes, hat=hat, yawn=yawn, look=look)
    scarf(g, 0.8 + sx * 1.2, head_y + 6.2, 6, flut)


def walk(g, t, hat, carry):
    ph = (t / P.WALK_D) * math.tau
    sx = math.sin(ph) * 1.1
    lf = (max(0.0, math.sin(ph)) * 1.2, max(0.0, -math.sin(ph)) * 1.2)
    stand(g, sx, lf, ((-10, -8 + sx), (10, -8 - sx)), -17.5 - abs(math.sin(ph)) * 0.5, hat, look=1, flut=0.6)
    if carry:
        P.paper(g, P.MOUTH[0] - 3, P.MOUTH[1] - 1, P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    fl = math.sin(t * math.tau) * flick * 0.8
    if groom:      # preening under her flipper
        foot(g, -3, True); foot(g, 1.5, False)
        flipper(g, [(-4, -12), (-9, -6)], True)
        egg(g, 0, -8.5, 7, 8.2)
        flipper(g, [(5, -12), (10, -13 - (1 if flick else 0))])
        head(g, 4, -15.5, eyes="closed", hat=hat, look=1)
        scarf(g, 3, -9.4)
        return
    right = ((10, -17), ) if paw else ((9, -6 - fl), )
    stand(g, 0, (0, 0), ((-9, -6 + fl), right[0]), hat=hat,
          eyes="closed" if (blink or yawn) else "open", yawn=yawn)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    flipper(g, [(-2, -6), (-9, -3)], True)
    egg(g, -1, -4.6 - br * 0.3, 10, 4.6 + br * 0.3, bx=2, brx=0.8, bry=0.55)
    foot(g, -12, False)
    head(g, 8, -6.5, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 0.8
    foot(g, -4, True); foot(g, 1, False)
    flipper(g, [(-5, -8), (-11, -5 + wig)], True)
    egg(g, wig * 0.3, -6, 8, 6)
    flipper(g, [(4, -8), (10, -5 - wig)])
    head(g, 6, -10, hat=hat, look=1)


def pounce(g, t, hat):
    """Diving through the air."""
    flipper(g, [(-3, -14), (-11, -18)], True)
    egg(g, -2, -12, 10.5, 4.6, bx=2, brx=0.8, bry=0.55)
    flipper(g, [(0, -12), (-9, -9)])
    foot(g, -15, True, y=-12); foot(g, -14, False, y=-11)
    head(g, 10, -14, hat=hat, look=1)


def stretch(g, t, hat):
    stand(g, 0, (0, 0), ((-11, -19), (11, -19)), -18, hat, eyes="closed", yawn=True)


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.2
    foot(g, -3 + sw, True); foot(g, 1.5 + sw, False)
    flipper(g, [(-4, -12), (-10 - sw, -10)], True)
    egg(g, 0, -8.5, 6.5, 8.2)
    flipper(g, [(5, -12), (11 + sw, -10)])
    head(g, 0.8, -18, hat=hat)
    scarf(g, 0.8, -11.8)


def pick(g, t, hat, carry):
    foot(g, -4, True); foot(g, 1, False)
    flipper(g, [(-5, -9), (-11, -7)], True)
    egg(g, -1, -7, 8.5, 6.5)
    flipper(g, [(4, -9), (9, -4)])
    head(g, 8, -9, hat=hat, look=1)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Flapping her flippers as hard as she can (up at t=0, down at t=0.5). Penguins can't fly."""
    if t < 0.25:
        stand(g, 0, (0.8, 0.8), ((-12, -16), (12, -16)), -18, hat, yawn=True, flut=1)
    else:
        stand(g, 0, (0, 0), ((-12, -5), (12, -5)), -17.5, hat, flut=1)


def peck(g, t, hat):
    """Bending down to eat: beak at the floor (t=0) / halfway up (t=0.5)."""
    down = t < 0.25
    foot(g, -5, True); foot(g, 0, False)
    flipper(g, [(-6, -9), (-12, -12)], True)
    egg(g, -2, -7, 8, 6.2)
    flipper(g, [(2, -9), (-4, -12)])
    head(g, 7, -5.5 if down else -9, eyes="closed" if down else "open", hat=hat, look=1)


def dash(g, t, hat):
    """Sliding along on her belly, flippers back (two frames)."""
    k = 1 if t < 0.25 else -1
    flipper(g, [(-2, -6), (-11, -5 - k)], True)
    egg(g, -1, -4.6, 10.5, 4.4, bx=2, brx=0.8, bry=0.55)
    flipper(g, [(1, -5), (-8, -3 + k)])
    foot(g, -14, True, y=-2); foot(g, -13, False, y=-1)
    head(g, 9, -8, hat=hat, look=1, yawn=k > 0)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
