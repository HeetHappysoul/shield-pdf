"""Checks blind set 5 from the finished files only.
Run: uv run python check5.py [first] [count], then uv run python check5.py report"""
import hashlib
import json
import pickle
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pypdf
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
OUT, WORK = HERE / "blind-5", HERE / "work5"


def squash(t):
    return re.sub(r"\s+", "", t.replace("\x00", "").replace("\ufffe", "-").replace("\u00ad", "-"))


def ocr(im, mode=7):
    import tesserocr
    with tesserocr.PyTessBaseAPI(path=str(HERE / "tessdata"), psm=mode) as api:
        api.SetImage(im)
        return api.GetUTF8Text()


def one(e):
    f = OUT / e["file"]
    bad = []
    a = pypdf.PdfReader(f)
    b = pdfium.PdfDocument(f)
    b.init_forms()
    ta = [squash(p.extract_text()) for p in a.pages]
    tb = [squash(p.get_textpage().get_text_bounded()) for p in b]
    if not 1 <= len(ta) <= 3:
        bad.append("page count")
    size = tuple(round(v) for v in b[0].get_size())
    if tuple(sorted(size)) not in ((595, 842), (612, 792)):
        bad.append(f"paper {size}")
    ims = [p.render(scale=3, may_draw_forms=True).to_pil().convert("RGB") for p in b]
    for i, (x, y) in enumerate(zip(ta, tb)):
        for lib, t in (("pypdf", x), ("pdfium", y)):
            if "SYNTHETICSPECIMEN" not in t:
                bad.append(f"no SPECIMEN line in {lib} page {i + 1}")
    small = [im.resize((im.width // 3, im.height // 3), Image.LANCZOS) for im in ims]
    crop, seen = None, ""
    if e["changed"]:
        n = e["page"]
        for lib, t in (("pypdf", ta), ("pdfium", tb)):
            if squash(e["stored"]) not in t[n - 1]:
                bad.append(f"stored value not extracted by {lib}")
            if e["group"] == "box-and-text" and "last part" not in e["how"] and squash(e["on_page"]) not in t[n - 1]:
                bad.append(f"new text not extracted by {lib}")
        if e["stored"] == e["on_page"]:
            bad.append("same value")
        im = ims[n - 1]
        x0, y0, x1, y1 = (v * s for v, s in zip(e["box"], im.size * 2))
        crop = im.crop((int(x0 - 130), int(y0 - 32), int(x1 + 130), int(y1 + 32)))
        word = im.crop((int(x0 - 5), int(y0 - 4), int(x1 + 5), int(y1 + 4)))
        seen = squash(ocr(word.resize((word.width * 2, word.height * 2), Image.BICUBIC)))
        if squash(e["stored"]) == seen:
            bad.append("the stored value can be seen")
    fields = [w["/V"] for p in a.pages for w in (p.get("/Annots") or []) for w in [w.get_object()] if w.get("/FT") == "/Tx"]
    return e, bad, small, crop, seen, dict(a.metadata), f.stat(), hashlib.sha256(f.read_bytes()).hexdigest(), len(fields), "/OCProperties" in a.root_object


def sheet(ims, cols, w, h, path):
    s = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h), (120, 120, 120))
    g = ImageDraw.Draw(s)
    for i, (name, im) in enumerate(ims):
        im = im.copy()
        im.thumbnail((w - 6, h - 16), Image.LANCZOS)
        x, y = i % cols * w, i // cols * h
        s.paste(im, (x, y + 14))
        g.text((x + 3, y + 1), name, fill=(255, 255, 0))
    s.save(path)


def report():
    key = json.loads((OUT / "answers.json").read_text(encoding="utf-8"))
    done = [t for f in sorted(WORK.glob("check-*.pkl")) for t in pickle.loads(f.read_bytes())]
    done = sorted({t[0]["file"]: t for t in done}.values(), key=lambda t: t[0]["file"])
    lines = (OUT / "SHA256.txt").read_bytes()
    assert b"\r" not in lines and [t[0] for t in done] == key
    sums = dict(reversed(ln.split(" *")) for ln in lines.decode().splitlines())
    fail = 0
    for e, bad, *rest in done:
        if sums.get(e["file"]) != rest[5]:
            bad.append("hash")
        if bad:
            fail += 1
            print(e["file"], e["how"][:60], bad)
    if {p.name for p in OUT.glob("*.pdf")} != set(sums):
        print("files and hash list differ")
    old = {hashlib.sha256(p.read_bytes()).hexdigest() for d in ("blind-1", "blind-2", "blind-3", "blind-4") for p in (HERE / d).glob("*.pdf")}
    print("copies of older files:", len(old & set(sums.values())), "| same file twice:", 200 - len(set(sums.values())))
    build = json.loads((WORK / "build.json").read_text())
    print("stored value shows through:", [(b["file"], b["trick"], b["hidden"], b["under"]) for b in build if b["hidden"] > 6 or b["under"] > 6])
    ch, ho = [d for d in done if d[0]["changed"]], [d for d in done if not d[0]["changed"]]
    read = {}
    for d in ch:
        ok = squash(d[0]["on_page"]).lower() in d[4].lower()
        read.setdefault(d[0]["group"], []).append(ok)
        if not ok:
            print("  look at", d[0]["file"], repr(d[0]["on_page"]), "read as", repr(d[4]))
    print({g: f"{sum(v)}/{len(v)} read by OCR" for g, v in read.items()})
    print("groups", Counter(d[0]["group"] for d in ch), "\nfacts", Counter(d[0]["fact"] for d in ch), "\npages", Counter(d[0]["page"] for d in ch), "\nkinds", Counter(d[0]["kind"] for d in ho))
    print("documents", Counter(d[0]["document"] for d in done))
    for tag, part in (("changed", ch), ("honest", ho)):
        z = sorted(d[6].st_size // 1024 for d in part)
        print(tag, "KB", [z[k] for k in (0, 25, 50, 75, 99)], "| makers", dict(Counter(d[5]["/Producer"] for d in part)), "| keys", {tuple(d[5]) for d in part},
              "| file times", {d[6].st_mtime for d in part}, "| pages", dict(Counter(len(d[2]) for d in part)), "| with fields", sum(d[8] > 0 for d in part), "| with layers", sum(d[9] for d in part),
              "| landscape", sum(d[2][0].width > d[2][0].height for d in part))
    for f in WORK.glob("sheet-*.png"):
        f.unlink()
    for part, tag in ((ch, "c"), (ho, "h")):
        pages = [(f"{d[0]['file'][3:6]} p{i + 1} {d[0].get('kind', '')}", im) for d in part for i, im in enumerate(d[2])]
        for k in range(0, len(pages), 12):
            sheet(pages[k:k + 12], 6, 420, 610, WORK / f"sheet-{tag}{k // 12:02d}.png")
    for g in read:
        part = [d for d in ch if d[0]["group"] == g]
        sheet([(f"{d[0]['file'][3:6]} {d[0]['on_page']}  (stored {d[0]['stored']})".encode("ascii", "replace").decode(), d[3]) for d in part], 3, 640, 170, WORK / f"zoom-{g}.png")
    print(len(done), "files,", fail, "with a fault")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["report"]:
        return report()
    a, c = (int(v) for v in sys.argv[1:3])
    key = json.loads((OUT / "answers.json").read_text(encoding="utf-8"))[a:a + c]
    with ProcessPoolExecutor(4) as pool:
        (WORK / f"check-{a:03d}.pkl").write_bytes(pickle.dumps(list(pool.map(one, key))))


if __name__ == "__main__":
    main()
