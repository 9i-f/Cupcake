"""The puppy: floppy ears, a soft muzzle with a black nose and a short tail that never stops wagging.
Same grid, lighting and coordinates as the cat in pets.py (local (0, 0) between the feet, facing right)."""
import math

from cupcake.art import pets as P

NAME = "Dog"
COATS = {        # shadow .. highlight
    "Golden":    ["#9a5a1c", "#cc8a3a", "#e6ab5c", "#f4c884", "#fde2b4"],
    "Cream":     ["#b08a62", "#dcbc94", "#f0dcbc", "#faeedc", "#fffaf2"],
    "Chocolate": ["#43261a", "#683c28", "#8a5438", "#a8704e", "#c48e6c"],
    "Black":     ["#141118", "#221e28", "#342e3c", "#4a4354", "#625a6e"],
    "Snow":      ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
    "Grey":      ["#55525e", "#77737f", "#9893a0", "#b6b2bf", "#d2cfda"],
    "Red":       ["#7e2e16", "#a84a26", "#c86638", "#e08852", "#f2ac7a"],
}
EARS = {         # ears and the patch on the back, dark .. light; None = same as the coat
    "Brown":     ["#4a2a18", "#6e4026", "#90583a", "#ad7552"],
    "Black":     ["#141118", "#221e28", "#342e3c", "#4a4354"],
    "Cream":     ["#c9a080", "#e6c4a2", "#f5dcc0", "#fff0dc"],
    "Ginger":    ["#8c3f14", "#c2621f", "#e5803a", "#f4a05c"],
    "Grey":      ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa"],
    "Same":      None,
}
DEFAULTS = {"coat": "Golden", "ears": "Brown"}
ROWS = (("coat", "Coat", COATS, lambda v: v[2]),
        ("ears", "Ears", EARS, lambda v: v[2] if v else None),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Collar", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 1 - 10, 2, 21)

COAT = COATS["Golden"]
EAR = EARS["Brown"]
MUZ = ["#e8c8a0", "#fff0d8", "#fffaf0"]
NOSE = "#2a1b1f"
TONGUE, TONGUE_D = "#ff7f9e", "#d9547a"


def set_style(st):
    global COAT, EAR, MUZ
    COAT = COATS.get(st.get("coat"), COATS["Golden"])
    e = EARS.get(st.get("ears"), EARS["Brown"]) if st.get("ears") in EARS else EARS["Brown"]
    EAR = e if e else COAT[:4]
    MUZ = [P._mix(COAT[3], "#ffffff", 0.35), P._mix(COAT[4], "#ffffff", 0.55), P._mix(COAT[4], "#ffffff", 0.8)]
    if st.get("coat") == "Black":
        MUZ = ["#9a663e", "#c48c5a", "#e0ac78"]     # black and tan
    return P.outline_for(COAT[0], st.get("coat") == "Black")


def summary(st):
    return [st["coat"] + " coat", "" if st["ears"] == "Same" else st["ears"].lower() + " ears",
            st["eyes"].lower() + " eyes", "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar"]


# ---------------------------------------------------------------- parts
def leg(g, x0, y0, x1, y1, far=False):
    R = [COAT[0], COAT[1], COAT[1]] if far else [COAT[1], COAT[2], COAT[3]]
    g.tube([(x0, y0), (x1, y1 - 1)], lambda u: 1.7 - 0.3 * u, lambda u, v: R[0] if v > 0.6 else (R[2] if u < 0.35 else R[1]))
    paw = COAT[1] if far else MUZ[1]
    for dx in (-1, 0, 1):
        g.set(x1 + dx, y1 - 1, paw)


def tail(g, x, y, wag=0.0, up=1.0):
    """A short tail curling up and back from (x, y); wag swings the tip."""
    pts = [(x, y), (x - 3, y - 2.5 * up), (x - 4.5 + wag * 0.5, y - 5.5 * up), (x - 3.5 + wag, y - 8 * up)]
    g.tube(pts, lambda u: 1.7 - 0.7 * u,
           lambda u, v: MUZ[1] if u > 0.82 else (COAT[1] if v > 0.6 else COAT[3] if u < 0.4 else COAT[2]))


def body(g, cx, cy, rx, ry, belly=0.45, lift=0.0, patch=True):
    def f(nx, ny):
        if ny > belly:
            return P.tone(MUZ, nx, (ny - belly) / (1 - belly), 0.6)
        if patch and EAR is not COAT[:4] and -0.7 < nx < 0.2 and ny < -0.05 - 0.25 * abs(nx + 0.25):
            return P.tone(EAR, nx, ny, lift)
        return P.tone(COAT, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def ears(g, cx, cy, perk=0.0):
    """Floppy ears hanging at both sides of the head; perk lifts them a little (barking, happy)."""
    up = perk * 2.5
    g.poly([(cx - 5, cy - 6.5), (cx - 9.6, cy - 4.5 - up), (cx - 10.6, cy + 1.5 - up), (cx - 9, cy + 4 - up),
            (cx - 6.6, cy + 2 - up), (cx - 5.2, cy - 2)],
           lambda x, y: EAR[3] if x < cx - 9 and y < cy - 1 else EAR[2] if y < cy + 1 else EAR[1])
    g.poly([(cx + 5.2, cy - 2), (cx + 6.6, cy + 2 - up), (cx + 9, cy + 4 - up), (cx + 10.6, cy + 1.5 - up),
            (cx + 9.6, cy - 4.5 - up), (cx + 5, cy - 6.5)],
           lambda x, y: EAR[2] if y < cy - 1 else EAR[1] if y < cy + 2 else EAR[0])


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False, perk=0.0):
    R, RY = 8.0, 7.0
    g.ellipse(cx, cy, R, RY, lambda nx, ny: P.tone(COAT, nx, ny, 0.15))
    # a lighter blaze down the forehead
    for y in range(int(cy - 6), int(cy - 1)):
        g.set(cx + look, y, MUZ[1] if y < cy - 3 else MUZ[0])
    ears(g, cx, cy, perk)
    ex0, ex1 = cx - 4 + look, cx + 2.5 + look
    P.eyes(g, ex0, ex1, cy, eyes == "open")
    for bx in (ex0 - 1.5, ex0 - 0.5, ex1 + 2, ex1 + 3):
        g.set(bx, cy + 2.5, P.BLUSH)
    # muzzle, nose and mouth
    mx = cx + 0.5 + look
    g.ellipse(mx, cy + 3.6, 3.6, 2.5, lambda a, b: MUZ[2] if b < -0.3 and a < 0.2 else MUZ[1] if b < 0.5 else MUZ[0])
    for dx in (-1, 0, 1):
        g.set(mx + dx, cy + 2.2, NOSE)
    g.set(mx, cy + 3.2, NOSE); g.set(mx - 1, cy + 1.6, "#6a5a70")
    if yawn:     # open mouth, tongue out
        g.ellipse(mx, cy + 5.2, 1.9, 1.5, lambda a, b: "#7a2c40" if b < 0.1 else TONGUE)
        g.set(mx, cy + 6.6, TONGUE); g.set(mx + 1, cy + 6.6, TONGUE_D); g.set(mx, cy + 7.4, TONGUE_D)
    else:
        g.set(mx - 1.5, cy + 4.2, P.LINE_DARK); g.set(mx - 0.5, cy + 4.6, P.LINE_DARK)
        g.set(mx + 0.5, cy + 4.6, P.LINE_DARK); g.set(mx + 1.5, cy + 4.2, P.LINE_DARK)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy, ex0, ex1)
    if hat:
        P.hard_hat(g, cx, cy + 0.6)


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    ph = (t / P.WALK_D) * math.tau
    bob = max(0.0, math.sin(ph * 2)) * 0.8
    def step(off):
        return math.sin(ph + off) * 2.4, max(0.0, math.cos(ph + off)) * 1.4
    legs = [(-7, math.pi, True), (5, 0, True), (-5, 0, False), (7, math.pi, False)]
    for x, off, far in legs:
        if far:
            dx, lift = step(off); leg(g, x, -7 - bob, x + dx, -lift, True)
    tail(g, -9, -11 - bob, math.sin(ph * 2) * 2.2)
    body(g, -1.5, -9.5 - bob, 9.5, 5.6)
    for x, off, far in legs:
        if not far:
            dx, lift = step(off); leg(g, x, -7 - bob, x + dx, -lift, False)
    hy = -16.5 - bob * 1.2 + math.sin(ph * 2 + 0.6) * 0.4
    head(g, 9.5, hy, hat=hat)
    P.collar(g, 9.5, hy + 7.4)
    if carry:
        P.paper(g, P.MOUTH[0] - 2, P.MOUTH[1] - 1 - round(bob), P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    wag = math.sin(t * math.tau) * (flick + 1.5)
    tail(g, -6, -3, wag, 0.9)
    g.ellipse(-4, -5.5, 6.5, 5.5, lambda nx, ny: P.tone(COAT, nx, ny, 0.1))            # haunch
    body(g, 0, -9, 7, 7.5, belly=2, patch=False)
    g.ellipse(2.5, -8.5, 3.6, 6.0, lambda nx, ny: P.tone(MUZ, nx, ny, 0.4))            # chest
    leg(g, 2, -7, 2, 0, True)
    if paw:
        g.tube([(5, -9), (8, -13), (10, -16)], 1.5, lambda u, v: COAT[1] if v > 0.6 else COAT[3])
        g.set(10, -17, MUZ[2]); g.set(11, -16, MUZ[1])
    elif groom:   # scratching behind the ear with a back leg
        g.tube([(-5, -6), (-8, -12), (-7, -17)], 1.6, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
        g.set(-7 + (1 if flick else 0), -18, MUZ[1])
        leg(g, 5, -7, 5, 0, False)
    else:
        leg(g, 5, -7, 5, 0, False)
    head(g, 1.5, -20, eyes="closed" if (blink or groom or yawn) else "open", hat=hat, yawn=yawn, look=-1 if groom else 0)
    P.collar(g, 1.5, -12.6)


def sleep(g, t, hat):
    br = (math.sin(t * math.tau) + 1) * 0.5
    tail(g, -12, -3, 0, 0.35)
    body(g, -1.5, -5 - br * 0.5, 13, 5 + br * 0.5, belly=2, lift=0.05)
    for dx in (8, 9, 10):
        g.set(dx, -0.5, MUZ[1])
    head(g, 10, -7.5, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 2.0
    tail(g, -10, -8, wig, 1.0)
    leg(g, -8, -7, -9, 0, True)
    body(g, -1, -6.5, 11, 4.4, belly=0.55)
    leg(g, -5, -6, -6, 0, False)
    g.tube([(7, -3), (12, -1)], 1.4, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
    g.set(13, -1, MUZ[2]); g.set(12, -0.5, MUZ[1])
    head(g, 12, -9, hat=hat)


def pounce(g, t, hat):
    tail(g, -11, -14, -2, 0.7)
    g.tube([(-8, -12), (-14, -9), (-20, -7)], lambda u: 1.8 - 0.6 * u, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
    g.set(-21, -7, MUZ[1])
    body(g, -1, -14, 12, 4.2, belly=0.5)
    g.tube([(7, -13), (14, -12), (20, -13)], lambda u: 1.6 - 0.4 * u, lambda u, v: COAT[1] if v > 0.6 else COAT[3])
    g.set(21, -13, MUZ[2]); g.set(21, -12, MUZ[1])
    head(g, 12, -18, hat=hat, look=1, yawn=True, perk=1)


def stretch(g, t, hat):
    tail(g, -9, -14, 1.5, 1.0)
    leg(g, -7, -11, -8, 0, True)
    g.tube([(4, -4), (10, -1.5), (15, -1)], 1.4, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
    body(g, -2.5, -10.5, 8, 4.4, belly=0.5)
    leg(g, -5, -11, -5, 0, False)
    g.tube([(5, -4), (12, -1), (17, -1)], 1.4, lambda u, v: COAT[1] if v > 0.6 else COAT[3])
    g.set(18, -1, MUZ[2]); g.set(17, -0.5, MUZ[1])
    head(g, 9, -7, eyes="closed", hat=hat, yawn=True)


def hang(g, t, hat):
    sw = math.sin(t * math.tau) * 1.5
    tail(g, -2, -7, sw * 2, -0.6)
    for x, far in ((-3, True), (3, True), (-1.5, False), (4.5, False)):
        leg(g, x, -10, x + sw * (0.6 if far else 1), -1, far)
    body(g, 0.5, -12, 6, 7, belly=0.3)
    head(g, 0.5, -23, hat=hat)
    P.collar(g, 0.5, -16, 4)


def pick(g, t, hat, carry):
    tail(g, -9, -11, 1.5, 1.0)
    leg(g, -7, -7, -7, 0, True); leg(g, 5, -7, 6, 0, True)
    body(g, -1.5, -9.5, 9.5, 5.4)
    leg(g, -5, -7, -5, 0, False); leg(g, 7, -7, 8, 0, False)
    head(g, 11, -10, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Barking: sitting up tall, ears perked, mouth open (t=0) / closed (t=0.5)."""
    loud = t < 0.25
    tail(g, -6, -3, 2.5 if loud else -1.5, 1.0)
    g.ellipse(-4, -5.5, 6.5, 5.5, lambda nx, ny: P.tone(COAT, nx, ny, 0.1))
    body(g, 0, -9.5, 7, 7.8, belly=2, patch=False)
    g.ellipse(2.5, -9, 3.6, 6.2, lambda nx, ny: P.tone(MUZ, nx, ny, 0.4))
    leg(g, 2, -7, 2, 0, True); leg(g, 5, -7, 5, 0, False)
    head(g, 2, -21 - (0.6 if loud else 0), hat=hat, yawn=loud, perk=1 if loud else 0.4)
    P.collar(g, 2, -13.2)


def peck(g, t, hat):
    """Digging: nose down, bottom up, front paws scraping (t=0 / t=0.5)."""
    a = t < 0.25
    tail(g, -9, -14, 2 if a else -2, 1.0)
    leg(g, -7, -11, -8, 0, True)
    body(g, -2.5, -10, 8, 4.6, belly=0.5)
    leg(g, -5, -11, -5, 0, False)
    g.tube([(4, -6), (8 + (2 if a else 0), -2), (10 + (3 if a else 0), -1)], 1.4, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
    g.tube([(5, -6), (10 - (1 if a else -2), -1)], 1.4, lambda u, v: COAT[1] if v > 0.6 else COAT[3])
    head(g, 9.5, -6.5, eyes="closed" if a else "open", hat=hat)


def dash(g, t, hat):
    """Running flat out: stretched (t=0) and bunched up (t=0.5)."""
    if t < 0.25:
        tail(g, -12, -11, -2, 0.6)
        g.tube([(-8, -9), (-14, -6), (-18, -3)], 1.6, lambda u, v: COAT[1] if v > 0.6 else COAT[2])
        body(g, -1, -10, 11.5, 4.6, belly=0.5)
        g.tube([(6, -9), (12, -6), (16, -4)], 1.5, lambda u, v: COAT[1] if v > 0.6 else COAT[3])
        g.set(17, -4, MUZ[2]); g.set(-19, -3, MUZ[1])
        head(g, 12, -15, hat=hat, yawn=True, perk=0.8)
    else:
        tail(g, -9, -12, 2, 0.9)
        leg(g, -5, -8, 1, -1, True); leg(g, 4, -8, -2, -1, True)
        body(g, -1, -10.5, 9, 5.6, belly=0.5)
        leg(g, -3, -8, 3, 0, False); leg(g, 6, -8, 0, 0, False)
        head(g, 10, -16, hat=hat, yawn=True, perk=0.8)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
