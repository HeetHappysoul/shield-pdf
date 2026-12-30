"""Ordinary things found in office PDFs. Each one takes a Ctx and adds itself to the
drawing plan. None of them changes what a fact on the page says."""
import io
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from layouts4 import INK, LINE, WHITE, WIN, inr


@lru_cache(200)
def face(file, px):
    return ImageFont.truetype(WIN + file, px)


def png(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def jpg(im, q=85):
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=q)
    return b.getvalue()


def put(d, data, x, y, w, h):
    d.pdf.image(io.BytesIO(data), x, y, w, h)


class Ctx:
    """What the honest first draft looks like, so that extras can find empty places."""

    def __init__(self, base, pages, r):
        self.base, self.r = base, r
        self.plan, self.post, self.notes = [], [], []
        self.paper = getattr(base, "paper", WHITE)
        self.pages = pages  # one array per page, one pixel per point
        self.busy = [(np.abs(p[:, :, :3].astype(int) - self.paper).max(2) > 2) for p in pages]
        m = 34 if base.W > 700 or base.H in (842,) and base.W == 612 else 14
        for b in self.busy:
            b[:m], b[-m:], b[:, :m], b[:, -m:] = True, True, True, True

    def space(self, w, h, gap=7, page=None, low=False):
        """A random empty place of w by h points."""
        order = [page] if page is not None else self.r.sample(range(len(self.busy)), len(self.busy))
        for p in order:
            b = self.busy[p]
            s = np.pad(b.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            W, H = int(w + 2 * gap), int(h + 2 * gap)
            if W >= b.shape[1] or H >= b.shape[0]:
                continue
            free = (s[H:, W:] - s[:-H, W:] - s[H:, :-W] + s[:-H, :-W]) == 0
            ys, xs = np.nonzero(free)
            if len(ys):
                if not low:  # stay near the rest of the page
                    k = np.nonzero(ys <= np.percentile(ys, 35))[0]
                    ys, xs = ys[k], xs[k]
                i = self.r.randrange(len(ys))
                x, y = int(xs[i]) + gap, int(ys[i]) + gap
                b[y - 2:y + int(h) + 2, x - 2:x + int(w) + 2] = True
                return p + 1, x, y
        return None

    def spot(self, inside=True):
        """Some place with text on it: a drawn fact on a random page."""
        return self.r.choice(list(self.base.spots.values()))


def shades(r):
    return r.choice([(170, 30, 40), (30, 60, 150), (20, 110, 70), (110, 40, 130), (60, 60, 70)])


# ---------------------------------------------------------------- pictures

def logo_im(r, name, col):
    k = 4
    im = Image.new("RGB", (190 * k, 52 * k), WHITE)
    g = ImageDraw.Draw(im)
    style = r.randrange(4)
    fg = WHITE if style == 3 else col
    if style == 3:
        g.rectangle((0, 0, 190 * k, 52 * k), fill=col)
    if style in (0, 3):
        g.ellipse((6 * k, 8 * k, 42 * k, 44 * k), outline=fg, width=4 * k)
        g.polygon([(24 * k, 14 * k), (36 * k, 36 * k), (12 * k, 36 * k)], fill=fg)
    elif style == 1:
        for i in range(3):
            g.rectangle(((8 + 12 * i) * k, (34 - 11 * i) * k, (17 + 12 * i) * k, 44 * k), fill=fg)
    else:
        g.rounded_rectangle((6 * k, 8 * k, 42 * k, 44 * k), 8 * k, fill=fg)
        g.text((24 * k, 26 * k), name[0], font=face("georgiab.ttf", 26 * k), fill=WHITE, anchor="mm")
    g.text((52 * k, 22 * k), name.upper(), font=face(r.choice(["arialbd.ttf", "trebucbd.ttf", "georgiab.ttf"]), 17 * k), fill=fg, anchor="lm")
    g.text((52 * k, 39 * k), r.choice(["Made with care", "Since 1987", "Work done well", "People and process"]),
           font=face("ariali.ttf", 9 * k), fill=fg, anchor="lm")
    return im


def title_name(ctx):
    """First word of the company named at the top of the document."""
    return ctx.r.choice(["Norvex", "Tulmira", "Pashtel", "Ovindra", "Kelstrom", "Umbrava"])


def logo(ctx):
    r = ctx.r
    col = ctx.base.t.accent if r.random() < 0.6 else shades(r)
    im = logo_im(r, title_name(ctx), col)
    k = r.uniform(0.6, 1.0)
    at = ctx.space(190 * k, 52 * k)
    if not at:
        return False
    data = jpg(im, 88) if r.random() < 0.5 else png(im)
    ctx.plan.append((at[0], "over", lambda d: put(d, data, at[1], at[2], 190 * k, 52 * k)))
    ctx.notes.append("picture logo with words")


def chart_pic(ctx):
    r = ctx.r
    w, h = r.choice([(230, 140), (200, 130), (260, 120)])
    at = ctx.space(w, h)
    if not at:
        return False
    k = 3
    im = Image.new("RGB", (w * k, h * k), WHITE)
    g = ImageDraw.Draw(im)
    f, fb = face("arial.ttf", 8 * k), face("arialbd.ttf", 9 * k)
    g.text((w * k // 2, 9 * k), r.choice(["Orders by month", "Units shipped", "Visitors by quarter"]), font=fb, fill=INK, anchor="mm")
    cols = [ctx.base.t.accent, (200, 130, 40), (90, 140, 90), (120, 120, 180), (180, 80, 80)]
    kind = r.choice(["bar", "line", "pie"])
    lab = r.choice([["Apr", "May", "Jun", "Jul", "Aug"], ["Q1", "Q2", "Q3", "Q4"]])
    v = [r.randint(20, 95) for _ in lab]
    if kind == "pie":
        a, R = -90, h * k * 0.36
        cx, cy = w * k * 0.32, h * k * 0.56
        for i, q in enumerate(v):
            e = a + 360 * q / sum(v)
            g.pieslice((cx - R, cy - R, cx + R, cy + R), a, e, fill=cols[i])
            a = e
            y = (30 + 17 * i) * k
            g.rectangle((w * k * 0.62, y, w * k * 0.62 + 8 * k, y + 8 * k), fill=cols[i])
            g.text((w * k * 0.62 + 12 * k, y + 4 * k), f"{lab[i]}  {q}", font=f, fill=INK, anchor="lm")
    else:
        x0, y0, y1 = 24 * k, 22 * k, (h - 18) * k
        for q in range(0, 101, 25):
            y = y1 - (y1 - y0) * q / 100
            g.line((x0, y, (w - 8) * k, y), fill=(215, 215, 220), width=k // 2 + 1)
            g.text((x0 - 3 * k, y), str(q), font=f, fill=INK, anchor="rm")
        step = ((w - 8) * k - x0) / len(v)
        pts = []
        for i, q in enumerate(v):
            cx, y = x0 + step * (i + .5), y1 - (y1 - y0) * q / 100
            pts.append((cx, y))
            if kind == "bar":
                g.rectangle((cx - step * .3, y, cx + step * .3, y1), fill=cols[0])
            g.text((cx, y - 6 * k), str(q), font=f, fill=INK, anchor="mm")
            g.text((cx, y1 + 8 * k), lab[i], font=f, fill=INK, anchor="mm")
        if kind == "line":
            g.line(pts, fill=cols[4], width=2 * k)
    data = jpg(im, 86) if r.random() < 0.5 else png(im)
    ctx.plan.append((at[0], "over", lambda d: put(d, data, at[1], at[2], w, h)))
    ctx.notes.append(f"{kind} chart as a picture")


def chart_shapes(ctx):
    r = ctx.r
    w, h = r.choice([(230, 130), (190, 120), (250, 115)])
    at = ctx.space(w, h)
    if not at:
        return False
    lab = r.choice([["North", "South", "East", "West"], ["Apr", "May", "Jun", "Jul", "Aug"]])
    v = [r.randint(15, 95) for _ in lab]
    kind, name = r.choice(["bar", "hbar", "line"]), r.choice(["Share of orders", "Calls answered", "Tonnes moved"])
    col2 = (205, 140, 50)

    def draw(d):
        _, x, y = at
        d.rect(x, y, w, h, line=(180, 180, 186), lw=.5)
        d.raw(x + 8, y + 13, name, 9, "B")
        step = (w - 20) / len(v)
        pts = []
        for i, q in enumerate(v):
            if kind == "hbar":
                yy = y + 22 + i * (h - 28) / len(v)
                d.rect(x + 46, yy, (w - 80) * q / 100, (h - 28) / len(v) - 5, fill=d.t.accent if i % 2 else col2)
                d.raw(x + 8, yy + 10, lab[i], 8)
                d.raw(x + 50 + (w - 80) * q / 100, yy + 10, str(q), 8)
                continue
            bh = (h - 48) * q / 100
            bx = x + 10 + i * step
            pts.append((bx + step / 2, y + h - 16 - bh))
            if kind == "bar":
                d.rect(bx + 4, y + h - 16 - bh, step - 8, bh, fill=d.t.accent if i % 2 else col2)
                if bh > 16:
                    d.raw(bx + step / 2 - 5, y + h - 21, str(q), 8, "B", WHITE)
                else:
                    d.raw(bx + step / 2 - 5, y + h - 19 - bh, str(q), 8, "B")
            else:
                d.raw(bx + step / 2 - 4, y + h - 21 - bh, str(q), 8)
            d.raw(bx + step / 2 - 9, y + h - 6, lab[i], 8)
        if kind == "line":
            for a, b in zip(pts, pts[1:]):
                d.line(*a, *b, color=d.t.accent, lw=1.6)
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append(f"{kind} chart drawn as shapes")


STAMPS = [("RECEIVED", "Front desk"), ("OFFICE COPY", "Records"), ("ORIGINAL", "Seal of office"), ("SCANNED", "Mail room"), ("FILED", "Accounts")]


def over_text(ctx, w, h):
    """A place that crosses some text but has little of it below the stamp's own words."""
    b, best = ctx.base, None
    for _ in range(150):
        s = ctx.spot()
        x = min(max(s.x + s.w * ctx.r.uniform(0, 1) - w * ctx.r.random(), 16), b.W - w - 16)
        y = min(max(s.base - h * ctx.r.random(), 95), b.H - h - 16)
        ink = ctx.pages[s.page - 1].min(2) < 130
        part = ink[int(y):int(y + h), int(x):int(x + w)]
        mid = ink[int(y + h * .22):int(y + h * .78), int(x + w * .1):int(x + w * .9)]
        if part.sum() > 25 and (best is None or mid.sum() < best[0]):
            best = mid.sum(), s.page, x, y
    return best[1:]


def stamp_pic(ctx, crossing=True):
    r = ctx.r
    a, b = r.choice(STAMPS)
    col, k = shades(r), 4
    rnd = r.random() < 0.5
    w, h = (92, 92) if rnd else (130, 52)
    im = Image.new("RGBA", (w * k, h * k), (*col, 0))
    g = ImageDraw.Draw(im)
    if rnd:
        g.ellipse((4, 4, w * k - 5, h * k - 5), outline=(*col, 255), width=3 * k)
        g.ellipse((26, 26, w * k - 27, h * k - 27), outline=(*col, 255), width=k)
    else:
        g.rounded_rectangle((4, 4, w * k - 5, h * k - 5), 6 * k, outline=(*col, 255), width=3 * k)
    g.text((w * k / 2, h * k * .42), a, font=face("arialbd.ttf", (12 if rnd else 17) * k), fill=(*col, 255), anchor="mm")
    g.text((w * k / 2, h * k * .7), b, font=face("arial.ttf", 9 * k), fill=(*col, 255), anchor="mm")
    im = im.rotate(r.uniform(-24, 24), expand=True, resample=Image.BICUBIC)
    n = np.array(im).astype(float)
    worn = np.random.default_rng(r.randrange(1 << 30)).random(n.shape[:2])
    n[:, :, 3] *= r.uniform(.42, .6) * (worn > .12)
    data = png(Image.fromarray(n.astype("uint8")))
    w, h = im.width / k, im.height / k
    at = over_text(ctx, w, h) if crossing else ctx.space(w, h)
    if not at:
        return False
    ctx.plan.append((at[0], "over", lambda d: put(d, data, at[1], at[2], w, h)))
    ctx.notes.append("rubber stamp picture" + (" partly over text" if crossing else ""))


def stamp_drawn(ctx):
    r = ctx.r
    a, b = r.choice(STAMPS)
    col = shades(r)
    w, h, ang = 128, 50, r.uniform(-18, 18)
    p, x, y = over_text(ctx, w, h)
    rnd = r.random() < 0.4

    def draw(d):
        with d.pdf.local_context(fill_opacity=.5, stroke_opacity=.55):
            with d.pdf.rotation(ang, x + w / 2, y + h / 2):
                d.pdf.set_draw_color(*col)
                d.pdf.set_line_width(2)
                if rnd:
                    d.pdf.ellipse(x, y, w, h, style="D")
                else:
                    d.pdf.rect(x, y, w, h, style="D")
                    d.pdf.set_line_width(.7)
                    d.pdf.rect(x + 4, y + 4, w - 8, h - 8, style="D")
                for t, s, yy in ((a, 14, .5), (b, 8, .76)):
                    tw = d.width(t, s, "B", "helvetica")
                    d.raw(x + (w - tw) / 2, y + h * yy, t, s, "B", col, "helvetica")
    ctx.plan.append((p, "over", draw))
    ctx.notes.append("drawn stamp partly over text")


def wm_text(ctx, crossing=True):
    r = ctx.r
    t = r.choice(["COPY", "SPECIMEN", "INTERNAL", "FILE COPY", "SAMPLE"])
    size, ang, when = r.randint(58, 88), r.choice([30, 42, 55]), r.choice(["under", "over"])
    g = r.choice([(120, 120, 130), ctx.base.t.accent, (190, 90, 90)])

    def draw(d):
        with d.pdf.local_context(fill_opacity=.13):
            with d.pdf.rotation(ang, d.W / 2, d.H * .42):
                w = d.width(t, size, "B", "helvetica")
                d.raw((d.W - w) / 2, d.H * .42 + size * .35, t, size, "B", g, "helvetica")
    for p in range(1, ctx.base.n + 1):
        ctx.plan.append((p, when, draw))
    ctx.notes.append(f"text watermark {'over' if when == 'over' else 'below'} the text")


def wm_pic(ctx):
    r, b = ctx.r, ctx.base
    im = logo_im(r, title_name(ctx), b.t.accent)
    n = np.array(im.convert("RGBA")).astype(float)
    dark = 255 - np.array(im.convert("L")).astype(float)
    n[:, :, 3] = np.minimum(255, dark * 1.3) * r.uniform(.12, .2)
    im = Image.fromarray(n.astype("uint8")).rotate(r.choice([0, 25, 35]), expand=True, resample=Image.BICUBIC)
    data, when = png(im), r.choice(["under", "over"])
    w = b.W * r.uniform(.55, .75)
    h = w * im.height / im.width
    if h > b.H * .6:
        w, h = w * b.H * .6 / h, b.H * .6
    p = r.randint(1, b.n)
    ctx.plan.append((p, when, lambda d: put(d, data, (d.W - w) / 2, (d.H - h) * .4, w, h)))
    ctx.notes.append(f"picture watermark {'over' if when == 'over' else 'below'} the text")


def dark_panel(ctx):
    r = ctx.r
    w, h = r.choice([(300, 58), (240, 70), (360, 50)])
    at = ctx.space(w, h)
    if not at:
        return False
    col = r.choice([ctx.base.t.accent, (30, 30, 36), (20, 80, 60)])
    say = r.sample(["Office hours are 10 am to 6 pm on working days.", "Write to help@example.com with any question.",
                    "Keep this paper with your records.", "Page printed from the accounts system."], 2)

    def draw(d):
        _, x, y = at
        d.rect(x, y, w, h, fill=col)
        d.raw(x + 10, y + 17, r_title, 11, "B", WHITE)
        d.raw(x + 10, y + 31, say[0], 8.5, "", WHITE)
        d.raw(x + 10, y + 43, say[1], 8.5, "", (215, 220, 230))
    r_title = r.choice(["Please note", "Contact us", "For your information"])
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append("white text on a dark panel")


def highlight(ctx):
    r = ctx.r
    how = r.choice(["multiply", "alpha", "annotation"])
    col = r.choice([(255, 240, 90), (170, 240, 160), (255, 190, 210)])
    spots = [s for s in ctx.base.spots.values() if s.bg in (WHITE, ctx.base.t.tint)]
    for s in r.sample(spots, min(len(spots), r.randint(2, 4))):
        x, y, w, h = s.x - 1.5, s.base - s.size * .86, s.w + 3, s.size * 1.15

        def draw(d, x=x, y=y, w=w, h=h):
            kw = dict(blend_mode="Multiply") if how == "multiply" else dict(fill_opacity=.28)
            with d.pdf.local_context(**kw):
                d.rect(x, y, w, h, fill=col)
        if how == "annotation":
            ctx.post.append(("highlight", s.page, (x, y, w, h), col))
        else:
            ctx.plan.append((s.page, "over", draw))
    ctx.notes.append(f"highlighted text ({how})")


def sign_im(r, col=(20, 30, 110)):
    k = 4
    im = Image.new("RGBA", (120 * k, 40 * k), (*col, 0))
    g = ImageDraw.Draw(im)
    a, b, c = r.uniform(5, 9), r.uniform(10, 16), r.uniform(0, 6)
    pts = []
    for i in range(240):
        t = i / 239
        pts.append((k * (8 + 100 * t + 7 * math.sin(a * 6 * t + c)),
                    k * (18 + 10 * (1 - .6 * t) * math.sin(b * 3 * t + c) * math.cos(4 * t))))
    g.line(pts, fill=(*col, 235), width=int(1.6 * k), joint="curve")
    g.line([(12 * k, 36 * k), (104 * k, 32 * k)], fill=(*col, 220), width=k)
    return im


def photo_sign(ctx):
    r = ctx.r
    done = []
    if r.random() < .6:
        w, h = 62, 78
        at = ctx.space(w, h)
        if at:
            k = 4
            yy, xx = np.mgrid[0:h * k, 0:w * k]
            base = np.stack([150 + yy * .15, 175 + yy * .1, 205 - yy * .05], 2)
            im = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
            g = ImageDraw.Draw(im)
            skin = r.choice([(196, 148, 112), (172, 122, 88), (218, 176, 140)])
            g.ellipse((4 * k, 52 * k, 58 * k, 110 * k), fill=shades(r))
            g.rectangle((26 * k, 42 * k, 36 * k, 58 * k), fill=skin)
            g.ellipse((17 * k, 11 * k, 45 * k, 48 * k), fill=(40, 30, 28))
            g.ellipse((19 * k, 17 * k, 43 * k, 50 * k), fill=skin)
            for ex in (26, 36):
                g.ellipse(((ex - 1.5) * k, 30 * k, (ex + 1.5) * k, 33 * k), fill=(30, 25, 25))
            g.arc((26 * k, 34 * k, 36 * k, 44 * k), 20, 160, fill=(120, 50, 50), width=k)
            n = np.array(im.filter(ImageFilter.GaussianBlur(3))).astype(float)
            n += np.random.default_rng(r.randrange(1 << 30)).normal(0, 6, n.shape)
            data = jpg(Image.fromarray(np.clip(n, 0, 255).astype("uint8")), 82)
            ctx.plan.append((at[0], "over", lambda d, data=data, at=at: put(d, data, at[1], at[2], w, h)))
            done.append("photo")
    data = png(sign_im(r))
    at = ctx.space(122, 52)
    if at:
        label = r.choice(["Checked by", "Signature", "For the office"])

        def draw(d):
            _, x, y = at
            d.raw(x + 20, y + 47, label, 8.5)
            put(d, data, x, y + 2, 120, 40)
        ctx.plan.append((at[0], "over", draw))
        done.append("signature touching its label")
    ctx.notes.append(" and ".join(done))
    return bool(done)


def small_side(ctx):
    r, b = ctx.r, ctx.base
    say = ("This paper was made by a computer. Figures are rounded. Words in the singular include the plural. The office keeps a copy "
           "for its own records and may correct slips of the pen. Subject to the rules of the office in force on the day of printing.")
    at = ctx.space(300, 34, low=True)
    if at:
        ctx.plan.append((at[0], "over", lambda d: d.para(at[1], at[2] + 8, 300, say, 5.5, 1.3, color=(90, 90, 96))))
    side = ctx.space(10, 170, gap=3)
    if side:
        t = f"Form {r.choice('ABCDEF')}-{r.randint(10, 99)}  Printed at the main office"

        def draw(d):
            with d.pdf.rotation(90, side[1] + 8, side[2] + 168):
                d.raw(side[1] + 8, side[2] + 168, t, 7, "", (110, 110, 118))
        ctx.plan.append((side[0], "over", draw))
    ctx.notes.append("small print and sideways text")
    return bool(at or side)


def letterhead(ctx):
    """A whole page picture below the text, as a designed letter paper has."""
    r, b = ctx.r, ctx.base
    k = 1.7
    W, H = int(b.W * k), int(b.H * k)
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.array(b.t.accent, float)
    page = np.full((H, W, 3), 255.0)
    wave = H * .09 + H * .025 * np.sin(xx / W * r.uniform(4, 8) + r.uniform(0, 6))
    for mask, s in ((yy < wave, .12), (yy > H - wave * .7, .16), (yy < wave * .5, .2)):
        page[mask] = 255 - (255 - a) * s
    im = Image.fromarray(page.astype("uint8"))
    g = ImageDraw.Draw(im)
    mark = tuple(int(255 - (255 - v) * .75) for v in b.t.accent)
    g.text((W / 2, H - 13 * k), "SYNTHETIC SPECIMEN letter paper  |  hello@example.com", font=face("arial.ttf", int(7.5 * k)), fill=mark, anchor="mm")
    data = jpg(im, 85)
    for p in range(1, b.n + 1):
        ctx.plan.append((p, "under", lambda d: put(d, data, 0, 0, d.W, d.H)))
    ctx.notes.append("full page letter paper picture below the text")


def barcode(ctx):
    r = ctx.r
    if r.random() < .5:
        n = 25
        at = ctx.space(66, 66)
        if not at:
            return False
        m = [[r.random() < .5 for _ in range(n)] for _ in range(n)]
        for oy, ox in ((0, 0), (0, n - 7), (n - 7, 0)):
            for i in range(-1, 8):
                for j in range(-1, 8):
                    if 0 <= oy + i < n and 0 <= ox + j < n:
                        ring = max(abs(i - 3), abs(j - 3))
                        m[oy + i][ox + j] = ring in (0, 1, 3)
        pic = r.random() < .5
        im = Image.fromarray(np.where(np.array(m), 0, 255).astype("uint8")).resize((n * 10, n * 10), 0).convert("RGB")
        data = png(im)

        def draw(d):
            _, x, y = at
            if pic:
                put(d, data, x, y, 66, 66)
            else:
                for i in range(n):
                    for j in range(n):
                        if m[i][j]:
                            d.rect(x + j * 2.64, y + i * 2.64, 2.66, 2.66, fill=(0, 0, 0))
        ctx.plan.append((at[0], "over", draw))
        ctx.notes.append("QR-like pattern")
        return
    at = ctx.space(150, 44)
    if not at:
        return False
    bars, x = [], 0
    while x < 146:
        w = r.choice([.9, .9, 1.8, 2.7])
        bars.append((x, w))
        x += w + r.choice([.9, 1.8, 2.7])
    num = "".join(r.choice("0123456789") for _ in range(12))

    def draw(d):
        for bx, w in bars:
            d.rect(at[1] + bx, at[2], w, 32, fill=(0, 0, 0))
        d.raw(at[1] + 30, at[2] + 42, num, 9, "", INK, "courier")
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append("barcode")


def form_boxes(ctx):
    r = ctx.r
    w, h = 268, 86
    at = ctx.space(w, h)
    if not at:
        return False
    code = "".join(r.choice("ABCDEFGHJKLMNPRSTUVWXYZ") for _ in range(4)) + str(r.randint(1000, 9999))
    ticks = [r.random() < .5 for _ in range(3)]
    real = r.random() < .5
    val = r.choice(["Counter 4", "Evening shift", "Second floor"])

    def draw(d):
        _, x, y = at
        d.raw(x, y + 13, "File code", 8.5)
        for i, c in enumerate(code):
            d.rect(x + 66 + i * 17, y, 17, 19, fill=(247, 248, 252), line=(120, 120, 130), lw=.6)
            d.raw(x + 71 + i * 17, y + 13.5, c, 10)
        for i, t in enumerate(["By post", "By hand", "By email"]):
            cx = x + i * 88
            d.rect(cx, y + 32, 10, 10, line=INK, lw=.8)
            if ticks[i]:
                d.line(cx + 2, y + 37, cx + 4.5, y + 40, INK, 1.4)
                d.line(cx + 4.5, y + 40, cx + 9, y + 33, INK, 1.4)
            d.raw(cx + 15, y + 41, t, 8.5)
        d.raw(x, y + 68, "Received at", 8.5)
        d.rect(x + 66, y + 55, 190, 19, fill=(240, 244, 252), line=(120, 120, 130), lw=.6)
        if not real:
            d.raw(x + 72, y + 68, val, 9.5)
    if real:
        ctx.post.append(("field", at[0], (at[1] + 67, at[2] + 56, 188, 17), val, (240, 244, 252), 9.5, INK, None))
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append("form boxes" + (" and a real form field" if real else ""))


def empty_cover(ctx):
    r = ctx.r
    n = 0
    for _ in range(r.randint(2, 4)):
        w, h = r.choice([(120, 24), (70, 14), (200, 40), (90, 60)])
        at = ctx.space(w, h, gap=r.choice([2, 3, 6]), low=r.random() < .3)
        if not at:
            continue
        n += 1
        kind = r.choice(["white box", "white picture", "tinted box", "outlined box"])
        data = png(Image.new("RGB", (w * 2, h * 2), ctx.paper))

        def draw(d, at=at, w=w, h=h, kind=kind, data=data):
            if kind == "white picture":
                put(d, data, at[1], at[2], w, h)
            else:
                d.rect(at[1], at[2], w, h, fill=d.t.tint if kind == "tinted box" else ctx.paper,
                       line=(140, 140, 146) if kind == "outlined box" else None)
        ctx.plan.append((at[0], "over", draw))
    ctx.notes.append("boxes and pictures that lie over nothing")
    return n > 0


def revisions(ctx):
    r = ctx.r
    at = ctx.space(250, 66)
    if not at:
        return False
    a, b, c = r.randint(20, 90) * 100, r.randint(20, 90) * 90, r.randint(1000, 9000)

    def draw(d):
        _, x, y = at
        d.raw(x, y + 12, "Service rate", 9.5, "B")
        old = f"Rs. {inr(a, 0)}"
        d.raw(x + 90, y + 12, old, 9.5, "", (120, 120, 126))
        d.line(x + 89, y + 9, x + 91 + d.width(old, 9.5), y + 9, (120, 120, 126), .7)
        d.raw(x + 160, y + 12, f"Rs. {inr(b, 0)} (new)", 9.5)
        d.raw(x, y + 32, "Adjustment", 9.5, "B")
        d.raw(x + 90, y + 32, f"({inr(c)})", 9.5, "", (190, 30, 30))
        d.raw(x, y + 52, "See the branch notice", 9.5)
        d.raw(x + .35, y + 52, "See the branch notice", 9.5)  # the same words twice, as some printers' bold
        d.line(x, y + 54, x + d.width("See the branch notice", 9.5), y + 54, INK, .6)
    ctx.plan.append((at[0], "over", draw))
    for s in r.sample(list(ctx.base.spots.values()), 2):
        ctx.plan.append((s.page, "over", lambda d, s=s: d.line(s.x, s.base + s.size * .17, s.x + s.w, s.base + s.size * .17, s.color, .5)))
    ctx.notes.append("struck-out old rate with the new one beside it, red figure, underlines, doubled text")


def banner(ctx):
    r = ctx.r
    w, h = r.choice([(280, 34), (220, 30)])
    at = ctx.space(w, h)
    if not at:
        return False
    k = 3
    a = np.array(ctx.base.t.accent, float)
    xx = np.linspace(0, 1, w * k)[None, :, None]
    im = Image.fromarray(np.repeat(a * (1 - xx * .45) + 255 * xx * .45, h * k, 0).astype("uint8"))
    ImageDraw.Draw(im).text((10 * k, h * k / 2), r.choice(["Thank you for your trust", "Other services we offer", "How to reach us"]),
                            font=face("trebucbd.ttf", 14 * k), fill=WHITE, anchor="lm")
    data = jpg(im, 88)

    def draw(d):
        put(d, data, at[1], at[2], w, h)
    ctx.plan.append((at[0], "over", draw))
    foot = ctx.space(230, 24)
    if foot:
        def note(d):
            d.line(foot[1], foot[2] + 2, foot[1] + 70, foot[2] + 2)
            d.raw(foot[1], foot[2] + 10, "1", 5.5)
            d.raw(foot[1] + 5, foot[2] + 13, "Rounded to the nearest unit. See www.example.com", 7.5, "", (40, 60, 150))
        ctx.plan.append((foot[0], "over", note))
        ctx.post.append(("link", foot[0], (foot[1], foot[2], 200, 16)))
        ctx.post.append(("sticky", foot[0], (foot[1] + 205, foot[2], 18, 18), "Please file with the April papers."))
    ctx.notes.append("title as a picture, footnote, link and sticky note")
