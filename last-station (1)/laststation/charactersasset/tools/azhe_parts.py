"""Body parts for the grandmother (әже). Absolute pixel coordinates."""

# --------------------------------------------------------------------------
# HEAD — 15 px wide, 15 px tall (scarf cap 4, face 8, chin bib 3)
# --------------------------------------------------------------------------
DOTS = ((4, 0, "scarfY"), (9, 0, "scarfG"), (2, 1, "scarfG"), (12, 2, "scarfY"),
        (7, 3, "scarfY"), (11, 3, "scarfG"), (13, 4, "scarfY"), (1, 7, "scarfY"),
        (13, 9, "scarfG"), (1, 10, "scarfG"))


def head_front(c, x, y, eyes="stern", mouth="smirk", dots=True, glint=True,
               grey=True, scarf_crooked=0, mouth_open=False, sweat=False):
    R, SH = "scarf", "coat_sh"
    # --- headscarf cap
    c.h(x + 3, x + 11, y + 0, R)
    c.h(x + 1, x + 13, y + 1, R)
    c.h(x + 0, x + 14, y + 2, R)
    c.h(x + 0, x + 14, y + 3, R)
    c.h(x + 2, x + 12, y + 3, SH)          # shadow under the brim
    # --- face
    c.h(x + 3, x + 11, y + 4, "skin")
    c.h(x + 2, x + 12, y + 5, "skin")
    for r in range(6, 11):
        c.h(x + 2, x + 12, y + r, "skin")
    c.h(x + 3, x + 11, y + 11, "skin")
    c.s(x + 2, y + 10, "skin_sh")
    c.s(x + 12, y + 10, "skin_sh")
    # --- drapes down both sides, then the knot under the chin
    crook = scarf_crooked
    for r in range(4, 11):
        c.h(x + 0, x + 1, y + r, R)
        c.h(x + 13, x + 14, y + r, R)
    c.v(x + 1, y + 5, y + 10, SH)
    c.v(x + 13, y + 5, y + 10, SH)
    c.s(x + 0, y + 11, R)
    c.s(x + 14, y + 11, R)
    # bib + knot
    c.h(x + 4 + crook, x + 9, y + 12, R)
    c.h(x + 5 + crook, x + 8, y + 13, R)
    c.h(x + 6, x + 7, y + 14, R)
    c.s(x + 5 + crook, y + 14, R)
    c.s(x + 8, y + 14, SH)
    c.h(x + 5, x + 6, y + 12, SH)
    # --- floral print
    if dots:
        for dx, dy, col in DOTS:
            if (x + dx, y + dy) in c.d and c.d[(x + dx, y + dy)] == R:
                c.s(x + dx, y + dy, col)
    # --- grey hairs escaping the scarf
    if grey:
        c.s(x + 2, y + 4, "white")
        c.s(x + 12, y + 4, "white")
        c.s(x + 13, y + 11, "white")
    # --- round brass wire glasses: 1 px rim, open lens
    for lx in (x + 2, x + 8):
        c.h(lx, lx + 4, y + 6, "wood")
        c.h(lx, lx + 4, y + 8, "wood")
        c.s(lx, y + 7, "wood")
        c.s(lx + 4, y + 7, "wood")
    c.s(x + 7, y + 7, "wood")
    # --- eyes inside the lenses
    _eyes(c, x, y, eyes)
    if glint:
        c.s(x + 5, y + 7, "white")
    # --- brows, nose, cheeks, mouth
    c.h(x + 2, x + 4, y + 5, "dark")
    c.h(x + 9, x + 11, y + 5, "dark")
    if eyes == "angry" or mouth == "shout":
        c.s(x + 5, y + 5, "dark")
        c.s(x + 8, y + 5, "dark")
    c.h(x + 6, x + 7, y + 9, "skin_sh")
    c.s(x + 3, y + 9, "blush")
    c.s(x + 4, y + 9, "blush")
    c.s(x + 10, y + 9, "blush")
    c.s(x + 11, y + 9, "blush")
    _mouth(c, x, y + 10, mouth, mouth_open)
    if sweat:
        c.s(x - 2, y + 4, "white")
        c.s(x - 2, y + 5, "white")
    return c


def _eyes(c, x, y, style):
    if style == "stern":
        c.h(x + 3, x + 4, y + 7, "dark")
        c.h(x + 9, x + 10, y + 7, "dark")
    elif style == "angry":
        c.h(x + 3, x + 4, y + 7, "dark")
        c.h(x + 9, x + 10, y + 7, "dark")
        c.s(x + 3, y + 6, "skin_sh")
        c.s(x + 10, y + 6, "skin_sh")
    elif style == "squint":
        c.s(x + 4, y + 7, "dark")
        c.s(x + 9, y + 7, "dark")
        c.s(x + 3, y + 6, "skin_sh")
        c.s(x + 10, y + 6, "skin_sh")
    elif style == "closed":
        c.h(x + 3, x + 4, y + 8, "dark")
        c.h(x + 9, x + 10, y + 8, "dark")
    elif style == "look_right":
        c.h(x + 4, x + 5, y + 7, "dark")
        c.h(x + 10, x + 11, y + 7, "dark")
    elif style == "look_left":
        c.h(x + 2, x + 3, y + 7, "dark")
        c.h(x + 8, x + 9, y + 7, "dark")
    elif style == "wide":
        c.h(x + 3, x + 4, y + 7, "white")
        c.h(x + 9, x + 10, y + 7, "white")
        c.s(x + 4, y + 7, "dark")
        c.s(x + 9, y + 7, "dark")
    elif style == "peek":
        c.h(x + 3, x + 4, y + 7, "dark")
        c.s(x + 10, y + 7, "dark")
        c.s(x + 9, y + 6, "skin_sh")
    elif style == "shut":
        c.s(x + 3, y + 7, "dark")
        c.s(x + 4, y + 8, "dark")
        c.s(x + 9, y + 8, "dark")
        c.s(x + 10, y + 7, "dark")


def _mouth(c, x, y, style, open_wide=False):
    if style == "smirk":
        c.h(x + 6, x + 7, y, "ol_burg")
        c.s(x + 8, y - 1, "ol_burg")
        c.s(x + 5, y - 1, "ol_burg")
    elif style == "flat":
        c.h(x + 6, x + 7, y, "ol_burg")
    elif style == "frown":
        c.s(x + 6, y, "ol_burg")
        c.s(x + 7, y - 1, "ol_burg")
        c.s(x + 8, y, "ol_burg")
    elif style == "smile":
        c.h(x + 6, x + 8, y, "ol_burg")
        c.s(x + 5, y - 1, "ol_burg")
        c.s(x + 9, y - 1, "ol_burg")
    elif style == "shout":
        c.rect(x + 5, y - 1, x + 8, y + 1, "ol_burg")
        c.h(x + 6, x + 7, y - 1, "white")
        c.s(x + 6, y + 1, "blush")
    elif style == "groan":
        c.rect(x + 6, y, x + 8, y, "ol_burg")
        c.s(x + 7, y + 1, "ol_burg")
    elif style == "o":
        c.s(x + 6, y, "ol_burg")
        c.s(x + 7, y, "ol_burg")
        c.s(x + 6, y + 1, "ol_burg")
        c.s(x + 7, y + 1, "ol_burg")
    elif style == "wavy":
        c.s(x + 5, y, "ol_burg")
        c.s(x + 6, y - 1, "ol_burg")
        c.s(x + 7, y, "ol_burg")
        c.s(x + 8, y - 1, "ol_burg")


def head_side(c, x, y, eyes="stern", mouth="smirk", glint=True):
    """12 px wide profile facing right, 15 px tall."""
    R, SH = "scarf", "coat_sh"
    c.h(x + 3, x + 9, y + 0, R)
    c.h(x + 1, x + 10, y + 1, R)
    c.h(x + 0, x + 11, y + 2, R)
    c.h(x + 0, x + 11, y + 3, R)
    c.h(x + 1, x + 10, y + 3, SH)
    # face
    c.h(x + 5, x + 10, y + 4, "skin")
    for r in range(5, 11):
        c.h(x + 4, x + 10, y + r, "skin")
    c.h(x + 5, x + 9, y + 11, "skin")
    # nose
    c.s(x + 11, y + 7, "skin")
    c.s(x + 10, y + 9, "skin_sh")
    # scarf drape over the back of the head and the neck
    c.h(x + 0, x + 3, y + 4, R)
    c.h(x + 0, x + 3, y + 5, R)
    c.v(x + 4, y + 11, y + 13, R)
    c.h(x + 1, x + 5, y + 12, R)
    c.h(x + 2, x + 5, y + 13, R)
    c.v(x + 3, y + 6, y + 11, SH)
    # floral dots on the scarf
    for dx, dy, col in ((1, 1, "scarfY"), (8, 2, "scarfG"), (2, 2, "scarfY"),
                        (1, 12, "scarfG")):
        if c.d.get((x + dx, y + dy)) == R:
            c.s(x + dx, y + dy, col)
    # grey hair at the nape
    c.s(x + 1, y + 4, "white")
    c.s(x + 0, y + 10, "white")
    # round lens over the eye
    c.rect(x + 6, y + 6, x + 9, y + 8, "dark")
    c.rect(x + 7, y + 7, x + 8, y + 7, "skin")
    c.s(x + 5, y + 7, "dark")
    c.h(x + 7, x + 8, y + 7, "dark" if eyes in ("stern", "look_right") else "skin")
    if eyes == "closed":
        c.h(x + 7, x + 8, y + 8, "dark")
    if eyes == "shut":
        c.s(x + 7, y + 8, "dark")
        c.s(x + 8, y + 6, "dark")
    if eyes == "wide":
        c.rect(x + 7, y + 7, x + 8, y + 7, "white")
        c.s(x + 8, y + 7, "dark")
    if glint:
        c.s(x + 7, y + 6, "white")
    # brow, cheek, mouth
    c.h(x + 6, x + 9, y + 5, "dark")
    c.s(x + 6, y + 9, "blush")
    _mouth(c, x - 1, y + 10, mouth)
    return c


# --------------------------------------------------------------------------
# COAT
# --------------------------------------------------------------------------
def coat_front(c, x=7, y=22, h=12, w=16, buttons=True, hem=False):
    c.rect(x, y, x + w - 1, y + h - 1, "coat")
    c.h(x + 1, x + w - 3, y, "coat_hi")
    c.h(x, x + w - 2, y + h - 1, "coat_sh")
    c.v(x + w - 1, y + 1, y + h - 1, "coat_sh")
    c.s(x, y + 1, "coat_hi")
    # double-breasted seam + lapels
    c.v(x + 8, y + 2, y + h - 2, "coat_sh")
    c.s(x + 7, y + 2, "coat_hi")
    c.h(x + 6, x + 9, y + 1, "coat_sh")
    # buttons
    if buttons:
        for by in range(y + 3, y + h - 2, 3):
            c.s(x + 6, by, "dark")
            c.s(x + 10, by, "dark")
    if hem:
        c.rect(x - 1, y + h - 2, x + w, y + h - 1, "coat")
        c.h(x - 1, x + w, y + h - 1, "coat_sh")
    return c


def coat_side(c, x=7, y=22, h=12):
    c.rect(x, y, x + 10, y + h - 1, "coat")
    c.h(x + 1, x + 8, y, "coat_hi")
    c.h(x, x + 9, y + h - 1, "coat_sh")
    c.v(x + 10, y + 1, y + h - 1, "coat_sh")
    c.h(x + 4, x + 8, y + 3, "coat_sh")
    c.s(x + 8, y + 7, "dark")
    c.s(x + 8, y + 10, "dark")
    return c


# --------------------------------------------------------------------------
# LEGS / SHOES
# --------------------------------------------------------------------------
def socks_shoes_front(c, y_sock=34, y_shoe=36):
    # beige knitted socks peeking out under the coat, with a clear gap between
    # the two orthopedic shoes
    for lx in (9, 19):
        c.rect(lx, y_sock, lx + 3, y_sock + 1, "sock")
        c.s(lx + 1, y_sock, "skin_sh")
        c.s(lx + 2, y_sock + 1, "skin_sh")
        c.rect(lx - 1, y_shoe, lx + 4, y_shoe + 3, "dark")
        c.h(lx - 1, lx + 4, y_shoe, "ol_grey")
        c.h(lx - 1, lx + 4, y_shoe + 3, "ol_grey")   # sole
        c.h(lx, lx + 3, y_shoe + 1, "ol")
    return c


def socks_shoes_side(c, y_sock=34, y_shoe=36, x=9, lift=0):
    c.rect(x + 1, y_sock, x + 5, y_sock + 1, "sock")
    c.s(x + 2, y_sock, "skin_sh")
    c.rect(x, y_shoe - lift, x + 7, y_shoe + 3 - lift, "dark")
    c.h(x, x + 7, y_shoe - lift, "ol_grey")
    return c


# --------------------------------------------------------------------------
# TROLLEY BAG / CANE
# --------------------------------------------------------------------------
def trolley_bag(c, x=0, y=28, w=7, h=11, open_top=False):
    """Checkered red/blue/white shopper bag with a baguette and a leek."""
    # pull-out handle up to her hand
    c.v(x + 4, y - 2, y - 1, "ol_grey")
    c.h(x + 2, x + 4, y - 2, "dark")
    # bag body, 2x2 checks
    for row in range(h):
        for col in range(w):
            if (row in (0, h - 1) and col in (0, w - 1)):
                continue
            c.s(x + col, y + row, ("bagR", "white", "bagB")[((col // 2) + (row // 2)) % 3])
    c.h(x + 1, x + w - 2, y, "white")
    c.h(x + 1, x + w - 2, y + h - 1, "bagB")
    # shopping sticking out of the top: a baguette and a leek
    c.s(x + 1, y - 1, "wood")
    c.s(x + 2, y - 1, "wood")
    c.s(x + 2, y - 2, "wood")
    c.s(x + 3, y - 2, "sock")
    c.s(x + 3, y - 3, "wood")
    c.s(x + 4, y - 3, "wood")
    c.s(x + 4, y - 4, "sock")
    c.v(x + 6, y - 4, y - 1, "scarfG")
    c.v(x + 5, y - 3, y - 1, "scarfG")
    c.s(x + 5, y - 1, "white")
    return c


def cane(c, x=25, y0=19, y1=39, hand=True, tilt=0):
    """Slim wooden cane with a curved handle, held on her right."""
    x += tilt
    c.v(x, y0 + 2, y1, "wood")
    c.h(x, x + 2, y0, "wood")
    c.s(x + 2, y0 + 1, "wood")
    c.s(x - 1, y1, "wood")
    if hand:
        c.rect(x - 1, y0 + 2, x, y0 + 3, "skin")
        c.s(x - 1, y0 + 3, "skin_sh")
    return c


def arm_front(c, x, y, n=6, hand=True, side="l"):
    c.rect(x, y, x + 1, y + n - 1, "coat")
    c.s(x, y, "coat_hi")
    c.v(x + 1, y + 1, y + n - 1, "coat_sh")
    if hand:
        c.rect(x, y + n, x + 1, y + n + 1, "skin")
        c.v(x + 1, y + n, y + n + 1, "skin_sh")
    return c


# --------------------------------------------------------------------------
# EFFECTS unique to her
# --------------------------------------------------------------------------
def storm_cloud(c, x, y):
    c.h(x, x + 4, y, "ol")
    c.h(x + 1, x + 3, y - 1, "ol")
    c.h(x + 1, x + 4, y + 1, "ol_grey")
    c.s(x + 2, y - 2, "ol")
    c.s(x + 3, y + 2, "bagB")


def speech_dots(c, x, y):
    """Three-dot speech mark: white dots inside a dark bubble, so the outline
    pass cannot fuse them into a bar."""
    c.rect(x, y, x + 2, y + 6, "dark")
    c.s(x + 1, y + 1, "white")
    c.s(x + 1, y + 3, "white")
    c.s(x + 1, y + 5, "white")


def music_note(c, x, y):
    c.v(x + 2, y, y + 3, "dark")
    c.s(x + 1, y + 3, "dark")
    c.s(x + 2, y + 3, "dark")
    c.s(x + 3, y + 2, "dark")
