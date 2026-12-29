"""Drawing toolkit: a page canvas that remembers every printed word, its box and which words are facts.
Markup in strings: [[kind|text]] or [[kind|text|replacement]]."""

import re, math, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

W, H = 1654, 2339  # A4 at 200 dpi
FD = "C:/Windows/Fonts/"
FAM = {
    "arial": ("arial.ttf", "arialbd.ttf", "ariali.ttf"),
    "times": ("times.ttf", "timesbd.ttf", "timesi.ttf"),
    "georgia": ("georgia.ttf", "georgiab.ttf", "georgiai.ttf"),
    "verdana": ("verdana.ttf", "verdanab.ttf", "verdanai.ttf"),
    "calibri": ("calibri.ttf", "calibrib.ttf", "calibrii.ttf"),
    "cambria": ("cambria.ttc", "cambriab.ttf", "cambriai.ttf"),
    "courier": ("cour.ttf", "courbd.ttf", "couri.ttf"),
    "tahoma": ("tahoma.ttf", "tahomabd.ttf", "tahoma.ttf"),
    "trebuc": ("trebuc.ttf", "trebucbd.ttf", "trebucit.ttf"),
    "segoe": ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf"),
    "pala": ("pala.ttf", "palab.ttf", "palai.ttf"),
    "consola": ("consola.ttf", "consolab.ttf", "consolai.ttf"),
}


@lru_cache(None)
def font(fam, style, size):
    return ImageFont.truetype(FD + FAM[fam]["rbi".index(style)], size)


TAG = re.compile(r"\[\[(\w+)\|([^\]|]*)(?:\|([^\]]*))?\]\]")


class Page:
    def __init__(s, seed, fam="arial"):
        s.r = random.Random(seed)
        s.fam = fam
        s.im = Image.new("RGB", (W, H), "white")
        s.d = ImageDraw.Draw(s.im)
        s.words, s.facts, s.nline, s.notes = [], [], 0, []
        s.force_dark = False
        s.indic = None
        s.ink = (25, 25, 30)

    # ---- text
    def parse(s, txt):
        """-> list of (word, fact_index or None)"""
        chars, tags, pos = "", [], 0
        for m in TAG.finditer(txt):
            chars += txt[pos : m.start()]
            tags += [None] * (m.start() - pos)
            fi = len(s.facts)
            s.facts.append({"kind": m[1], "text": m[2], "alt": m[3]})
            chars += m[2]
            tags += [fi] * len(m[2])
            pos = m.end()
        chars += txt[pos:]
        tags += [None] * (len(txt) - pos)
        out = []
        for m in re.finditer(r"\S+", chars):
            t = [x for x in tags[m.start() : m.end()] if x is not None]
            out.append((m[0], t[0] if t else None))
        return out

    def width(s, toks, f):
        sp = f.getlength(" ")
        return sum(f.getlength(w) for w, _ in toks) + sp * max(0, len(toks) - 1)

    def _draw(s, x, y, toks, f, fill, line, rec=True):
        sp = f.getlength(" ")
        for w, fi in toks:
            s.d.text((x, y), w, font=f, fill=fill)
            b = f.getbbox(w)
            if rec:
                s.words.append(
                    {
                        "t": w,
                        "box": [x + b[0], y + b[1], x + b[2], y + b[3]],
                        "line": line,
                        "fact": fi,
                    }
                )
            x += f.getlength(w) + sp

    def newline(s):
        s.nline += 1
        return s.nline

    def t(
        s, x, y, txt, size=29, st="r", al="l", fill=None, fam=None, line=None, maxw=None
    ):
        toks = s.parse(txt)
        fam = fam or s.fam
        f = font(fam, st, size)
        while maxw and s.width(toks, f) > maxw and size > 14:
            size -= 1
            f = font(fam, st, size)
        w = s.width(toks, f)
        x0 = x if al == "l" else x - w if al == "r" else x - w / 2
        s._draw(x0, y, toks, f, fill or s.ink, line or s.newline())
        return y + int(size * 1.45)

    def wrap(s, toks, f, w):
        lines, cur = [], []
        for t in toks:
            if cur and s.width(cur + [t], f) > w:
                lines.append(cur)
                cur = []
            cur.append(t)
        if cur:
            lines.append(cur)
        return lines or [[]]

    def para(
        s,
        x,
        y,
        w,
        txt,
        size=29,
        st="r",
        lead=1.5,
        al="l",
        fill=None,
        indent=0,
        gap=0.5,
        fam=None,
    ):
        f = font(fam or s.fam, st, size)
        toks = s.parse(txt)
        if indent:
            toks = [("\0", None)] + toks
        for i, ln in enumerate(s.wrap(toks, f, w - (indent if indent else 0))):
            xx = x
            if ln and ln[0][0] == "\0":
                ln = ln[1:]
                xx = x + indent
            lw = s.width(ln, f)
            if al == "c":
                xx = x + (w - lw) / 2
            s._draw(xx, y, ln, f, fill or s.ink, s.newline())
            y += int(size * lead)
        return y + int(size * gap)

    def kv(s, x, y, k, v, vx, size=29, colon=True, st="r", vst="b", w=None):
        ln = s.newline()
        s.t(x, y, k + (" :" if colon else ""), size, st, line=ln)
        return s.t(vx, y, v, size, vst, line=ln, maxw=w or (W - 120 - vx))

    # ---- shapes
    def line(s, x0, y0, x1, y1, c=(60, 60, 60), w=2):
        s.d.line((x0, y0, x1, y1), fill=c, width=w)

    def rect(s, x0, y0, x1, y1, c=(60, 60, 60), w=2, fill=None):
        s.d.rectangle((x0, y0, x1, y1), outline=c, width=w, fill=fill)

    def table(
        s,
        x,
        y,
        ws,
        rows,
        als=None,
        size=26,
        hdr="grey",
        grid="all",
        pad=10,
        dark=(35, 50, 85),
        bold_last=False,
        lead=1.35,
        line_c=(80, 80, 80),
    ):
        als = als or "l" * len(ws)
        xs = [x]
        for w in ws:
            xs.append(xs[-1] + w)
        if s.force_dark and hdr != "none":
            hdr = "dark"
        for i, row in enumerate(rows):
            head = i == 0 and hdr != "none"
            st = "b" if head or (bold_last and i == len(rows) - 1) else "r"
            f = font(s.fam, st, size)
            cells = [s.wrap(s.parse(str(c)), f, w - 2 * pad) for c, w in zip(row, ws)]
            n = max(len(c) for c in cells)
            h = int(n * size * lead) + 2 * pad
            col = s.ink
            if head and hdr == "dark":
                s.d.rectangle((x, y, xs[-1], y + h), fill=dark)
                col = (255, 255, 255)
                if "white text on dark table header" not in s.notes:
                    s.notes.append("white text on dark table header")
            elif head and hdr == "grey":
                s.d.rectangle((x, y, xs[-1], y + h), fill=(222, 224, 228))
            ids = [s.newline() for _ in range(n)]
            for c, (ls, a) in enumerate(zip(cells, als)):
                for k, toks in enumerate(ls):
                    lw = s.width(toks, f)
                    xx = (
                        xs[c] + pad
                        if a == "l"
                        else xs[c + 1] - pad - lw
                        if a == "r"
                        else (xs[c] + xs[c + 1] - lw) / 2
                    )
                    s._draw(xx, y + pad + int(k * size * lead), toks, f, col, ids[k])
            if grid == "all":
                s.rect(x, y, xs[-1], y + h, line_c)
                for v in xs[1:-1]:
                    s.line(v, y, v, y + h, line_c)
            elif grid == "h":
                s.line(x, y + h, xs[-1], y + h, (150, 150, 150), 1 if not head else 3)
            y += h
        return y

    # ---- standard pieces
    def spec(s, x, y, size=24, al="c", fill=(120, 30, 30), txt="SYNTHETIC SPECIMEN"):
        if s.force_dark:
            f = font(s.fam, "b", size)
            w = f.getlength(txt) + 60
            x0 = x - w / 2 if al == "c" else x - 30 if al == "l" else x - w + 30
            s.d.rectangle((x0, y - 8, x0 + w, y + size * 1.4), fill=(40, 40, 48))
            fill = (255, 255, 255)
            s.notes.append("white text on dark banner")
        return s.t(x, y, txt, size, "b", al, fill)

    def slot(s, x, y, w):
        if not s.indic:
            return y
        txt = {
            "hi": [
                "यह दस्तावेज़ केवल परीक्षण हेतु बनाया गया नमूना है।",
                "कृपया सभी विवरण ध्यान से जाँच लें।",
                "यह प्रति कार्यालय उपयोग के लिए है।",
            ],
            "gu": [
                "આ દસ્તાવેજ ફક્ત ચકાસણી માટે બનાવેલો નમૂનો છે.",
                "કૃપા કરીને બધી વિગતો ધ્યાનથી તપાસો.",
                "આ નકલ કચેરીના ઉપયોગ માટે છે.",
            ],
        }[s.indic]
        f = ImageFont.truetype(FD + "Nirmala.ttc", 32)
        s.d.text((x + w / 2, y), s.r.choice(txt), font=f, fill=s.ink, anchor="ma")
        return y + 62

    # ---- harmless extras
    def layer(s, lay):
        s.im.paste(ImageChops.multiply(s.im, lay))
        s.d = ImageDraw.Draw(s.im)

    def stamp(s, cx, cy, txts, col, ang, shape="round"):
        L = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(L)
        f = font("arial", "b", 30)
        f2 = font("arial", "b", 22)
        if shape == "round":
            for rr, ww in ((135, 6), (100, 3)):
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=col, width=ww)
            for i, t in enumerate(txts):
                d.text(
                    (cx, cy + (i - (len(txts) - 1) / 2) * 34),
                    t,
                    font=f2,
                    fill=col,
                    anchor="mm",
                )
        else:
            w = max(f.getlength(t) for t in txts) / 2 + 28
            h = 24 * len(txts) + 18
            d.rectangle((cx - w, cy - h, cx + w, cy + h), outline=col, width=6)
            for i, t in enumerate(txts):
                d.text(
                    (cx, cy + (i - (len(txts) - 1) / 2) * 44),
                    t,
                    font=f,
                    fill=col,
                    anchor="mm",
                )
        s.layer(
            L.rotate(ang, center=(cx, cy), fillcolor="white", resample=Image.BICUBIC)
        )

    def scribble(s, x, y, w=260, h=70, col=(30, 40, 120), n=9, wd=4):
        pts = [
            (
                x + w * i / n + s.r.uniform(-w / n, w / n) * 0.6,
                y + s.r.uniform(-h, h) * (0.6 if i % 2 else 1) / 2,
            )
            for i in range(n + 1)
        ]
        out = []
        for i in range(len(pts) - 1):  # Catmull-Rom through random points
            p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n, i + 2)]
            for k in range(16):
                t = k / 16
                out.append(
                    tuple(
                        0.5
                        * (
                            2 * p1[j]
                            + (p2[j] - p0[j]) * t
                            + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                            + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t**3
                        )
                        for j in (0, 1)
                    )
                )
        s.d.line(out, fill=col, width=wd, joint="curve")

    def fold(s, y=None, x=None):
        L = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(L)
        if y:
            d.line((0, y, W, y + s.r.randint(-8, 8)), fill=(120, 120, 120), width=5)
        if x:
            d.line((x, 0, x + s.r.randint(-8, 8), H), fill=(130, 130, 130), width=5)
        soft = L.filter(ImageFilter.GaussianBlur(9))
        L = ImageChops.multiply(L.filter(ImageFilter.GaussianBlur(1.2)), soft)
        s.layer(L)

    def watermark(s, txt, shade=218, size=150, ang=38):
        L = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(L)
        d.text(
            (W / 2, H / 2),
            txt,
            font=font("arial", "b", size),
            fill=(shade,) * 3,
            anchor="mm",
        )
        s.layer(L.rotate(ang, fillcolor="white", resample=Image.BICUBIC))
