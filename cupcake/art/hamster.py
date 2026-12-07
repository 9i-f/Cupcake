"""The hamster: a round little potato with tiny ears, a white tummy and cheeks that stuff full of seeds.
She can curl into a ball and roll. Same grid, lighting and coordinates as the cat in pets.py."""
import math

from cupcake.art import pets as P

NAME = "Hamster"
FURS = {         # shadow .. highlight
    "Golden":    ["#a0601e", "#d08a3c", "#e8a85a", "#f6c47e", "#ffdeaa"],
    "Cream":     ["#b08a62", "#dcbc94", "#f0dcbc", "#faeedc", "#fffaf2"],
    "Grey":      ["#55525e", "#77737f", "#9893a0", "#b6b2bf", "#d2cfda"],
    "Black":     ["#141118", "#221e28", "#342e3c", "#4a4354", "#625a6e"],
    "Cinnamon":  ["#7a3a20", "#a85634", "#c8744c", "#de946a", "#f0b48e"],
    "Snow":      ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
    "Lilac":     ["#7a6a96", "#9c8cb8", "#bcaed4", "#d8ccea", "#f0e8fa"],
}
BELLIES = {      # tummy and cheeks, shadow .. light; None = same as the fur
    "White":     ["#c8c4d4", "#ebe9f2", "#ffffff"],
    "Cream":     ["#e0c4a0", "#f5e2c8", "#fff6e8"],
    "Same":      None,
}
DEFAULTS = {"hamfur": "Golden", "belly": "White"}
ROWS = (("hamfur", "Fur", FURS, lambda v: v[2]),
        ("belly", "Tummy", BELLIES, lambda v: v[1] if v else None),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Bow tie", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 1 - 9, 7, 18)

FUR = FURS["Golden"]
BEL = BELLIES["White"]
FEET = ("#e0708e", "#ffb0c4")


def set_style(st):
    global FUR, BEL
    FUR = FURS.get(st.get("hamfur"), FURS["Golden"])
    b = BELLIES.get(st.get("belly")) if st.get("belly") in BELLIES else BELLIES["White"]
    BEL = b if b else FUR[2:]
    return P.outline_for(FUR[0], st.get("hamfur") == "Black")


def summary(st):
    return [st["hamfur"] + " fur", "" if st["belly"] == "Same" else st["belly"].lower() + " tummy",
            st["eyes"].lower() + " eyes", "" if st["collar"] == "None" else st["collar"].lower() + " bow tie"]


# ---------------------------------------------------------------- parts
def potato(g, cx, cy, rx, ry, belly=0.35, lift=0.0):
    """The round body with a light tummy on the lower front."""
    def f(nx, ny):
        if ny > belly and nx > -0.55:
            return P.tone(BEL, nx, (ny - belly) / (1 - belly), 0.9)
        return P.tone(FUR, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def feet(g, x, far=False, lift=0.0):
    c = FEET[0] if far else FEET[1]
    g.set(x, -1 - lift, c); g.set(x + 1, -1 - lift, c)


def hand(g, x, y):
    g.set(x, y, FEET[1]); g.set(x + 1, y, FEET[0])


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False, stuffed=0.0):
    R, RY = 7.0, 6.0
    for sx, c in ((-1, FUR[2]), (1, FUR[1])):          # little round ears
        g.ellipse(cx + sx * 4.6, cy - 4.8, 2.1, 2.0, lambda nx, ny, c=c: c if (nx * nx + ny * ny) > 0.35 else P.PINK)
    def f(nx, ny):
        # tummy colour around the mouth and down the cheeks
        if ny > 0.15 and abs(nx - look / R) < 0.55:
            return P.tone(BEL, nx, ny, 0.9)
        return P.tone(FUR, nx, ny, 0.15)
    g.ellipse(cx, cy, R, RY, f)
    if stuffed:     # cheek pouches full of seeds
        for sx in (-1, 1):
            g.ellipse(cx + sx * (5.2 + stuffed), cy + 2.2, 2.6 + stuffed, 2.4 + stuffed * 0.5,
                      lambda nx, ny: P.tone(BEL, nx, ny, 0.8))
    ex0, ex1 = cx - 3.8 + look, cx + 2.3 + look
    P.eyes(g, ex0, ex1, cy - 0.5, eyes == "open", 4)
    for bx in (ex0 - 1.5, ex0 - 0.5, ex1 + 2, ex1 + 3):
        g.set(bx, cy + 1.6, P.BLUSH)
    nx0 = cx + 0.3 + look
    g.set(nx0, cy + 1.6, P.PINK); g.set(nx0 + 1, cy + 1.6, P.PINK_D)
    if yawn:
        g.ellipse(nx0 + 0.5, cy + 3.6, 1.4, 1.3, lambda a, b: "#7a2c40" if b > -0.3 else "#ffffff")
    else:
        g.set(nx0 - 0.8, cy + 2.6, P.LINE_DARK); g.set(nx0 + 0.5, cy + 3, P.LINE_DARK); g.set(nx0 + 1.8, cy + 2.6, P.LINE_DARK)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy + 0.8, ex0, ex1, 0.85)
    if hat:
        P.hard_hat(g, cx, cy + 0.6, 0.88)


def ball(g, cx, cy, r, a, eyes="closed"):
    """Curled up into a ball; a is the roll angle (where her tummy and face are)."""
    ea = a - 1.25        # her ears, just behind the face
    for k, c in ((-0.45, FUR[2]), (0.45, FUR[1])):
        g.ellipse(cx + math.cos(ea + k) * r * 1.08, cy + math.sin(ea + k) * r * 1.08, 1.8, 1.7,
                  lambda nx, ny, c=c: c if (nx * nx + ny * ny) > 0.35 else P.PINK)
    def f(nx, ny):
        d = nx * math.cos(a) + ny * math.sin(a)
        if d > 0.35:
            return P.tone(BEL, nx, ny, 0.9)
        return P.tone(FUR, nx, ny, 0.1)
    g.ellipse(cx, cy, r, r * 0.95, f)
    # a stripe on the back so the roll reads
    for k in range(-3, 4):
        bx = cx - math.cos(a) * r * 0.55 + math.sin(a) * k * 0.9
        by = cy - math.sin(a) * r * 0.55 - math.cos(a) * k * 0.9
        g.set(bx, by, FUR[1])
    fx, fy = cx + math.cos(a) * r * 0.5, cy + math.sin(a) * r * 0.5
    if math.cos(a) > -0.2:      # the face is on the visible side
        P.eyes(g, fx - 2.5, fx + 1.5, fy, eyes == "open", 3)
        g.set(fx, fy + 1.5, P.PINK)


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    ph = (t / P.WALK_D) * math.tau
    bob = abs(math.sin(ph * 2)) * 0.7
    for x, off in ((-5, math.pi), (3, 0)):
        feet(g, x + math.sin(ph + off) * 1.2, True, max(0.0, math.cos(ph + off)) * 0.8)
    g.set(-10, -4 - bob, FEET[0])     # tiny tail
    potato(g, -1.5, -5.6 - bob, 8.6, 5.2, belly=0.4)
    for x, off in ((-3, 0), (5, math.pi)):
        feet(g, x + math.sin(ph + off) * 1.2, False, max(0.0, math.cos(ph + off)) * 0.8)
    hy = -10.5 - bob
    head(g, 7, hy, hat=hat)
    P.bowtie(g, 7, hy + 6.2)
    if carry:      # carries it over her head
        P.paper(g, P.MOUTH[0] - 4, P.MOUTH[1] - 7 - round(bob), P.DOC_COLORS.get(carry, "#adb5bd"))
        hand(g, 8, hy - 4); hand(g, 12, hy - 4)


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    wob = math.sin(t * math.tau) * flick * 0.25
    feet(g, -3, True); feet(g, 3, False)
    potato(g, 0, -6.2, 6.8, 6.0, belly=-0.2)
    g.set(-7, -1.5, FEET[0])
    if groom:    # washing her face with both little hands
        k = 1 if flick else 0
        hand(g, -1, -12 - k); hand(g, 3, -12 + k)
    elif paw:
        hand(g, -1, -8); g.tube([(3, -9), (6, -13)], 1.0, lambda u, v: FUR[3]); hand(g, 6, -14)
    else:
        hand(g, -1, -8); hand(g, 2, -8)
    head(g, 1 + wob, -14, eyes="closed" if (blink or groom or yawn) else "open", hat=hat, yawn=yawn)
    P.bowtie(g, 1, -7.6)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    ball(g, 0, -5.4 - br * 0.3, 6.4 + br * 0.3, 0.9)
    if hat:
        P.hard_hat(g, 2, -8, 0.8)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 0.8
    feet(g, -5, True); feet(g, 3, True)
    potato(g, -1 + wig * 0.3, -4.2, 9, 4.0, belly=0.45)
    feet(g, -3, False); feet(g, 5, False)
    head(g, 8, -6.5, hat=hat)


def pounce(g, t, hat):
    g.set(-11, -10, FEET[0]); g.set(-12, -10, FEET[0])
    potato(g, -1, -10, 9.5, 4.2, belly=0.45)
    hand(g, 8, -9); hand(g, 9, -10)
    head(g, 9, -13, hat=hat, look=1)


def stretch(g, t, hat):
    feet(g, -5, True); feet(g, -3, False)
    potato(g, -1.5, -5.6, 7.8, 4.6, belly=0.4)
    g.tube([(4, -3), (10, -1)], 1.0, lambda u, v: FUR[3]); hand(g, 11, -1)
    head(g, 7, -7, eyes="closed", hat=hat, yawn=True)


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.2
    feet(g, -2 + sw, True); feet(g, 2 + sw, False)
    potato(g, 0.5, -7, 5.6, 6.2, belly=-0.3)
    hand(g, -3 + sw * 0.5, -6); hand(g, 3 + sw * 0.5, -6)
    head(g, 0.5, -16, hat=hat)
    P.bowtie(g, 0.5, -10)


def pick(g, t, hat, carry):
    feet(g, -5, True); feet(g, 3, True)
    potato(g, -1.5, -5.4, 8.4, 5.0, belly=0.4)
    feet(g, -3, False); feet(g, 5, False)
    head(g, 8.5, -7.5, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Standing up tall on her back feet, sniffing the air (nose up at t=0)."""
    a = t < 0.25
    feet(g, -2, True); feet(g, 2, False)
    potato(g, 0, -7.2, 5.8, 7.0, belly=-0.25)
    hand(g, 0, -11); hand(g, 3, -11)
    head(g, 1, -17.5 - (0.6 if a else 0), eyes="closed" if a else "open", hat=hat, look=1 if a else 0)
    P.bowtie(g, 1, -11.5)


def peck(g, t, hat):
    """Stuffing her cheeks: hands at her mouth, cheeks puffing out (t=0) / chewing (t=0.5)."""
    a = t < 0.25
    feet(g, -3, True); feet(g, 3, False)
    potato(g, 0, -6.2, 6.8, 6.0, belly=-0.2)
    hand(g, 0, -10); hand(g, 2, -10)
    head(g, 1, -14, eyes="closed" if a else "open", hat=hat, stuffed=1.4 if a else 1.0)


def dash(g, t, hat):
    """Rolling along curled up in a ball (two angles of the roll)."""
    ball(g, 0, -6.2, 6.2, 0.4 if t < 0.25 else 0.4 + math.pi, "open")
    if hat:
        P.hard_hat(g, 1, -9, 0.8)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
