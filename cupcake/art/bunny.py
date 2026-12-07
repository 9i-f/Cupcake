"""The bunny: long ears, a pink nose, a cotton tail and big hind feet. She hops instead of walking.
Same grid, lighting and coordinates as the cat in pets.py (local (0, 0) between the feet, facing right)."""
import math

from cupcake.art import pets as P

NAME = "Bunny"
FURS = {         # shadow .. highlight
    "Snow":      ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
    "Cream":     ["#b08a62", "#dcbc94", "#f0dcbc", "#faeedc", "#fffaf2"],
    "Brown":     ["#6a4228", "#94603c", "#b47e56", "#cc9c74", "#e2bc98"],
    "Grey":      ["#55525e", "#77737f", "#9893a0", "#b6b2bf", "#d2cfda"],
    "Black":     ["#141118", "#221e28", "#342e3c", "#4a4354", "#625a6e"],
    "Lilac":     ["#7a6a96", "#9c8cb8", "#bcaed4", "#d8ccea", "#f0e8fa"],
    "Strawberry":["#c46a8a", "#e890ad", "#f7b4c9", "#ffd3e0", "#ffeef4"],
}
INSIDES = {      # inside the ears and the nose: shade, main
    "Pink":      ("#e0708e", "#ff9db8"),
    "Peach":     ("#e08a6a", "#ffb594"),
    "Lilac":     ("#9a76c8", "#c8a8f0"),
    "Grey":      ("#7e7a8b", "#aeaabb"),
}
DEFAULTS = {"bunfur": "Snow", "inside": "Pink"}
ROWS = (("bunfur", "Fur", FURS, lambda v: v[2]),
        ("inside", "Ears", INSIDES, lambda v: v[1]),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Collar", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 2 - 11, 1, 22)

FUR = FURS["Snow"]
INS = INSIDES["Pink"]
TEETH = "#ffffff"


def set_style(st):
    global FUR, INS
    FUR = FURS.get(st.get("bunfur"), FURS["Snow"])
    INS = INSIDES.get(st.get("inside"), INSIDES["Pink"])
    return P.outline_for(FUR[0], st.get("bunfur") == "Black")


def summary(st):
    return [st["bunfur"] + " fur", st["inside"].lower() + " ears", st["eyes"].lower() + " eyes",
            "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar"]


# ---------------------------------------------------------------- parts
def fluff(nx, ny, lift=0.0):
    return P.tone(FUR, nx, ny, lift)


def puff(g, x, y, r=2.6):
    """The cotton tail."""
    g.ellipse(x, y, r, r * 0.9, lambda nx, ny: FUR[4] if nx + ny < 0.2 else FUR[3] if ny < 0.5 else FUR[2])


def foot(g, x, y, far=False, length=5.0):
    """A long hind foot lying flat, heel at x, toes to the right."""
    R = [FUR[0], FUR[1], FUR[2]] if far else [FUR[1], FUR[3], FUR[4]]
    g.ellipse(x + length / 2, y - 1, length / 2 + 0.6, 1.4, lambda nx, ny: R[0] if ny > 0.4 else R[2] if nx > 0.3 else R[1])


def front(g, x, y, far=False):
    """A small front paw / leg from (x, y) down to the floor."""
    R = [FUR[1], FUR[2]] if far else [FUR[2], FUR[4]]
    g.tube([(x, y), (x + 0.5, -1.2)], 1.2, lambda u, v: R[0] if v > 0.7 else R[1])
    g.set(x + 0.5, -0.6, FUR[4] if not far else FUR[2]); g.set(x + 1.5, -0.6, FUR[3] if not far else FUR[1])


def ear(g, x, y, ang, length=6.0, w=2.0, far=False):
    """One long ear from its base (x, y), pointing at angle ang (0 = straight up, + = leaning back/left)."""
    dx, dy = -math.sin(ang), -math.cos(ang)
    pts = [(x + dx * length * k, y + dy * length * k) for k in (0, 0.5, 1)]
    shade = FUR[1] if far else FUR[2]
    g.tube(pts, lambda u: w * (1 - 0.35 * u * u) + 0.3, lambda u, v: FUR[3] if (v > 0.55 and not far and u > 0.15) else shade if v > 0.55 else FUR[3])
    g.tube(pts[:2] + [(x + dx * length * 0.85, y + dy * length * 0.85)], lambda u: w * 0.45,
           lambda u, v: INS[0] if far or u < 0.25 else INS[1])


def ears(g, cx, cy, mode="up", t=0.0):
    if mode == "up":
        ear(g, cx - 2.6, cy - 5, 0.18 + t * 0.15, 7.5, far=True)
        ear(g, cx + 2.6, cy - 5.2, -0.12 - t * 0.1, 7.8)
    elif mode == "back":      # lying flat along the back (sleeping, crouching)
        ear(g, cx - 2, cy - 4.5, 1.25, 8.5, 1.8, far=True)
        ear(g, cx - 1, cy - 5.5, 1.1, 8.5, 1.8)
    elif mode == "fly":       # streaming back in a leap
        ear(g, cx - 2.5, cy - 4.5, 0.85, 8.5, far=True)
        ear(g, cx - 0.5, cy - 5.5, 0.6, 8.5)
    elif mode == "flop":      # one up, one flopped over (binky / happy)
        ear(g, cx - 2.6, cy - 5, 0.55 + t, 7.5, far=True)
        ear(g, cx + 2.6, cy - 5.2, -0.5 - t, 7.5)


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False, ear_mode="up", ear_t=0.0, chew=False):
    R, RY = 7.4, 6.6
    if not hat:
        ears(g, cx, cy, ear_mode, ear_t)
    g.ellipse(cx, cy, R, RY, lambda nx, ny: fluff(nx, ny, 0.15))
    for sx in (-1, 1):       # fluffy cheeks
        g.set(cx + sx * (R + 0.4), cy + 2, FUR[3] if sx < 0 else FUR[2])
    ex0, ex1 = cx - 3.8 + look, cx + 2.3 + look
    P.eyes(g, ex0, ex1, cy, eyes == "open")
    for bx in (ex0 - 1.5, ex0 - 0.5, ex1 + 2, ex1 + 3):
        g.set(bx, cy + 2.2, P.BLUSH)
    nx0 = cx + 0.3 + look
    g.set(nx0, cy + 2, INS[1]); g.set(nx0 + 1, cy + 2, INS[0])        # little pink nose
    if yawn:
        g.ellipse(nx0 + 0.5, cy + 4.2, 1.6, 1.5, lambda a, b: "#7a2c40" if b > -0.3 else TEETH)
        g.set(nx0, cy + 3.2, TEETH); g.set(nx0 + 1, cy + 3.2, TEETH)
    else:     # a "Y" mouth; chewing makes it wiggle
        g.set(nx0 + 0.5, cy + 3, P.LINE_DARK)
        w = 1 if chew else 0
        g.set(nx0 - 0.5 - w, cy + 3.8, P.LINE_DARK); g.set(nx0 + 1.5 + w, cy + 3.8, P.LINE_DARK)
        if chew:
            g.set(nx0, cy + 4, TEETH); g.set(nx0 + 1, cy + 4, TEETH)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy, ex0, ex1, 0.9)
    if hat:
        g.tube([(cx + 1, cy - 8), (cx + 3, cy - 13)], 1.4, lambda u, v: FUR[2])      # ears poke out of the hat
        g.tube([(cx - 2, cy - 8), (cx - 3.5, cy - 12.5)], 1.4, lambda u, v: FUR[1])
        P.hard_hat(g, cx, cy, 0.92)


# ---------------------------------------------------------------- poses
def loaf(g, cx, cy, rx, ry, lift=0.0):
    g.ellipse(cx, cy, rx, ry, lambda nx, ny: fluff(nx, ny, lift) if ny < 0.5 else P.tone(FUR[1:], nx, (ny - 0.5) * 2, 0.8))


def walk(g, t, hat, carry):
    """A hop per cycle: crouched (u=0), in the air stretched (u=0.5), landing (u near 1)."""
    u = (t / P.WALK_D) % 1.0
    air = math.sin(u * math.pi)
    y = -air * 3.2
    st = air * 1.8
    puff(g, -9 - st * 0.4, -7 + y)
    foot(g, -7 - st, 0 + y * 0.4 - air * 1.2, True, 5)
    loaf(g, -1, -7.5 + y, 8.5 + st * 0.6, 6 - st * 0.3)
    foot(g, -5 - st * 1.3, 0 + y * 0.4 - air * 1.0, False, 5.5)
    front(g, 5 + st, -5 + y, True); front(g, 6.5 + st * 1.4, -4.5 + y * 0.6, False)
    hy = -13 + y - st * 0.4
    head(g, 8.5, hy, hat=hat, ear_mode="fly" if air > 0.3 else "up", ear_t=air)
    P.collar(g, 8.5, hy + 6.6, 5)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, P.MOUTH[1] - 1 + round(y), P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw_up=False, groom=False, yawn=False, paw=False):
    paw_up = paw_up or paw
    tw = math.sin(t * math.tau) * flick * 0.3
    puff(g, -7.5 + tw, -4)
    foot(g, -3, 0, True, 6)
    g.ellipse(-2.5, -4.5, 6, 4.5, lambda nx, ny: fluff(nx, ny, 0.1))             # haunch
    loaf(g, 0.5, -7.5, 6.8, 6.5, 0.05)
    g.ellipse(2.5, -6.5, 3.4, 4.6, lambda nx, ny: P.tone(FUR, nx, ny, 0.7))      # chest
    foot(g, -1.5, 0.3, False, 6.5)
    if groom:   # both little paws up at the face, washing it
        k = 1 if flick else 0
        g.tube([(3, -6), (4, -10 - k)], 1.3, lambda u, v: FUR[2]); g.tube([(5, -6), (6, -10 + k)], 1.3, lambda u, v: FUR[3])
    elif paw_up:
        front(g, 3, -5, True)
        g.tube([(5, -6), (8, -10), (9.5, -13)], 1.3, lambda u, v: FUR[1] if v > 0.6 else FUR[3])
        g.set(10, -14, FUR[4])
    else:
        front(g, 3, -5, True); front(g, 5, -5, False)
    head(g, 1.5, -15, eyes="closed" if (blink or groom or yawn) else "open", hat=hat, yawn=yawn,
         ear_t=math.sin(t * math.tau) * flick * 0.15)
    P.collar(g, 1.5, -8.6, 5)
    if groom:
        g.set(4, -11 - (1 if flick else 0), FUR[4]); g.set(6, -11 + (1 if flick else 0), FUR[4])


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    puff(g, -10, -3.5)
    loaf(g, -1.5, -4.6 - br * 0.4, 10.5, 4.6 + br * 0.4, 0.05)
    foot(g, 3, 0.3, False, 5)
    head(g, 7.5, -6.8, eyes="closed", hat=hat, ear_mode="back")


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 1.0
    puff(g, -10 + wig, -5)
    foot(g, -8, 0, True, 6)
    loaf(g, -1 + wig * 0.3, -5, 10, 4.6)
    foot(g, -6, 0.3, False, 6)
    front(g, 7, -3, False)
    head(g, 10.5, -7.8, hat=hat, ear_mode="back")


def pounce(g, t, hat):
    puff(g, -11, -13)
    foot(g, -20, -10, True, 6); foot(g, -19, -9, False, 6.5)
    loaf(g, -2, -13, 11, 4.4)
    g.tube([(6, -12), (13, -12)], 1.3, lambda u, v: FUR[1] if v > 0.6 else FUR[3]); g.set(14, -12, FUR[4])
    head(g, 11, -16, hat=hat, look=1, ear_mode="fly", ear_t=1)


def stretch(g, t, hat):
    puff(g, -8, -11)
    foot(g, -8, 0, True, 6)
    g.ellipse(-3, -7, 6, 5, lambda nx, ny: fluff(nx, ny, 0.1))
    loaf(g, 1, -6.5, 7, 4.2)
    foot(g, -6, 0.3, False, 6.5)
    g.tube([(5, -3), (11, -1), (16, -1)], 1.3, lambda u, v: FUR[1] if v > 0.6 else FUR[3]); g.set(17, -1, FUR[4])
    head(g, 9, -6.5, eyes="closed", hat=hat, yawn=True, ear_mode="back")


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.5
    puff(g, -4 - sw, -5)
    foot(g, -4 + sw * 0.6, 0, True, 4); foot(g, 0 + sw, 0.2, False, 4.5)
    loaf(g, 0.5, -9, 6, 7.5)
    for x, far in ((-2, True), (3, False)):
        g.tube([(x, -12), (x + sw * 0.5, -7)], 1.2, lambda u, v: FUR[1] if far else FUR[3])
    head(g, 0.5, -19, hat=hat)
    P.collar(g, 0.5, -12.6, 4)


def pick(g, t, hat, carry):
    puff(g, -9, -9)
    foot(g, -7, 0, True, 5)
    loaf(g, -1.5, -7.5, 8.5, 5.6)
    foot(g, -5, 0.3, False, 5.5)
    front(g, 5, -4, True); front(g, 7, -4, False)
    head(g, 10, -8.5, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """A binky: a happy twisting leap. t=0 twisted one way, t=0.5 the other."""
    a = t < 0.25
    s = 1 if a else -1
    puff(g, -9, -9 + s * 2)
    foot(g, -9, -4 + s * 2, True, 5); foot(g, -8, -3 + s * 2.5, False, 5.5)
    g.ellipse(-1, -10, 9, 5.5, lambda nx, ny: fluff(nx + s * 0.2 * ny, ny, 0.1))
    front(g, 6, -8 - s, True); front(g, 7.5, -7.5 - s, False)
    head(g, 8.5, -16 - s, eyes="closed", hat=hat, ear_mode="flop", ear_t=0.3 if a else -0.1, look=s)


def peck(g, t, hat):
    """Nibbling something on the floor: head down, mouth chewing (t=0 / t=0.5)."""
    a = t < 0.25
    puff(g, -9, -8)
    foot(g, -6, 0, True, 6)
    g.ellipse(-3, -5.5, 6, 4.8, lambda nx, ny: fluff(nx, ny, 0.1))
    loaf(g, 0, -6.5, 7, 5)
    foot(g, -4.5, 0.3, False, 6.5)
    front(g, 5, -3, True); front(g, 7, -3, False)
    head(g, 9, -6 + (0.5 if a else 0), eyes="closed" if a else "open", hat=hat, chew=a)


def dash(g, t, hat):
    """Big fast leaps: stretched out (t=0) and gathered (t=0.5)."""
    if t < 0.25:
        puff(g, -12, -11)
        foot(g, -21, -6, True, 6); foot(g, -20, -5, False, 6.5)
        loaf(g, -2, -10, 11.5, 4.4)
        g.tube([(7, -9), (14, -6)], 1.3, lambda u, v: FUR[1] if v > 0.6 else FUR[3]); g.set(15, -6, FUR[4])
        head(g, 11, -14, hat=hat, ear_mode="fly", ear_t=1)
    else:
        puff(g, -9, -6)
        foot(g, -3, 0, True, 6); foot(g, -1, 0.3, False, 6.5)
        loaf(g, -1, -6.5, 8, 5.8)
        front(g, 2, -4, True); front(g, 4, -4, False)
        head(g, 8, -11, hat=hat, ear_mode="fly", ear_t=0.5)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
