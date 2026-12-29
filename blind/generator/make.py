"""Blind set maker. usage: make.py run [seconds]  (resumable) | make.py finish"""

import os

os.environ["OMP_THREAD_LIMIT"] = "1"
import sys, io, json, math, random, re, time, pathlib, shutil
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from PIL import Image, ImageFilter, ImageFont
import layouts as Y
from page import W, H

SEED = 260917
OUT = pathlib.Path("blind-1")
WORK = pathlib.Path("work")
TYPES = list(Y.L)
QUAL = ["good", "average", "poor"]
KINDS = [f"C{i}" for i in range(1, 10)]
SPECIAL = {
    "stamp": 6,
    "squiggle": 5,
    "fold": 5,
    "shadow": 5,
    "watermark": 5,
    "dark": 4,
    "two_column": 5,
    "dense": 5,
    "hindi": 3,
    "gujarati": 2,
}


def plan():
    r = random.Random(SEED)
    q = QUAL * 30
    r.shuffle(q)
    t = [1, 2, 3] * 26 + [4] * 6 + [5] * 6
    r.shuffle(t)
    T_ = [TYPES[(n + n // 30) % 6] for n in range(90)]

    def cost():  # unevenness of quality and layout over kinds and types
        c = {}
        for n in range(90):
            for key in (
                (n // 10, q[n]),
                (n // 10, "t", t[n]),
                (T_[n], q[n]),
                (T_[n], "t", t[n]),
            ):
                c[key] = c.get(key, 0) + 1
        return sum(v * v for v in c.values())

    best = cost()
    for _ in range(6000):  # swap until spread evenly
        l = r.choice((q, t))
        i, k = r.randrange(90), r.randrange(90)
        l[i], l[k] = l[k], l[i]
        new = cost()
        if new <= best:
            best = new
        else:
            l[i], l[k] = l[k], l[i]
    J = [
        {"kind": KINDS[n // 10], "ty": T_[n], "tpl": t[n], "q": q[n]} for n in range(90)
    ]
    sp = [
        "stamp",
        "stamp",
        "squiggle",
        "fold",
        "shadow",
        "watermark",
        "dark",
        "dark",
        "hindi",
        "gujarati",
    ] * 3
    for j, s in zip(r.sample(J, 30), sp):
        j["sp"] = [s]
    q = QUAL * 15
    r.shuffle(q)
    n = 0
    for s, c in SPECIAL.items():
        for _ in range(c):
            tpl = 4 if s == "two_column" else 5 if s == "dense" else n % 3 + 1
            J.append(
                {
                    "kind": None,
                    "ty": TYPES[(n + n // 6) % 6],
                    "tpl": tpl,
                    "q": q[n],
                    "sp": [s],
                }
            )
            n += 1
    for j in r.sample(J[90:], 10):
        j["sp"].append(
            r.choice(
                [x for x in ("stamp", "squiggle", "fold", "shadow") if x not in j["sp"]]
            )
        )
    ids = list(range(1, 136))
    r.shuffle(ids)
    for j, i in zip(J, ids):
        j["base"] = f"b{i:03d}"
        j.setdefault("sp", [])
        j["seed"] = r.randrange(10**9)
    return J


# ---------- scan damage
def field(r, w, h, lo, hi, n=4):
    a = np.array(
        [[r.uniform(lo, hi) for _ in range(n)] for _ in range(n + 1)], np.float32
    )
    return np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC))


def damage(im, q, r, ease, shadow):
    dpi = {
        "good": r.choice([190, 200]),
        "average": r.choice([165, 175, 185]),
        "poor": r.choice([150, 155, 165]),
    }[q]
    w, h = round(W * dpi / 200), round(H * dpi / 200)
    k = {"good": 0.35, "average": 0.7, "poor": 1.0}[q] * ease
    g = np.random.default_rng(r.randrange(2**32))
    im = im.resize((w, h), Image.LANCZOS)
    a = 255 - np.asarray(im, np.float32)
    fade = {"good": 1, "average": r.uniform(0.75, 1), "poor": r.uniform(0.58, 0.85)}[q]
    fade = fade + (1 - fade) * (1 - ease)
    a *= (np.clip(fade * field(r, w, h, 1 - 0.3 * k, 1.1, 6), 0.3, 1.05))[..., None]
    if q != "good":
        a *= (1 - np.clip(g.normal(0, 0.25 * k, (h, w)), 0, 0.7))[
            ..., None
        ]  # patchy ink
    paper = np.array([r.randint(236, 252)] * 3) - np.array(
        [0, r.randint(0, 4), r.randint(0, 14)]
    )
    a = np.clip(paper - a * paper / 255, 0, 255)
    ang = r.choice([-1, 1]) * r.uniform(0.15, 1.45) * k
    im = Image.fromarray(a.astype(np.uint8)).rotate(
        ang, Image.BICUBIC, fillcolor=tuple(int(x * 0.8) for x in paper)
    )
    im = im.filter(ImageFilter.GaussianBlur(0.3 + r.uniform(0.4, 0.75) * k))
    a = np.asarray(im, np.float32)
    L = field(r, w, h, 1 - 0.2 * k, 1.03, 3)
    if shadow == "corner":
        yy, xx = np.mgrid[0:h, 0:w]
        cx = r.choice([0, w])
        L = L * (
            1
            - 0.45
            * np.exp(
                -((xx - cx) ** 2 + (yy - h * r.choice([0.1, 0.9])) ** 2)
                / (2 * (w * 0.3) ** 2)
            )
        )
    elif shadow == "band":
        xx = np.arange(w)
        c = r.uniform(0.2, 0.8) * w
        L = L * (1 - 0.33 * np.exp(-(((xx - c) / (w * 0.09)) ** 2)))[None, :]
    elif shadow == "edge":
        xx = np.arange(w)
        s = r.choice([0, 1])
        L = L * (1 - 0.6 * np.exp(-(abs(xx - s * w) / (w * 0.06))))[None, :]
    n = g.normal(0, 1, (h, w)).astype(np.float32)
    n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1)) / 1.7
    a = a * L[..., None] + (n * (2 + 6.5 * k))[..., None]
    for _ in range(int(60 * k * k)):
        x, y = r.randrange(w - 3), r.randrange(h - 3)
        a[y : y + r.randint(1, 3), x : x + r.randint(1, 3)] = r.randint(40, 150)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = im.convert("L") if r.random() < 0.35 else im
    b = io.BytesIO()
    im.save(
        b, "JPEG", quality={"good": 78, "average": 58, "poor": 40}[q], dpi=(dpi, dpi)
    )
    t = math.radians(ang)
    c, s, cx, cy, z = math.cos(t), math.sin(t), w / 2, h / 2, dpi / 200

    def mp(bx):
        P = [(x * z - cx, y * z - cy) for x in (bx[0], bx[2]) for y in (bx[1], bx[3])]
        P = [(cx + c * x + s * y, cy - s * x + c * y) for x, y in P]
        return [
            min(p[0] for p in P),
            min(p[1] for p in P),
            max(p[0] for p in P),
            max(p[1] for p in P),
        ]

    return b.getvalue(), dpi, mp


def extras(p, sp, r):
    notes = []
    body = [w for w in p.words if w["fact"] is not None] or p.words
    ref = r.choice(body)["box"]
    for s in sp:
        if s == "stamp":
            col = r.choice([(90, 50, 150), (30, 60, 160), (190, 50, 50)])
            over = r.random() < 0.65
            cx, cy = (
                (ref[0] + 60, ref[1] + 30)
                if over
                else (
                    r.randint(500, 1300),
                    min(H - 250, int(max(w["box"][3] for w in p.words[:-3])) + 160),
                )
            )
            cx = min(max(cx, 200), W - 200)
            cy = min(max(cy, 200), H - 200)
            sh = r.choice(["round", "box"])
            p.stamp(
                cx,
                cy,
                r.choice(
                    [
                        ["RECEIVED", "SPECIMEN DESK"],
                        ["OFFICE COPY", "SPECIMEN"],
                        ["CHECKED", "SAMPLE ONLY"],
                        ["INWARD", "DESK 4", "SAMPLE"],
                    ]
                ),
                col,
                r.uniform(-28, 28),
                sh,
            )
            notes.append(f"{sh} rubber stamp" + (" over printed text" if over else ""))
        elif s == "squiggle":
            for _ in range(r.randint(2, 4)):
                b = r.choice(body)["box"]
                p.scribble(
                    b[0] + r.randint(-80, 60),
                    b[1] + r.randint(-20, 70),
                    r.randint(150, 380),
                    r.randint(40, 90),
                    r.choice([(30, 40, 130), (40, 40, 45), (170, 40, 40)]),
                    r.randint(6, 13),
                    r.randint(3, 5),
                )
            b = r.choice(body)["box"]
            p.d.ellipse(
                (b[0] - 25, b[1] - 18, b[2] + 25, b[3] + 18),
                outline=(30, 40, 130),
                width=4,
            )
            notes.append("handwriting-like squiggles and a pen circle")
        elif s == "fold":
            x = r.choice([None, r.randint(600, 1050)])
            p.fold(r.choice([H // 3, H // 2, 2 * H // 3]) + r.randint(-60, 60), x)
            notes.append("fold lines" + (" both ways" if x else ""))
        elif s == "watermark":
            t = r.choice(["SPECIMEN", "SAMPLE COPY", "NOT GENUINE"])
            p.watermark(
                t,
                r.randint(208, 226),
                190 if len(t) < 9 else 150,
                r.choice([35, 45, -35]),
            )
            notes.append("diagonal watermark behind text")
        elif s == "shadow":
            notes.append("shadow")
        elif s in ("hindi", "gujarati"):
            notes.append(f"one line of {s.title()}")
        elif s == "two_column":
            notes.append("two-column page")
        elif s == "dense":
            notes.append("dense table")
    return notes


# ---------- OCR
def ocr(
    jpg, dpi, thr=0
):  # thr 0 = Tesseract's default threshold, 2 = its adaptive (Sauvola) one
    import tesserocr as T

    api = T.PyTessBaseAPI(path="tessdata", lang="eng", psm=T.PSM.AUTO)
    api.SetVariable("thresholding_method", str(thr))
    api.SetImage(Image.open(io.BytesIO(jpg)))
    api.SetSourceResolution(dpi)
    api.Recognize()
    out, ln = [], -1
    it = api.GetIterator()
    WD, TL = T.RIL.WORD, T.RIL.TEXTLINE
    if it:
        for w in T.iterate_level(it, WD):
            if w.IsAtBeginningOf(TL):
                ln += 1
            if w.Empty(WD):
                continue
            t = w.GetUTF8Text(WD)
            b = w.BoundingBox(WD)
            bl = w.Baseline(WD)
            if t and t.strip() and b:
                out.append(
                    {
                        "t": t.strip().replace("\ufb01", "fi").replace("\ufb02", "fl"),
                        "box": list(b),
                        "base": (bl[0][1] + bl[1][1]) / 2 if bl else b[3],
                        "ln": ln,
                    }
                )
    api.End()
    return out


norm = lambda t: (
    t.replace("\u2019", "'")
    .replace("\u2018", "'")
    .replace("\u201c", '"')
    .replace("\u201d", '"')
    .replace("\u2014", "-")
    .replace("\u2013", "-")
)
strip = lambda t: re.sub(r"^\W+|\W+$", "", norm(t))


def match(words, O):
    """printed word -> index of the OCR word at that place (or None), and if it reads exactly the same"""
    C = [((o["box"][0] + o["box"][2]) / 2, (o["box"][1] + o["box"][3]) / 2) for o in O]
    ok = tot = 0
    for w in words:
        x0, y0, x1, y1 = w["sb"]
        hit = [
            i
            for i, (x, y) in enumerate(C)
            if x0 - 4 <= x <= x1 + 4 and y0 - 5 <= y <= y1 + 5
        ]
        w["o"] = next((i for i in hit if norm(O[i]["t"]) == w["t"]), None)
        w["hits"] = hit
        if strip(w["t"]):
            tot += 1
            ok += any(strip(O[i]["t"]) == strip(w["t"]) for i in hit)
    return ok / max(tot, 1)


# ---------- changes
def fmt(v, like):
    dec = len(like.split(".")[1]) if "." in like else 0
    s = Y.commas(int(v)) if v >= 1000 else str(int(v))
    return s + (
        f"{v - int(v):.{dec}f}"[1:]
        if dec and round(v - int(v), dec) < 1
        else "." + "0" * dec
        if dec
        else ""
    )


def m_c1(s, r):
    v = float(s.replace(",", ""))
    f = r.choice([r.uniform(0.25, 0.65), r.uniform(1.6, 4.5)])
    n = v * f
    if "." not in s and s.endswith("0"):
        n = round(n, -1)
    if s.endswith(".00"):
        n = round(n)
    return fmt(round(n, 2), s)


def m_c2(s, r):
    if "." in s and "," not in s and r.random() < 0.5:
        a, b = s.split(".")
        return (
            a + b[0] + "." + b[1:]
            if len(a) < 2 or r.random() < 0.5
            else a[:-1] + "." + a[-1] + b
        )
    pos = [i for i, c in enumerate(s) if c.isdigit()]
    i = r.choice(pos)
    c = r.choice([x for x in "0123456789" if x != s[i] and not (i == 0 and x == "0")])
    return s[:i] + c + s[i + 1 :]


def m_c3(s, r):
    return {"lakh": "crore", "crore": "lakh", "Lakh": "Crore", "Crore": "Lakh"}[s]


def m_c4(s, r):
    if m := re.fullmatch(r"(\d{4})-(\d\d)", s):
        y = int(m[1]) + r.choice([-2, -1, 1, 2])
        return f"{y}-{(y + 1) % 100:02d}"
    k = r.choices("ymd", [4, 3, 3])[0]
    dy = r.choice([-2, -1, 1, 2])
    o = lambda a, b, x: r.choice([i for i in range(a, b + 1) if i != x])
    if m := re.fullmatch(r"(\d\d)([/-])(\d\d)[/-](\d{4})", s):
        d, mo, y = int(m[1]), int(m[3]), int(m[4])
        d, mo, y = (
            (d, mo, y + dy)
            if k == "y"
            else (d, o(1, 12, mo), y)
            if k == "m"
            else (o(1, 28, d), mo, y)
        )
        return f"{d:02d}{m[2]}{mo:02d}{m[2]}{y}"
    p = s.split()
    if k == "y" or p[0] == "31":
        p[-1] = str(int(p[-1]) + dy)
    elif k == "m" or len(p) == 2:
        p[-2] = r.choice([x for x in Y.MON if x != p[-2]])
    else:
        p[0] = str(o(1, 28, int(p[0])))
    return " ".join(p)


def m_c5(s, r):
    pos = [i for i, c in enumerate(s) if c.isdigit() or (c.isupper() and c not in "XZ")]
    n = r.choices([1, 2, 4], [6, 2, 2])[0]
    a = list(s)
    if s[-4:].isdigit() and int(s[-4:]) in range(2020, 2030):
        pos = [i for i in pos if i < len(s) - 4]
    for i in r.sample(pos, min(n, len(pos))):
        a[i] = r.choice(
            [
                c
                for c in ("0123456789" if a[i].isdigit() else Y.AL)
                if c != a[i] and not (i == 0 and c == "0") and c not in "XZ"
            ]
        )
    return "".join(a)


def m_c6(s, r):
    up = s.isupper()
    L = lambda l, x: r.choice([y for y in l if y.lower() != x.lower()])
    p = s.split()
    if s.title() in Y.BK:
        n = L(Y.BK, s)
    elif p[0].title() in Y.FN:
        p[0] = L(Y.FN, p[0])
        p[1] = L(Y.LN, p[1]) if r.random() < 0.5 else p[1]
        n = " ".join(p)
    else:
        p[0] = L(Y.CO1, p[0])
        n = " ".join(p)
    return n.upper() if up else n


FACT = {
    "C1": ("amt", m_c1),
    "C2": ("amt", m_c2),
    "C3": ("unit", m_c3),
    "C4": ("date", m_c4),
    "C5": ("id", m_c5),
    "C6": ("name", m_c6),
    "C7": ("mean", None),
}


def added(ty, d, r):
    v = r.uniform(2, 9)
    dt = d.date(tag=False)
    return r.choice(
        {
            "turnover_certificate": [
                f"Turnover for the current half year: Rs. {v * 3:.2f} crore",
                "The concern is exempt from the experience condition.",
                f"Net profit for the last year was Rs. {v * 9:.2f} lakh",
            ],
            "gst_certificate": [
                f"Refund of Rs. {Y.rs(v * 90000)} sanctioned on {dt}",
                "No tax dues are outstanding against the holder.",
                f"Additional place of business: {d.town2} warehouse",
            ],
            "bank_letter": [
                f"An extra limit of Rs. {v * 8:.2f} lakh has been approved.",
                "The bank waives all charges on this facility.",
                f"Collateral released on {dt} after full repayment.",
            ],
            "bank_statement": [
                f"{dt} Cash deposit Rs. {Y.rs(v * 100000)} credited",
                "No loan is outstanding in the name of the holder.",
                f"Average monthly balance: Rs. {v:.2f} lakh",
            ],
            "invoice": [
                f"Advance of Rs. {Y.rs(v * 10000)} received on {dt}",
                "This bill has been settled in full.",
                f"Special discount of Rs. {Y.rs(v * 1000)} to be deducted",
            ],
            "salary_slip": [
                f"Special incentive of Rs. {Y.rs(v * 10000)} paid in cash",
                f"Promoted to Manager with effect from {dt}",
                f"Arrears payable next month: Rs. {Y.rs(v * 7000)}",
            ],
        }[ty]
    )


HEL = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 1000)
union = lambda B: [
    min(b[0] for b in B),
    min(b[1] for b in B),
    max(b[2] for b in B),
    max(b[3] for b in B),
]


def change(kind, p, d, O, jpg, mp, ty, r):
    """-> (new OCR list, change dict) or None"""
    size = Image.open(io.BytesIO(jpg)).size
    share = lambda b: [
        round(min(max(v / size[i % 2], 0), 1), 4) for i, v in enumerate(b)
    ]
    if kind in FACT:
        fk, fn = FACT[kind]
        c = []
        for fi, f in enumerate(p.facts):
            ws = [w for w in p.words if w["fact"] == fi]
            if (
                f["kind"] != fk
                or not ws
                or len({w["line"] for w in ws}) > 1
                or any(w["o"] is None for w in ws)
            ):
                continue
            ix = [w["o"] for w in ws]
            if (
                ix != list(range(ix[0], ix[0] + len(ix)))
                or len({O[i]["ln"] for i in ix}) > 1
            ):
                continue
            full = " ".join(w["t"] for w in ws)
            if full.count(f["text"]) != 1 or (kind == "C5" and len(f["text"]) < 5):
                continue
            c.append((f, ix, full))
        if not c:
            return None
        if kind == "C4" and r.random() < 0.7:
            c = [x for x in c if " " in x[2] or "-" in x[2]] or c
        f, ix, full = r.choice(c)
        new = f["alt"] if f["alt"] else fn(f["text"], r)
        after = full.replace(f["text"], new)
        assert new != f["text"], f
        nw = after.split()
        old = [O[i] for i in ix]
        bx = union([o["box"] for o in old])
        if len(nw) == len(old):
            rep = [{**o, "t": t} for o, t in zip(old, nw)]
        else:
            tot = HEL.getlength(after)
            x = bx[0]
            k = (bx[2] - bx[0]) / tot
            k0 = (bx[2] - bx[0]) / HEL.getlength(full)
            k = k0 if k > k0 and r.random() < 0.5 else k
            rep = []
            for t in nw:
                wd = HEL.getlength(t) * k
                rep.append(
                    {
                        "t": t,
                        "box": [x, bx[1], x + wd, bx[3]],
                        "base": old[0]["base"],
                        "ln": old[0]["ln"],
                    }
                )
                x += wd + HEL.getlength(" ") * k
        return O[: ix[0]] + rep + O[ix[-1] + 1 :], {
            "kind": kind,
            "on_page": full,
            "before": " ".join(o["t"] for o in old),
            "after": after,
            "box": share(bx),
        }
    if kind == "C8":
        g = np.asarray(p.im.convert("L")) < 205
        txt = added(ty, d, r)
        fs = r.choice([26, 28, 30])
        w = int(HEL.getlength(txt) * fs / 1000)
        h = int(fs * 1.1)
        S = np.pad(g.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        x0 = int(np.percentile([a["box"][0] for a in p.words], 8))
        c = []
        for x in [x0, x0, x0 + 60, W // 2 - w // 2, W - 140 - w]:
            for y in range(110, H - 200, 12):
                if x < 80 or x + w > W - 80:
                    continue
                a, b, e, f = x - 25, y - 22, x + w + 25, y + h + 22
                if S[f, e] - S[b, e] - S[f, a] + S[b, a] == 0:
                    c.append((x, y))
        if not c:
            return None
        near = [q for q in c if q[1] < max(a["box"][3] for a in p.words)]
        x, y = r.choice(near or c)
        bx = mp([x, y, x + w, y + h])
        z = (bx[2] - bx[0]) / w
        if any(
            o["box"][0] < bx[2]
            and o["box"][2] > bx[0]
            and o["box"][1] < bx[3]
            and o["box"][3] > bx[1]
            for o in O
        ):
            return None
        xx = bx[0]
        rep = []
        mid = (mp([x, y, x, y])[1] + mp([x + w, y, x + w, y])[1]) / 2
        sl = (mp([x + w, y, x + w, y])[1] - mp([x, y, x, y])[1]) / (w * z)
        hh = h * z
        ln = max([o["ln"] for o in O] + [0]) + 1000
        for t in txt.split():
            wd = HEL.getlength(t) * fs / 1000 * z
            top = mid + sl * (xx + wd / 2 - (bx[0] + bx[2]) / 2)
            rep.append(
                {
                    "t": t,
                    "box": [xx, top + 0.15 * hh, xx + wd, top + 0.85 * hh],
                    "base": top + 0.82 * hh,
                    "ln": ln,
                }
            )
            xx += wd + HEL.getlength(" ") * fs / 1000 * z
        ends = [
            i
            for i in range(1, len(O) + 1)
            if i == len(O) or O[i]["ln"] != O[i - 1]["ln"]
        ]
        up = [i for i in ends if O[i - 1]["box"][3] <= bx[1]]
        at = max(up, key=lambda i: O[i - 1]["box"][3]) if up else 0
        return O[:at] + rep + O[at:], {
            "kind": kind,
            "on_page": "",
            "before": "",
            "after": txt,
            "box": share(union([q["box"] for q in rep])),
        }
    # C9
    c = []
    for ln in {w["line"] for w in p.words}:
        ws = [w for w in p.words if w["line"] == ln]
        if (
            len(ws) < 4
            or not any(w["fact"] is not None for w in ws)
            or any("SPECIMEN" in w["t"] for w in ws)
        ):
            continue
        if sum(w["o"] is not None for w in ws) < 0.85 * len(ws):
            continue
        ix = set(i for w in ws for i in w["hits"])
        oth = set(i for w in p.words if w["line"] != ln for i in w["hits"])
        if ix & oth:
            continue
        u = union(
            [w["sb"] for w in ws]
        )  # stray marks read inside the same strip go too
        ix |= {
            i
            for i, o in enumerate(O)
            if i not in oth
            and u[0] - 6 <= (o["box"][0] + o["box"][2]) / 2 <= u[2] + 6
            and u[1] - 4 <= (o["box"][1] + o["box"][3]) / 2 <= u[3] + 4
        }
        c.append((ws, ix))
    if not c:
        return None
    ws, ix = r.choice(sorted(c, key=lambda x: x[0][0]["line"]))
    return [o for i, o in enumerate(O) if i not in ix], {
        "kind": kind,
        "on_page": " ".join(w["t"] for w in ws),
        "before": " ".join(O[i]["t"] for i in sorted(ix)),
        "after": "",
        "box": share(union([w["sb"] for w in ws])),
    }


# ---------- PDF (hand-written, so partners are built by the very same steps)
def content(O, w, h, dpi):
    k = 72 / dpi
    pw, ph = w * k, h * k
    out = [f"q {pw:.2f} 0 0 {ph:.2f} 0 0 cm /Im0 Do Q", "BT 3 Tr"]
    cur = None
    med = {}
    for o in O:
        med.setdefault(o["ln"], []).append(o["box"][3] - o["box"][1])
    for o in O:
        if o["ln"] != cur:
            cur = o["ln"]
            fs = max(5, min(60, float(np.median(med[cur])) * k / 0.74))
            out.append(f"/F1 {fs:.2f} Tf")
        b = o["t"].encode("cp1252", "replace")
        t = b.decode("cp1252")
        nat = HEL.getlength(t) * fs / 1000 or 1
        tz = (o["box"][2] - o["box"][0]) * k / nat * 100
        e = "".join(
            "\\" + chr(c)
            if chr(c) in "()\\"
            else chr(c)
            if 32 <= c < 127
            else f"\\{c:03o}"
            for c in b
        )
        out.append(
            f"{tz:.2f} Tz 1 0 0 1 {o['box'][0] * k:.2f} {ph - o['base'] * k:.2f} Tm ({e} ) Tj"
        )
    return ("\n".join(out) + "\nET\n").encode("ascii"), pw, ph


WID = " ".join(
    str(round(HEL.getlength(bytes([c]).decode("cp1252", "replace"))))
    for c in range(32, 256)
)


def pdf(path, jpg, O, dpi, size, date):
    w, h = Image.open(io.BytesIO(jpg)).size
    gray = Image.open(io.BytesIO(jpg)).mode == "L"
    s, pw, ph = content(O, w, h, dpi)
    s = s.ljust(size, b" ")
    ob = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {pw:.2f} {ph:.2f}] /Resources << /XObject << /Im0 4 0 R >> /Font << /F1 6 0 R >> >> /Contents 5 0 R >>".encode(),
        f"<< /Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace /Device{'Gray' if gray else 'RGB'} /BitsPerComponent 8 /Filter /DCTDecode /Length {len(jpg)} >>\nstream\n".encode()
        + jpg
        + b"\nendstream",
        f"<< /Length {len(s)} >>\nstream\n".encode() + s + b"\nendstream",
        f"<< /Type /Font /Subtype /TrueType /BaseFont /Arial /Encoding /WinAnsiEncoding /FirstChar 32 /LastChar 255 /Widths [{WID}] /FontDescriptor 7 0 R >>".encode(),
        b"<< /Type /FontDescriptor /FontName /Arial /Flags 32 /FontBBox [-665 -325 2000 1006] /ItalicAngle 0 /Ascent 905 /Descent -212 /CapHeight 716 /StemV 80 >>",
        f"<< /Producer (Specimen Scan Station 2.1) /Creator (Specimen Scan Station) /CreationDate (D:{date}) >>".encode(),
    ]
    b = b"%PDF-1.5\n%\xe2\xe3\xcf\xd3\n"
    off = []
    for i, x in enumerate(ob):
        off.append(len(b))
        b += f"{i + 1} 0 obj\n".encode() + x + b"\nendobj\n"
    x = len(b)
    b += f"xref\n0 {len(ob) + 1}\n0000000000 65535 f \n".encode() + b"".join(
        f"{o:010d} 00000 n \n".encode() for o in off
    )
    path.write_bytes(
        b
        + f"trailer\n<< /Size {len(ob) + 1} /Root 1 0 R /Info 8 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    )


def job(j):
    why = []
    for att in range(12):
        seed = j["seed"] + att * 7919
        r = random.Random(seed)
        ease = 1 if att < 4 else max(0.5, 1 - 0.12 * (att - 3))
        p, d = Y.draw(j["ty"], j["tpl"], seed, set(j["sp"]))
        notes = extras(p, j["sp"], r)
        sh = r.choice(["corner", "band", "edge"]) if "shadow" in j["sp"] else None
        notes = [n + f" ({sh})" if n == "shadow" else n for n in notes] + sorted(
            set(p.notes)
        )
        jpg, dpi, mp = damage(p.im, j["q"], r, ease, sh)
        O = ocr(jpg, dpi)
        thr = 0
        for w in p.words:
            w["sb"] = mp(w["box"])
        rate = match(p.words, O)
        if (
            rate < 0.75
        ):  # blotchy page: try the adaptive threshold too, keep the better reading
            O2 = ocr(jpg, dpi, 2)
            r2 = match(p.words, O2)
            if r2 > rate:
                O, rate, thr = O2, r2, 2
            else:
                match(p.words, O)
        if rate < 0.62:
            why.append(f"read {rate:.2f}")
            continue
        ch = (
            change(j["kind"], p, d, O, jpg, mp, j["ty"], r)
            if j["kind"]
            else (None, None)
        )
        if ch is None:
            why.append("no fact")
            continue
        break
    else:
        return {**j, "fail": why}
    im = Image.open(io.BytesIO(jpg))
    w, h = im.size
    L = [O] + ([ch[0]] if j["kind"] else [])
    size = -(-(max(len(content(o, w, h, dpi)[0]) for o in L) + 200) // 1024) * 1024
    date = f"20260{r.randint(1, 9)}{r.randint(10, 28)}{r.randint(10, 18)}{r.randint(10, 59)}00"
    sfx = r.sample("12", 2)
    res = []
    for o, c, s in zip(L, (None, ch[1]), sfx):
        f = f"{j['base']}-{s}.pdf"
        pdf(OUT / f, jpg, o, dpi, size, date)
        res.append(
            {
                "file": f,
                "base": j["base"],
                "split": "blind",
                "document": j["ty"],
                "template": j["tpl"],
                "quality": j["q"],
                "change": c,
                "notes": "; ".join(notes),
            }
        )
    return {
        **j,
        "items": res,
        "rate": round(rate, 3),
        "att": att,
        "why": why,
        "dpi": dpi,
        "thr": thr,
        "words": len(p.words),
    }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True)
    J = plan()
    cmd = sys.argv[1]
    if cmd == "run":
        t0 = time.time()
        lim = float(sys.argv[2]) if len(sys.argv) > 2 else 200
        todo = [j for j in J if not (WORK / f"{j['base']}.json").exists()]
        if len(sys.argv) > 3:
            todo = (
                [j for j in todo if j["base"] in sys.argv[3].split(",")]
                if "b" in sys.argv[3]
                else todo[:: int(sys.argv[3])]
            )
        with ProcessPoolExecutor(5) as ex:
            it = iter(todo)
            run = {ex.submit(job, j) for j in [x for _, x in zip(range(5), it)]}
            while run:
                f = next(as_completed(run))
                run.discard(f)
                x = f.result()
                (WORK / f"{x['base']}.json").write_text(json.dumps(x), encoding="utf8")
                if time.time() - t0 < lim and (n := next(it, None)):
                    run.add(ex.submit(job, n))
        done = [json.loads(f.read_text(encoding="utf8")) for f in WORK.glob("b*.json")]
        print(
            "done",
            len(done),
            "of",
            len(J),
            "fail",
            [
                (x["base"], x["kind"], x["ty"], x["tpl"], x["q"], x["fail"])
                for x in done
                if "fail" in x
            ],
            round(time.time() - t0),
            "s",
        )
        print(
            "adaptive",
            sum(x.get("thr", 0) == 2 for x in done),
            "rates",
            {
                q: [
                    round(
                        float(
                            np.percentile(
                                [x["rate"] for x in done if x["q"] == q and "rate" in x]
                                or [0],
                                z,
                            )
                        ),
                        2,
                    )
                    for z in (0, 25, 50)
                ]
                for q in QUAL
            },
        )
        print(
            "retries",
            [
                (x["base"], x["q"], x["kind"], x["sp"], x["why"])
                for x in done
                if x.get("att")
            ],
        )
    else:
        X = [
            json.loads(f.read_text(encoding="utf8"))
            for f in sorted(WORK.glob("b*.json"))
        ]
        A = sorted((i for x in X for i in x["items"]), key=lambda i: i["file"])
        (OUT / "answers.json").write_text(
            json.dumps(A, ensure_ascii=False, indent=1), encoding="utf8"
        )
        print(len(A), "files")
