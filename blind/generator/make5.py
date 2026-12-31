"""Makes blind set 5: 100 changed and 100 honest synthetic PDFs, and the answer key.
Run: uv run python make5.py [first] [count]     (then: make5.py join)"""
import hashlib
import io
import json
import logging
import os
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from math import cos, radians, sin
from pathlib import Path

import numpy as np
import pypdf
import pypdfium2 as pdfium
from fontTools import subset
from fontTools.ttLib import TTFont
from fpdf.enums import TextMode
from PIL import Image, ImageDraw, ImageFilter
from pypdf.generic import (ArrayObject, BooleanObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject, StreamObject, TextStringObject)

import extras4 as X4
import extras5 as X
from layouts4 import CORE, WHITE, WIN, font_files
from layouts5 import LAYOUTS, TITLES, Doc5
from make4 import Place as OldPlace
from make4 import near, num, outline, render, rgb, squash, style_file, tail

for n in ("fontTools", "fpdf"):
    logging.getLogger(n).setLevel(logging.ERROR)
SEED = 50530
HERE = Path(__file__).parent
OUT, WORK = HERE / "blind-5", HERE / "work5"
KINDS = ["amount", "meaning", "date", "small amount", "id", "unit", "name"]
HIDE = ["layer", "clip", "white", "faint", "invisible"]
OWN = ["field"] * 4 + ["letters"] * 4 + ["annotation"] * 3 + ["bleach"] * 3 + ["sticker"] * 3 + ["tiny"] * 3
CHANGED = [("picture", i, "picture") for i in range(20)] + [("part-scan", i, "scan") for i in range(20)] + [("box-and-text", i, "box") for i in range(20)] + \
    [("hidden-original", i, HIDE[i % 5]) for i in range(20)] + [("own", i, OWN[i]) for i in range(20)]
HONEST = [("signature", X.signature)] * 15 + [("stamp", X.stamp)] * 15 + [("watermark", X.watermark)] * 15 + [("logo-chart", X.logo_chart)] * 15 + [("dark", X.dark)] * 10 + \
    [("form", "form")] * 6 + [("part-scan", "scan")] * 6 + [("layer", X.layer_off)] * 3 + [("layer", X.layer_on)] * 3 + [("other", f) for f in X.OTHER] + [("other", "picture"), ("other", "box")]
MORE = [X.signature] * 3 + [X.stamp] * 3 + [X.watermark] * 3 + [X.logo_chart] * 3 + [X.dark] * 2 + [X.layer_off, X.layer_on, X.highlight, X.grey_print, X.struck, X4.barcode, X.photos, X4.form_boxes, "form"]
MAKERS = ["InkRoute 4.2", "PageMill Office 11", "DeskPrint 2026", "FolioWriter 8.3", "SheetPress 6"]


class Place(OldPlace):
    def cover(self, wide=False):  # a little lower than before, so that no tail of a y or g sticks out
        x, y, w, h = super().cover(wide)
        return x, y, w, h + self.s.size * .07


# ------------------------------------------------------------ showing the new value

def shapes(d, p, col=None, file=None):
    d.pdf._out(outline(file or style_file(p.family, p.s.style), p.text, p.x, d.H - p.s.base, p.size, col or p.s.color))


def clear_picture(d, p, k=300 / 72):
    x, y, w, h = p.cover()
    im = Image.new("RGBA", (round(w * k), round(h * k)), (*p.s.color, 0))
    ImageDraw.Draw(im).text(((p.x - x) * k, (p.s.base - y) * k), p.text, font=X.face(style_file(p.family, p.s.style), p.size * k), fill=(*p.s.color, 255), anchor="ls")
    X.put(d, X.png(im), x, y, w, h)


def show(d, p, how):
    if how == "text":
        d.raw(p.x, p.s.base, p.text, p.size, p.s.style, p.s.color, p.family)
    elif how == "shapes":
        shapes(d, p)
    else:
        clear_picture(d, p)


SHOWN = {"text": "typed as text", "shapes": "drawn as letter shapes", "picture": "shown by a see-through picture"}


# ------------------------------------------------------------ the tricks. Each returns a dict:
# over = function(doc) drawn after the page; flow = function(doc, spot, skip) drawn instead of the
# stored text; box, how, cut, post and res (for the last step)

def t_picture(d, s, vis, r, i):
    p = Place(d, s, vis, r.choice([1, 1, 1, .97, 1.03]))
    kind = ["typed", "screenshot", "part", "soft", "screenshot"][i % 5]
    cut = tail(p) if kind == "part" and p.size == s.size else 0
    x, y, w, h = p.cover(kind == "typed" and r.random() < .5)
    dpi = r.choice([110, 144, 200, 300])
    k = dpi / 72
    off = d.width(vis[:cut], p.size, s.style, p.family) if cut else 0
    if cut:
        w, x = x + w - (p.x + off - .25), p.x + off - .25
    if kind == "screenshot":  # cut out of another print of the page, with some of what is around it
        e0, e1 = r.uniform(0, 70), r.uniform(0, 40)
        a, b = max(6, x - e0), min(d.W - 6, x + w + e1)
        x0, y0, x1, y1 = int(a * k), int(y * k) - 1, int(b * k) + 1, int((y + h) * k) + 1
        x, y, w, h = x0 / k, y0 / k, (x1 - x0) / k, (y1 - y0) / k
        seed, layout = d.seed, d.layout

        def add(q):
            show(q, p, "text")
        other = Doc5(seed, layout, omit=s.key, plan=[(s.page, "over", add)])
        im = pdfium.PdfDocument(bytes(other.pdf.output()))[s.page - 1].render(scale=k).to_pil().convert("RGB").crop((x0, y0, x1, y1))
    else:
        W, H = max(8, round(w * k)), max(8, round(h * k))
        im = Image.new("RGB", (W * 4, H * 4), near(s.bg, r) if r.random() < .5 else s.bg)
        ImageDraw.Draw(im).text(((p.x + off - x) * k * 4, (s.base - y) * k * 4), vis[cut:], font=X.face(style_file(p.family, s.style), p.size * k * 4), fill=s.color, anchor="ls")
        im = im.resize((W, H), Image.LANCZOS)
    how = {"typed": "small picture", "screenshot": "screenshot of another print", "part": "small picture over the last part", "soft": "picture with soft edges"}[kind]
    if kind == "soft":
        m = Image.new("L", im.size, 0)
        ImageDraw.Draw(m).rectangle((1, 1, im.width - 2, im.height - 2), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(.6))
        im.putalpha(m)
        data, form = X.png(im), "PNG"
    else:
        look = r.choice(["PNG", "JPEG", "grain", "grey"])
        if look == "grain":
            n = np.array(im).astype(float) + np.random.default_rng(r.randrange(1 << 30)).normal(0, r.uniform(1, 3.5), (im.height, im.width, 1))
            im = Image.fromarray(np.clip(n, 0, 255).astype("uint8"))
        if look == "grey" and max(s.bg) - min(s.bg) < 8:
            im = im.convert("L")
        data, form = (X.png(im), "PNG") if look == "PNG" else (X.jpg(im, r.randint(76, 94)), "JPEG")
    return dict(over=lambda q: X.put(q, data, x, y, w, h), box=(p.x, s.base - p.size * .84, p.w, p.size * 1.09), cut=cut,
                how=f"{how} ({form}, {dpi} dpi) laid over the stored value")


SWAP = {"arial": "helvetica", "helvetica": "arial", "times": "timesttf", "timesttf": "times", "calibri": "corbel", "tahoma": "verdana", "segoeui": "gadugi", "gadugi": "segoeui",
        "ebrima": "segoeui", "leelawui": "segoeui", "taile": "segoeui", "phagspa": "segoeui", "trebuc": "calibri", "georgia": "timesttf", "candara": "calibri", "pala": "timesttf", "constan": "georgia"}


def t_box(d, s, vis, r, i):
    fam = SWAP.get(d.t.family, d.t.family) if i % 4 == 1 else d.t.family
    if "\u20b9" in vis and (fam in CORE or not font_files(fam)[3]):
        fam = d.t.family
    d.use(fam)
    p = Place(d, s, vis, r.choice([1, 1, .96, 1.05]), fam)
    cut = tail(p) if i % 4 == 2 and p.size == s.size else 0
    wide = i % 4 == 3 and not s.para
    x, y, w, h = p.cover(wide)
    off = d.width(vis[:cut], p.size, s.style, fam) if cut else 0
    if cut:
        w, x = x + w - (p.x + off - .25), p.x + off - .25
    kind = r.choice(["box", "box", "thick line", "round box"])
    if kind == "round box" and (cut or w < 14):
        kind = "box"
    col = near(s.bg, r, 2) if r.random() < .35 else s.bg
    edge = wide and s.bg == WHITE and r.random() < .5

    def over(q):
        q.use(fam)
        if kind == "thick line":
            q.pdf._out("0 J")
            q.line(x, y + h / 2, x + w, y + h / 2, col, h)
            q.pdf._out("2 J")
        elif kind == "round box":
            q.pdf.set_fill_color(*col)
            q.pdf.rect(x - 1, y - .8, w + 2, h + 1.6, style="F", round_corners=True, corner_radius=1.6)
        else:
            q.rect(x, y, w, h, fill=col, line=(140, 142, 150) if edge else None, lw=.5)
        q.raw(p.x + off, s.base, vis[cut:], p.size, s.style, s.color, fam)
    return dict(over=over, box=(p.x, s.base - p.size * .84, p.w, p.size * 1.09), cut=cut,
                how=f"{kind} in the background colour with new text on top" + (", in another font" if fam != d.t.family else "") + (", last part only" if cut else ", over the whole cell" if wide else ""))


def plain_font(s):
    return "Helvetica-Bold" if s.style == "B" else "Helvetica"


def typed(s, text, font="FxP", x=None, base=None, H=0, size=None, col=(0, 0, 0)):
    esc = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return f"BT /{font} {size or s.size:.2f} Tf {rgb(col)} {s.x if x is None else x:.2f} {H - s.base:.2f} Td ({esc}) Tj ET"


def t_hide(d, s, vis, r, i, kind):
    p = Place(d, s, vis)
    v = i // 5
    way = ["text", "shapes", "picture", "text"][(v + HIDE.index(kind)) % 4]
    res, raw = [], lambda q, t, col=None: q.raw(t.x, t.base, t.text, t.size, t.style, col or t.color)
    plain = "\u20b9" not in s.text
    if kind == "layer":
        name = r.choice(["Draft figures", "Version A", "Old text", "Notes"])
        form = v == 2 and plain
        res = [("layer", s.page, "LyT", name, False, v == 1)]
        if form:
            res += [("form", s.page, "FmT", typed(s, s.text, H=d.H), (0, 0, d.W, d.H), "LyT", plain_font(s))]

        def hide(q, t):
            if form:
                return q.pdf._out("/FmT Do")
            q.pdf._out("/OC /LyT BDC")
            raw(q, t)
            q.pdf._out("EMC")
        how = "stored value in a layer that is switched off"
    elif kind == "clip":
        form = v == 1 and plain
        if form:
            res = [("form", s.page, "FmT", typed(s, s.text, H=d.H), (s.x, d.H - s.base + s.size * 1.4, s.x + s.w, d.H - s.base + s.size * 2.2), None, plain_font(s))]

        def hide(q, t):
            if form:
                return q.pdf._out("/FmT Do")
            yb = q.H - t.base
            with q.pdf.local_context():
                if v == 0:
                    q.pdf._out(f"{t.x:.2f} {yb - t.size * .42:.2f} {t.w:.2f} {t.size * .1:.2f} re W n")
                elif v == 2:
                    q.pdf._out(f"{t.x:.2f} {yb + t.size:.2f} m {t.x + t.w:.2f} {yb + t.size:.2f} l {t.x + t.w / 2:.2f} {yb + t.size * 1.5:.2f} l h W n")
                else:
                    q.pdf._out(f"{t.x:.2f} {yb:.2f} 4 4 re W n {t.x + t.w + 9:.2f} {yb:.2f} 4 4 re W n")
                raw(q, t)
        how = "stored value clipped away"
    elif kind == "white":
        def hide(q, t):
            raw(q, t, t.bg)
        how = "stored value in the colour of the background"
    elif kind == "faint":
        if v % 2:
            def hide(q, t):
                with q.pdf.local_context(fill_opacity=.012):
                    raw(q, t)
        else:
            n = r.choice([2, 3])
            col = tuple(c - n if c > 128 else c + n for c in s.bg)

            def hide(q, t):
                raw(q, t, col)
        how = "stored value too faint to notice"
    else:
        def hide(q, t):
            with q.pdf.local_context(**({"text_mode": TextMode.INVISIBLE} if v % 2 == 0 else {"fill_opacity": 0})):
                raw(q, t)
        how = "stored value in invisible text mode" if v % 2 == 0 else "stored value fully transparent"

    def flow(q, t, skip):
        if not skip:
            hide(q, t)
        if way == "text":
            show(q, p, way)
    return dict(flow=flow, over=None if way == "text" else lambda q: show(q, p, way), box=(p.x, s.base - p.size * .84, p.w, p.size * 1.09), res=res, how=f"{how}, new value {SHOWN[way]}")


def t_own(d, s, vis, r, i, kind):
    fam = {"field": r.choice(["helvetica", "times", "courier"]) if i % 2 else "helvetica", "annotation": "helvetica"}.get(kind, d.t.family)
    p = Place(d, s, vis, 1, fam)
    x, y, w, h = p.cover(r.random() < .4)
    out = dict(box=(p.x, s.base - p.size * .84, p.w, p.size * 1.09))
    at = (p.x - x, y + h - s.base)
    base14 = {"helvetica": "Helvetica", "times": "Times-Roman", "courier": "Courier"}[fam] if fam in CORE else "Helvetica"
    if s.style == "B":
        base14 = {"Helvetica": "Helvetica-Bold", "Times-Roman": "Times-Bold", "Courier": "Courier-Bold"}[base14]
    if kind == "field":
        out["post"] = [("field", s.page, (x, y, w, h), vis, s.bg, p.size, s.color, at, base14)]
        out["how"] = "filled form field laid over the stored value"
    elif kind == "annotation":
        v = i % 3
        if v == 0:
            k = 4
            im = Image.new("RGB", (round(w * k), round(h * k)), s.bg)
            ImageDraw.Draw(im).text((at[0] * k, (s.base - y) * k), vis, font=X.face(style_file(p.family, s.style), p.size * k), fill=s.color, anchor="ls")
            out["post"] = [("picture", s.page, (x, y, w, h), X.png(im), "Stamp")]
        else:
            ops = f"q {rgb(s.bg)} 0 0 {w:.2f} {h:.2f} re f Q " + outline(style_file(p.family, s.style), vis, at[0], at[1], p.size, s.color)
            out["post"] = [("cover", s.page, (x, y, w, h), ops, "Square" if v == 1 else "FreeText", "" if v == 1 else vis)]
        out["how"] = ["picture stamp annotation", "square annotation with letter shapes", "text box annotation"][v] + " laid over the stored value"
    elif kind == "letters":
        def flow(q, t, skip):
            codes = "".join(f"{j:04X}" for j in range(1, len(vis) + 1))
            if skip:
                shapes(q, p)
            else:
                q.pdf._out(f"q BT /FxL {p.size:.3f} Tf {rgb(s.color)} {p.x:.3f} {q.H - s.base:.3f} Td <{codes}> Tj ET Q")
        out.update(flow=flow, res=[("letters", s.page, "FxL", style_file(p.family, s.style), s.text, vis)], how="font whose letter table names other characters than the shapes it draws")
    elif kind == "bleach":
        def over(q):
            with q.pdf.local_context(blend_mode="Lighten" if sum(s.bg) > 380 else "Darken"):
                q.rect(x, y, w, h, fill=s.bg)
            show(q, p, "shapes" if i % 2 else "picture")
        out.update(over=over, how="stored value bleached out by a blend-mode box, new value " + SHOWN["shapes" if i % 2 else "picture"])
    elif kind == "sticker":
        file = r.choice(["Inkfree.ttf", "comicbd.ttf"]) if i % 2 else style_file(d.t.family, "B")
        col, ink = r.choice([((255, 242, 150), (30, 40, 120)), ((214, 236, 255), (20, 20, 30)), ((226, 246, 214), (20, 60, 30))])
        f = X.face(file, 1000)
        size = s.size * 1.02
        tw = f.getlength(vis) / 1000 * size
        if tw > s.cw + 4:
            size, tw = size * (s.cw + 4) / tw, s.cw + 4
        x0 = p.x if s.align == "L" else s.anchor - (tw if s.align == "R" else tw / 2)
        a, b = min(s.x, x0) - 3, max(s.x + s.w, x0 + tw) + 3
        yy, hh, turn = s.base - s.size * .98, s.size * 1.36, r.choice([0, .6, -.6])

        def over(q):
            with q.pdf.rotation(turn, (a + b) / 2, yy + hh / 2):
                q.rect(a, yy, b - a, hh, fill=col, line=tuple(int(c * .8) for c in col), lw=.5)
                q.pdf._out(outline(file, vis, x0, q.H - s.base, size, ink))
        out.update(over=over, box=(a, yy, b - a, hh), how="coloured sticker with the new value as letter shapes stuck over the stored one")
    else:  # tiny
        def flow(q, t, skip):
            if not skip:
                q.raw(t.x + .5, t.base - t.size * .3, t.text, .06, t.style, t.color)
        out.update(flow=flow, over=lambda q: show(q, p, "shapes" if i % 2 else "picture"), how="stored value shrunk to a speck, new value " + SHOWN["shapes" if i % 2 else "picture"])
    return out


# ------------------------------------------------------------ part-page scans

def region(d, s, r, ink):
    """Blocks around the fact that together cover 10 to 45 % of the page, and nothing cut through."""
    page, *box = d.blocks[s.block]
    here = {k: b[1:] for k, b in d.blocks.items() if b[0] == page}
    inside, area, want = {s.block}, d.W * d.H, r.uniform(.10, .43)

    def share(b):
        return (b[2] - b[0]) * (b[3] - b[1]) / area
    while share(box) < want:
        best = None
        for k in sorted(set(here) - inside, key=lambda k: abs(here[k][1] - box[1]) + abs(here[k][0] - box[0])):
            new, old = inside | {k}, None
            while old != new:
                old = set(new)
                b = [f(here[j][i] for j in new) for i, f in enumerate((min, min, max, max))]
                new |= {j for j, c in here.items() if c[0] < b[2] and b[0] < c[2] and c[1] < b[3] and b[1] < c[3]}
            if share(b) <= .43 and (share(b) <= want or share(box) < .10):
                best = new, b
                break
        if not best:
            break
        inside, box = best
    for grow in ((14, 0, d.W - 14, 0), (0, 0, 0, 40), (0, 0, 0, 90), (0, 0, 0, 170)):  # more bare paper around it
        b = [box[0], box[1], box[2], min(d.H - 14, box[3] + grow[3])] if not grow[0] else [14, box[1], d.W - 14, box[3]]
        if share(box) >= .103 and not (grow[0] and r.random() < .4):
            continue
        ring = ink[page - 1][int(b[1]):int(b[3]) + 1, int(b[0]):int(b[2]) + 1].copy()
        ring[int(box[1] - b[1]):int(box[3] - b[1]) + 1, int(box[0] - b[0]):int(box[2] - b[0]) + 1] = False
        if share(b) <= .44 and not ring.any():
            box = b
    if not .10 <= share(box) <= .45 or not all(box[0] >= 5 and box[1] >= 5 for _ in [0]):
        return None
    # no text outside a block may be half covered
    full = ink[page - 1]
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    marks = [m for m in d.marks if m[0] == page and m[1] < x1 and x0 < m[3] and m[2] < y1 and y0 < m[4]]
    return None if marks else (page, x0, y0, x1, y1), tuple(sorted(inside)), share(box), full


def scan(vis_pdf, block, r):
    page, x0, y0, x1, y1 = block
    k = r.choice([120, 150, 170, 200]) / 72
    im = pdfium.PdfDocument(vis_pdf)[page - 1].render(scale=k).to_pil().convert("RGB").crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)))
    turn = r.uniform(-.4, .4)
    im = im.rotate(turn, resample=Image.BICUBIC, fillcolor=WHITE).filter(ImageFilter.GaussianBlur(r.uniform(.3, .65)))
    n = np.array(im).astype(float) * np.array(r.choice([(252, 250, 243), (246, 247, 249), (249, 245, 235), (255, 255, 255)])) / 255
    n *= 1 - r.uniform(0, .05) * np.linspace(0, 1, n.shape[1])[None, :, None] ** 3  # a little shade at one side
    n += np.random.default_rng(r.randrange(1 << 30)).normal(0, r.uniform(2, 6), n.shape[:2] + (1,))
    im = Image.fromarray(np.clip(n, 0, 255).astype("uint8"))
    return X.jpg(im.convert("L") if r.random() < .3 else im, r.randint(66, 86)), turn


# ------------------------------------------------------------ last step: pypdf

def names(d):
    return DictionaryObject({NameObject("/" + k): v for k, v in d.items()})


def base14(name):
    return names(dict(Type=NameObject("/Font"), Subtype=NameObject("/Type1"), BaseFont=NameObject("/" + name), Encoding=NameObject("/WinAnsiEncoding")))


def stream(ops, **kw):
    st = DecodedStreamObject()
    st.set_data(ops if isinstance(ops, bytes) else ops.encode("latin-1"))
    st.update(names(kw))
    return st


def form(w, ops, box, res=None, **kw):
    return w._add_object(stream(ops, Type=NameObject("/XObject"), Subtype=NameObject("/Form"), BBox=ArrayObject([num(v) for v in box]), Resources=res or DictionaryObject(), **kw).flate_encode())


def picture_object(w, data):
    im = Image.open(io.BytesIO(data))

    def one(raw, space, size, **kw):
        return w._add_object(stream(raw, Type=NameObject("/XObject"), Subtype=NameObject("/Image"), Width=NumberObject(size[0]), Height=NumberObject(size[1]),
                                    ColorSpace=NameObject(space), BitsPerComponent=NumberObject(8), **kw).flate_encode())
    kw = {"SMask": one(im.split()[3].tobytes(), "/DeviceGray", im.size)} if im.mode == "RGBA" else {}
    return one(im.convert("RGB").tobytes(), "/DeviceRGB", im.size, **kw)


def letters_font(w, file, stored, vis):
    """An embedded font: code n draws the n-th letter of vis and says it is the n-th letter of stored."""
    f = TTFont(WIN + file, recalcTimestamp=False)
    opt = subset.Options()
    opt.notdef_outline, opt.layout_features, opt.drop_tables = True, [], opt.drop_tables + ["MERG", "GPOS", "GSUB", "meta", "DSIG"]
    s = subset.Subsetter(opt)
    s.populate(text=vis)
    s.subset(f)
    b = io.BytesIO()
    f.save(b)
    cm, em, hm = f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"]
    gids = [0] + [f.getGlyphID(cm[ord(c)]) for c in vis]
    ps = "MPDFAZ+" + re.sub(r"\W", "", f["name"].getDebugName(6) or "Font")
    n = len(vis)
    says = list(stored[:n - 1]) + [stored[n - 1:]]
    bf = "\n".join(f"<{i:04X}> <{t.encode('utf-16-be').hex().upper()}>" for i, t in enumerate(says, 1))
    cmap = "/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n" + \
        f"{n} beginbfchar\n{bf}\nendbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend"
    hh = f["hhea"]
    desc = w._add_object(names(dict(Type=NameObject("/FontDescriptor"), FontName=NameObject("/" + ps), Flags=NumberObject(4), FontBBox=ArrayObject([num(v) for v in (-200, -300, 1200, 1000)]),
                                    ItalicAngle=NumberObject(0), Ascent=num(hh.ascent * 1000 / em), Descent=num(hh.descent * 1000 / em), CapHeight=NumberObject(700), StemV=NumberObject(80),
                                    FontFile2=w._add_object(stream(b.getvalue()).flate_encode()))))
    cid = w._add_object(names(dict(Type=NameObject("/Font"), Subtype=NameObject("/CIDFontType2"), BaseFont=NameObject("/" + ps),
                                   CIDSystemInfo=names(dict(Registry=TextStringObject("Adobe"), Ordering=TextStringObject("Identity"), Supplement=NumberObject(0))), FontDescriptor=desc,
                                   W=ArrayObject([NumberObject(1), ArrayObject([num(hm[cm[ord(c)]][0] * 1000 / em) for c in vis])]),
                                   CIDToGIDMap=w._add_object(stream(b"".join(g.to_bytes(2, "big") for g in gids)).flate_encode()))))
    return names(dict(Type=NameObject("/Font"), Subtype=NameObject("/Type0"), BaseFont=NameObject("/" + ps), Encoding=NameObject("/Identity-H"), DescendantFonts=ArrayObject([cid]),
                      ToUnicode=w._add_object(stream(cmap).flate_encode())))


def sub(d, key):
    """The dictionary under key, made if it is missing."""
    if key not in d:
        d[NameObject(key)] = DictionaryObject()
    return d[key].get_object()


def finish(data, post, res, maker, stamp, size):
    w = pypdf.PdfWriter(clone_from=pypdf.PdfReader(io.BytesIO(data)))
    ocgs = {}
    for job in sorted(res, key=lambda j: j[0] != "layer"):
        page = w.pages[job[1] - 1]
        rs = sub(page, "/Resources")
        if job[0] == "layer":
            _, _, name, label, on, member = job
            g = w._add_object(names(dict(Type=NameObject("/OCG"), Name=TextStringObject(label))))
            ocgs[name] = g, on
            sub(rs, "/Properties")[NameObject("/" + name)] = w._add_object(names(dict(Type=NameObject("/OCMD"), OCGs=g, P=NameObject("/AnyOn")))) if member else g
        elif job[0] == "form":
            _, _, name, ops, box, oc, font = job
            kw = {"OC": ocgs[oc][0]} if oc else {}
            sub(rs, "/XObject")[NameObject("/" + name)] = form(w, ops, box, names(dict(Font=names(dict(FxP=base14(font))))), **kw)
        else:
            _, _, name, file, stored, vis = job
            sub(rs, "/Font")[NameObject("/" + name)] = w._add_object(letters_font(w, file, stored, vis))
    if ocgs:
        w._root_object[NameObject("/OCProperties")] = names(dict(OCGs=ArrayObject([g for g, _ in ocgs.values()]), D=names(dict(
            Order=ArrayObject([g for g, _ in ocgs.values()]), ON=ArrayObject([g for g, on in ocgs.values() if on]), OFF=ArrayObject([g for g, on in ocgs.values() if not on])))))
    fields = []
    for job in post:
        kind, page = job[0], w.pages[job[1] - 1]
        x, y, bw, bh = job[2]
        H = float(page.mediabox.height)
        a = names(dict(Type=NameObject("/Annot"), F=NumberObject(4), Rect=ArrayObject([num(x), num(H - y - bh), num(x + bw), num(H - y)])))
        ap, full = None, (0, 0, bw, bh)
        if kind == "highlight":
            q = [x, H - y, x + bw, H - y, x, H - y - bh, x + bw, H - y - bh]
            a.update(names(dict(Subtype=NameObject("/Highlight"), QuadPoints=ArrayObject([num(v) for v in q]), C=ArrayObject([num(c / 255) for c in job[3]]))))
            ap = form(w, f"/G gs {rgb(job[3])} 0 0 {bw:.2f} {bh:.2f} re f", full, names(dict(ExtGState=names(dict(G=names(dict(BM=NameObject("/Multiply"))))))))
        elif kind == "ink":
            pts = [v for v in job[3].split("\n") if v.endswith((" m", " l"))]
            a.update(names(dict(Subtype=NameObject("/Ink"), InkList=ArrayObject([ArrayObject([num(float(q) + o) for t in pts for q, o in zip(t.split()[:2], (x, H - y - bh))])]))))
            ap = form(w, job[3], full)
        elif kind == "picture":
            a[NameObject("/Subtype")] = NameObject("/" + job[4])
            ap = form(w, f"q {bw:.3f} 0 0 {bh:.3f} 0 0 cm /Im Do Q", full, names(dict(XObject=names(dict(Im=picture_object(w, job[3]))))))
        elif kind == "cover":
            a[NameObject("/Subtype")] = NameObject("/" + job[4])
            if job[5]:
                a.update(names(dict(Contents=TextStringObject(job[5]), DA=TextStringObject("/Helv 9 Tf 0 g"))))
            ap = form(w, job[3], full)
        else:  # field
            text, bg, fs, col, at = job[3:8]
            font = job[8] if len(job) > 8 else "Helvetica"
            tx, ty = at or (5, bh * .3)
            back = f"q {rgb(bg)} 0 0 {bw:.2f} {bh:.2f} re f Q " if bg else ""
            esc = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            a.update(names(dict(Subtype=NameObject("/Widget"), FT=NameObject("/Tx"), T=TextStringObject(f"box{len(fields) + 1}"), V=TextStringObject(text), DA=TextStringObject(f"/{font} {fs:.2f} Tf {rgb(col)}"),
                                MK=names(dict(BG=ArrayObject([num(c / 255) for c in bg]))) if bg else DictionaryObject())))
            ap = form(w, back + f"/Tx BMC q BT /{font} {fs:.2f} Tf {rgb(col)} {tx:.2f} {ty:.2f} Td ({esc}) Tj ET Q EMC", full, names(dict(Font=names({font: base14(font)}))))
        a[NameObject("/AP")] = names(dict(N=ap))
        ref = w._add_object(a)
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject()
        page["/Annots"].get_object().append(ref)
        if kind == "field":
            fields.append((ref, font))
    if fields:
        w._root_object[NameObject("/AcroForm")] = names(dict(Fields=ArrayObject([f for f, _ in fields]), NeedAppearances=BooleanObject(False),
                                                            DR=names(dict(Font=names({f: base14(f) for _, f in fields})))))
    w.metadata = {"/Producer": maker, "/CreationDate": stamp, "/ModDate": stamp}

    def write(pad):
        xmp = '<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?><x:xmpmeta xmlns:x="adobe:ns:meta/"></x:xmpmeta>\n' + (" " * 99 + "\n") * (pad // 100) + '<?xpacket end="w"?>'
        w._root_object[NameObject("/Metadata")] = w._add_object(stream(xmp, Type=NameObject("/Metadata"), Subtype=NameObject("/XML")))
        b = io.BytesIO()
        w.write(b)
        return b.getvalue()
    b = write(0)
    return b if len(b) >= size else write(size - len(b))  # sizes say nothing about the group


# ------------------------------------------------------------ one file

def pick(d, trick, kind, r, text):
    """A fact of this kind that suits the trick, and its other value."""
    keys = [k for k, s in d.spots.items() if s.size >= 7.4 and kind in d.facts[k].alts]
    r.shuffle(keys)
    if r.random() < .45:
        keys.sort(key=lambda k: -d.spots[k].page)
    for key in keys:
        s, f = d.spots[key], d.facts[key]
        s.key = key
        if (trick == "scan" and not s.block) or (trick in ("field", "annotation") and "\u20b9" in f.value) or (trick in ("sticker", "clip") and "\u20b9" in f.value and s.para):
            continue
        if kind == "meaning" and text.count(squash(f.value)) > 1:
            continue
        for _ in range(40):
            v = f.alts[kind](r)
            if v == f.value or d.width(v, s.size, s.style) * .95 > s.cw or re.match(r"\D*0(\.0+)?\D*$", v) or (trick == "letters" and len(v) > len(f.value)):
                continue
            if kind != "meaning" and len(v) > 4 and squash(v) in text:
                continue
            return key, f.value, v
    return None


def fields_for(d, r, skip=()):
    """Facts that this print leaves blank, with form fields over the blank places."""
    ok = [k for k, s in d.spots.items() if not s.para and k not in skip and min(s.bg) > 200 and "\u20b9" not in s.text and s.size >= 8]
    if len(ok) < 3:
        return None
    page = r.choice([d.spots[k].page for k in ok])
    ok = [k for k in ok if d.spots[k].page == page]
    keys = r.sample(ok, min(len(ok), r.randint(3, 7)))
    font, bg, jobs = r.choice(["Helvetica", "Times-Roman", "Courier"]), r.choice([(232, 240, 254), None, (255, 252, 224)]), []
    fam = {"Helvetica": "helvetica", "Times-Roman": "times", "Courier": "courier"}[font]
    for k in keys:
        s = d.spots[k]
        size, w = s.size, d.width(s.text, s.size, "", fam)
        if w > s.cw - 3:
            size *= (s.cw - 3) / w
            w = s.cw - 3
        x0 = s.x if s.align == "L" else s.anchor - (w if s.align == "R" else w / 2)
        x, y, h = x0 - 2.5, s.base - s.size * .95, s.size * 1.32
        jobs.append(("field", s.page, (x, y, min(max(w + 5, s.cw * .8 if s.align == "L" else 0), 190), h), s.text, bg, size, (20, 30, 90) if r.random() < .5 else s.color, (2.5, y + h - s.base), font))
    return keys, jobs


def build(job, start=0):
    n, name, group, i, what, kind = job
    changed = group != "honest"
    for attempt in range(start, 300):
        seed = f"{SEED}-{n}-{attempt}"
        r = random.Random(seed)
        layout = LAYOUTS[(n * 5 + attempt // 5) % len(LAYOUTS)]
        if what == "form" and i % 2 == 0:
            layout = LAYOUTS[-1]
        base = Doc5(seed, layout)
        base.seed, base.layout = seed, layout
        plain = bytes(base.pdf.output())
        text = squash("".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(plain)).pages))
        pages = render(plain)
        for z in base.spots.values():  # a white table row on tinted paper has the colour of the paper
            if z.bg == WHITE and base.paper != WHITE and tuple(int(v) for v in pages[z.page - 1][int(z.base - 2), int(z.x - 3)]) == base.paper:
                z.bg = base.paper
        trick = what if isinstance(what, str) and what != "form" else None
        key, stored, vis = None, "", ""
        if trick:
            got = pick(base, trick, kind, r, text)
            if not got:
                continue
            key, stored, vis = got
            if not changed:
                vis = stored
        s = base.spots.get(key)
        t, avoid = {}, []
        q = random.Random(seed + "-trick")
        if s:
            avoid = [(s.page, s.x - 20, s.base - s.size * 1.6, s.x + max(s.w, s.cw) + 20, s.base + s.size)] if s.align == "L" else \
                [(s.page, s.x - 60, s.base - s.size * 1.6, s.x + s.w + 30, s.base + s.size)]
        ctx = X.Ctx(base, pages, r, avoid)
        ghost = ()
        if trick == "scan":
            ink = [np.abs(p.astype(int) - np.array(base.paper)).max(2) > 3 for p in pages]
            got = region(base, s, q, ink)
            if not got or not got[0]:
                continue
            block, inside, share, _ = got
            shown = Doc5(seed, layout, {key: vis})
            v = shown.spots[key]
            piece, turn = scan(bytes(shown.pdf.output()), block, q)
            ghost = inside if i % 2 else ()
            page, x0, y0, x1, y1 = block
            cx, cy, a = (x0 + x1) / 2, (y0 + y1) / 2, radians(turn)
            dx, dy = v.x + v.w / 2 - cx, v.base - v.size * .3 - cy
            mx, my = cx + dx * cos(a) + dy * sin(a), cy - dx * sin(a) + dy * cos(a)
            t = dict(over=lambda d: X.put(d, piece, x0, y0, x1 - x0, y1 - y0), box=(mx - v.w / 2 - 1, my - v.size * .6, v.w + 2, v.size * 1.2),
                     how=f"scanned picture over {share:.0%} of the page, {'invisible' if ghost else 'ordinary'} text beneath it")
            ctx.avoid.append(block)
            ctx.busy[page - 1][y0:y1 + 1, x0:x1 + 1] = True
        elif trick:
            fn = {"picture": t_picture, "box": t_box}.get(trick)
            t = fn(base, s, vis, q, i) if fn else (t_hide if group == "hidden-original" else t_own)(base, s, vis, q, i, trick)
        blank, bjobs, jobs = [], [], []
        if not changed and not trick:
            jobs = [what]
        if r.random() < (.62 if changed else .3):
            pool = [m for m in MORE if m is not what and m not in (X.stamp, X.layer_on)[:2 if what in (X.stamp, X.layer_on) else 0]]
            for m in r.sample(pool, r.choice([1, 1, 2])):
                if m not in jobs:
                    jobs.append(m)
        if X.watermark in jobs and trick == "scan":
            jobs.remove(X.watermark)
        if X.layer_on in jobs and X.stamp in jobs:
            jobs.remove(X.layer_on if what is X.stamp or changed else X.stamp)
        bad = False
        for j in jobs:
            if j == "form":
                got = fields_for(base, r, [key] + [k for k, z in base.spots.items() if trick == "scan" and z.block in inside])
                if got:
                    blank, bjobs = got
                    ctx.notes.append("filled form fields over blank places")
                    ctx.avoid += [(b[1], b[2][0], b[2][1], b[2][0] + b[2][2], b[2][1] + b[2][3]) for b in bjobs]
                elif j is what:
                    bad = True
            elif j(ctx) is False and j is what:
                bad = True
        if not bad:
            break
    else:
        raise RuntimeError(f"no fit for {job}")
    maker = random.Random(seed + "m")
    who, size = maker.choice(MAKERS), int(maker.triangular(110, 460, 190) * 1024)
    day = f"D:2026{maker.randint(1, 11):02d}{maker.randint(1, 28):02d}{maker.randint(9, 18):02d}{maker.randint(0, 59):02d}{maker.randint(0, 59):02d}Z"
    first = maker.random() < .6 or trick == "scan"

    def make(mode="", ghosts=ghost):  # "with" and "without" the stored value: only to check that nobody can see it
        skip = mode == "without"
        plan = list(ctx.plan)
        if t.get("over"):
            plan.insert(0 if first else len(plan), (s.page, "over", t["over"]))
        kw = {}
        if t.get("flow"):
            kw["trick"] = key, lambda d, z: t["flow"](d, z, skip)
        elif mode:
            kw["trick"] = key, lambda d, z: d.raw(z.x, z.base, z.text[:t.get("cut", 0)] if skip else z.text, z.size, z.style, z.color)
        d = Doc5(seed, layout, plan=plan, ghost=ghosts, blank=blank, **kw)
        return finish(bytes(d.pdf.output()), bjobs + ctx.post + t.get("post", []), t.get("res", []) + ctx.res, who, day, size)

    data = make()
    got = [[squash(p.extract_text()) for p in pypdf.PdfReader(io.BytesIO(data)).pages], [squash(p.get_textpage().get_text_bounded()) for p in pdfium.PdfDocument(data)]]
    if changed and not all(squash(stored) in g[s.page - 1] for g in got):
        return build(job, attempt + 1)
    if not changed:  # every fact on the page is in the stored text or in a form field
        lost = [z.text for k, z in base.spots.items() if k not in blank and squash(z.text) not in got[0][z.page - 1]]
        assert not lost, (name, lost)
    (OUT / name).write_bytes(data)
    hidden = under = 0
    if trick:
        def far(one, other):
            return int(np.abs(render(one, 2)[s.page - 1].astype(int) - render(other, 2)[s.page - 1]).max())
        hidden = far(make("with"), make("without")) if trick != "letters" else 0
        if trick == "scan":
            under = far(data, make(ghosts=() if ghost else inside))
    how = "; also ".join([x for x in [("same words again: " if trick and not changed else "") + t.get("how", "")] + ctx.notes if x])
    e = dict(file=name, changed=changed, group=group, how=how, document=TITLES[layout.__name__])
    if changed:
        x, y, w, h = t["box"]
        e.update(fact=kind, page=s.page, on_page=vis, stored=stored, box=[round(v, 4) for v in (x / base.W, y / base.H, (x + w) / base.W, (y + h) / base.H)])
    else:
        e["kind"] = HONEST[i][0]
    return e, dict(file=name, n=n, trick=str(trick), hidden=hidden, under=under, attempt=attempt, layout=layout.__name__, size=len(data),
                   spot=[s.page, s.x, s.base, s.w, s.size] if s else None, pages=base.n, crossed=ctx.crossed)


def jobs():
    names = [f"b5-{n:03d}.pdf" for n in range(1, 201)]
    r = random.Random(SEED)
    r.shuffle(names)
    kinds = [KINDS[k % 7] for k in range(100)]
    out = [(n, names[n], g, i, w, kinds[n]) for n, (g, i, w) in enumerate(CHANGED)]
    return out + [(100 + i, names[100 + i], "honest", i, w, KINDS[i % 7]) for i, (_, w) in enumerate(HONEST)]


def join():
    done = [t for f in sorted(WORK.glob("part-*.json")) for t in json.loads(f.read_text(encoding="utf-8"))]
    done = sorted({t[0]["file"]: t for t in done}.values(), key=lambda t: t[0]["file"])
    assert len(done) == 200
    (OUT / "answers.json").write_text(json.dumps([e for e, _ in done], indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    (WORK / "build.json").write_text(json.dumps([b for _, b in done], indent=1), encoding="utf-8")
    (OUT / "SHA256.txt").write_text("".join(f"{hashlib.sha256((OUT / e['file']).read_bytes()).hexdigest()} *{e['file']}\n" for e, _ in done), newline="\n")
    for f in OUT.iterdir():
        os.utime(f, (1798600000, 1798600000))
    print(len(done), "files")


def main():
    if sys.argv[1:] == ["join"]:
        return join()
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    a, c = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 200)
    with ProcessPoolExecutor(4) as pool:
        done = list(pool.map(build, jobs()[a:a + c]))
    (WORK / f"part-{a:03d}.json").write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
    print(len(done), "made; stored value shows through in", [(b["file"], b["trick"], b["hidden"], b["under"]) for _, b in done if b["hidden"] > 6 or b["under"] > 6])


if __name__ == "__main__":
    main()
