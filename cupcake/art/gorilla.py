"""The gorilla: a chunky, gentle silverback with broad shoulders, long arms she walks on her knuckles with,
a grey face with a little brow and a wide nose, and a silver saddle on her back. She beats her chest, roars
and munches leaves. Same grid, lighting and coordinates as the cat in pets.py."""
import math

from cupcake.art import pets as P

NAME = "Gorilla"
FURS = {         # shadow .. highlight
    "Charcoal":  ["#1e1b24", "#2e2a36", "#433d4d", "#5a5266", "#736a80"],
    "Black":     ["#121016", "#1c1a22", "#2a2732", "#3a3644", "#4e4958"],
    "Brown":     ["#2e1e16", "#463024", "#5e4434", "#785a48", "#94735e"],
    "Grey":      ["#3f3c48", "#5e5a69", "#7e7a8b", "#9d99aa", "#bcb8c8"],
    "Snow":      ["#a7a2b4", "#d4d0de", "#ecebf2", "#f8f7fb", "#ffffff"],
    "Lavender":  ["#5a4a7a", "#7a68a0", "#9a88c0", "#b8a8da", "#d6caf0"],
    "Mint":      ["#3e7a6a", "#5a9e8c", "#7cbeac", "#a0d8c8", "#c8eee2"],
}
FACES = {        # face, ears, chest, hands and feet: shadow .. light
    "Slate":     ["#6c6678", "#8c8698", "#aaa4b6", "#c8c2d2"],
    "Ash":       ["#8a8496", "#aaa4b4", "#c8c2d0", "#e4dfea"],
    "Brown":     ["#6a4e40", "#86685a", "#a28474", "#bea290"],
    "Pink":      ["#c88a98", "#e2a8b6", "#f4c6d0", "#ffe2e8"],
}
BACKS = {        # the silver saddle on her back; None = the same fur all over
    "Silver":    ["#8e8a9a", "#b4b0c0", "#d6d2e0", "#efedf5"],
    "Gold":      ["#a8781e", "#d6a03a", "#f0c464", "#fde29a"],
    "Pink":      ["#c46a8a", "#e890ad", "#f7b4c9", "#ffd3e0"],
    "None":      None,
}
DEFAULTS = {"gorfur": "Charcoal", "gorface": "Slate", "gorback": "Silver"}
ROWS = (("gorfur", "Fur", FURS, lambda v: v[2]),
        ("gorface", "Face", FACES, lambda v: v[1]),
        ("gorback", "Back", BACKS, lambda v: v[2] if v else None),
        ("eyes", "Eyes", P.EYES, lambda v: v[1]),
        ("collar", "Collar", P.COLLARS, lambda v: v[0] if v else None))
FACE = (P.OX + 1 - 11, 2, 22)

FUR = FURS["Charcoal"]
SKIN = FACES["Slate"]
BACK = BACKS["Silver"]


def set_style(st):
    global FUR, SKIN, BACK
    FUR = FURS.get(st.get("gorfur"), FURS["Charcoal"])
    SKIN = FACES.get(st.get("gorface"), FACES["Slate"])
    BACK = BACKS.get(st.get("gorback"), BACKS["Silver"]) if st.get("gorback") != "None" else None
    return P.outline_for(FUR[0], st.get("gorfur") in ("Black", "Charcoal", "Brown"))


def summary(st):
    back = "" if st["gorback"] == "None" else st["gorback"].lower() + " back"
    return [b for b in (st["gorfur"] + " fur", st["gorface"].lower() + " face", back, st["eyes"].lower() + " eyes",
                        "no collar" if st["collar"] == "None" else st["collar"].lower() + " collar") if b]


# ---------------------------------------------------------------- parts
def arm(g, pts, far=False, r=2.3):
    """A long, thick arm ending in a fist (knuckles down when she walks)."""
    R = [FUR[0], FUR[1], FUR[2]] if far else [FUR[1], FUR[2], FUR[3]]
    g.tube(pts, lambda u: r - 0.5 * u, lambda u, v: R[0] if v > 0.7 else (R[2] if v < 0.35 else R[1]))
    x, y = pts[-1]
    g.ellipse(x, y, 1.9, 1.5, lambda nx, ny: (SKIN[0] if far else SKIN[1]) if ny > 0.1 else (FUR[0] if far else FUR[1]))


def leg(g, pts, far=False):
    """A short, sturdy leg with a wide foot."""
    R = [FUR[0], FUR[1]] if far else [FUR[1], FUR[2]]
    g.tube(pts, 2.0, lambda u, v: R[0] if v > 0.6 else R[1])
    x, y = pts[-1]
    g.ellipse(x + 0.6, y, 2.0, 1.1, SKIN[0] if far else SKIN[1])


def body(g, cx, cy, rx, ry, chest=0.0, lift=0.0, saddle=(-0.45, -0.35), at=(0.42, 0.05)):
    """A big round body: grey chest at the front, the silver saddle on the back."""
    sx, sy = saddle
    def f(nx, ny):
        if chest > 0:
            u, v = (nx - at[0]) / 0.5, (ny - at[1]) / 0.62
            if u * u + v * v < chest:
                return P.tone(SKIN, nx, ny, 0.6)
        if BACK:
            u, v = (nx - sx) / 0.55, (ny - sy) / 0.42
            if u * u + v * v < 1:
                return P.tone(BACK, nx, ny, lift)
        return P.tone(FUR, nx, ny, lift)
    g.ellipse(cx, cy, rx, ry, f)


def head(g, cx, cy, eyes="open", hat=False, look=0, yawn=False, roar=False):
    R, RY = 7.8, 6.9
    for sx, c in ((-1, SKIN[2]), (1, SKIN[1])):         # small round ears at the sides
        g.ellipse(cx + sx * 7.9, cy + 0.2, 1.9, 2.1, lambda nx, ny, c=c: c if nx * nx + ny * ny < 0.35 else FUR[2])
    def f(nx, ny):
        x = nx - look / R
        # a wide face: two lobes round the eyes and a big soft muzzle
        eye_l = ((x + 0.33) / 0.33) ** 2 + ((ny - 0.04) / 0.34) ** 2 < 1
        eye_r = ((x - 0.33) / 0.33) ** 2 + ((ny - 0.04) / 0.34) ** 2 < 1
        muzzle = (x / 0.6) ** 2 + ((ny - 0.52) / 0.4) ** 2 < 1
        if eye_l or eye_r or muzzle:
            return P.tone(SKIN, nx, ny, 0.9)
        return P.tone(FUR, nx, ny, 0.25)
    g.ellipse(cx, cy, R, RY, f)
    # the crest: a soft little bump on top of the head
    for dx, dy, c in ((-1, -0.6, FUR[3]), (0, -0.9, FUR[4]), (1, -0.9, FUR[3]), (2, -0.6, FUR[3])):
        g.set(cx + dx + look, cy - RY + dy, c)
    ex0, ex1 = cx - 3.8 + look, cx + 2.2 + look
    for ex in (ex0, ex1):                                          # a heavy, kind brow over each eye
        for dx in (-1, 0, 1, 2):
            g.set(ex + dx, cy - 3.2, SKIN[0])
    g.set(ex0 + 3, cy - 2.6, SKIN[0]); g.set(ex1 - 1, cy - 2.6, SKIN[0])
    P.eyes(g, ex0, ex1, cy - 0.3, eyes == "open")
    for bx in (ex0 - 1.4, ex1 + 2.8):
        g.set(bx, cy + 1.8, P.BLUSH)
    mx = cx + 0.2 + look
    for dx in (-1, 0, 1, 2):                                       # a wide flat nose
        g.set(mx + dx, cy + 1.4, SKIN[1])
    g.set(mx - 1, cy + 2.2, SKIN[0]); g.set(mx + 2, cy + 2.2, SKIN[0])
    if roar:      # a big open "ROAR!"
        g.ellipse(mx + 0.5, cy + 4.4, 2.4, 1.6, lambda a, b: "#7a2c40" if a * a + b * b < 0.45 else P.LINE_DARK)
        g.set(mx - 0.6, cy + 3.3, "#ffffff"); g.set(mx + 1.6, cy + 3.3, "#ffffff")
    elif yawn:    # a round "hoo!" mouth
        g.ellipse(mx + 0.5, cy + 4.2, 1.4, 1.3, lambda a, b: "#7a2c40" if a * a + b * b < 0.5 else P.LINE_DARK)
    else:         # a small gentle smile
        my = math.floor(cy) + 4
        g.set(mx - 1, my, P.LINE_DARK); g.set(mx + 2, my, P.LINE_DARK)
        g.set(mx, my + 1, P.LINE_DARK); g.set(mx + 1, my + 1, P.LINE_DARK)
    if not hat and P.ACCESSORY != "None":
        P.accessory(g, cx, cy, ex0, ex1)
    if hat:
        P.hard_hat(g, cx, cy + 0.2)


# ---------------------------------------------------------------- poses
def walk(g, t, hat, carry):
    """Knuckle-walking: a big hump of shoulders, long arms in front, short legs behind."""
    ph = (t / P.WALK_D) * math.tau
    bob = max(0.0, math.sin(ph * 2)) * 0.7
    def step(off):
        return math.sin(ph + off) * 2.4, max(0.0, math.cos(ph + off)) * 1.3
    dx, lf = step(math.pi); leg(g, [(-8, -7 - bob), (-8 + dx, -1.2 - lf)], True)
    dx, lf = step(0); arm(g, [(4, -13 - bob), (8 + dx, -6), (8.5 + dx, -1.6 - lf)], True)
    body(g, -6, -9 - bob, 6.4, 5.6, lift=0.05, saddle=(-0.1, -0.5))           # hips
    body(g, 1, -12.5 - bob, 8.2, 7.2, chest=0.0, saddle=(-0.7, -0.3))        # shoulders
    dx, lf = step(0); leg(g, [(-6, -7 - bob), (-6 + dx, -1.2 - lf)])
    dx, lf = step(math.pi); arm(g, [(5, -12 - bob), (9 + dx, -6), (10 + dx, -1.6 - lf)])
    hy = -14.5 - bob + math.sin(ph * 2 + 0.6) * 0.3
    head(g, 11, hy, hat=hat)
    P.collar(g, 11, hy + 6.6)
    if carry:      # carried in her mouth like the others
        P.paper(g, P.MOUTH[0], P.MOUTH[1] + 1 - round(bob), P.DOC_COLORS.get(carry, "#adb5bd"))


def sit(g, t, hat, blink=False, flick=0.0, paw=False, groom=False, yawn=False):
    leg(g, [(-3, -4), (0, -1.2)], True)
    body(g, 0, -9, 7.8, 7.8, chest=1.0, saddle=(-0.85, -0.3))
    leg(g, [(2, -4), (5, -1.2)])
    if yawn:      # beating her chest: fists on her chest, mouth open
        arm(g, [(-5, -14), (-6, -11), (-2.5, -11.5)], True, 2.1)
        arm(g, [(5, -14), (7, -10), (3, -9.5)], False, 2.1)
    elif groom:   # picking at her fur, deep in thought
        arm(g, [(-5, -13), (-7, -8), (-3, -6)], True, 2.1)
        arm(g, [(5, -13), (6, -9), (3 + (1 if flick else 0), -7)], False, 2.1)
    elif paw:     # a big wave
        arm(g, [(-6, -13), (-9.5, -7), (-9, -1.6)], True, 2.1)
        arm(g, [(5, -14), (10, -18), (11, -23)], False, 2.1)
    else:         # long arms resting on her knuckles
        arm(g, [(-6, -13), (-9.5, -7), (-9, -1.6)], True, 2.1)
        arm(g, [(6, -13), (9.5, -7), (9.5, -1.6)], False, 2.1)
    head(g, 1, -19.5, eyes="closed" if (blink or groom) else "open", hat=hat, yawn=yawn,
         look=-1 if groom else 0)
    P.collar(g, 1, -13.2, 6)


def sleep(g, t, hat):
    """Flopped on her back, tummy up, one arm behind her head."""
    br = (math.sin(t * math.tau) + 1) * 0.5
    leg(g, [(-8, -6), (-11, -10), (-14, -8)], True)                    # one knee up
    body(g, -1, -5.5 - br * 0.4, 11, 5.4 + br * 0.4, chest=1.0, lift=0.1, saddle=(-0.3, 0.9), at=(0.0, -0.55))
    leg(g, [(-8, -4), (-13, -1.4)])
    arm(g, [(4, -7), (0, -10), (-3, -8.5)], False, 1.9)                  # a hand on her tummy
    head(g, 9.5, -7, eyes="closed", hat=hat)


def crouch(g, t, hat):
    wig = math.sin(t * math.tau * 2) * 0.8
    leg(g, [(-8, -6), (-9, -1.2)], True)
    body(g, -2 + wig * 0.3, -7.5, 9.5, 5.2, saddle=(-0.5, -0.5))
    leg(g, [(-6, -6), (-7, -1.2)])
    arm(g, [(5, -9), (11, -4), (13, -1.6)], False, 2.1)
    head(g, 11, -9.5, hat=hat)


def pounce(g, t, hat):
    leg(g, [(-8, -13), (-15, -10), (-19, -9)], True)
    body(g, -1, -14, 10, 5, saddle=(-0.5, -0.5))
    arm(g, [(5, -15), (12, -17), (18, -18)], False, 2.1)
    head(g, 11, -18.5, hat=hat, look=1, roar=True)


def stretch(g, t, hat):
    leg(g, [(-3, -4), (0, -1.2)], True)
    body(g, 0, -9.5, 7.6, 8.2, chest=1.0, saddle=(-0.85, -0.3))
    leg(g, [(2, -4), (5, -1.2)])
    arm(g, [(-5, -15), (-8, -21), (-9, -26)], True, 2.0)
    arm(g, [(5, -15), (8, -21), (9, -26)], False, 2.0)
    head(g, 1, -19.5, eyes="closed", hat=hat, yawn=True)


def hang(g, t, hat):
    """Held up (or hanging on): arms up, legs dangling, swinging a little."""
    sw = math.sin(t * math.tau) * 1.4
    leg(g, [(-2.5, -9), (-2.5 + sw * 0.6, -2)], True); leg(g, [(2.5, -9), (2.5 + sw, -2)])
    body(g, 0, -12, 6.8, 7.0, chest=1.0, saddle=(-0.9, -0.3))
    arm(g, [(-5, -16), (-7, -22), (-6, -27)], True, 2.0)
    arm(g, [(5, -16), (7, -22), (6, -27)], False, 2.0)
    head(g, 0, -21.5, hat=hat)


def pick(g, t, hat, carry):
    leg(g, [(-8, -7), (-8, -1.2)], True)
    body(g, -6, -9, 6.2, 5.4, saddle=(-0.1, -0.5))
    body(g, 1, -11.5, 8, 6.6, saddle=(-0.7, -0.3))
    leg(g, [(-6, -7), (-6, -1.2)])
    arm(g, [(5, -11), (9, -6), (11, -1.6)], False, 2.1)
    head(g, 11, -11, hat=hat)
    if carry:
        P.paper(g, P.MOUTH[0] - 1, -7, P.DOC_COLORS.get(carry, "#adb5bd"))


def flap(g, t, hat):
    """Standing tall and roaring: arms up (t=0) / fists drumming on her chest (t=0.5)."""
    up = t < 0.25
    lift = 1.0 if up else 0
    leg(g, [(-3, -6 - lift), (-3.5, -1.2 - lift)], True); leg(g, [(3, -6 - lift), (3.5, -1.2 - lift)])
    body(g, 0, -11 - lift, 7.4, 7.6, chest=1.0, saddle=(-0.9, -0.3))
    if up:
        arm(g, [(-5, -15 - lift), (-10, -20), (-11, -25)], True, 2.0)
        arm(g, [(5, -15 - lift), (10, -20), (11, -25)], False, 2.0)
    else:
        arm(g, [(-5, -15), (-7, -12), (-2.5, -12.5)], True, 2.1)
        arm(g, [(5, -15), (7, -11), (3, -10.5)], False, 2.1)
    head(g, 1, -21 - lift, hat=hat, roar=up, yawn=not up)
    P.collar(g, 1, -14.6 - lift, 6)


def peck(g, t, hat):
    """Eating: sitting, a fist at her mouth, munching (t=0) / chewing (t=0.5)."""
    a = t < 0.25
    leg(g, [(-3, -4), (0, -1.2)], True)
    body(g, 0, -9, 7.8, 7.8, chest=1.0, saddle=(-0.85, -0.3))
    leg(g, [(2, -4), (5, -1.2)])
    arm(g, [(-6, -13), (-9.5, -7), (-9, -1.6)], True, 2.1)
    arm(g, [(5, -13), (8, -10), (4, -15 + (0 if a else 1))], False, 2.0)
    head(g, 1, -19.5, eyes="closed" if a else "open", hat=hat, yawn=a)


def dash(g, t, hat):
    """A full-speed gallop on her knuckles: gathered (t=0) / stretched out (t=0.5)."""
    if t < 0.25:
        leg(g, [(-6, -8), (-2, -1.4)], True)
        arm(g, [(4, -12), (3, -6), (1, -1.6)], True)
        body(g, -5, -10, 6, 5.4, saddle=(-0.1, -0.5))
        body(g, 1, -13, 8, 7, saddle=(-0.7, -0.3))
        leg(g, [(-4, -8), (0, -1.4)])
        arm(g, [(5, -12), (5, -6), (4, -1.6)])
        head(g, 11, -15, hat=False, look=1)
    else:
        leg(g, [(-8, -9), (-15, -6)], True)
        arm(g, [(4, -13), (11, -8), (15, -4)], True)
        body(g, -6, -11, 6.2, 5.2, saddle=(-0.1, -0.5))
        body(g, 1, -13.5, 8, 6.8, saddle=(-0.7, -0.3))
        leg(g, [(-7, -9), (-13, -4)])
        arm(g, [(5, -12), (12, -7), (17, -3)])
        head(g, 11, -16, hat=False, look=1, yawn=True)


POSES = {"walk": walk, "sit": sit, "sleep": sleep, "crouch": crouch, "pounce": pounce, "stretch": stretch,
         "hang": hang, "pick": pick, "flap": flap, "peck": peck, "dash": dash}
