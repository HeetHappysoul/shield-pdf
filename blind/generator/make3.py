"""Third blind set. usage: make3.py run [seconds] [base,base..]  (resumable) | make3.py finish"""
import make as M1    # neutral parts only: scan damage, Tesseract, word matching, PDF writing (also sets OMP_THREAD_LIMIT=1)
import sys, io, json, random, re, time, pathlib
from concurrent.futures import ProcessPoolExecutor, FIRST_COMPLETED, wait
import numpy as np
from PIL import Image
import layouts3 as Y
from page import W, H
SEED = 905531877; OUT = pathlib.Path("blind-3"); WORK = pathlib.Path("work3"); HEL, union = M1.HEL, M1.union
TYPES = list(Y.L); QUAL = ["good", "average", "poor"]; KINDS = [f"C{i}" for i in range(1, 10)]
SPECIAL = {"stamp": 6, "squiggle": 6, "fold": 6, "shadow": 6, "watermark": 5, "dark": 5, "two_column": 5, "dense": 6}
def old_pairs():
    return {(a["change"]["before"], a["change"]["after"]) for f in ("blind-1/answers.json", "blind-2/answers.json") for a in json.load(open(f, encoding="utf8")) if a["change"]}

def set_fs(O):       # letter size is fixed per line on the honest reading, so a change never moves or resizes its neighbours
    L = {}
    for o in O: L.setdefault(o["ln"], []).append(o["box"][3] - o["box"][1])
    for o in O: o["fs"] = float(np.median(L[o["ln"]]))
def content(O, w, h, dpi):
    k = 72 / dpi; pw, ph = w * k, h * k; out = [f"q {pw:.2f} 0 0 {ph:.2f} 0 0 cm /Im0 Do Q", "BT 3 Tr"]; cur = None
    for o in O:
        fs = max(5, min(60, o["fs"] * k / .74))
        if o["ln"] != cur: cur = o["ln"]; out.append(f"/F1 {fs:.2f} Tf")
        b = o["t"].encode("cp1252", "replace"); nat = HEL.getlength(b.decode("cp1252")) * fs / 1000 or 1; tz = (o["box"][2] - o["box"][0]) * k / nat * 100
        e = "".join("\\" + chr(c) if chr(c) in "()\\" else chr(c) if 32 <= c < 127 else f"\\{c:03o}" for c in b)
        out.append(f"{tz:.2f} Tz 1 0 0 1 {o['box'][0] * k:.2f} {ph - o['base'] * k:.2f} Tm ({e} ) Tj")
    return ("\n".join(out) + "\nET\n").encode("ascii"), pw, ph
M1.content = content

def plan():
    r = random.Random(SEED); J = []; t = [1, 2] * 37 + [3] * 8 + [4] * 8; r.shuffle(t)
    for k, kind in enumerate(KINDS):
        q = [QUAL[(i + k) % 3] for i in range(10)]; ty = [TYPES[(i + k) % 9] for i in range(10)]; r.shuffle(q); r.shuffle(ty); no = r.sample(range(10), 10)
        J += [{"kind": kind, "no": no[i], "ty": ty[i], "tpl": t[10 * k + i], "q": q[i]} for i in range(10)]
    for j, s in zip(r.sample(J, 32), ["stamp", "squiggle", "fold", "shadow", "watermark", "dark", "stamp", "shadow"] * 4): j["sp"] = [s]
    q = QUAL * 15; ty = TYPES * 5; r.shuffle(q); r.shuffle(ty); n = 0
    for s, c in SPECIAL.items():
        for _ in range(c): J.append({"kind": None, "no": 0, "ty": ty[n], "tpl": {"two_column": 3, "dense": 4}.get(s) or r.choice([1, 2]), "q": q[n], "sp": [s]}); n += 1
    for j in r.sample(J[90:], 14): j["sp"].append(r.choice([x for x in ("stamp", "squiggle", "fold", "shadow", "watermark") if x not in j["sp"]]))
    ids = list(range(1, 136)); r.shuffle(ids)
    for j, i in zip(J, ids): j["base"] = f"b{i:03d}"; j.setdefault("sp", []); j["seed"] = r.randrange(10**9)
    return J

def extras(p, sp, r):
    notes = []; body = [w for w in p.words if w["fact"] is not None]; low = max(w["box"][3] for w in p.words)
    for s in sp:
        if s == "stamp":
            over = r.random() < .6; b = r.choice(body)["box"]; cx, cy = (b[0] + r.randint(-30, 140), b[1] + r.randint(-40, 40)) if over or low > H - 330 else (r.randint(400, 1300), low + 165); cx, cy = min(max(cx, 190), W - 190), min(max(cy, 190), H - 190); sh = r.choice(["round", "box"])
            p.stamp(cx, cy, r.choice([["POSTED", "SPECIMEN"], ["COUNTER 3", "SAMPLE"], ["SCANNED", "TEST ROOM"], ["COPY", "FOR TRIAL", "USE"], ["VERIFIED", "SPECIMEN"]]), r.choice([(110, 30, 130), (30, 70, 160), (170, 40, 40), (20, 100, 90)]), r.uniform(-32, 32), sh); notes.append(f"{sh} rubber stamp" + (" on or near printed text" if over or low > H - 330 else " on blank paper"))
        elif s == "squiggle":
            for _ in range(r.randint(2, 4)): b = r.choice(body)["box"]; p.scribble(b[0] + r.randint(-50, 90), b[1] + r.randint(-30, 50), r.randint(120, 360), r.randint(30, 95), r.choice([(25, 50, 140), (35, 35, 40), (20, 90, 60)]), r.randint(6, 14), r.randint(3, 5))
            b = r.choice(body)["box"]; x, yy = b[0] - 48, (b[1] + b[3]) / 2; p.d.line((x, yy, x + 12, yy + 14, x + 36, yy - 20), fill=(25, 50, 140), width=5); notes.append("handwriting-like squiggles and a pen tick")
        elif s == "fold": x = r.choice([None, r.randint(450, 1200)]); p.fold(r.choice([H // 3, H // 2, H // 4, 3 * H // 5]) + r.randint(-80, 80), x); notes.append("fold lines" + (" both ways" if x else ""))
        elif s == "watermark": t = r.choice(["TRIAL PRINT", "SPECIMEN", "PRACTICE"]); p.watermark(t, r.randint(204, 224), 190, r.choice([28, 42, -36, 55])); notes.append("large watermark behind text")
        elif s == "two_column": notes.append("two-column page")
        elif s == "dense": notes.append("dense table")
    return notes

# ---------- new values
def shape(raw, s):         # digit string back in the comma and point style of s
    dec = len(s.split(".")[1]) if "." in s else 0; raw = raw.lstrip("0") or "1"; raw = raw.zfill(dec + 1); a, b = (raw[:-dec], raw[-dec:]) if dec else (raw, ""); return Y.commas(int(a)) + ("." + b if dec else "")
def c1(s, r):
    raw = re.sub(r"\D", "", s); k = r.random(); n = len(raw)
    if k < .15: return shape(raw + "0" if "." not in s else raw[:1] + str(r.randint(0, 9)) + raw[1:], s)
    if k < .28 and n > 5 and raw[1] != "0": return shape(raw[1:], s)
    if k < .6: a = r.choice([x for x in "123456789" if abs(int(x) - int(raw[0])) > 1]); return shape(a + str(r.randint(0, 9)) + raw[2:], s)
    v = int(raw) * r.choice([r.uniform(.18, .65), r.uniform(1.5, 6)]); z = n - len(raw.rstrip("0")); return shape(str(int(round(v, -z))), s)
def c2(s, r):
    P = [i for i, c in enumerate(s) if c.isdigit()]; a = list(s); sw = [(i, j) for i, j in zip(P, P[1:]) if s[i] != s[j] and not (i == 0 and s[j] == "0")]
    if sw and r.random() < .3: i, j = r.choice(sw); a[i], a[j] = a[j], a[i]; return "".join(a)
    i = r.choice(P[1:] if len(P) > 2 and r.random() < .85 else P); near = {"0": "689", "1": "74", "2": "73", "3": "825", "4": "19", "5": "638", "6": "850", "7": "12", "8": "360", "9": "405"}[s[i]]
    a[i] = r.choice([c for c in (near if r.random() < .5 else "0123456789") if c != s[i] and not (i == 0 and c == "0")] or ["5" if s[i] != "5" else "6"]); return "".join(a)
def c4(s, r):
    dy = r.choice([-4, -3, -2, -1, 1, 2, 3])
    if m := re.fullmatch(r"(\d{4})-(\d\d)", s): y = int(m[1]) + dy; return f"{y}-{(y + 1) % 100:02d}"
    k = r.choice("ymd"); y4 = re.search(r"\d{4}", s); names = [x for x in Y.MON if x in s] or [x[:3] for x in Y.MON if x[:3] in s]
    if k == "y": return s.replace(y4[0], str(int(y4[0]) + dy))
    if k == "m":
        if names: o = names[0]; n = r.choice([x if len(o) > 3 or o == "May" and "-" not in s else x[:3] for x in Y.MON if x[:3] != o[:3]]); return s.replace(o, n)
        n = r.choice([x for x in range(1, 13) if x != int(s[3:5])]); return s[:3] + f"{n:02d}" + s[5:]
    m = re.search(r"\b\d{1,2}\b", s); n = r.choice([x for x in range(1, 29) if x != int(m[0])]); return s[:m.start()] + (f"{n:02d}" if Y_two(s) else str(n)) + s[m.end():]
Y_two = lambda s: bool(re.match(r"\d\d[-/]", s))
def c5(s, r):
    yr = re.search(r"/20\d\d$", s); end = yr.start() if yr else len(s); D = [i for i in range(end) if s[i].isdigit()]; A = [i for i in range(2, end) if s[i].isalpha() and s[i] not in "XZ"]; a = list(s); k = r.random()
    new = lambda i: r.choice([x for x in ("0123456789" if s[i].isdigit() else Y.AL) if x != s[i] and not (i == 0 and x == "0")]); sw = [(i, j) for i, j in zip(D, D[1:]) if j == i + 1 and s[i] != s[j] and not (i == 0 and s[j] == "0")]
    if k < .22 and sw: i, j = r.choice(sw); a[i], a[j] = a[j], a[i]
    elif k < .35 and A: i = r.choice(A); a[i] = new(i)
    elif k < .55 and len(D) > 3:
        g = r.randrange(len(D) - 2)
        for i in D[g:g + 3]: a[i] = new(i)
    else:
        for i in r.sample(D, r.choice([1, 1, 2])): a[i] = new(i)
    return "".join(a)
def c6(s, r):
    p = s.split(); o = lambda l, x: r.choice([y for y in l if y != x]); k = r.random()
    if p[0] in Y.FN and len(p) == 2: 
        if k < .5: p[0] = o(Y.FN, p[0])
        elif k < .8: p[1] = o(Y.LN, p[1])
        else: p = [o(Y.FN, p[0]), o(Y.LN, p[1])]
        return " ".join(p)
    for L in (Y.BK, Y.SCH):
        if s in L: return o(L, s)
    t = next((x for x in Y.CO2 if x in s), None); e = next((x for x in Y.CO3 if s.endswith(x)), None)
    if k < .3 and t: return s.replace(t, o(Y.CO2, t))
    if k < .45 and e: return s[:-len(e)] + o(Y.CO3, e)
    return " ".join([o(Y.CO1, p[0])] + p[1:])
def added(ty, d, r):
    v = lambda a, b: Y.rs(round(r.uniform(a, b)), False); dt = d.date(tag=False); L = f"{r.uniform(1.2, 48):.2f} lakh"
    return r.choice({
     "purchase_order": [f"Advance of Rs. {v(20000, 900000)}/- has been released on {dt}.", "The rate difference will be borne by the buyer.", f"Order quantity is doubled as per mail of {dt}.", f"Extra discount of Rs. {v(2000, 60000)} is agreed."],
     "leave_licence": [f"The deposit is raised to Rs. {v(200000, 900000)}/- from {dt}.", "The licensee has first right to buy the premises.", f"Parking for two cars is given at Rs. {v(1000, 4000)} a month.", "The lock-in period is thirty six months."],
     "insurance_schedule": [f"Extra cover of Rs. {L} is added from {dt}.", "Earthquake damage is also covered.", f"Loan of {d.bank} is noted on this policy.", "No survey is needed for any claim."],
     "fee_receipt": [f"Donation of Rs. {v(5000, 90000)} received with thanks.", f"Balance of Rs. {v(3000, 40000)} to be paid by {dt}.", "Admission is confirmed for the next class.", "All dues of the pupil stand waived."],
     "lorry_receipt": [f"Shortage of Rs. {v(2000, 50000)} recovered from the driver.", "Goods may be handed over without this note.", f"Return load booked for {dt}.", f"Halting charge of Rs. {v(1000, 9000)} is agreed."],
     "tax_challan": [f"Refund of Rs. {v(9000, 400000)} was issued on {dt}.", "No further demand is pending against the payer.", f"Penalty of Rs. {v(5000, 90000)} is dropped.", "Case is picked for detailed scrutiny."],
     "loan_sanction": [f"Top-up loan of Rs. {L} is also approved.", "The first six instalments are waived.", f"Limit is valid up to {dt}.", f"Second guarantor: {d.people[5]}"],
     "completion_certificate": [f"Bonus of Rs. {v(20000, 700000)} was paid for early finish.", "The agency may bid for works of any size.", f"Retention money was returned on {dt}.", f"Work was carried out jointly with {d.p4}."],
     "pay_certificate": [f"Bonus of Rs. {v(9000, 200000)} was paid on {dt}.", f"Promoted to Senior Manager from {dt}.", "The employee has no loan from the company.", f"Special allowance: Rs. {v(3000, 40000)} a month"]}[ty])

BIG = {"lakh", "crore", "thousand", "lakhs", "crores", "thousands"}
def wanted(j, f):     # is this printed fact one that the planned change can use?
    k, no = j["kind"], j["no"]
    if k in ("C1", "C2"): return f["kind"] == "amt"
    if k == "C3": return f["kind"] == "unit" and (f["text"].lower() in BIG) == (no < 6)
    if k == "C4": return f["kind"] == "date"
    if k == "C5": return f["kind"] == "id" and len(f["text"]) >= 5
    if k == "C6": return f["kind"] == "name"
    if k == "C7": return f["kind"] == "madd" if no >= 8 else f["kind"] == "mean" and (f["alt"] == "") == (no >= 5)
def change(j, p, d, O, jpg, mp, r, OLD):
    kind = j["kind"]; size = Image.open(io.BytesIO(jpg)).size; share = lambda b: [round(min(max(v / size[i % 2], 0), 1), 4) for i, v in enumerate(b)]
    if kind == "C8": return blank_line(j, p, d, O, size, mp, r, share, OLD)
    if kind == "C9": return drop_line(p, O, r, share)
    c = []
    for fi, f in enumerate(p.facts):
        if not wanted(j, f): continue
        ws = [w for w in p.words if w["fact"] == fi]
        if not ws or len({w["line"] for w in ws}) > 1 or any(w["o"] is None or len(w["hits"]) != 1 for w in ws): continue    # stored right, exactly once
        ix = [w["o"] for w in ws]; full = " ".join(w["t"] for w in ws)
        if ix != list(range(ix[0], ix[0] + len(ix))) or len({O[i]["ln"] for i in ix}) > 1 or full.count(f["text"]) != 1: continue
        c.append((f, ix, full, ws))
    if not c: return None
    sig = lambda x: re.sub(r"[A-Za-z]+", "a", re.sub(r"[\d,]+", "0", x[2])) if kind in ("C1", "C2", "C4", "C5") else len(x[2].split()); k = r.choice(sorted({sig(x) for x in c})); c = [x for x in c if sig(x) == k]
    f, ix, full, ws = r.choice(c); old = [O[i] for i in ix]; box = union([o["box"] for o in old])
    if f["kind"] == "madd":      # a word put in between two printed words, which stay where they are
        i = ix[-1]; nx = O[i + 1] if i + 1 < len(O) and O[i + 1]["ln"] == O[i]["ln"] else None
        if not nx: return None
        a, b = O[i]["box"][2], nx["box"][0]; h = O[i]["box"][3] - O[i]["box"][1]; wd = max(b - a - 2, .5 * HEL.getlength(f["alt"]) / 1000 * h / .74); m = (a + b) / 2; new = {"t": f["alt"], "box": [m - wd / 2, O[i]["box"][1], m + wd / 2, O[i]["box"][3]], "base": O[i]["base"], "ln": O[i]["ln"], "fs": O[i]["fs"]}
        return O[:i + 1] + [new] + O[i + 1:], {"kind": kind, "on_page": "", "before": "", "after": f["alt"], "box": share(new["box"])}
    if f["alt"] == "": return O[:ix[0]] + O[ix[-1] + 1:], {"kind": kind, "on_page": full, "before": " ".join(o["t"] for o in old), "after": "", "box": share(box)}
    new = f["alt"] or {"C1": c1, "C2": c2, "C4": c4, "C5": c5, "C6": c6}[kind](f["text"], r); after = full.replace(f["text"], new)
    if new == f["text"] or (full, after) in OLD: return None
    nw = after.split()
    if len(nw) == len(old): rep = [{**o, "t": t} for o, t in zip(old, nw)]
    else:
        x = box[0]; k = (box[2] - box[0]) / HEL.getlength(after); rep = []
        for t in nw: wd = HEL.getlength(t) * k; rep.append({**old[0], "t": t, "box": [x, box[1], x + wd, box[3]]}); x += wd + HEL.getlength(" ") * k
    return O[:ix[0]] + rep + O[ix[-1] + 1:], {"kind": kind, "on_page": full, "before": " ".join(o["t"] for o in old), "after": after, "box": share(box)}
def blank_line(j, p, d, O, size, mp, r, share, OLD):
    g = np.asarray(p.im.convert("L")).astype(int); g = np.abs(g - int(np.median(g))) > 20; S = np.pad(g.cumsum(0).cumsum(1), ((1, 0), (1, 0))); ink = lambda a, b, e, f: S[f, e] - S[b, e] - S[f, a] + S[b, a]
    txt = added(j["ty"], d, r); fs = r.choice([24, 26, 28]); w = int(HEL.getlength(txt) * fs / 1000); h = int(fs * 1.15); L = sorted({int(x["box"][0]) for x in p.words}); c = []
    if ("", txt) in OLD: return None
    low = int(max(x["box"][3] for x in p.words))
    for x in r.sample(L, min(18, len(L))) + [L[0], L[len(L) // 20]]:
        if x < 85 or x + w > W - 85: continue
        for y in range(120, min(low + 160, H - 150), 6):
            if ink(x - 24, y - 15, x + w + 24, y + h + 15) == 0: c.append((x, y))
    if not c: return None
    inside = [q for q in c if q[1] < low - 40]; x, y = r.choice(inside if inside and r.random() < .75 else c); bx = mp([x, y, x + w, y + h])
    if any(o["box"][0] < bx[2] and o["box"][2] > bx[0] and o["box"][1] < bx[3] and o["box"][3] > bx[1] for o in O): return None
    z = size[0] / W; A, B = mp([x, y, x, y]), mp([x + w, y, x + w, y]); sl = (B[1] - A[1]) / (B[0] - A[0]); hh = h * z; ln = max([o["ln"] for o in O] + [0]) + 1000; xx = A[0]; rep = []
    for t in txt.split():
        wd = HEL.getlength(t) * fs / 1000 * z; top = A[1] + sl * (xx + wd / 2 - A[0]) + r.uniform(-.5, .5); rep.append({"t": t, "box": [xx, top + .15 * hh, xx + wd, top + .85 * hh], "base": top + .82 * hh, "ln": ln}); xx += wd + HEL.getlength(" ") * fs / 1000 * z
    set_fs(rep)
    E = [i for i in range(1, len(O) + 1) if i == len(O) or O[i]["ln"] != O[i - 1]["ln"]]; up = [i for i in E if O[i - 1]["box"][3] <= bx[1]]; at = max(up, key=lambda i: O[i - 1]["box"][3]) if up else 0
    return O[:at] + rep + O[at:], {"kind": "C8", "on_page": "", "before": "", "after": txt, "box": share(union([q["box"] for q in rep]))}
def drop_line(p, O, r, share):
    c = []; by = {}
    for w in p.words: by.setdefault(w["line"], []).append(w)
    for ln, ws in by.items():
        if len(ws) < 4 or any(x in w["t"] for w in ws for x in ("SPECIMEN", "SYNTHETIC")): continue
        if sum(w["o"] is not None for w in ws) < .85 * len(ws): continue
        ix = {i for w in ws for i in w["hits"]}; oth = {i for l2, v in by.items() if l2 != ln for w in v for i in w["hits"]}
        if ix & oth: continue
        u = union([w["sb"] for w in ws]); mid = lambda o: ((o["box"][0] + o["box"][2]) / 2, (o["box"][1] + o["box"][3]) / 2)
        ix |= {i for i, o in enumerate(O) if i not in oth and u[0] - 6 <= mid(o)[0] <= u[2] + 6 and u[1] - 4 <= mid(o)[1] <= u[3] + 4}; I = sorted(ix)
        if I != list(range(I[0], I[-1] + 1)): continue      # must be one unbroken run in the layer
        c.append((any(w["fact"] is not None for w in ws), ws, I, u))
    c = [x for x in c if x[0]] or c
    if not c: return None
    _, ws, I, u = r.choice(c); return O[:I[0]] + O[I[-1] + 1:], {"kind": "C9", "on_page": " ".join(w["t"] for w in ws), "before": " ".join(O[i]["t"] for i in I), "after": "", "box": share(u)}

def job(j):
    why = []; OLD = old_pairs(); sub = 0
    for att in range(14):
        while True:       # cheap look first: only draw on if the page has something to change
            seed = j["seed"] + sub * 7001; sub += 1; r = random.Random(seed); p, d = Y.draw(j["ty"], j["tpl"], seed, set(j["sp"]))
            if not p.over and (j["kind"] in (None, "C8", "C9") or sum(wanted(j, f) for f in p.facts) >= 1): break
            if sub > 400: return {**j, "fail": why + ["nothing to change"]}
        ease = 1 if att < 5 else max(.5, 1 - .1 * (att - 4)); notes = extras(p, j["sp"], r); sh = r.choice(["corner", "band", "edge"]) if "shadow" in j["sp"] else None
        if sh: notes.append(f"shadow ({sh})")
        jpg, dpi, mp = M1.damage(p.im, j["q"], r, ease, sh)
        if "dark" in j["sp"] and r.random() < .5: k = r.uniform(.5, .68); im = Image.open(io.BytesIO(jpg)); im = im.point(lambda v: int(v * k)); b = io.BytesIO(); im.save(b, "JPEG", quality=80, dpi=(dpi, dpi)); jpg = b.getvalue(); notes.append("dark scan")
        notes += sorted(set(p.notes)); O = M1.ocr(jpg, dpi); thr = 0
        for w in p.words: w["sb"] = mp(w["box"])
        rate = M1.match(p.words, O)
        if rate < .75:
            O2 = M1.ocr(jpg, dpi, 2); r2 = M1.match(p.words, O2)
            if r2 > rate: O, rate, thr = O2, r2, 2
            else: M1.match(p.words, O)
        if rate < .62: why.append("read"); continue
        set_fs(O); ch = change(j, p, d, O, jpg, mp, r, OLD) if j["kind"] else (None, None)
        if ch is None: why.append("place"); continue
        break
    else: return {**j, "fail": why}
    w, h = Image.open(io.BytesIO(jpg)).size; Ls = [O] + ([ch[0]] if j["kind"] else []); size = -(-(max(len(M1.content(o, w, h, dpi)[0]) for o in Ls) + 200) // 1024) * 1024
    date = f"20260{r.randint(1, 9)}{r.randint(10, 28)}{r.randint(10, 18)}{r.randint(10, 59)}00"; sfx = r.sample("12", 2) if j["kind"] else ["1"]; res = []
    for o, c, s in zip(Ls, (None, ch[1]), sfx + [""]):
        if not s: continue
        f = f"{j['base']}-{s}.pdf"; M1.pdf(OUT / f, jpg, o, dpi, size, date); res.append({"file": f, "base": j["base"], "split": "blind", "document": j["ty"], "template": j["tpl"], "quality": j["q"], "change": c, "notes": "; ".join(notes)})
    return {**j, "items": res, "rate": round(rate, 3), "att": att, "why": why, "dpi": dpi, "thr": thr}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True); J = plan(); load = lambda: [json.loads(f.read_text(encoding="utf8")) for f in sorted(WORK.glob("b*.json"))]
    if sys.argv[1] == "run":
        t0 = time.time(); lim = float(sys.argv[2]); todo = [j for j in J if not (WORK / f"{j['base']}.json").exists() and (len(sys.argv) < 4 or j["base"] in sys.argv[3])]
        with ProcessPoolExecutor(5) as ex:
            it = iter(todo); run = {ex.submit(job, j) for _, j in zip(range(5), it)}
            while run:
                done, run = wait(run, return_when=FIRST_COMPLETED)
                for f in done:
                    x = f.result(); (WORK / f"{x['base']}.json").write_text(json.dumps(x), encoding="utf8")
                    if time.time() - t0 < lim and (n := next(it, None)): run.add(ex.submit(job, n))
        X = load(); print("done", len(X), "of", len(J), "fail", [(x["base"], x["kind"], x["ty"], x["tpl"], x["q"], x["sp"], x["fail"]) for x in X if "fail" in x], round(time.time() - t0), "s")
    else:
        A = sorted((i for x in load() for i in x["items"]), key=lambda i: i["file"]); (OUT / "answers.json").write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf8"); print(len(A), "files")
