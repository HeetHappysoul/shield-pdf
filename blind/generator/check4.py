"""Checks blind set 4 from the finished files only. Run: uv run python check4.py"""
import hashlib
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pypdf
import pypdfium2 as pdfium
from PIL import Image

HERE = Path(__file__).parent
OUT, WORK = HERE / "blind-4", HERE / "work4"


def squash(t):
    return re.sub(r"\s+", "", t.replace("\x00", ""))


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
    for i, (x, y) in enumerate(zip(ta, tb)):
        for lib, t in (("pypdf", x), ("pdfium", y)):
            if "SYNTHETICSPECIMEN" not in t:
                bad.append(f"no SPECIMEN line in {lib} page {i + 1}")
    ims = [p.render(scale=3, may_draw_forms=True).to_pil().convert("RGB") for p in b]
    small = [im.resize((im.width // 3, im.height // 3), Image.LANCZOS) for im in ims]
    n, crop, seen = e["page"], None, ""
    if e["changed"]:
        for lib, t in (("pypdf", ta), ("pdfium", tb)):
            if squash(e["stored"]) not in t[n - 1]:
                bad.append(f"stored value not extracted by {lib}")
        if e["stored"] == e["on_page"]:
            bad.append("same value")
        im = ims[n - 1]
        W, H = im.size
        x0, y0, x1, y1 = (v * s for v, s in zip(e["box"], (W, H, W, H)))
        crop = im.crop((int(x0 - 130), int(y0 - 30), int(x1 + 130), int(y1 + 30)))
        import tesserocr
        with tesserocr.PyTessBaseAPI(path=str(HERE / "tessdata"), psm=7) as api:
            word = im.crop((int(x0 - 4), int(y0 - 5), int(x1 + 4), int(y1 + 5)))
            api.SetImage(word.resize((word.width * 2, word.height * 2), Image.BICUBIC))
            seen = squash(api.GetUTF8Text())
        if squash(e["stored"]) == seen:
            bad.append("the stored value can be seen")
    elif [e[k] for k in ("fact", "page", "on_page", "stored", "box")] != ["", 0, "", "", []]:
        bad.append("key of an honest file is not empty")
    return e, bad, small, crop, seen, dict(a.metadata), f.stat().st_size, hashlib.sha256(f.read_bytes()).hexdigest()


def sheet(ims, cols, w, h, path):
    s = Image.new("RGB", (cols * w, -(-len(ims) // cols) * h), (120, 120, 120))
    from PIL import ImageDraw
    g = ImageDraw.Draw(s)
    for i, (name, im) in enumerate(ims):
        im = im.copy()
        im.thumbnail((w - 6, h - 16), Image.LANCZOS)
        x, y = i % cols * w, i // cols * h
        s.paste(im, (x, y + 14))
        g.text((x + 3, y + 1), name, fill=(255, 255, 0))
    s.save(path)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    key = json.loads((OUT / "answers.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(14) as pool:
        done = list(pool.map(one, key))
    sums = dict(reversed(l.split("  ")) for l in (OUT / "SHA256.txt").read_text().splitlines())
    fail = 0
    for e, bad, *_, digest in done:
        if sums.get(e["file"]) != digest:
            bad.append("hash")
        if bad:
            fail += 1
            print(e["file"], bad)
    if {p.name for p in OUT.glob("*.pdf")} != set(sums):
        print("files and hash list differ")
    hidden = [b for b in json.loads((WORK / "build.json").read_text()) if (b["hidden"] or 0) > 6]
    print("stored value shows through:", hidden)
    read = {}
    for e, _, _, _, seen, *_ in done:
        if e["changed"]:
            ok = squash(e["on_page"]) in seen
            read.setdefault(e["group"], []).append(ok)
            if not ok:
                print("  look at", e["file"], repr(e["on_page"]), "read as", repr(seen))
    print({g: f"{sum(v)}/{len(v)} read by OCR" for g, v in read.items()})
    for flag in (True, False):
        z = sorted(d[6] // 1024 for d in done if d[0]["changed"] == flag)
        print("changed" if flag else "honest", "KB: smallest, middle, largest", z[0], z[len(z) // 2], z[-1],
              "| makers", sorted({d[5].get("/Producer") for d in done if d[0]["changed"] == flag}), "| metadata keys", {tuple(d[5]) for d in done if d[0]["changed"] == flag})
    for flag, tag in ((True, "c"), (False, "h")):
        pages = [(f"{d[0]['file'][3:6]} p{i + 1}", im) for d in done if d[0]["changed"] == flag for i, im in enumerate(d[2])]
        for k in range(0, len(pages), 10):
            sheet(pages[k:k + 10], 5, 520, 760, WORK / f"sheet-{tag}{k // 10:02d}.png")
    for g in ("picture", "part-scan", "box-and-text", "own"):
        sheet([(f"{d[0]['file'][3:6]} {d[0]['on_page'].encode('ascii', 'replace').decode()}", d[3]) for d in done if d[0]["group"] == g], 4, 620, 175, WORK / f"zoom-{g}.png")
    print(len(done), "files,", fail, "with a fault")


if __name__ == "__main__":
    main()
