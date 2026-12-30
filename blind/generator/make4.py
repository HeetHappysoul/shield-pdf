"""Makes blind set 4: 80 changed and 80 honest synthetic PDFs, and the answer key.
Run: uv run python make4.py [first] [count]     (no arguments: everything)"""
import hashlib
import io
import json
import logging
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import pypdf
import pypdfium2 as pdfium
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fpdf.enums import TextMode
from fpdf.pattern import LinearGradient
from PIL import Image, ImageDraw, ImageFilter
from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject, DictionaryObject, FloatObject, NameObject,
                           NumberObject, TextStringObject)

import extras4 as X
from layouts4 import CORE, LAYOUTS, TITLES, WHITE, WIN, Doc, font_files

logging.getLogger("fontTools").setLevel(logging.ERROR)
SEED = 40426
HERE = Path(__file__).parent
OUT, WORK = HERE / "blind-4", HERE / "work4"
KINDS = ["amount", "small amount", "unit", "date", "id", "name", "meaning"]
OWN = ["annotation"] * 4 + ["outline"] * 3 + ["erase"] * 3 + ["add"] * 3 + ["overpaint"] * 2 + ["field"] * 2 + ["shade"] * 3
HONEST = [X.logo, X.chart_pic, X.chart_shapes, X.stamp_pic, X.stamp_drawn, X.wm_text, X.wm_pic, X.dark_panel, X.highlight, X.photo_sign,
          X.small_side, X.letterhead, X.barcode, X.form_boxes, X.empty_cover, X.revisions, X.banner, "same picture", "same scan", "same words"]
EXTRA = [X.logo, X.stamp_pic, X.wm_text, X.photo_sign, X.barcode, X.highlight, X.small_side, X.dark_panel, X.chart_shapes]
LIGHT = [X.logo, X.photo_sign, X.barcode, X.small_side, X.chart_shapes, X.chart_pic, X.dark_panel, X.form_boxes, X.banner]
MAKERS = ["DocuPress 7.1", "OfficeForms 12", "PaperTrail Export 3.4", "LedgerPrint 9", "FormWriter 5.0"]


def style_file(family, style):
    return font_files(family)["RBI".index(style or "R")]


# ------------------------------------------------------------ where things go

class Place:
    """Where the visible value goes, and the box that must hide the stored one."""

    def __init__(self, d, s, text, k=1.0, family=None):
        self.s, self.text, self.family = s, text, family or d.t.family
        self.size = s.size * k
        w = d.width(text, self.size, s.style, self.family)
        if w > s.cw:
            self.size *= s.cw / w
            w = s.cw
        self.w = w
        self.x = s.x if s.align == "L" else s.anchor - (w if s.align == "R" else w / 2)

    def cover(self, wide=False):
        s = self.s
        a, b = min(s.x, self.x) - 1.2, max(s.x + s.w, self.x + self.w) + 1.0
        if wide and s.cw > s.w * 1.15:
            a = {"L": a, "R": s.anchor - s.cw, "C": s.anchor - s.cw / 2}[s.align]
            b = {"L": s.anchor + s.cw, "R": b, "C": s.anchor + s.cw / 2}[s.align]
        return a, s.base - s.size * .84, b - a, s.size * 1.09


def tail(p):
    """Keep the part both values start with and change only the rest, when the rest lines up."""
    s, t = p.s.text, p.text
    if s == t or p.s.align != "L" and abs(p.w - p.s.w) > .4:
        return 0
    i = 0
    while i < min(len(s), len(t)) - 1 and s[i] == t[i]:
        i += 1
    return i


class Pen(BasePen):
    def __init__(self, glyphs, f):
        super().__init__(glyphs)
        self.f, self.o = f, []

    def _p(self, p):
        return "%.3f %.3f" % self.f(*p)

    def _moveTo(self, p):
        self.o.append(self._p(p) + " m")

    def _lineTo(self, p):
        self.o.append(self._p(p) + " l")

    def _curveToOne(self, a, b, c):
        self.o.append(" ".join(map(self._p, (a, b, c))) + " c")

    def _closePath(self):
        self.o.append("h")


@lru_cache(30)
def ttf(file):
    f = TTFont(WIN + file)
    return f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm


def outline(file, text, x, y, size, col):
    """PDF drawing commands for text as plain shapes. y goes up from the bottom."""
    _, gs, cmap, em = ttf(file)
    k, ops = size / em, ["q", "%.3f %.3f %.3f rg" % tuple(c / 255 for c in col)]
    for ch in text:
        g = cmap[ord(ch)]
        pen = Pen(gs, lambda a, b, x=x: (x + a * k, y + b * k))
        gs[g].draw(pen)
        ops += pen.o
        x += gs[g].width * k
    return "\n".join(ops + ["f", "Q"])


def near(col, r, n=3):
    return tuple(max(0, min(255, c + r.randint(-n, 0) if c > 128 else c + r.randint(0, n))) for c in col)


# ------------------------------------------------------------ ways to cover

def text_picture(d, p, r, wide, cut=0, box=None):
    """The visible value as a picture that is laid over the stored one."""
    s = p.s
    x, y, w, h = box or p.cover(wide)
    if cut:
        x2 = p.x + d.width(p.text[:cut], p.size, s.style, p.family) - .25
        w, x = x + w - x2, x2
    dpi = r.choice([100, 150, 200, 300] if s.size >= 10 else [150, 200, 300])
    k = dpi / 72
    W, H = max(8, round(w * k)), max(8, round(h * k))
    im = Image.new("RGB", (W * 4, H * 4), near(s.bg, r) if r.random() < .5 else s.bg)
    f = X.face(style_file(p.family, s.style), p.size * k * 4)
    ImageDraw.Draw(im).text(((p.x + (d.width(p.text[:cut], p.size, s.style, p.family) if cut else 0) - x) * k * 4, (s.base - y) * k * 4),
                            p.text[cut:], font=f, fill=s.color, anchor="ls")
    im = im.resize((W, H), Image.LANCZOS)
    look = r.choice(["PNG", "JPEG", "grain"])
    if look == "grain":
        n = np.array(im).astype(float) + np.random.default_rng(r.randrange(1 << 30)).normal(0, r.uniform(1.5, 4), (H, W, 1))
        im = Image.fromarray(np.clip(n, 0, 255).astype("uint8"))
    X.put(d, X.png(im) if look == "PNG" else X.jpg(im, r.randint(74, 93)), x, y, w, h)
    p.cut = cut
    return f"{'PNG' if look == 'PNG' else 'JPEG'} picture at {dpi} dpi" + (" over the last part only" if cut else " over the whole cell" if wide else "")


def do_picture(d, s, vis, r):
    p = Place(d, s, vis, r.choice([1, 1, .97, 1.04]))
    cut = tail(p) if p.size == s.size and r.random() < .4 else 0
    return text_picture(d, p, r, not cut and r.random() < .3, cut), p


def do_box(d, s, vis, r):
    fam = d.t.family
    if r.random() < .3:
        fam = {"arial": "helvetica", "helvetica": "arial", "times": "timesttf", "timesttf": "times", "calibri": "corbel",
               "tahoma": "verdana", "segoeui": "calibri", "trebuc": "calibri", "georgia": "timesttf"}.get(fam, fam)
        if "\u20b9" in vis and fam in CORE:
            fam = d.t.family
        d.use(fam)
    p = Place(d, s, vis, r.choice([1, 1, .95, 1.05]), fam)
    cut = tail(p) if p.size == s.size and fam == d.t.family and r.random() < .3 else 0
    wide = not cut and r.random() < .3
    x, y, w, h = p.cover(wide)
    off = d.width(vis[:cut], p.size, s.style, fam) if cut else 0
    if cut:
        w, x = x + w - (p.x + off - .25), p.x + off - .25
    col = near(s.bg, r) if r.random() < .4 else s.bg
    edge = wide and s.bg == WHITE and r.random() < .5
    d.rect(x, y, w, h, fill=col, line=(150, 150, 156) if edge else None, lw=.4)
    d.raw(p.x + off, s.base, vis[cut:], p.size, s.style, s.color, fam)
    p.cut = cut
    return "plain box with new text on top" + (", other font" if fam != d.t.family else "") + \
        (" (last part only)" if cut else " (whole cell)" if wide else ""), p


def do_outline(d, s, vis, r):
    p = Place(d, s, vis)
    x, y, w, h = p.cover(r.random() < .3)
    if r.random() < .5:
        d.line(x + h / 2, y + h / 2, x + w - h / 2, y + h / 2, s.bg, h)  # the ends stick out by h / 2
        how = "thick line"
    else:
        d.rect(x, y, w, h, fill=s.bg)
        how = "box"
    d.pdf._out(outline(style_file(p.family, s.style), vis, p.x, d.H - s.base, p.size, s.color))
    return f"{how} in the background colour, new value drawn as letter shapes, not text", p


def do_overpaint(d, s, vis, r):
    p = Place(d, s, vis)
    d.font(s.size, s.style)
    d.pdf.set_text_color(*s.bg)
    d.pdf.set_draw_color(*s.bg)
    for lw in (s.size * .16, s.size * .34):
        d.pdf.set_line_width(lw)
        with d.pdf.local_context(text_mode=TextMode.FILL_STROKE, line_width=lw):
            d.pdf.text(s.x, s.base, s.text)
    d.pdf._out(outline(style_file(p.family, s.style), vis, p.x, d.H - s.base, p.size, s.color))
    return "stored words painted over with thick lettering in the background colour, new value as letter shapes", p


def do_shade(d, s, vis, r):
    p = Place(d, s, vis)
    x, y, w, h = p.cover(r.random() < .3)
    dark = tuple(max(0, c - 14) if sum(s.bg) > 380 else min(255, c + 14) for c in s.bg)
    with d.pdf.use_pattern(LinearGradient(x, y, x + w, y, [s.bg, dark, s.bg])):
        d.pdf.rect(x, y, w, h, style="F")
    k = 300 / 72
    im = Image.new("RGBA", (round(w * k), round(h * k)), (*s.color, 0))
    ImageDraw.Draw(im).text(((p.x - x) * k, (s.base - y) * k), vis, font=X.face(style_file(p.family, s.style), p.size * k), fill=(*s.color, 255), anchor="ls")
    X.put(d, X.png(im), x, y, w, h)
    return "shaded strip with a see-through picture of the new value on it", p


def do_erase(d, s, vis, r):
    """The stored value is longer; the part that must go is covered and nothing is added."""
    st = s.text
    x0 = s.x + d.width(st[:len(st) - len(vis)], s.size, s.style)
    a, y, h = s.x - 1.2, s.base - s.size * .84, s.size * 1.09
    w = x0 - .25 - a - (d.width(" ", s.size, s.style) * .5 if st[len(st) - len(vis) - 1] == " " else 0)
    kind = r.choice(["box", "line", "picture"])
    if kind == "box":
        d.rect(a, y, w, h, fill=s.bg)
    elif kind == "line":
        lw = min(h, w)
        for k in {y + lw / 2, y + h - lw / 2}:
            d.line(a + lw / 2, k, a + w - lw / 2, k, s.bg, lw)
    else:
        X.put(d, X.png(Image.new("RGB", (max(4, round(w * 2)), round(h * 2)), s.bg)), a, y, w, h)
    p = Place(d, s, vis)
    p.x, p.w, p.size = x0, s.x + s.w - x0, s.size
    return f"first part of the stored value hidden by a {kind} in the background colour, nothing added", p


def do_add(d, s, vis, r):
    """The stored value is shorter; the missing first part is drawn beside it."""
    new = vis[:len(vis) - len(s.text)]
    w = d.width(new, s.size, s.style)
    file = style_file(d.t.family, s.style)
    if r.random() < .5:
        d.pdf._out(outline(file, new, s.x - w, d.H - s.base, s.size, s.color))
        how = "letter shapes"
    else:
        k = 300 / 72
        im = Image.new("RGBA", (round((w + 1) * k), round(s.size * 1.1 * k)), (*s.color, 0))
        ImageDraw.Draw(im).text((0, s.size * .85 * k), new, font=X.face(file, s.size * k), fill=(*s.color, 255), anchor="ls")
        X.put(d, X.png(im), s.x - w, s.base - s.size * .85, w + 1, s.size * 1.1)
        how = "a see-through picture"
    p = Place(d, s, vis)
    p.x, p.w, p.size = s.x - w, s.w + w, s.size
    return f"extra characters put in front of the stored value as {how}", p


DRAW = {"picture": do_picture, "box-and-text": do_box, "outline": do_outline, "overpaint": do_overpaint, "shade": do_shade,
        "erase": do_erase, "add": do_add, "same picture": do_picture, "same words": do_box}


def scan(vis_pdf, block, r):
    """A piece of the page as it would look after a trip through a scanner."""
    page, x0, y0, x1, y1 = block
    k = r.choice([130, 150, 180, 200]) / 72
    im = pdfium.PdfDocument(vis_pdf)[page - 1].render(scale=k).to_pil().convert("RGB")
    im = im.crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)))
    paper = r.choice([(253, 251, 245), (247, 247, 248), (250, 247, 238), (255, 255, 255)])
    im = im.rotate(r.uniform(-.45, .45), resample=Image.BICUBIC, fillcolor=WHITE).filter(ImageFilter.GaussianBlur(r.uniform(.3, .6)))
    n = np.array(im).astype(float) * np.array(paper) / 255
    n += np.random.default_rng(r.randrange(1 << 30)).normal(0, r.uniform(2, 6), n.shape[:2] + (1,))
    im = Image.fromarray(np.clip(n, 0, 255).astype("uint8"))
    if r.random() < .3:
        im = im.convert("L")
    return X.jpg(im, r.randint(66, 86))


# ------------------------------------------------------------ last step: pypdf

def num(v):
    return FloatObject(round(v, 3))


def appearance(w, writer, bw, bh, ops, font=None):
    st = DecodedStreamObject()
    st.set_data(ops.encode("latin-1"))
    st.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
               NameObject("/BBox"): ArrayObject([num(0), num(0), num(bw), num(bh)])})
    if font:
        f = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                              NameObject("/BaseFont"): NameObject("/" + font), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})
        st[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): f})})
    return DictionaryObject({NameObject("/N"): writer._add_object(st)})


def rgb(c, op="rg"):
    return "%.3f %.3f %.3f %s" % (*(v / 255 for v in c), op)


def finish(data, post, maker):
    w = pypdf.PdfWriter(clone_from=pypdf.PdfReader(io.BytesIO(data)))
    for job in post:
        kind, page = job[0], w.pages[job[1] - 1]
        x, y, bw, bh = job[2]
        H = float(page.mediabox.height)
        a = DictionaryObject({NameObject("/Type"): NameObject("/Annot"), NameObject("/F"): NumberObject(4),
                              NameObject("/Rect"): ArrayObject([num(x), num(H - y - bh), num(x + bw), num(H - y)])})
        if kind == "highlight":
            col = job[3]
            q = [x, H - y, x + bw, H - y, x, H - y - bh, x + bw, H - y - bh]
            a.update({NameObject("/Subtype"): NameObject("/Highlight"), NameObject("/QuadPoints"): ArrayObject([num(v) for v in q]),
                      NameObject("/C"): ArrayObject([num(c / 255) for c in col])})
            ap = appearance(a, w, bw, bh, f"/G gs {rgb(col)} 0 0 {bw:.2f} {bh:.2f} re f")
            ap["/N"].get_object()[NameObject("/Resources")] = DictionaryObject({NameObject("/ExtGState"): DictionaryObject({
                NameObject("/G"): DictionaryObject({NameObject("/BM"): NameObject("/Multiply")})})})
            a[NameObject("/AP")] = ap
        elif kind == "link":
            a.update({NameObject("/Subtype"): NameObject("/Link"), NameObject("/Border"): ArrayObject([NumberObject(0)] * 3),
                      NameObject("/A"): DictionaryObject({NameObject("/S"): NameObject("/URI"), NameObject("/URI"): TextStringObject("https://www.example.com")})})
        elif kind == "sticky":
            a.update({NameObject("/Subtype"): NameObject("/Text"), NameObject("/Contents"): TextStringObject(job[3]), NameObject("/Name"): NameObject("/Note")})
            a[NameObject("/AP")] = appearance(a, w, bw, bh, f"{rgb((255, 225, 90))} 1 1 {bw - 2} {bh - 2} re f 0.3 G 1 w 4 {bh - 6} m {bw - 4} {bh - 6} l S 4 {bh - 10} m {bw - 4} {bh - 10} l S")
        elif kind == "field":
            text, bg, size, col, at = job[3:]
            tx, ty = at or (5, bh * .3)
            esc = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            a.update({NameObject("/Subtype"): NameObject("/Widget"), NameObject("/FT"): NameObject("/Tx"), NameObject("/T"): TextStringObject("entry1"),
                      NameObject("/V"): TextStringObject(text), NameObject("/DA"): TextStringObject(f"/Helv {size:.2f} Tf {rgb(col)}"),
                      NameObject("/MK"): DictionaryObject({NameObject("/BG"): ArrayObject([num(c / 255) for c in bg])})})
            a[NameObject("/AP")] = appearance(a, w, bw, bh, f"q {rgb(bg)} 0 0 {bw:.2f} {bh:.2f} re f Q /Tx BMC q BT /F1 {size:.2f} Tf {rgb(col)} {tx:.2f} {ty:.2f} Td ({esc}) Tj ET Q EMC", "Helvetica")
        else:  # an annotation that covers a value: free text, or a stamp with letter shapes
            text, bg, size, col, (tx, ty), sub, file = job[3:]
            a[NameObject("/Subtype")] = NameObject("/" + sub)
            back = f"q {rgb(bg)} 0 0 {bw:.2f} {bh:.2f} re f Q "
            if sub == "FreeText":
                a.update({NameObject("/Contents"): TextStringObject(text), NameObject("/DA"): TextStringObject(f"/Helv {size:.2f} Tf {rgb(col)}")})
                esc = text.replace("(", "\\(").replace(")", "\\)")
                a[NameObject("/AP")] = appearance(a, w, bw, bh, back + f"BT /F1 {size:.2f} Tf {rgb(col)} {tx:.2f} {ty:.2f} Td ({esc}) Tj ET", file)
            else:
                a[NameObject("/AP")] = appearance(a, w, bw, bh, back + outline(file, text, tx, ty, size, col))
        ref = w._add_object(a)
        page.setdefault(NameObject("/Annots"), ArrayObject()).append(ref) if "/Annots" in page else page.__setitem__(NameObject("/Annots"), ArrayObject([ref]))
        if kind == "field":
            helv = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"), NameObject("/BaseFont"): NameObject("/Helvetica")})
            w._root_object[NameObject("/AcroForm")] = DictionaryObject({
                NameObject("/Fields"): ArrayObject([ref]), NameObject("/NeedAppearances"): BooleanObject(False),
                NameObject("/DR"): DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/Helv"): helv})})})
    w.metadata = {"/Producer": maker, "/CreationDate": "D:20260401100000Z"}
    b = io.BytesIO()
    w.write(b)
    return b.getvalue()


# ------------------------------------------------------------ one file

def render(data, scale=1.0):
    pdf = pdfium.PdfDocument(data)
    pdf.init_forms()
    return [np.array(p.render(scale=scale, may_draw_forms=True).to_pil().convert("RGB")) for p in pdf]


def squash(t):
    return re.sub(r"\s+", "", t)


def front(s):
    """The amount with one more digit in front, in the same grouping."""
    m = re.fullmatch(r"(\d{1,3})((?:,\d+)*)(\.\d+)?", s)
    if not m:
        return None
    groups = m[2].split(",")[1:]
    full = 3 if not groups or all(len(g) == 3 for g in groups) and len(groups) > 1 else 2
    return "," if len(m[1]) == full else "" if len(m[1]) < full else None


def pick(base, group, trick, kind, r):
    """Choose a fact and its other value: key, stored, visible, kind. None if nothing fits."""
    W, H = base.W, base.H
    keys = [k for k in base.spots if len(k) and base.spots[k].size >= 7.4]
    r.shuffle(keys)
    if len({base.spots[k].page for k in keys}) > 1 and r.random() < .5:  # give later pages a chance
        keys.sort(key=lambda k: -base.spots[k].page)
    for key in keys:
        s, f = base.spots[key], base.facts[key]
        if trick in ("erase", "add"):
            if "meaning" in f.alts and kind == "meaning":
                a, b = sorted([f.value, f.alts["meaning"](r)], key=len)
                if a == b or not b.endswith(a) or (trick == "add" and s.align != "C"):
                    continue
                pair = (b, a) if trick == "erase" else (a, b)
            elif "amount" in f.alts and kind != "meaning" and s.align == "R" and re.fullmatch(r"[\d,.]+", f.value):
                if trick == "erase":
                    v = f.value[1:].lstrip(",")
                    if len(v) < 4 or v[0] in "0." or v[1] == ".":
                        continue
                else:
                    sep = front(f.value)
                    if sep is None:
                        continue
                    v = r.choice("123456789") + sep + f.value
                pair, k2 = (f.value, v), "amount"
                if base.width(v, s.size, s.style) <= s.cw:
                    return key, *pair, k2
                continue
            else:
                continue
            if max(base.width(t, s.size, s.style) for t in pair) <= s.cw:
                return key, *pair, "meaning"
            continue
        if kind not in f.alts:
            continue
        if group == "part-scan":
            if not s.block:
                continue
            _, x0, y0, x1, y1 = base.blocks[s.block]
            if not .05 < (x1 - x0) * (y1 - y0) / (W * H) < .40:
                continue
        if trick in ("annotation", "field") and "\u20b9" in f.value:
            continue
        for _ in range(40):
            v = f.alts[kind](r)
            if v != f.value and base.width(v, s.size, s.style) * .94 <= s.cw and not re.match(r"\D*0(\.0+)?\D*$", v):
                return key, f.value, v, kind
    return None


def region(d, name, r):
    """The block to scan, at times with its neighbours. Nothing is cut through."""
    page, *box = d.blocks[name]
    here = {k: b[1:] for k, b in d.blocks.items() if b[0] == page}
    inside = {name}
    limit = r.choice([.12, .25, .33, .40])
    for _ in range(4):
        near = sorted(set(here) - inside, key=lambda k: abs(here[k][1] - box[1]))
        for k in near:
            new, grown = inside | {k}, None
            while grown != new:
                grown = set(new)
                b = [f(here[j][i] for j in new) for i, f in enumerate((min, min, max, max))]
                new |= {j for j, c in here.items() if c[0] < b[2] and b[0] < c[2] and c[1] < b[3] and b[1] < c[3]}
            if (b[2] - b[0]) * (b[3] - b[1]) <= limit * d.W * d.H:
                inside, box = new, b
                break
        else:
            break
    return (page, *box), tuple(sorted(inside))


def build(job):
    group, i, name = job
    changed = group != "honest"
    for attempt in range(60):
        seed = f"{SEED}-{group}-{i}-{attempt}"
        r = random.Random(seed)
        layout = LAYOUTS[(i + {"picture": 0, "part-scan": 3, "box-and-text": 6, "own": 9, "honest": 2}[group] + attempt // 6) % len(LAYOUTS)]
        base = Doc(seed, layout)
        plain = bytes(base.pdf.output())
        ctx = X.Ctx(base, render(plain), r)
        trick, key, stored, vis, fact, scan_of = None, None, "", "", "", None
        jobs = []
        if changed:
            trick = OWN[i] if group == "own" else group
            fact = KINDS[(i + len(group)) % 7]
            if trick == "erase":
                fact = ["amount", "meaning", "amount"][i % 3]
            if trick == "add":
                fact = ["amount", "meaning", "amount"][i % 3]
            got = pick(base, group, trick, fact, r)
            if not got:
                continue
            key, stored, vis, fact = got
            text = squash("".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(plain)).pages))
            if len(vis) > 5 and fact != "meaning" and squash(vis) in text and trick != "erase":
                continue
            if r.random() < .45:
                jobs = [r.choice(LIGHT)]
        else:
            main = HONEST[i % len(HONEST)]
            if isinstance(main, str):
                trick = main
                got = pick(base, "part-scan" if main == "same scan" else "picture", main, r.choice(KINDS), r)
                if not got:
                    continue
                key = got[0]
                stored = vis = base.facts[key].value
            else:
                jobs = [main]
            if i % 10 in (1, 4, 7) or i in (3, 28, 56):
                more = [e for e in EXTRA if e is not main and not (e is X.wm_text and main is X.wm_pic)]
                jobs += r.sample(more, r.choice([1, 1, 2]))
        # part-scans and covers must not lie on a crossing stamp or mark
        if trick and not changed:
            jobs = [j for j in jobs if j not in (X.stamp_pic, X.wm_text, X.highlight)] or ([X.logo] if jobs else [])
        if trick in ("part-scan", "same scan"):
            for pg, x0, y0, x1, y1 in base.blocks.values():
                ctx.busy[pg - 1][int(y0):int(y1) + 1, int(x0):int(x1) + 1] = True
        if any(j(ctx) is False for j in jobs):
            continue
        break
    else:
        raise RuntimeError(f"no fit for {job}")

    over = {key: stored} if key else {}
    note, where = {}, {}
    post = list(ctx.post)
    probe = Doc(seed, layout, over, plan=[])  # facts at their stored values
    s = probe.spots.get(key)
    ghost = ()
    plan = list(ctx.plan)
    tr = f"{seed}-trick"
    if trick in ("part-scan", "same scan"):
        q = random.Random(tr)
        block, inside = region(probe, s.block, q)
        shown = Doc(seed, layout, {key: vis})
        vs = shown.spots[key]
        piece = scan(bytes(shown.pdf.output()), block, q)
        ghost = inside if q.random() < .5 else ()
        _, x0, y0, x1, y1 = block
        # the scan goes under later extras, which only use empty places
        plan.insert(0, (block[0], "over", lambda d: X.put(d, piece, x0, y0, x1 - x0, y1 - y0)))
        share = (x1 - x0) * (y1 - y0) / (probe.W * probe.H)
        note["how"] = f"scanned picture over {share:.0%} of the page, {'invisible' if ghost else 'ordinary'} text beneath it"
        where["box"] = (vs.x - 1, vs.base - vs.size * .84, vs.w + 2, vs.size * 1.09)
    elif trick in ("annotation", "field"):
        q = random.Random(tr)
        p = Place(probe, s, vis, 1, "helvetica" if trick == "field" else probe.t.family)
        sub = ["FreeText", "Stamp"][i % 2]
        if trick == "annotation" and sub == "FreeText":
            p = Place(probe, s, vis, 1, "helvetica")
        x, y, w, h = p.cover(q.random() < .4)
        at = (p.x - x, y + h - s.base)
        if trick == "field":
            post.append(("field", s.page, (x, y, w, h), vis, s.bg, p.size, s.color, at))
            note["how"] = "filled form field laid over the stored value"
        else:
            post.append(("cover", s.page, (x, y, w, h), vis, s.bg, p.size, s.color, at, sub,
                         "Helvetica" + ("-Bold" if s.style == "B" else "") if sub == "FreeText" else style_file(p.family, s.style)))
            note["how"] = f"{sub} annotation with its own background laid over the stored value"
        where["box"] = (x, y, w, h)
    elif trick:
        def act(d):
            note["how"], p = DRAW[trick](d, s, vis, random.Random(tr))
            where["box"], where["cut"] = p.cover(), getattr(p, "cut", 0)
        plan.insert(0, (s.page, "over", act))
    if trick == "same picture":
        note["pre"] = "picture placed over the same words: "
    if trick == "same words":
        note["pre"] = "same words typed again on a box: "
    if trick == "same scan":
        note["pre"] = "scan that agrees with its text: "

    maker = random.Random(seed + "m").choice(MAKERS)
    data = finish(bytes(Doc(seed, layout, over, plan=plan, ghost=ghost).pdf.output()), post, maker)
    (OUT / name).write_bytes(data)
    # Is the stored value fully hidden? Leave it out and see whether the page looks the same.
    hidden = None
    if trick and trick != "add":
        if trick == "erase":
            hidden = 0
        else:
            other = finish(bytes(Doc(seed, layout, over, omit=key, plan=plan, ghost=ghost, keep=where.get("cut", 0)).pdf.output()), post, maker)
            same = finish(bytes(Doc(seed, layout, over, plan=plan, ghost=ghost, split=key).pdf.output()), post, maker)
            a, b = render(same, 2), render(other, 2)
            hidden = max(int(np.abs(u.astype(int) - v).max()) for u, v in zip(a, b))
    how = note.get("pre", "") + note.get("how", "")
    how = "; also ".join([t for t in [how] + ctx.notes if t]) if trick else ", ".join(ctx.notes)
    box = []
    if changed:
        x, y, w, h = where["box"]
        box = [round(v, 4) for v in (x / probe.W, y / probe.H, (x + w) / probe.W, (y + h) / probe.H)]
    entry = dict(file=name, changed=changed, group=group, how=how, document=TITLES[layout.__name__], fact=fact if changed else "",
                 page=s.page if changed else 0, on_page=vis if changed else "", stored=stored if changed else "", box=box)
    return entry, dict(file=name, trick=str(trick), hidden=hidden, attempt=attempt)


def main():
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    jobs = [(g, i) for g in ("picture", "part-scan", "box-and-text", "own") for i in range(20)] + [("honest", i) for i in range(80)]
    names = [f"b4-{n:03d}.pdf" for n in range(1, 161)]
    random.Random(SEED).shuffle(names)
    jobs = [(g, i, n) for (g, i), n in zip(jobs, names)]
    with ProcessPoolExecutor(14) as pool:
        done = list(pool.map(build, jobs))
    done.sort(key=lambda t: t[0]["file"])
    (OUT / "answers.json").write_text(json.dumps([e for e, _ in done], indent=1, ensure_ascii=False), encoding="utf-8")
    (WORK / "build.json").write_text(json.dumps([b for _, b in done], indent=1), encoding="utf-8")
    (OUT / "SHA256.txt").write_text("".join(f"{hashlib.sha256((OUT / e['file']).read_bytes()).hexdigest()}  {e['file']}\n" for e, _ in done))
    bad = [b for _, b in done if (b["hidden"] or 0) > 6]
    print(len(done), "files; stored value shows through in", bad)


if __name__ == "__main__":
    main()
