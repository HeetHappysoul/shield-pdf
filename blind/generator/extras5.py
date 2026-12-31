"""Ordinary things on office papers for blind set 5: signatures, stamps, watermarks, logos, charts,
dark panels, layers and so on. None of them changes what a fact on the page says."""
import io
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import extras4 as X
from extras4 import face, jpg, png, put
from layouts4 import INK, WHITE
from make4 import outline

HANDS = ["segoesc.ttf", "Inkfree.ttf", "segoepr.ttf", "mvboli.ttf", "comici.ttf"]


class Ctx(X.Ctx):
    """avoid: places (page, x0, y0, x1, y1) that crossing things must leave alone."""

    def __init__(self, base, pages, r, avoid=()):
        super().__init__(base, pages, r)
        self.avoid = list(base.marks) + list(avoid)
        self.res = []  # layers for the last step
        self.crossed = []
        paper = np.array(self.paper)
        self.ink = [np.abs(p[:, :, :3].astype(int) - paper).max(2) > 110 for p in pages]

    def free(self, page, x, y, w, h):
        return not any(p == page and x < c and a < x + w and y < e and b < y + h for p, a, b, c, e in self.avoid)

    def clear(self, page, x, y, mask, most):
        """Is every printed value below the mask still readable?"""
        h, w = mask.shape
        big = np.zeros(self.ink[page - 1].shape, bool)
        big[y:y + h, x:x + w] = mask
        for s in self.base.spots.values():
            if s.page == page and s.x < x + w and x < s.x + s.w and s.base - s.size < y + h and y < s.base:
                part = np.s_[int(s.base - s.size * .8):int(s.base) + 1, int(s.x):int(s.x + s.w) + 1]
                ink = self.ink[page - 1][part]
                if ink.mean() > .6 or (ink & big[part]).sum() > most * max(1, ink.sum()):
                    return False
        return True

    def cross(self, mask, want=14, near=None, most=1):
        """A place (page, x, y) where the mask (one pixel per point) crosses printed text."""
        h, w = mask.shape
        r, b = self.r, self.base
        for i in range(400):
            if near and i < 12:
                page, cx, cy = near
            else:
                s = r.choice(list(b.spots.values()))
                page, cx, cy = s.page, s.x + s.w * r.random(), s.base - s.size * .35
            x = int(min(max(cx - w * r.uniform(.25, .75), 14), b.W - w - 14))
            y = int(min(max(cy - h * r.uniform(.3, .7), 14), b.H - h - 14))
            part = self.ink[page - 1][y:y + h, x:x + w]
            if part.shape == mask.shape and self.free(page, x, y, w, h) and (part & mask).sum() >= want and self.clear(page, x, y, mask, most):
                self.crossed.append((page, x, y, w, h))
                self.avoid.append((page, x, y, x + w, y + h))  # one crossing thing in one place
                return page, x, y
        return None


def small_mask(im, w, h):
    return np.array(im.resize((max(1, int(w)), max(1, int(h))), Image.BILINEAR)) > 70


# ------------------------------------------------------------ signatures

def strokes(r):
    """A quick hand: one long wavy line, sometimes a second stroke. Points in a box of 1 by 1."""
    n = 260
    t = np.linspace(0, 1, n)
    f, g = r.uniform(5, 10), r.uniform(4, 9)
    amp = np.interp(t, np.linspace(0, 1, 7), [r.uniform(.3, .46), r.uniform(.12, .4)] + [r.uniform(.05, .28) for _ in range(5)])
    x = .06 + .84 * t + .05 * np.sin(2 * np.pi * f * t + r.uniform(0, 6))
    y = .5 + .08 * np.sin(3 * t + r.random()) + amp * np.sin(2 * np.pi * g * t + r.uniform(0, 6))
    out = [list(zip(x, y))]
    if r.random() < .7:
        a, b = r.uniform(0, .3), r.uniform(.8, 1)
        c = r.uniform(.6, .95)
        out.append([(a + (b - a) * k / 30, c - .12 * math.sin(k / 30 * 3) - r.uniform(0, .01)) for k in range(31)])
    if r.random() < .4:
        q = r.uniform(.1, .7)
        out.append([(q, .1), (q + .05, .9)])
    return out


def signature(ctx):
    r, b = ctx.r, ctx.base
    w, h = r.uniform(105, 190), r.uniform(34, 58)
    col = r.choice([(22, 34, 120), (10, 20, 80), (20, 20, 28), (30, 60, 160), (12, 60, 50)])
    lw = r.uniform(.8, 1.4)
    k = 5
    im = Image.new("L", (round(w * k), round(h * k)), 0)
    g = ImageDraw.Draw(im)
    hand = r.random() < .35
    lines, text = strokes(r), None
    if hand:
        file = r.choice(HANDS)
        text = f"{r.choice('ABDGHJKMNPRSTV')}. {r.choice(['Dhalve', 'Morikar', 'Sutaria', 'Velkari', 'Bhonde', 'Trivane'])}"
        size = h * .62
        while face(file, size * k).getlength(text) > w * k * .92:
            size *= .94
        g.text((w * k * .04, h * k * .66), text, font=face(file, size * k), fill=255, anchor="ls")
        lines = lines[1:2]
    for ln in lines:
        g.line([(x * w * k, y * h * k) for x, y in ln], fill=255, width=max(2, int(lw * k)), joint="curve")
    turn = r.uniform(-7, 7) if hand else 0
    if turn:
        im = im.rotate(turn, resample=Image.BICUBIC)
    near = None
    if b.signs and r.random() < .7:
        p, sx, sy = r.choice(b.signs)
        near = p, sx + r.uniform(40, 80), sy + r.uniform(-2, 7)
    at = ctx.cross(small_mask(im, w, h), 10, near, .17)
    if not at:
        return False
    page, x, y = at
    how = r.choice(["picture", "picture", "annotation"]) if hand else r.choice(["picture", "lines", "annotation", "multiply"])
    if how == "multiply":
        soft = np.array(im.filter(ImageFilter.GaussianBlur(1))).astype(float)[..., None] / 255
        data = jpg(Image.fromarray((255 - (255 - np.array(col)) * soft).astype("uint8")), 88)

        def draw(d):
            with d.pdf.local_context(blend_mode="Multiply"):
                put(d, data, x, y, w, h)
        ctx.plan.append((page, "over", draw))
    elif how in ("lines", "annotation") and not hand:
        ops = [f"q 1 J 1 j {lw:.2f} w {col[0] / 255:.3f} {col[1] / 255:.3f} {col[2] / 255:.3f} RG"]
        dx, dy = (0, 0) if how == "annotation" else (x, b.H - y - h)
        for ln in lines:
            ops += [f"{dx + a * w:.2f} {dy + (1 - c) * h:.2f} {'l' if i else 'm'}" for i, (a, c) in enumerate(ln)] + ["S"]
        ops = "\n".join(ops + ["Q"])
        if how == "annotation":
            ctx.post.append(("ink", page, (x, y, w, h), ops))
        else:
            ctx.plan.append((page, "over", lambda d: d.pdf._out(ops)))
    else:
        rgba = np.zeros((im.height, im.width, 4), "uint8")
        rgba[..., :3], rgba[..., 3] = col, (np.array(im) * r.uniform(.85, 1)).astype("uint8")
        data = png(Image.fromarray(rgba))
        if how == "annotation":
            ctx.post.append(("picture", page, (x, y, w, h), data, "Stamp"))
        else:
            ctx.plan.append((page, "over", lambda d: put(d, data, x, y, w, h)))
    ctx.notes.append(f"signature across printed words ({how})")


# ------------------------------------------------------------ rubber stamps

SAY = [("RECEIVED", "Inward desk"), ("DESPATCHED", "Post room"), ("ENTERED", "Ledger section"), ("SEEN", "Reading room"), ("COPY SENT", "Records wing"), ("POSTED", "Book keeping")]


def ring_text(im, text, cx, cy, rad, px, col, start):
    f = face("arialbd.ttf", px)
    ang = start
    for ch in text:
        w = f.getlength(ch)
        ang += w / 2 / rad
        g = Image.new("RGBA", (px * 2, px * 2), (*col, 0))
        ImageDraw.Draw(g).text((px, px), ch, font=f, fill=(*col, 255), anchor="mm")
        g = g.rotate(-math.degrees(ang), resample=Image.BICUBIC)
        im.alpha_composite(g, (int(cx + rad * math.sin(ang) - px), int(cy - rad * math.cos(ang) - px)))
        ang += w / 2 / rad


def stamp(ctx, layer=None):
    r, b = ctx.r, ctx.base
    a, c = r.choice(SAY)
    day = f"{r.randint(1, 28):02d} {r.choice('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split())} 2026"
    col = r.choice([(176, 24, 40), (28, 56, 156), (18, 112, 72), (112, 36, 132), (190, 70, 20)])
    ang = 0 if r.random() < .3 else r.uniform(-22, 22)
    shape = r.choice(["round", "box", "box", "oval"])
    k = 4
    w, h = {"round": (104, 104), "box": (138, 60), "oval": (140, 72)}[shape]
    drawn = r.random() < .45 and shape != "round"
    im = Image.new("RGBA", (w * k, h * k), (*col, 0))
    g = ImageDraw.Draw(im)
    full = (*col, 255)
    if shape == "round":
        g.ellipse((6, 6, w * k - 7, h * k - 7), outline=full, width=10)
        g.ellipse((88, 88, w * k - 89, h * k - 89), outline=full, width=5)
        ring_text(im, f"{a} * {c.upper()} *", w * k / 2, h * k / 2, w * k / 2 - 48, 38, col, r.uniform(-2, 0))
        g.text((w * k / 2, h * k / 2), day, font=face("arialbd.ttf", 34), fill=full, anchor="mm")
    else:
        if shape == "box":
            g.rectangle((5, 5, w * k - 6, h * k - 6), outline=full, width=11)
        else:
            g.ellipse((5, 5, w * k - 6, h * k - 6), outline=full, width=10)
        g.text((w * k / 2, h * k * .33), a, font=face("arialbd.ttf", 66), fill=full, anchor="mm")
        g.text((w * k / 2, h * k * .59), day, font=face("courbd.ttf", 48), fill=full, anchor="mm")
        g.text((w * k / 2, h * k * .79), c, font=face("arial.ttf", 34), fill=full, anchor="mm")
    turned = im.rotate(ang, expand=True, resample=Image.BICUBIC)
    tw, th = turned.width / k, turned.height / k
    at = ctx.cross(small_mask(turned.split()[3], tw, th), 24, None, .55)
    if not at:
        return False
    page, x, y = at
    solid = r.uniform(.42, .62)
    if drawn:
        cx, cy = x + tw / 2, y + th / 2

        def draw(d):
            with d.pdf.local_context(fill_opacity=solid, stroke_opacity=solid), d.pdf.rotation(ang, cx, cy):
                d.pdf.set_draw_color(*col)
                d.pdf.set_line_width(2.4)
                (d.pdf.rect if shape == "box" else d.pdf.ellipse)(cx - w / 2 + 1, cy - h / 2 + 1, w - 2, h - 2, style="D")
                for t, s, yy, st, fam in ((a, 16, .42, "B", "helvetica"), (day, 11, .65, "B", "courier"), (c, 8.5, .84, "", "helvetica")):
                    d.raw(cx - d.width(t, s, st, fam) / 2, cy - h / 2 + h * yy, t, s, st, col, fam)
        kind = "drawn text"
    else:
        n = np.array(turned).astype(float)
        worn = np.random.default_rng(r.randrange(1 << 30)).random((n.shape[0] // 3 + 1, n.shape[1] // 3 + 1)).repeat(3, 0).repeat(3, 1)[:n.shape[0], :n.shape[1]]
        n[..., 3] *= solid * (worn > r.uniform(.03, .16))
        kind = r.choice(["see-through picture", "see-through picture", "multiplied picture", "annotation"]) if not layer else "see-through picture"
        if kind == "multiplied picture":
            al = n[..., 3:] / 255
            data = jpg(Image.fromarray((255 * (1 - al) + n[..., :3] * al).astype("uint8")), 86)
        else:
            data = png(Image.fromarray(n.astype("uint8")))

        def draw(d):
            with d.pdf.local_context(**({"blend_mode": "Multiply"} if kind == "multiplied picture" else {})):
                put(d, data, x, y, tw, th)
    if kind == "annotation":
        ctx.post.append(("picture", page, (x, y, tw, th), data, "Stamp"))
    elif layer:
        def wrapped(d):
            d.pdf._out(f"/OC /{layer} BDC")
            draw(d)
            d.pdf._out("EMC")
        ctx.plan.append((page, "over", wrapped))
        return page
    else:
        ctx.plan.append((page, "over", draw))
    ctx.notes.append(f"{'level' if ang == 0 else 'tilted'} rubber stamp across printed words ({kind})")


# ------------------------------------------------------------ watermarks

def bottom(ctx, p):
    ys = np.nonzero(ctx.ink[p - 1].any(1))[0]
    return ys[-1] if len(ys) else 300


def watermark(ctx):
    r, b = ctx.r, ctx.base
    kind = r.choice(["diagonal text", "diagonal text", "rows of small text", "level text", "see-through picture", "see-through picture"])
    when = r.choice(["under", "over"])
    col = r.choice([(110, 110, 120), b.t.accent, (190, 70, 70), (60, 90, 170)])
    t = r.choice(["DUPLICATE", "OFFICE COPY", "SPECIMEN", "ARCHIVE", "FOR RECORD", "UNSIGNED COPY"])
    if b.paper != WHITE:
        when = "over"
    al = r.uniform(.08, .17)
    if kind == "see-through picture":
        k = 3
        im = Image.new("L", (360 * k, 360 * k), 0)
        g = ImageDraw.Draw(im)
        g.ellipse((8 * k, 8 * k, 352 * k, 352 * k), outline=255, width=9 * k)
        g.ellipse((44 * k, 44 * k, 316 * k, 316 * k), outline=255, width=3 * k)
        m = r.choice(["leaf", "bars", "star"])
        if m == "bars":
            for i in range(4):
                g.rectangle(((110 + 38 * i) * k, (210 - 26 * i) * k, (136 + 38 * i) * k, 240 * k), fill=255)
        elif m == "star":
            g.polygon([(180 * k + (90 if i % 2 else 42) * k * math.sin(i * math.pi / 5), 160 * k - (90 if i % 2 else 42) * k * math.cos(i * math.pi / 5)) for i in range(10)], fill=255)
        else:
            g.pieslice((90 * k, 70 * k, 270 * k, 250 * k), 100, 260, fill=255)
            g.pieslice((110 * k, 90 * k, 290 * k, 270 * k), 280, 440, fill=255)
        g.text((180 * k, 278 * k), t, font=face("georgiab.ttf", 24 * k), fill=255, anchor="mm")
        im = im.rotate(r.choice([0, 0, 20, 35]), resample=Image.BICUBIC)
        rgba = np.zeros((im.height, im.width, 4), "uint8")
        rgba[..., :3], rgba[..., 3] = col, (np.array(im) * al * 1.1).astype("uint8")
        data = png(Image.fromarray(rgba))
    size, ang, shapes = r.randint(56, 92), r.choice([28, 38, 52, -35]), r.random() < .4

    def draw(d):
        low = min(bottom(ctx, d.n), d.H - 60)
        cy = max(low * .55, 150)
        if kind == "see-through picture":
            s = min(d.W * .72, max(low * 1.05, 260))
            return put(d, data, (d.W - s) / 2, max(10, cy - s / 2), s, s)
        with d.pdf.local_context(fill_opacity=al):
            if kind == "rows of small text":
                with d.pdf.rotation(24, d.W / 2, cy):
                    for i in range(-5, 6):
                        for j in range(-2, 3):
                            d.raw(d.W / 2 + j * 190 + (i % 2) * 90 - 60, cy + i * 62, t, 17, "B", col, "helvetica")
                return
            s = size
            while d.width(t, s, "B", "helvetica") > d.W * (.95 if kind == "diagonal text" else .86):
                s *= .94
            w = d.width(t, s, "B", "helvetica")
            with d.pdf.rotation(ang if kind == "diagonal text" else 0, d.W / 2, cy):
                if shapes:
                    d.pdf._out(outline("arialbd.ttf", t, (d.W - w) / 2, d.H - cy - s * .35, s, col))
                else:
                    d.raw((d.W - w) / 2, cy + s * .35, t, s, "B", col, "helvetica")
    for p in range(1, b.n + 1):
        if p == 1 or r.random() < .8:
            ctx.plan.append((p, when, draw))
    ctx.notes.append(f"watermark {'above' if when == 'over' else 'below'} the text ({kind})")


# ------------------------------------------------------------ logos and charts

def logo(ctx):
    r, k = ctx.r, 4
    word = r.choice(["Hexalune", "Brimsote", "Cordavel", "Fenwicke & Co", "Lunaspar", "Ostrivane"])
    col = r.choice([ctx.base.t.accent, (200, 60, 50), (30, 100, 160), (60, 130, 70)])
    w, h = r.choice([(170, 50), (120, 78)])
    im = Image.new("RGB", (w * k, h * k), ctx.paper)
    g = ImageDraw.Draw(im)
    if h == 50:
        for i in range(3):
            g.arc(((6 + 6 * i) * k, (6 + 6 * i) * k, (44 - 6 * i) * k, (44 - 6 * i) * k), 40 * i, 40 * i + 270, fill=col, width=3 * k)
        g.text((52 * k, 20 * k), word, font=face("georgiab.ttf", 17 * k), fill=col, anchor="lm")
        g.text((52 * k, 37 * k), f"since {r.randint(1951, 2009)}  |  {r.randint(12, 90)} branches", font=face("arial.ttf", 8 * k), fill=(90, 90, 96), anchor="lm")
    else:
        g.polygon([(60 * k, 4 * k), (84 * k, 24 * k), (60 * k, 44 * k), (36 * k, 24 * k)], fill=col)
        g.text((60 * k, 24 * k), word[0], font=face("arialbd.ttf", 22 * k), fill=WHITE, anchor="mm")
        g.text((60 * k, 56 * k), word.upper(), font=face("trebucbd.ttf", 12 * k), fill=col, anchor="mm")
        g.text((60 * k, 70 * k), f"Reg. {r.randint(1000, 9999)}", font=face("arial.ttf", 8 * k), fill=(90, 90, 96), anchor="mm")
    q = r.uniform(.75, 1.05)
    at = ctx.space(w * q, h * q)
    if not at:
        return False
    data = jpg(im, 88) if r.random() < .4 else png(im)
    ctx.plan.append((at[0], "over", lambda d: put(d, data, at[1], at[2], w * q, h * q)))
    ctx.notes.append("logo picture with words and a number")


def chart(ctx):
    r, k = ctx.r, 3
    w, h = r.choice([(240, 140), (210, 150), (300, 120)])
    at = ctx.space(w, h)
    if not at:
        return False
    im = Image.new("RGB", (w * k, h * k), WHITE)
    g = ImageDraw.Draw(im)
    f, fb, big = face("arial.ttf", 8 * k), face("arialbd.ttf", 9 * k), face("arialbd.ttf", 20 * k)
    A, B = ctx.base.t.accent, (214, 140, 44)
    kind = r.choice(["two-colour bar", "ring", "gauge", "area", "number tile"])
    g.rectangle((0, 0, w * k - 1, h * k - 1), outline=(205, 206, 212), width=2)
    g.text((8 * k, 11 * k), r.choice(["Letters answered", "Share of repeat orders", "Tonnes by road", "Days to close"]), font=fb, fill=INK, anchor="lm")
    if kind in ("ring", "gauge"):
        v = r.randint(18, 93)
        R, cx, cy = h * k * .36, w * k * .5, h * k * (.56 if kind == "ring" else .78)
        a0, sweep = (-90, 360) if kind == "ring" else (180, 180)
        g.arc((cx - R, cy - R, cx + R, cy + R), a0, a0 + sweep, fill=(226, 228, 234), width=13 * k)
        g.arc((cx - R, cy - R, cx + R, cy + R), a0, a0 + sweep * v / 100, fill=A, width=13 * k)
        g.text((cx, cy - (0 if kind == "ring" else 8 * k)), f"{v}%", font=big, fill=INK, anchor="mm")
    elif kind == "number tile":
        for i in range(3):
            x = (12 + i * (w - 16) / 3) * k
            g.rectangle((x, 28 * k, x + (w / 3 - 12) * k, (h - 12) * k), fill=[A, B, (90, 120, 150)][i])
            g.text((x + (w / 6 - 6) * k, h * .47 * k), f"{r.randint(12, 980)}", font=big, fill=WHITE, anchor="mm")
            g.text((x + (w / 6 - 6) * k, h * .7 * k), ["sites", "staff", "vans"][i], font=f, fill=WHITE, anchor="mm")
    else:
        lab = r.choice([["2021", "2022", "2023", "2024", "2025"], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]])
        x0, y0, y1 = 28 * k, 26 * k, (h - 18) * k
        for q in (0, 50, 100):
            y = y1 - (y1 - y0) * q / 100
            g.line((x0, y, (w - 8) * k, y), fill=(222, 223, 228), width=2)
            g.text((x0 - 4 * k, y), str(q), font=f, fill=INK, anchor="rm")
        step, pts = ((w - 10) * k - x0) / len(lab), []
        for i, n in enumerate(lab):
            cx = x0 + step * (i + .5)
            a, b = r.randint(20, 92), r.randint(10, 70)
            g.text((cx, y1 + 9 * k), n, font=f, fill=INK, anchor="mm")
            y = y1 - (y1 - y0) * a / 100
            pts.append((cx, y))
            if kind == "two-colour bar":
                g.rectangle((cx - step * .34, y, cx - 2, y1), fill=A)
                g.rectangle((cx + 2, y1 - (y1 - y0) * b / 100, cx + step * .34, y1), fill=B)
            g.text((cx - (step * .17 if kind != "area" else 0), y - 6 * k), str(a), font=f, fill=INK, anchor="mm")
        if kind == "area":
            g.polygon([(pts[0][0], y1)] + pts + [(pts[-1][0], y1)], fill=tuple(int(255 - (255 - c) * .3) for c in A))
            g.line(pts, fill=A, width=2 * k)
    data = jpg(im, 87) if r.random() < .5 else png(im)
    ctx.plan.append((at[0], "over", lambda d: put(d, data, at[1], at[2], w, h)))
    ctx.notes.append(f"chart picture with numbers ({kind})")


def logo_chart(ctx):
    r = ctx.r
    a = [logo, chart] if r.random() < .5 else [chart] if r.random() < .6 else [logo]
    if r.random() < .3:
        a.append(chart if chart not in a else logo)
    n = len(ctx.notes)
    for f in a:
        f(ctx)
    return len(ctx.notes) > n


# ------------------------------------------------------------ dark panels

def dark(ctx):
    r, b = ctx.r, ctx.base
    kind = r.choice(["panel", "tiles", "on a picture"])
    w, h = r.choice([(330, 64), (400, 56), (270, 76)])
    at = ctx.space(w, h)
    if not at:
        return False
    col = r.choice([b.t.accent, (24, 26, 34), (16, 70, 60), (90, 20, 40)])
    say = r.sample([f"Counter {r.randint(1, 9)} is open from 9.30 to {r.choice(['17.00', '18.30'])}", f"Call 00000 {r.randint(10000, 99999)} on working days", "Write to desk@example.com",
                    f"Keep this paper for {r.randint(3, 8)} years", f"Printed in {r.randint(2, 4)} copies"], 3)
    num = [(str(r.randint(3, 980)), t) for t in r.sample(["open files", "replies sent", "visits", "counters", "days a year"], 3)]
    if kind == "on a picture":
        xx = np.linspace(0, 1, w * 2)[None, :, None]
        yy = np.linspace(0, 1, h * 2)[:, None, None]
        a = np.array(col) * (1 - .35 * xx * yy) + 12 * np.sin(xx * 9 + yy * 5)
        a = a + np.random.default_rng(r.randrange(1 << 30)).normal(0, 3, (h * 2, w * 2, 1))
        data = jpg(Image.fromarray(np.clip(a, 0, 150).astype("uint8")), 85)

    def draw(d):
        _, x, y = at
        if kind == "tiles":
            tw = (w - 16) / 3
            for i, (n, t) in enumerate(num):
                d.rect(x + i * (tw + 8), y, tw, h, fill=col)
                d.raw(x + i * (tw + 8) + 10, y + h * .5, n, 17, "B", WHITE)
                d.raw(x + i * (tw + 8) + 10, y + h * .8, t, 8.5, "", (228, 230, 236))
            return
        put(d, data, x, y, w, h) if kind == "on a picture" else d.rect(x, y, w, h, fill=col)
        d.raw(x + 12, y + h * .33, say[0], 11, "B", WHITE)
        d.raw(x + 12, y + h * .59, say[1], 9, "", WHITE)
        d.raw(x + 12, y + h * .84, say[2], 9, "", (222, 226, 236))
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append(f"white text on a dark {kind if kind != 'on a picture' else 'picture'}")


# ------------------------------------------------------------ layers

def layer_off(ctx):
    r, b = ctx.r, ctx.base
    kind = r.choice(["grid", "cut marks", "proof note"])
    page = r.randint(1, b.n)
    name = r.choice(["Page grid", "Press marks", "Proof notes"])

    def draw(d):
        d.pdf._out("/OC /LyA BDC")
        if kind == "grid":
            for i in range(1, 12):
                d.line(i * d.W / 12, 0, i * d.W / 12, d.H, (120, 190, 230), .4)
                d.line(0, i * d.H / 12, d.W, i * d.H / 12, (120, 190, 230), .4)
        elif kind == "cut marks":
            for x, y in ((10, 10), (d.W - 30, 10), (10, d.H - 10), (d.W - 30, d.H - 10)):
                d.line(x, y, x + 20, y, INK, .5)
            d.raw(d.W - 90, d.H - 16, "cut here", 7)
        else:
            d.raw(40, d.H - 24, "Proof 2, page layout only", 9, "I", (0, 120, 200))
        d.pdf._out("EMC")
    ctx.plan.append((page, "over", draw))
    ctx.res.append(("layer", page, "LyA", name, False, False))
    ctx.notes.append(f"switched-off layer that holds only {kind}")


def layer_on(ctx):
    page = stamp(ctx, "LyB")
    if not page:
        return False
    ctx.res.append(("layer", page, "LyB", ctx.r.choice(["Stamps", "Office marks", "Received"]), True, False))
    ctx.notes.append("rubber stamp in a layer that is switched on")


# ------------------------------------------------------------ other things

def highlight(ctx):
    r, b = ctx.r, ctx.base
    how = r.choice(["multiply", "annotation"])
    col = r.choice([(255, 236, 80), (150, 235, 150), (255, 180, 205), (150, 215, 255)])
    ok = [s for s in b.spots.values() if min(s.bg) > 200 and ctx.free(s.page, s.x, s.base - s.size, s.w, s.size)]
    for s in r.sample(ok, min(len(ok), r.randint(2, 5))):
        x, y, w, h = s.x - 2, s.base - s.size * .9, s.w + 4, s.size * 1.2
        if how == "annotation":
            ctx.post.append(("highlight", s.page, (x, y, w, h), col))
        else:
            def draw(d, x=x, y=y, w=w, h=h):
                with d.pdf.local_context(blend_mode="Multiply"):
                    d.rect(x, y, w, h, fill=col)
            ctx.plan.append((s.page, "over", draw))
    ctx.notes.append(f"highlighted values ({how})")


def struck(ctx):
    """An old price struck through with the new one after it: a person and the text both have both."""
    r = ctx.r
    at = ctx.space(300, 60)
    if not at:
        return False
    a, b = r.randint(20, 95) * 10, r.randint(20, 95) * 10
    c = r.choice(["Courier charge", "Copy charge", "Parking charge"])

    def draw(d):
        _, x, y = at
        d.raw(x, y + 14, c, 10, "B")
        d.raw(x + 110, y + 14, f"Rs. {a}.00", 10, "", (110, 110, 118))
        w = d.width(f"Rs. {a}.00", 10)
        d.line(x + 108, y + 10.6, x + 112 + w, y + 10.6, (110, 110, 118), .9)
        d.raw(x + 122 + w, y + 14, f"Rs. {b}.00", 10)
        d.raw(x, y + 36, "Clause seven of the old terms no longer holds.", 9.5)
        d.line(x, y + 32.8, x + d.width("Clause seven of the old terms no longer holds.", 9.5), y + 32.8, INK, .8)
    ctx.plan.append((at[0], "over", draw))
    ctx.notes.append("old price and old clause struck through")


def grey_print(ctx):
    r = ctx.r
    col = r.choice([(165, 165, 172), (175, 175, 180), (150, 156, 166)])
    say = ("Kept by the records wing for the time the office rules ask for. Words in the margin are for sorting only. If a line is hard to read, ask the counter "
           "for a fresh print. Paper weight, ink and size follow the house style. ")
    at = ctx.space(380, 52, low=True)
    if not at:
        return False
    ctx.plan.append((at[0], "over", lambda d: d.para(at[1], at[2] + 9, 380, say * 2, 6.2, 1.35, color=col)))
    ctx.notes.append("light grey small print")


def hatch(ctx):
    """Fine lines behind the text of the page, like safety paper."""
    r, b = ctx.r, ctx.base
    if b.paper != WHITE:
        return False
    c = tuple(int(255 - (255 - v) * .16) for v in b.t.accent)

    def draw(d):
        for i in range(0, int(d.W + d.H), 7):
            d.line(i, 0, i - d.H, d.H, c, .5)
    for p in range(1, b.n + 1):
        ctx.plan.append((p, "under", draw))
    ctx.notes.append("fine slanted lines behind the text, like safety paper")


def photos(ctx):
    r, n = ctx.r, 0
    for _ in range(2):
        w, h = r.choice([(120, 84), (100, 100), (150, 90)])
        at = ctx.space(w, h + 16)
        if not at:
            continue
        yy, xx = np.mgrid[0:h * 3, 0:w * 3]
        hill = h * 3 * (.62 + .12 * np.sin(xx / r.uniform(28, 60) + r.uniform(0, 6)))
        im = np.where((yy < hill)[..., None], np.stack([140 + yy * .3, 180 + yy * .2, 225 - yy * .05], 2), np.stack([70 + xx * .1, 120 - yy * .1, 60 + xx * .05], 2))
        im = im + np.random.default_rng(r.randrange(1 << 30)).normal(0, 7, im.shape)
        pic = Image.fromarray(np.clip(im, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1))
        board = f"GATE {r.randint(1, 9)}"
        g = ImageDraw.Draw(pic)
        g.rectangle((w * 1, h * 1.6, w * 2, h * 2.2), fill=(240, 236, 220), outline=(60, 50, 40), width=3)
        g.text((w * 1.5, h * 1.9), board, font=face("arialbd.ttf", 30), fill=(40, 40, 40), anchor="mm")
        data, cap = jpg(pic, 84), r.choice(["The yard in spring", "Back of the store", "The new road"])

        def draw(d, at=at, data=data, cap=cap, w=w, h=h):
            put(d, data, at[1], at[2], w, h)
            d.raw(at[1], at[2] + h + 11, cap, 8, "I", (90, 90, 96))
        ctx.plan.append((at[0], "over", draw))
        n += 1
    ctx.notes.append("photos with a sign board in them")
    return n > 0


OTHER = [highlight, grey_print, struck, X.barcode, photos, hatch, X.letterhead, highlight, X.form_boxes, X.empty_cover]
