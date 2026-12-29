"""Independent look at the finished third set; reads only the PDFs and answers.json (pypdf + pypdfium2), shares no code with make3.py."""
import json, collections, hashlib, re, difflib, pathlib, sys
import pypdfium2 as pf, pypdf
V = "-v" in sys.argv; D = pathlib.Path("blind-3"); A = json.load(open(D / "answers.json", encoding="utf8")); by = collections.defaultdict(list); bad = []; C = collections.Counter
for a in A: by[a["base"]].append(a)
CMD = re.compile(rb"([\d.]+) Tz 1 0 0 1 ([-\d.]+) ([-\d.]+) Tm \(((?:\\.|[^\\)])*)\) Tj")
UN = lambda b: re.sub(rb"\\(\d{3}|.)", lambda m: bytes([int(m[1], 8)]) if len(m[1]) == 3 else m[1], b).decode("cp1252", "replace").strip()
def layer(f):      # every hidden word with its place, from the raw page stream
    raw = pypdf.PdfReader(D / f).pages[0].get_contents().get_data(); return raw, [(UN(m[4]), m[2], m[3], m[1]) for m in CMD.finditer(raw)]
def in_box(f, box, px, py):
    pg = pf.PdfDocument(D / f)[0]; W, H = pg.get_size(); tp = pg.get_textpage(); out = []
    for i in range(tp.count_chars()):
        c = tp.get_text_range(i, 1)
        if not c.strip(): continue
        l, b, r, t = tp.get_charbox(i, loose=True); x, y = (l + r) / 2 / W, 1 - (b + t) / 2 / H
        if box[0] - px <= x <= box[2] + px and box[1] - py <= y <= box[3] + py: out.append(c)
    return "".join(out), tp.get_text_range()
sq = lambda s: re.sub(r"\s", "", s).encode("cp1252", "replace").decode("cp1252")
opened = 0; ink = 0
for a in A:
    pg = pf.PdfDocument(D / a["file"]); assert len(pg) == 1; im = pg[0].render(scale=.3).to_pil().convert("L"); lo, hi = im.getextrema(); opened += 1; ink += hi - lo > 60
    ch = a["change"]
    if ch and not (len(ch["box"]) == 4 and 0 <= ch["box"][0] < ch["box"][2] <= 1 and 0 <= ch["box"][1] < ch["box"][3] <= 1): bad.append((a["base"], "box"))
for b, v in by.items():
    S = []
    for a in v:
        rd = pypdf.PdfReader(D / a["file"]); pg = rd.pages[0]; S.append((hashlib.md5(pg["/Resources"]["/XObject"]["/Im0"]._data).hexdigest(), (D / a["file"]).stat().st_size, str(rd.metadata), str(pg.mediabox)))
        if b"BT 3 Tr" not in pg.get_contents().get_data(): bad.append((b, "render mode"))
    if len(v) == 1:
        if v[0]["change"] is not None or not v[0]["file"].endswith("-1.pdf"): bad.append((b, "single"))
        continue
    if S[0] != S[1]: bad.append((b, "partner differs in picture, size or style"))
    if sum(a["change"] is not None for a in v) != 1: bad.append((b, "not one change")); continue
    if any(v[0][k] != v[1][k] for k in ("document", "template", "quality", "notes")): bad.append((b, "labels"))
    c = next(a for a in v if a["change"]); h = next(a for a in v if not a["change"]); ch = c["change"]; rc, wc = layer(c["file"]); rh, wh = layer(h["file"])
    if len(wc) != rc.count(b" Tj") or len(wh) != rh.count(b" Tj"): bad.append((b, "stream parse"))
    ops = [o for o in difflib.SequenceMatcher(None, [w[0] for w in wh], [w[0] for w in wc], autojunk=False).get_opcodes() if o[0] != "equal"]
    nb, na = len(ch["before"].split()), len(ch["after"].split()); pre = 0; m = min(len(wh), len(wc))
    while pre < m and wh[pre] == wc[pre]: pre += 1
    suf = 0
    while suf < m - pre and wh[-1 - suf] == wc[-1 - suf]: suf += 1
    # everything outside the changed words is identical, position included; what is left is before -> after
    lh, lc = wh[pre:len(wh) - suf], wc[pre:len(wc) - suf]; ok = len(lh) <= nb and len(lc) <= na and len(wh) - len(wc) == nb - na
    full_h = [w[0] for w in wh]; full_c = [w[0] for w in wc]; hit = False
    for i in range(max(0, pre - nb - na), pre + 1):
        if full_h[:i] == full_c[:i] and full_h[i:i + nb] == [sq(x) for x in ch["before"].split()] and full_c[i:i + na] == [sq(x) for x in ch["after"].split()] and full_h[i + nb:] == full_c[i + na:]: hit = True
    if not ok or not hit or not ops: bad.append((b, ch["kind"], "layer change is not exactly the one in the key"))
    if ch["on_page"] and ch["kind"] != "C9" and sq(ch["on_page"]).translate(str.maketrans("’‘—–", "''--")) != sq(ch["before"]).translate(str.maketrans("’‘—–", "''--")): bad.append((b, ch["kind"], "honest layer is not the printed value"))
    # second reader: characters found at the place of the change
    tc, fc = in_box(c["file"], ch["box"], .002, .004); th, fh = in_box(h["file"], ch["box"], .002, .004)
    good = (sq(ch["after"]) in tc if na else True) and (sq(ch["before"]) in th if nb else True) and fc != fh and tc != th
    if ch["kind"] == "C9": good = fc != fh and len(tc) <= .15 * len(th) and sum((C(sq(ch["before"])) & C(th)).values()) >= .95 * len(sq(ch["before"]))
    if ch["kind"] == "C8": good = th == "" and tc == sq(ch["after"])
    if not good: bad.append((b, ch["kind"], "second reader disagrees at the place"))
n = lambda f, S=A: dict(sorted(C(f(a) for a in S).items())); ch = [a for a in A if a["change"]]; one = [v[0] for v in by.values() if len(v) == 1]; two = [v[0] for v in by.values() if len(v) == 2]
print("files", len(A), "on disk", len(list(D.glob("*.pdf"))), "names match", {a["file"] for a in A} == {f.name for f in D.glob("*.pdf")}, "opened", opened, "with picture", ink); print("bases", len(by), sorted(by) == [f"b{i:03d}" for i in range(1, 136)], "pairs", len(two), "singles", len(one))
print("kinds", n(lambda a: a["change"]["kind"], ch)); print("quality pairs", n(lambda a: a["quality"], two), "singles", n(lambda a: a["quality"], one)); print("types pairs", n(lambda a: a["document"], two)); print("types singles", n(lambda a: a["document"], one)); print("templates", n(lambda a: a["template"], two + one)); print("changed suffix", n(lambda a: a["file"][-5], ch))
N = C(); [N.update({re.sub(r" \(.*| on .*", "", x) for x in a["notes"].split("; ") if x}) for a in one]; print("single specials", dict(N)); N = C(); [N.update({re.sub(r" \(.*| on .*", "", x) for x in a["notes"].split("; ") if x}) for a in two]; print("pair specials", dict(N))
old = {(x["change"]["before"], x["change"]["after"]) for f in ("blind-1", "blind-2") for x in json.load(open(f + "/answers.json", encoding="utf8")) if x["change"]}; print("before/after shared with earlier sets", sum((a["change"]["before"], a["change"]["after"]) in old for a in ch))
print("distinct pictures", len({hashlib.md5(pypdf.PdfReader(D / v[0]["file"]).pages[0]["/Resources"]["/XObject"]["/Im0"]._data).hexdigest() for v in by.values()}))
print("bad", len(bad)); [print(x) for x in bad]
if V: [print(a["base"], a["quality"][0], a["change"]["kind"], "|", a["change"]["on_page"], "|", a["change"]["before"], "->", a["change"]["after"]) for a in sorted(ch, key=lambda a: a["change"]["kind"])]
