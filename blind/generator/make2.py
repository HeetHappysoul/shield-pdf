"""Second blind set. usage: make2.py run [seconds] [bases]  (resumable) | make2.py finish"""
import make as M1   # only the neutral parts: scan damage, Tesseract, word matching, PDF writing
import sys, io, json, math, random, re, time, pathlib
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from PIL import Image
import layouts2 as Y
from page import W, H
SEED = 74120261; OUT = pathlib.Path("blind-2"); WORK = pathlib.Path("work2"); HEL, union = M1.HEL, M1.union
TYPES = list(Y.L); QUAL = M1.QUAL; KINDS = M1.KINDS
SPECIAL = {"stamp": 5, "squiggle": 5, "fold": 5, "shadow": 5, "watermark": 4, "dark": 5, "two_column": 5, "dense": 5, "hindi": 3, "gujarati": 3}
OLD = {(a["change"]["before"], a["change"]["after"]) for a in json.load(open("blind-1/answers.json", encoding="utf8")) if a["change"]}

def plan():
    r = random.Random(SEED); q = QUAL * 30; r.shuffle(q); t = [1, 2, 3] * 26 + [4] * 6 + [5] * 6; r.shuffle(t); T_ = [TYPES[(5 * n + n // 30) % 6] for n in range(90)]
    def cost():
        c = {}
        for n in range(90):
            for key in ((n // 10, q[n]), (n // 10, "t", t[n]), (T_[n], q[n]), (T_[n], "t", t[n])): c[key] = c.get(key, 0) + 1
        return sum(v * v for v in c.values())
    best = cost()
    for _ in range(6000):
        l = r.choice((q, t)); i, k = r.randrange(90), r.randrange(90); l[i], l[k] = l[k], l[i]; new = cost()
        if new <= best: best = new
        else: l[i], l[k] = l[k], l[i]
    J = [{"kind": KINDS[n // 10], "no": n % 10, "ty": T_[n], "tpl": t[n], "q": q[n]} for n in range(90)]
    for j, s in zip(r.sample(J, 30), ["stamp", "squiggle", "squiggle", "fold", "shadow", "shadow", "watermark", "dark", "hindi", "gujarati"] * 3): j["sp"] = [s]
    q = QUAL * 15; r.shuffle(q); n = 0
    for s, c in SPECIAL.items():
        for _ in range(c): J.append({"kind": None, "ty": TYPES[(5 * n + n // 6) % 6], "tpl": 4 if s == "two_column" else 5 if s == "dense" else (n + n // 3) % 3 + 1, "q": q[n], "sp": [s]}); n += 1
    for j in r.sample(J[90:], 12): j["sp"].append(r.choice([x for x in ("stamp", "squiggle", "fold", "shadow", "watermark") if x not in j["sp"]]))
    ids = list(range(1, 136)); r.shuffle(ids)
    for j, i in zip(J, ids): j["base"] = f"b{i:03d}"; j.setdefault("sp", []); j["seed"] = r.randrange(10**9)
    return J

def extras(p, sp, r):
    notes = []; body = [w for w in p.words if w["fact"] is not None]
    for s in sp:
        if s == "stamp":
            over = r.random() < .6; ref = r.choice(body)["box"]; low = max(w["box"][3] for w in p.words if "SPECIMEN" not in w["t"] and "SYNTHETIC" not in w["t"])
            cx, cy = (ref[0] + r.randint(20, 120), ref[1] + r.randint(-20, 60)) if over else (r.randint(450, 1250), low + 170); cx, cy = min(max(cx, 200), W - 200), min(max(cy, 200), H - 220); sh = r.choice(["round", "box"])
            p.stamp(cx, cy, r.choice([["ENTERED", "SAMPLE BOOK"], ["DUPLICATE", "SPECIMEN"], ["SEEN", "TRIAL DESK"], ["FILE ROOM", "SAMPLE", "NO. 7"], ["DISPATCHED"]]), r.choice([(20, 110, 80), (150, 40, 110), (40, 70, 170), (180, 60, 30)]), r.uniform(-35, 35), sh); notes.append(f"{sh} rubber stamp" + (" over or beside printed text" if over else " on blank paper"))
        elif s == "squiggle":
            for _ in range(r.randint(1, 4)): b = r.choice(body)["box"]; p.scribble(b[2] + r.randint(-60, 40), b[1] + r.randint(-25, 60), r.randint(110, 340), r.randint(30, 100), r.choice([(20, 60, 140), (30, 30, 35), (150, 30, 60)]), r.randint(5, 15), r.randint(3, 5))
            b = r.choice(body)["box"]; p.d.line((b[0] - 5, b[3] + 8, b[2] + 8, b[3] + r.randint(4, 14)), fill=(150, 30, 60), width=4); notes.append("handwriting-like squiggles and a pen underline")
        elif s == "fold": x = r.choice([None, None, r.randint(500, 1150)]); p.fold(r.choice([H // 4, H // 2, H // 3, 2 * H // 3]) + r.randint(-70, 70), x); notes.append("fold lines" + (" both ways" if x else ""))
        elif s == "watermark": t = r.choice(["DEMO", "TRAINING COPY", "SAMPLE PRINT"]); p.watermark(t, r.randint(206, 226), 260 if t == "DEMO" else 145, r.choice([30, 50, -40, 0])); notes.append("large watermark behind text")
        elif s in ("hindi", "gujarati"): notes.append(f"one line of {s.title()}")
        elif s != "dark": notes.append({"shadow": "shadow", "two_column": "two-column page", "dense": "dense table"}[s])
    return notes

# ---------- ways to change a value
def like(v, s):
    dec = len(s.split(".")[1]) if "." in s else 0; t = f"{v:.{dec}f}"; a, _, b = t.partition("."); return (Y.commas(int(a)) if int(a) >= 1000 else a) + ("." + b if dec else "")
def digits(s, t):   # put digit string t into the comma style of s
    dec = len(s.split(".")[1]) if "." in s else 0; return like(int(t) / 10**dec, s)
def c1(s, r):
    raw = re.sub(r"\D", "", s); w = r.random(); v = float(s.replace(",", ""))
    if w < .2: return digits(s, raw[:2] + raw[1:] if "." not in s else raw + str(r.randint(1, 9)))      # a digit too many
    if w < .35 and len(raw) > 4: return digits(s, raw[0] + raw[2:]) if raw[2] != "0" else digits(s, raw[:-1])  # a digit dropped
    if w < .6: return digits(s, str(r.choice([d for d in range(1, 10) if abs(d - int(raw[0])) > 1])) + str(r.randint(0, 9)) + raw[2:])   # new leading figures
    n = v * r.choice([r.uniform(.2, .7), r.uniform(1.4, 5.5)])
    if "." not in s: k = len(raw) - len(raw.rstrip("0")); n = round(n, -k)
    return like(round(n) if s.endswith(".00") else n, s)
def c2(s, r):
    if "." in s and "," not in s and r.random() < .3:
        a, b = s.split("."); return a + b[0] + "." + b[1:] if len(a) == 1 or r.random() < .7 else a[:-1] + "." + a[-1] + b[:1]
    pos = [i for i, c in enumerate(s) if c.isdigit()]; a = list(s); sw = [(i, j) for i, j in zip(pos, pos[1:]) if s[i] != s[j] and not (i == 0 and s[j] == "0")]
    if sw and r.random() < .35: i, j = r.choice(sw); a[i], a[j] = a[j], a[i]; return "".join(a)
    i = r.choice(pos); a[i] = r.choice([c for c in "0123456789" if c != s[i] and not (i == 0 and c == "0")]); return "".join(a)
UN = {"lakhs": "crores", "crores": "lakhs", "Lacs": "Crores", "Crores": "Lacs", "LAKH": "CRORE", "CRORE": "LAKH"}
def c4(s, r):
    if m := re.fullmatch(r"(\d{4})-(\d\d)", s): y = int(m[1]) + r.choice([-3, -2, -1, 1, 2]); return f"{y}-{(y + 1) % 100:02d}"
    dy = r.choice([-3, -2, -1, 1, 2, 10]); nd = lambda hi, x: r.choice([i for i in range(1, hi + 1) if i != x])
    if m := re.fullmatch(r"(\d\d)([/.])(\d\d)[/.](\d{4})", s):
        d, mo, y = int(m[1]), int(m[3]), int(m[4]); k = r.random()
        if k < .25 and d <= 12 and d != mo: d, mo = mo, d
        elif k < .6: y += dy
        elif k < .8: mo = nd(12, mo)
        else: d = nd(28, d)
        return f"{d:02d}{m[2]}{mo:02d}{m[2]}{y}"
    k = r.random(); full = [x for x in Y.MON if x in s]; ab = [x for x in Y.MON if x[:3] in s]; dm = re.search(r"\b\d{1,2}\b", s)
    if k < .4 or (not dm and k < .5): return re.sub(r"\d{4}", lambda m: str(int(m[0]) + dy), s)
    if k < .75 or not dm: o, n = ab[0], r.choice([x for x in Y.MON if x != ab[0]]); return s.replace(o, n) if full else s.replace(o[:3], n[:3])
    n = nd(28, int(dm[0])); return s[:dm.start()] + (f"{n:02d}" if len(dm[0]) == 2 and dm[0][0] == "0" or " " in s and s[:2].isdigit() and any(x[:3] + " " in s for x in Y.MON if x != "May") else str(n)) + s[dm.end():]
def c5(s, r):
    D = [i for i, c in enumerate(s) if c.isdigit()]; A = [i for i, c in enumerate(s) if c.isalpha() and c not in "XZ" and i > 1]; a = list(s); k = r.random(); nw = lambda c, i: r.choice([x for x in ("0123456789" if c.isdigit() else Y.AL) if x != c and not (i == 0 and x == "0")])
    sw = [(i, j) for i, j in zip(D, D[1:]) if s[i] != s[j] and j == i + 1 and not (i == 0 and s[j] == "0")]
    if k < .2 and sw: i, j = r.choice(sw); a[i], a[j] = a[j], a[i]
    elif k < .4 and len(D) >= 4:
        for i in D[-4:]: a[i] = nw(a[i], i)
    elif k < .55 and A: i = r.choice(A); a[i] = nw(a[i], i)
    else:
        for i in r.sample(D, r.choice([1, 1, 2])): a[i] = nw(a[i], i)
    return "".join(a)
def c6(s, r):
    up = s.isupper(); t = s.title() if up else s; o = lambda l, x: r.choice([y for y in l if y.lower() != x.lower()]); p = t.split(); k = r.random(); person = p[0] in Y.FN
    if k < .18: i = r.choice([0, 1]) if person else 0; w = p[i]; pos = [n for n, c in enumerate(w) if n and c in "aeiou"]; n = r.choice(pos); p[i] = w[:n] + r.choice([v for v in "aeiou" if v != w[n]]) + w[n + 1:]
    elif person:
        if k < .75: p[0] = o(Y.FN, p[0])
        if k > .5: p[1] = o(Y.LN, p[1])
    elif t in Y.BK: p = o(Y.BK, t).split()
    else:
        tail = next((x for x in sorted(Y.CO3, key=len, reverse=True) if t.lower().endswith(x.lower())), None); mid = next((x for x in Y.CO2 if f" {x} " in f" {t} "), None)
        if k < .4 and tail: p = (t[:-len(tail)] + o(Y.CO3, tail)).split()
        elif k < .6 and mid: p = t.replace(mid, o(Y.CO2, mid)).split()
        else: p[0] = o(Y.CO1, p[0])
    out = " ".join(p); return out.upper() if up else out
FACT = {"C1": ("amt", c1), "C2": ("amt", c2), "C4": ("date", c4), "C5": ("id", c5), "C6": ("name", c6), "C7": ("mean", None)}
def added(ty, d, r):
    v = r.uniform(1.3, 9.6); dt = d.date(tag=False); g = Y.idt("")[:0]
    return r.choice({"turnover_certificate": [f"Sales up to {dt} have crossed INR {v * 7:.2f} crores.", "The concern may bid without paying earnest money.", f"Reserves and surplus: INR {v * 11:.2f} lakhs", f"Export income of Rs. {Y.rs(v * 310000, False)}/- is to be added."],
        "gst_certificate": [f"Penalty of Rs. {Y.rs(v * 21000, False)}/- has been waived.", f"Validity extended up to {dt}", "The holder may issue bills without charging tax.", f"Second place of work: {d.addr2}"],
        "bank_letter": [f"Further loan of INR {v * 6:.2f} lakhs is cleared for release.", "No interest will be charged from now on.", f"The bank stands surety up to Rs. {Y.rs(v * 420000, False)}/-", f"Name of joint borrower: {d.people[4]}"],
        "bank_statement": [f"Fixed deposit of INR {v * 5:.2f} lakhs matures on {dt}", f"Salary credit expected: Rs. {Y.rs(v * 13000)}", "The customer holds priority status at all branches.", f"Uncleared cheque Rs. {Y.rs(v * 47000)} will be added."],
        "invoice": [f"Received in full by cheque on {dt}", f"New account for payment: {d.r.randint(8 * 10**10, 9 * 10**10)}", f"Less rebate for bulk order Rs. {Y.rs(v * 2300)}", "Free replacement is promised for five years."],
        "salary_slip": [f"Festival bonus Rs. {Y.rs(v * 6100)} is included for this month.", f"Pay scale raised to Rs. {Y.rs(v * 24000, False)}/- from {dt}", "The employee is allowed to work from home.", f"Deputy head of section since {dt}"]}[ty])

def change(j, p, d, O, jpg, mp, r):
    kind = j["kind"]
    if kind == "C9": return M1.change("C9", p, d, O, jpg, mp, j["ty"], r)
    size = Image.open(io.BytesIO(jpg)).size; share = lambda b: [round(min(max(v / size[i % 2], 0), 1), 4) for i, v in enumerate(b)]
    if kind != "C8":
        fk, fn = FACT.get(kind) or (("unit", lambda s, r: UN[s]) if j["no"] < 6 else ("unitx", None)); c = []
        for fi, f in enumerate(p.facts):
            ws = [w for w in p.words if w["fact"] == fi]
            if f["kind"] != fk or not ws or len({w["line"] for w in ws}) > 1 or any(w["o"] is None for w in ws): continue
            ix = [w["o"] for w in ws]; full = " ".join(w["t"] for w in ws)
            if ix != list(range(ix[0], ix[0] + len(ix))) or len({O[i]["ln"] for i in ix}) > 1 or full.count(f["text"]) != 1 or (kind == "C5" and len(f["text"]) < 5): continue
            c.append((f, ix, full))
        if not c: return None
        if kind in ("C4", "C5", "C6"):   # long lists should not swallow the choice: prefer each distinct style equally
            sig = lambda x: re.sub(r"[A-Za-z]+", "a", re.sub(r"\d", "0", x[2])); k = r.choice(sorted({sig(x) for x in c})); c = [x for x in c if sig(x) == k]
        f, ix, full = r.choice(c); new = f["alt"] if f["alt"] else fn(f["text"], r)
        if new == f["text"]: return None
        after = full.replace(f["text"], new); nw = after.split(); old = [O[i] for i in ix]; bx = union([o["box"] for o in old])
        if (full, after) in OLD: return None
        if len(nw) == len(old): rep = [{**o, "t": t} for o, t in zip(old, nw)]
        else:
            x = bx[0]; k = (bx[2] - bx[0]) / HEL.getlength(after); k0 = (bx[2] - bx[0]) / HEL.getlength(full); k = k0 if k > k0 and r.random() < .5 else k; rep = []
            for t in nw: wd = HEL.getlength(t) * k; rep.append({"t": t, "box": [x, bx[1], x + wd, bx[3]], "base": old[0]["base"], "ln": old[0]["ln"]}); x += wd + HEL.getlength(" ") * k
        return O[:ix[0]] + rep + O[ix[-1] + 1:], {"kind": kind, "on_page": full, "before": " ".join(o["t"] for o in old), "after": after, "box": share(bx)}
    # C8: a line in blank paper, usually close to other text
    g = np.asarray(p.im.convert("L")).astype(int); g = np.abs(g - np.median(g)) > 25; txt = added(j["ty"], d, r); fs = r.choice([25, 27, 29]); w = int(HEL.getlength(txt) * fs / 1000); h = int(fs * 1.1); S = np.pad(g.cumsum(0).cumsum(1), ((1, 0), (1, 0))); free = lambda a, b, e, f: S[f, e] - S[b, e] - S[f, a] + S[b, a] == 0
    lefts = sorted({int(x["box"][0]) for x in p.words}); xs = r.sample(lefts, min(14, len(lefts))) + [int(np.percentile([x["box"][0] for x in p.words], q)) for q in (4, 10)] + [W - 130 - w]; c = []
    for x in xs:
        if x < 80 or x + w > W - 80: continue
        for y in range(110, H - 190, 7):
            if free(x - 22, y - 16, x + w + 22, y + h + 16): c.append((not free(max(x - 22, 0), max(y - 90, 0), x + w + 22, min(y + h + 90, H)), x, y))
    if not c: return None
    near = [q for q in c if q[0]]; _, x, y = r.choice(near if near and r.random() < .75 else c); bx = mp([x, y, x + w, y + h])
    if any(o["box"][0] < bx[2] and o["box"][2] > bx[0] and o["box"][1] < bx[3] and o["box"][3] > bx[1] for o in O): return None
    z = size[0] / W; A, B = mp([x, y, x, y]), mp([x + w, y, x + w, y]); sl = (B[1] - A[1]) / (B[0] - A[0]); hh = h * z; ln = max([o["ln"] for o in O] + [0]) + 1000; xx = A[0]; rep = []
    for t in txt.split():
        wd = HEL.getlength(t) * fs / 1000 * z; top = A[1] + sl * (xx + wd / 2 - A[0]) + r.uniform(-.6, .6); rep.append({"t": t, "box": [xx, top + .15 * hh, xx + wd, top + .85 * hh], "base": top + .82 * hh, "ln": ln}); xx += wd + HEL.getlength(" ") * fs / 1000 * z
    ends = [i for i in range(1, len(O) + 1) if i == len(O) or O[i]["ln"] != O[i - 1]["ln"]]; up = [i for i in ends if O[i - 1]["box"][3] <= bx[1]]; at = max(up, key=lambda i: O[i - 1]["box"][3]) if up else 0
    return O[:at] + rep + O[at:], {"kind": kind, "on_page": "", "before": "", "after": txt, "box": share(union([q["box"] for q in rep]))}

def job(j):
    why = []
    for att in range(14):
        seed = j["seed"] + att * 6101; r = random.Random(seed); ease = 1 if att < 5 else max(.5, 1 - .1 * (att - 4)); p, d = Y.draw(j["ty"], j["tpl"], seed, set(j["sp"])); notes = extras(p, j["sp"], r); sh = r.choice(["corner", "band", "edge"]) if "shadow" in j["sp"] else None
        notes = [n + f" ({sh})" if n == "shadow" else n for n in notes] + sorted(set(p.notes)); jpg, dpi, mp = M1.damage(p.im, j["q"], r, ease, sh); O = M1.ocr(jpg, dpi); thr = 0
        for w in p.words: w["sb"] = mp(w["box"])
        rate = M1.match(p.words, O)
        if rate < .75:
            O2 = M1.ocr(jpg, dpi, 2); r2 = M1.match(p.words, O2)
            if r2 > rate: O, rate, thr = O2, r2, 2
            else: M1.match(p.words, O)
        if rate < .62: why.append(f"read {rate:.2f}"); continue
        ch = change(j, p, d, O, jpg, mp, r) if j["kind"] else (None, None)
        if ch is None: why.append("no fact"); continue
        break
    else: return {**j, "fail": why}
    w, h = Image.open(io.BytesIO(jpg)).size; Ls = [O] + ([ch[0]] if j["kind"] else []); size = -(-(max(len(M1.content(o, w, h, dpi)[0]) for o in Ls) + 200) // 1024) * 1024
    date = f"20260{r.randint(1, 9)}{r.randint(10, 28)}{r.randint(10, 18)}{r.randint(10, 59)}00"; sfx = r.sample("12", 2); res = []
    for o, c, s in zip(Ls, (None, ch[1]), sfx):
        f = f"{j['base']}-{s}.pdf"; M1.pdf(OUT / f, jpg, o, dpi, size, date); res.append({"file": f, "base": j["base"], "split": "blind", "document": j["ty"], "template": j["tpl"], "quality": j["q"], "change": c, "notes": "; ".join(notes)})
    return {**j, "items": res, "rate": round(rate, 3), "att": att, "why": why, "dpi": dpi, "thr": thr}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True); J = plan(); load = lambda: [json.loads(f.read_text(encoding="utf8")) for f in sorted(WORK.glob("b*.json"))]
    if sys.argv[1] == "run":
        t0 = time.time(); lim = float(sys.argv[2]); todo = [j for j in J if not (WORK / f"{j['base']}.json").exists() and (len(sys.argv) < 4 or j["base"] in sys.argv[3])]
        with ProcessPoolExecutor(5) as ex:
            it = iter(todo); run = {ex.submit(job, j) for j in [x for _, x in zip(range(5), it)]}
            while run:
                f = next(as_completed(run)); run.discard(f); x = f.result(); (WORK / f"{x['base']}.json").write_text(json.dumps(x), encoding="utf8")
                if time.time() - t0 < lim and (n := next(it, None)): run.add(ex.submit(job, n))
        X = load(); print("done", len(X), "of", len(J), "fail", [(x["base"], x["kind"], x["ty"], x["tpl"], x["q"], x["fail"]) for x in X if "fail" in x], round(time.time() - t0), "s")
    else:
        A = sorted((i for x in load() for i in x["items"]), key=lambda i: i["file"]); (OUT / "answers.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf8"); print(len(A), "files")
