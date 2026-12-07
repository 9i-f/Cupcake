"""The monkey: a cheeky face with a heart-shaped mask, round ears at the sides, long arms and a curly tail.
She cartwheels, cheers and loves bananas. Same grid, lighting and coordinates as the cat in pets.py."""
import math

from cupcake.art import pets as P

NAME = "Monkey"
FURS = {         # shadow .. highlight
    "Brown":     ["#4a2a18", "#6e4026", "#90583a", "#ad7552", "#c8946e"],
    "Chocolate": ["#2e1a12", "#4a2a1c", "#663a28", "#82503a", "#9c6a50"],
    "Golden":    ["#9a5a1c", "#cc8a3a", "#e6ab5c", "#f4c884", "#fde2b4"],
    "Ginger":    ["#7e2e16", "#a84a26", "#c86638", "#e08852", "#f2ac7a"],
    "Grey":      ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa", "#bcb8c8"],
    "Black":     ["#141118", "#221e28", "#342e3c", "#4a4354", "#625a6e"],
    "Snow":      ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
}
FACES = {        # face, ears, tummy, hands and feet: shadow .. light
    "Peach":     ["#d89a7a", "#f2c0a0", "#ffdcc4", "#fff0e2"],
    "Cream":     ["#d6bc98", "#eed8b8", "#faecd6", "#fff8ee"],
    "Pink":      ["#e098a8", "#f6bccb", "#ffd8e2", "#fff0f4"],
    "Tan":       ["#b07e52", "#cc9c6e", "#e2ba8e", "#f2d4b0"],
}
DEFAULTS = {"monkfur": "Brown", "face": "Peach"}
ROWS = (("monkfur", "Fur", FURS, lambda v: v[2]),
        ("face", "Face", FACES, lambda v: v[1]),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Collar", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 2 - 11, 3, 22)

FUR = FURS["Brown"]
SKIN = FACES["Peach"]


def set_style(st):
    global FUR, SKIN
    FUR = FURS.get(st.get("monkfur"), FURS["Brown"])
    SKIN = FACES.get(st.get("face"), FACES["Peach"])
    return P.outline_for(FUR[0], st.get("monkfur") in ("Black", "Chocolate"))


def summary(st):
    return [st["monkfur"] + " fur", st["face"].lower() + " face", st["eyes"].lower() + " eyes",
            "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar"]


# ---------------------------------------------------------------- parts
def limb(g, pts, far=False, r=1.5):
    """An arm or a leg along pts, with a light hand or foot at the end."""
    R = [FUR[0], FUR[1], FUR[1]] if far else [FUR[1], FUR[2], FUR[3]]
    g.tube(pts, lambda u: r - 0.3 * u, lambda u, v: R[0] if v > 0.6 else (R[2] if u < 0.35 else R[1]))
    x, y = pts[-1]
    g.ellipse(x, y, 1.3, 1.1, SKIN[0] if far else SKIN[2])


def tail(g, x, y, swish=0.0, up=1.0):
    """A long tail that rises behind her and curls at the tip."""
    pts = [(x, y), (x - 4, y - 2 * up), (x - 6.5, y - 6 * up), (x - 5.5 + swish, y - 10 * up),
           (x - 3 + swish, y - 11.5 * up), (x - 1.8 + swish, y - 9.8 * up), (x - 3 + swish, y - 8.6 * up)]
    g.tube(pts, lambda u: 1.3 - 0.45 * u, lambda u, v: FUR[1] if v > 0.6 else FUR[2] if u < 0.5 else FUR[3])


def body(g, cx, cy, rx, ry, belly=0.0, lift=0.0):
    def f(nx, ny):
        u, v = (nx - 0.2) / 0.62, (ny - 0.2) / 0.75
        if u * u + v * v < 1 and ny > belly - 0.3:
            return P.tone(SKIN, nx, ny, 0.8)
        return P.tone(FUR, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False):
    R, RY = 7.6, 6.8
    for sx, c in ((-1, SKIN[2]), (1, SKIN[1])):        # round ears at the sides
        g.ellipse(cx + sx * 8.2, cy + 0.2, 2.5, 2.6, lambda nx, ny, c=c: c if nx * nx + ny * ny < 0.4 else FUR[2] if sx < 0 else FUR[1])
    def f(nx, ny):
        x = nx - look / R
        # heart-shaped face mask: two bumps around the eyes and a round muzzle
        eye_l = ((x + 0.33) / 0.36) ** 2 + ((ny + 0.05) / 0.42) ** 2 < 1
        eye_r = ((x - 0.33) / 0.36) ** 2 + ((ny + 0.05) / 0.42) ** 2 < 1
        muzzle = (x / 0.62) ** 2 + ((ny - 0.45) / 0.45) ** 2 < 1
        if eye_l or eye_r or muzzle:
            return P.tone(SKIN, nx, ny, 0.9)
        return P.tone(FUR, nx, ny, 0.15)
    g.ellipse(cx, cy, R, RY, f)
    g.set(cx - 1 + look, cy - RY - 0.5, FUR[3]); g.set(cx + look, cy - RY - 1.2, FUR[3]); g.set(cx + 1 + look, cy - RY - 0.5, FUR[2])
    ex0, ex1 = cx - 3.6 + look, cx + 2.1 + look
    P.eyes(g, ex0, ex1, cy - 0.5, eyes == "open")
    for bx in (ex0 - 1.3, ex1 + 2.6):
        g.set(bx, cy + 1.6, P.BLUSH)
    mx = cx + 0.3 + look
    g.set(mx, cy + 1.8, SKIN[0]); g.set(mx + 1, cy + 1.8, SKIN[0])          # nostrils
    if yawn:      # a round "ooh!" mouth
        g.ellipse(mx + 0.5, cy + 4, 1.5, 1.4, lambda a, b: "#7a2c40" if a * a + b * b < 0.5 else P.LINE_DARK)
    else:         # a wide cheeky smile
        my = math.floor(cy) + 3
        g.set(mx - 2, my, P.LINE_DARK); g.set(mx + 3, my, P.LINE_DARK)
        for dx in range(-1, 3):
            g.set(mx + dx, my + 1, P.LINE_DARK)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy, ex0, ex1)
    if hat:
        P.hard_hat(g, cx, cy + 0.4)


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    ph = (t / P.WALK_D) * math.tau
    bob = max(0.0, math.sin(ph * 2)) * 0.8
    def step(off):
        return math.sin(ph + off) * 2.6, max(0.0, math.cos(ph + off)) * 1.4
    dx, lf = step(math.pi); limb(g, [(-6, -7 - bob), (-6 + dx, -1 - lf)], True)        # far leg
    dx, lf = step(0); limb(g, [(5, -10 - bob), (7 + dx, -1 - lf)], True, 1.4)          # far arm (long)
    tail(g, -8, -9 - bob, math.sin(ph) * 1.5)
    body(g, -1, -9.5 - bob, 8.5, 5.4, belly=0.4)
    dx, lf = step(0); limb(g, [(-4, -7 - bob), (-4 + dx, -1 - lf)])
    dx, lf = step(math.pi); limb(g, [(6, -10 - bob), (9 + dx, -1 - lf)], False, 1.4)
    hy = -17 - bob * 1.2 + math.sin(ph * 2 + 0.6) * 0.4
    head(g, 9, hy, hat=hat)
    P.collar(g, 9, hy + 7)
    if carry:      # held up in one hand
        P.paper(g, P.MOUTH[0] - 2, P.MOUTH[1] - 1 - round(bob), P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    sw = math.sin(t * math.tau) * flick
    tail(g, -6, -2, sw * 0.6, 0.9)
    limb(g, [(-2, -4), (1, -1)], True)                                   # legs folded in front
    body(g, 0, -8.5, 6.8, 7.2, belly=0)
    limb(g, [(2, -4), (5, -1)])
    if groom:     # scratching her head, the classic monkey move
        k = 1 if flick else 0
        limb(g, [(-4, -12), (-7, -18), (-4 + k, -23)], True, 1.3)
        limb(g, [(4, -11), (6, -6), (5, -3)], False, 1.3)
    elif paw:     # waving
        limb(g, [(-4, -12), (-6, -6), (-5, -3)], True, 1.3)
        limb(g, [(4, -12), (8, -16), (10, -21)], False, 1.3)
    else:
        limb(g, [(-4, -12), (-6, -6), (-5, -2.5)], True, 1.3)
        limb(g, [(4, -12), (6, -6), (5, -2.5)], False, 1.3)
    head(g, 1, -19.5, eyes="closed" if (blink or groom or yawn) else "open", hat=hat, yawn=yawn, look=-1 if groom else 0)
    P.collar(g, 1, -12.6, 5)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    tail(g, -10, -2, 0, 0.4)
    body(g, -1, -5 - br * 0.4, 11, 5 + br * 0.4, belly=0.9, lift=0.05)
    limb(g, [(4, -3), (8, -1)])
    head(g, 8.5, -7.5, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 1.2
    tail(g, -9, -6, wig, 0.9)
    limb(g, [(-6, -6), (-7, -1)], True)
    body(g, -1, -6.5, 9.5, 4.6, belly=0.5)
    limb(g, [(-4, -6), (-5, -1)])
    limb(g, [(6, -6), (11, -1.5)], False, 1.3)
    head(g, 11, -9, hat=hat)


def pounce(g, t, hat):
    tail(g, -10, -14, -2, 0.6)
    limb(g, [(-7, -13), (-14, -10), (-19, -9)], True)
    body(g, -1, -14, 10.5, 4.4, belly=0.5)
    limb(g, [(6, -14), (13, -15), (19, -16)], False, 1.3)
    head(g, 11, -18, hat=hat, look=1, yawn=True)


def stretch(g, t, hat):
    tail(g, -6, -2, 1, 1.0)
    limb(g, [(-2, -4), (1, -1)], True)
    body(g, 0, -9, 6.6, 7.6, belly=0)
    limb(g, [(2, -4), (5, -1)])
    limb(g, [(-4, -14), (-7, -20), (-8, -26)], True, 1.3)
    limb(g, [(4, -14), (8, -20), (9, -26)], False, 1.3)
    head(g, 1, -19.5, eyes="closed", hat=hat, yawn=True)


def hang(g, t, hat):
    """Held up (or hanging on): arms up, legs dangling, swinging a little."""
    sw = math.sin(t * math.tau) * 1.6
    tail(g, -2, -8, sw * 1.5, -0.7)
    limb(g, [(-2, -9), (-2 + sw * 0.6, -1)], True); limb(g, [(2, -9), (2 + sw, -1)])
    body(g, 0, -12, 5.8, 6.6, belly=0)
    limb(g, [(-4, -16), (-6, -22), (-5, -28)], True, 1.3)
    limb(g, [(4, -16), (6, -22), (5, -28)], False, 1.3)
    head(g, 0, -22, hat=hat)


def pick(g, t, hat, carry):
    tail(g, -8, -10, 1, 1.0)
    limb(g, [(-6, -7), (-6, -1)], True)
    body(g, -1, -9.5, 8.5, 5.4, belly=0.4)
    limb(g, [(-4, -7), (-4, -1)])
    limb(g, [(6, -9), (10, -3)], False, 1.3)
    head(g, 10.5, -10, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Cheering: jumping with both arms up (t=0) / arms out (t=0.5). Ooh ooh aah aah!"""
    up = t < 0.25
    lift = 1.0 if up else 0
    tail(g, -6, -3 - lift, 2 if up else -1, 1.0)
    limb(g, [(-2, -5 - lift), (-3, -1 - lift)], True); limb(g, [(2, -5 - lift), (3, -1 - lift)])
    body(g, 0, -9.5 - lift, 6.6, 7.2, belly=0)
    if up:
        limb(g, [(-4, -14), (-8, -20), (-9, -25)], True, 1.3); limb(g, [(4, -14), (8, -20), (9, -25)], False, 1.3)
    else:
        limb(g, [(-4, -13), (-9, -14), (-13, -12)], True, 1.3); limb(g, [(4, -13), (9, -14), (13, -12)], False, 1.3)
    head(g, 1, -20.5 - lift, hat=hat, yawn=up, eyes="open" if up else "closed")
    P.collar(g, 1, -13.6 - lift, 5)


def peck(g, t, hat):
    """Eating: sitting with both hands at her mouth, biting (t=0) / chewing (t=0.5)."""
    a = t < 0.25
    tail(g, -6, -2, 0.5, 0.9)
    limb(g, [(-2, -4), (1, -1)], True)
    body(g, 0, -8.5, 6.8, 7.2, belly=0)
    limb(g, [(2, -4), (5, -1)])
    limb(g, [(-4, -12), (-3, -10), (0, -14 + (0 if a else 1))], True, 1.3)
    limb(g, [(4, -12), (5, -10), (3, -14 + (0 if a else 1))], False, 1.3)
    head(g, 1, -19.5, eyes="closed" if a else "open", hat=hat, yawn=a)


def dash(g, t, hat):
    """A cartwheel: upside down on her hands (t=0), then sideways like a star (t=0.5)."""
    if t < 0.25:
        limb(g, [(-3, -6), (-5, -1)], True, 1.3); limb(g, [(3, -6), (5, -1)], False, 1.3)
        head(g, 0, -6.5, hat=False, yawn=True)
        body(g, 0, -15, 5.6, 6.4, belly=0)
        tail(g, 2, -20, 1, -0.6)
        limb(g, [(-2, -19), (-6, -27)], True); limb(g, [(2, -19), (6, -27)])
    else:
        tail(g, -8, -12, 0, 0.6)
        limb(g, [(-4, -12), (-11, -18)], True); limb(g, [(-4, -9), (-11, -3)])
        body(g, -1, -11, 6.6, 5.4, belly=0)
        limb(g, [(4, -13), (10, -19)], True, 1.3); limb(g, [(4, -9), (10, -2)], False, 1.3)
        head(g, 6, -11, hat=False, look=1, yawn=True)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
