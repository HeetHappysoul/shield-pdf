"""Independent look at the finished files (pypdfium2 + pypdf)."""
import json, collections, hashlib, re, random, sys, pathlib
import pypdfium2 as pf, pypdf
from PIL import ImageDraw, Image
A=json.load(open("blind-2/answers.json",encoding="utf8")); by=collections.defaultdict(list); bad=[]
def text_in(f,box,pad=.0015):
    pg=pf.PdfDocument(f"blind-2/{f}")[0]; W,H=pg.get_size(); tp=pg.get_textpage(); out=[]
    for i in range(tp.count_chars()):
        c=tp.get_text_range(i,1)
        if not c.strip(): continue
        l,b,r,t=tp.get_charbox(i,loose=True); x=(l+r)/2/W; y=1-(b+t)/2/H
        if box[0]-pad<=x<=box[2]+pad and box[1]-pad*2<=y<=box[3]+pad*2: out.append(c)
    return "".join(out), tp.get_text_range()
sq=lambda s: re.sub(r"\s","",s)
for a in A: by[a["base"]].append(a)
for b,v in by.items():
    H=[]
    for a in v:
        rd=pypdf.PdfReader(f"blind-2/{a['file']}"); pg=rd.pages[0]; o=pg["/Resources"]["/XObject"]["/Im0"]; H.append((hashlib.md5(o._data).hexdigest(),pathlib.Path(f"blind-2/{a['file']}").stat().st_size,str(rd.metadata),len(rd.pages)))
        if b"3 Tr" not in pg.get_contents().get_data(): bad.append((b,"Tr"))
    if len(v)==2:
        if H[0]!=H[1]: bad.append((b,"partner differs",H))
        c=next(a for a in v if a["change"]); h=next(a for a in v if not a["change"]); ch=c["change"]
        tc,fc=text_in(c["file"],ch["box"]); th,fh=text_in(h["file"],ch["box"]); tc,th=sq(tc),sq(th)
        if ch["kind"]=="C9": ok = tc=="" and sq(ch["before"])[:200] in th or (tc=="" and sorted(th)==sorted(sq(ch["before"])))
        else: ok = tc==sq(ch["after"]) and th==sq(ch["before"])
        if fc==fh: ok=False
        if not ok: bad.append((b,ch["kind"],ch["before"],ch["after"],"| changed has:",tc,"| honest has:",th))
print("files",len(A),"bases",len(by),"pairs",sum(len(v)==2 for v in by.values()),"on disk",len(list(pathlib.Path("blind-2").glob("*.pdf"))))
C=lambda f,S=A: dict(collections.Counter(f(a) for a in S)); ch=[a for a in A if a["change"]]; hon=[a for a in A if len(by[a["base"]])==1]
print(C(lambda a:a["change"]["kind"],ch)); print("quality all",C(lambda a:a["quality"])," singles",C(lambda a:a["quality"],hon)); print("types",C(lambda a:a["document"])); print("templates",C(lambda a:a["template"]))
print("changed file suffix",C(lambda a:a["file"][-5],ch)); print("special in pairs",sum(bool(a["notes"]) for a in ch)); print("bad",len(bad)); [print(x) for x in bad]
for a in ch: print(a["base"],a["quality"][0],a["change"]["kind"],"|",a["change"]["on_page"],"|",a["change"]["before"],"->",a["change"]["after"])
O=json.load(open("blind-1/answers.json",encoding="utf8")); op={(x["change"]["before"],x["change"]["after"]) for x in O if x["change"]}; print("pairs shared with blind-1:",[a["base"] for a in ch if (a["change"]["before"],a["change"]["after"]) in op])
import glob; X=[json.load(open(f,encoding="utf8")) for f in glob.glob("work2/b*.json")]; K=collections.Counter
print("rates",{q:(min(x["rate"] for x in X if x["q"]==q),sorted(x["rate"] for x in X if x["q"]==q)[22]) for q in "good average poor".split()},"adaptive",K(x["q"] for x in X if x["thr"]),"redrawn",K(x["q"] for x in X if x["att"]),"softened",K(x["q"] for x in X if x["att"]>4),"why",K(w.split()[0] for x in X for w in x["why"]))
print("pair specials",K(s for x in X if x["kind"] for s in x["sp"]),"single",K(s for x in X if not x["kind"] for s in x["sp"])); print("kind/quality",sorted(K((x["kind"],x["q"]) for x in X if x["kind"]).values())[:3]); print("specimen missing in honest text:",sum("SYNTHETIC" not in pypdf.PdfReader("blind-2/"+a["file"]).pages[0].extract_text() for a in A if not a["change"]))
