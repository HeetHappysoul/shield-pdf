"""Second set: new fictional data, new sentences, 18 new layouts + two new shared ones (4 = two-column, 5 = dense)."""
import random
from PIL import Image
import page as PG
from page import W, H
from layouts import commas, rs, w2
PG.FAM.update({"constan": ("constan.ttf", "constanb.ttf", "constani.ttf"), "corbel": ("corbel.ttf", "corbelb.ttf", "corbeli.ttf"), "candara": ("Candara.ttf", "Candarab.ttf", "Candarai.ttf")})

MON = "January February March April May June July August September October November December".split()
CO1 = "Veltrika Borsandi Chandrexa Ganvira Haskeri Jomarin Mevantra Ombrika Pelicor Ranvelli Sohrika Tulvani Umbarka Wadhrix Ishtava Kirtanza".split()
CO2 = ["Dairy Products", "Solar Systems", "Garments", "Chemicals", "Furniture House", "Stationers", "Auto Parts", "Granites", "Seeds and Farms", "Printers", "Cold Storage", "Marine Exports", "Glass Works", "Fasteners"]
CO3 = ["Pvt. Ltd.", "Industries", "Corporation", "Traders", "Co-operative Society", "LLP", "Private Limited"]
FN = "Kunal Rupal Hetvi Tushar Varsha Dhaval Nandini Sagar Charmi Yogesh Komal Mihir Falguni Alpesh Sejal Girish Toral Manoj Reema Ashwin".split()
LN = "Dholakvi Marfatkar Zaverich Pandorkar Limbachin Sanghvir Voranik Talsaneri Ghelanic Rathvekar Unadkin Hirvadkar Modhvanic Panchmalik Sodhavar Bhojvanti".split()
BK = ["Kesar Valley Bank", "Lotuspond Savings Bank", "Meridian Ghat Bank", "Silverneem Bank", "Palmyra Rural Bank", "Tidewater Nagrik Bank"]
TOWN = "Pelvanpur Girnoda Sutalwadi Omkheda Varnasar Bilimpada Dhanverli Khorasan-Nagar Limdivav Jharipet".replace("Khorasan-Nagar", "Kohinagar").split()
ST = ["Gandhak Marg", "Lake View Lane", "Warehouse Row", "Mill Estate", "Clock Tower Circle", "Post Office Road", "Riverside Colony"]
AL = "ABCDEFGHJKLMNPQRSTUVWY"

def words(n, L="Lacs", C="Crores", up=False):
    out = []
    for v, u in ((10**7, f"[[unit|{C}]]"), (10**5, f"[[unit|{L}]]"), (1000, "Thousand"), (100, "Hundred")):
        if n >= v: out.append(w2(n // v) + " " + u); n %= v
    if n: out.append(w2(n))
    return " ".join(out)
def amt(v, dec=True): return f"[[amt|{rs(v, dec) if v >= 1000 else (f'{v:.2f}' if dec else int(v))}]]"
def slash(v): return f"Rs. {amt(v, False)}/-"
def big(v, u=None):
    u = u or ("crores" if v >= 1e7 else "lakhs")
    return f"[[amt|{v / (1e7 if u.lower()[0] == 'c' else 1e5):.2f}]] [[unit|{u}]]"
def nm(s): return f"[[name|{s}]]"
def idt(s): return f"[[id|{s}]]"
def ux(a, b): return f"[[unitx|{a}|{b}]]"

class Page2(PG.Page):
    def slot(s, x, y, w):
        if not s.indic: return y
        g = Image.open(f"assets2/{s.indic}{s.r.randrange(3)}.png").convert("RGB"); s.im.paste(g, (int(x), int(y))); return y + 60
    def tick(s, x, y, on, sz=26):
        s.rect(x, y, x + sz, y + sz, (50, 50, 50), 2)
        if on: s.line(x + 4, y + 13, x + 11, y + 22, s.ink, 4); s.line(x + 11, y + 22, x + 23, y + 3, s.ink, 4)
    def row(s, x, xr, y, k, v, size=28, st="r", vst="b", rule=True):
        ln = s.newline(); s.t(x, y, k, size, st, line=ln, maxw=(xr - x) * .55); y2 = s.t(xr, y, v, size, vst, "r", line=ln, maxw=(xr - x) * .6)
        if rule: s.line(x, y2 + 4, xr, y2 + 4, (170, 170, 170), 1)
        return y2 + 16

class D:
    def __init__(d, r):
        d.r = r; c1, c2 = r.sample(CO1, 2); d.co = f"{c1} {r.choice(CO2)} {r.choice(CO3)}"; d.co2 = f"{c2} {r.choice(CO2)} {r.choice(CO3)}"
        d.people = [f"{a} {b}" for a, b in zip(r.sample(FN, 5), r.sample(LN, 5))]; d.p1, d.p2, d.p3 = d.people[:3]; d.bank = r.choice(BK); d.town, d.town2 = r.sample(TOWN, 2)
        ad = lambda t: f"{r.choice(['Unit', 'Shop', 'Plot', 'Office'])} {r.randint(3, 240)}, {r.choice(ST)}, {t} 0{r.randint(10000, 99999)}"
        d.addr, d.addr2 = ad(d.town), ad(d.town2); d.pan, d.pan2 = d.mkpan(), d.mkpan()
        g = lambda p: f"{r.choice([85, 86, 88, 91, 93])}{p}{r.randint(1, 9)}Z{r.choice(AL)}"; d.gst, d.gst2 = g(d.pan), g(d.pan2)
        d.acc = "8" + "".join(r.choice("0123456789") for _ in range(r.choice([9, 11, 12, 14]))); d.ifsc = f"ZZX{r.choice(AL)}0{r.randint(100000, 999999)}"
        d.y = r.choice([2022, 2023, 2024, 2025, 2026]); d.style = r.choice("swdau"); d.m0 = r.randint(1, 9)
        d.d1, d.d2, d.d3 = (d.date(m=d.m0 + k) for k in (0, 1, 3))
        d.ref = f"{r.choice(['BR', 'HO', 'LTR', 'CERT'])}-{r.randint(10, 99)}-{r.randint(1000, 9999)}"; d.bill = f"{r.choice(['GB', 'MX', 'RC', 'SV'])}{r.randint(10, 99)}/{r.randint(100, 9999)}"
        b = r.choice([r.uniform(1.5e6, 9.5e6), r.uniform(1.1e7, 8e7), r.uniform(5e7, 4e8)]); d.turn = []
        for _ in range(5): d.turn.append(b); b *= r.uniform(.72, 1.08)
    def mkpan(d): r = d.r; return "".join(r.choice(AL) for _ in range(3)) + "X" + r.choice(AL) + str(r.randint(1000, 9999)) + r.choice(AL)
    def date(d, y=None, m=None, tag=True):
        r = d.r; dd, m, y = r.randint(1, 28), m or r.randint(1, 12), y or d.y
        s = {"s": f"{dd:02d}/{m:02d}/{y}", "w": f"{dd} {MON[m-1]} {y}", "d": f"{dd:02d}.{m:02d}.{y}", "a": f"{dd:02d} {MON[m-1][:3]} {y}", "u": f"{MON[m-1]} {dd}, {y}"}[d.style]
        return f"[[date|{s}]]" if tag else s
    def fy(d, k=0): y = d.y - 1 - k; return f"[[date|{y}-{(y + 1) % 100:02d}]]"
    def money(d, a, b): return round(d.r.uniform(a, b), 2)

def pool(ty, d):
    r = d.r; m = d.money; mean = lambda a, b: f"[[mean|{b}|{a}]]" if r.random() < .45 else f"[[mean|{a}|{b}]]"
    M = {
     "turnover_certificate": [f"Stock records were {mean('never produced', 'duly produced')} for our inspection.", f"Turnover has {mean('fallen', 'risen')} when compared with the previous year.",
        f"The applicant {mean('fails', 'passes')} the financial test laid down in the bid papers.", f"Sales to sister concerns are {mean('included', 'ignored')} while working out these totals.",
        f"This certificate is {mean('void without', 'valid without')} the annual return attached.", f"We have {mean('serious doubts', 'no doubts')} about the cash sales shown in the books."],
     "gst_certificate": [f"The taxpayer {mean('has defaulted', 'has never defaulted')} in payment of tax.", f"The request for change of address is {mean('refused', 'allowed')} by the proper officer.",
        f"E-way bill facility for this number is {mean('blocked', 'working')} at present.", f"The dealer falls in the {mean('high risk', 'low risk')} group for this year.",
        f"Bank details given by the applicant are {mean('unverified', 'verified')} till now.", f"The unit was found {mean('closed', 'open')} when our inspector went there."],
     "bank_letter": [f"The borrower {mean('has failed to clear', 'has cleared')} all dues of the bank.", f"The title deeds {mean('will be retained', 'will be returned')} by the bank after this letter.",
        f"The guarantor is {mean('still bound by', 'released from')} the promise made to us.", f"Cheques drawn on this account were {mean('often dishonoured', 'always honoured')} last year.",
        f"The bank {mean('objects', 'has no objection')} to the sale of the mortgaged shop.", f"The credit score of the customer is {mean('poor', 'excellent')} on our scale."],
     "bank_statement": [f"Internet banking is {mean('disabled', 'enabled')} for this customer.", f"The account is {mean('frozen', 'running')} as per the latest order.", f"Minimum balance was {mean('not maintained', 'maintained')} in this period.",
        f"The standing instruction for rent {mean('failed', 'succeeded')} this month.", f"The locker rent for the year is {mean('due', 'received')} as per our books.", f"The joint holder {mean('may not', 'may')} operate this account alone."],
     "invoice": [f"This bill is {mean('disputed', 'agreed')} by the purchase department.", f"Warranty on the supplied parts {mean('has expired', 'is in force')} as on today.", f"The consignment reached {mean('in damaged condition', 'in good condition')} at the site.",
        f"Packing charges are {mean('extra', 'free')} on this order.", f"The advance paid earlier is {mean('not adjusted', 'adjusted')} in this bill.", f"Part delivery is {mean('forbidden', 'permitted')} under the purchase order."],
     "salary_slip": [f"The increment for this year is {mean('withheld', 'released')} by the management.", f"The officer has {mean('no', 'full')} right to sign cheques for the office.", f"Overtime claims of the month were {mean('refused', 'accepted')} by the supervisor.",
        f"Conduct of the staff member was found {mean('improper', 'proper')} during the year.", f"The post is {mean('temporary', 'permanent')} under the service rules.", f"Provident fund papers are {mean('incomplete', 'complete')} in our file."]}[ty]
    a, b, c = m(2.2e5, 9.4e6), m(4e5, 6e7), m(1.2e5, 8e6); q = r.randint
    U = {
     "turnover_certificate": [f"Job work income of INR {big(a)} forms part of the sales.", f"Closing stock on {d.date()} was valued at INR {big(c)} by the owners.", f"The best single order in {d.fy()} was worth INR {big(b)} to the concern."],
     "gst_certificate": [f"Tax paid in cash during {d.fy()} came to INR {big(c)} in all.", f"The applicant expects yearly sales of about INR {big(b)} from this place.", f"A bond for INR {big(a)} signed on {d.date()} is on our file."],
     "bank_letter": [f"The original loan of INR {big(b)} was given on {d.date(d.y - 2)} for machinery.", f"Security worth INR {big(b * 1.4)} is held by us.", f"Interest of INR {big(c)} was collected in {d.fy()} from the borrower."],
     "bank_statement": [f"The highest balance reached in the period was INR {big(c)} on one day.", f"A gold loan of INR {big(a)} is linked with this customer number.", f"Card spending limit has been fixed at INR {big(m(1.1e5, 9e5))} by the branch."],
     "invoice": [f"Total business with this buyer in {d.fy()} was INR {big(b)} before tax.", f"A bank guarantee of INR {big(a)} is held against supplies.", f"Pending orders worth INR {big(c)} will be sent later."],
     "salary_slip": [f"House loan of INR {big(m(3e5, 4.5e6))} was given by the employer.", f"Yearly pay after revision will be INR {big(m(3.2e5, 2.8e6), 'lakhs')} before tax.", f"Accident cover of INR {big(m(5e5, 3e7))} is provided to all staff."]}[ty]
    X = {
     "turnover_certificate": [f"The bid period covered by this paper is {q(2, 9)} {ux('years', 'months')} from the date below.", f"Finished goods sold were {q(120, 950)} {ux('tonnes', 'quintals')} in the last season."],
     "gst_certificate": [f"The reply must reach this office within {q(7, 45)} {ux('days', 'weeks')} of the notice.", f"Late fee is charged at Rs. {q(20, 90)} {ux('per day', 'per month')} until the return is filed."],
     "bank_letter": [f"The balance period of the loan is {q(14, 90)} {ux('months', 'years')} as on date.", f"Interest is charged at {r.uniform(8, 14):.2f} percent {ux('per annum', 'per quarter')} on the daily balance."],
     "bank_statement": [f"Deposits linked here earn {r.uniform(3, 7.5):.2f} percent {ux('per annum', 'per month')} at the current rate.", f"Unused cheques lapse after {q(3, 9)} {ux('months', 'years')} from issue."],
     "invoice": [f"Net weight of the goods is {q(110, 980)} {ux('kg', 'tonnes')} as per the weighbridge slip.", f"Payment is expected within {q(10, 60)} {ux('days', 'months')} of the bill date."],
     "salary_slip": [f"Notice period for this post is {q(2, 6)} {ux('months', 'weeks')} on either side.", f"Travel allowance is fixed at Rs. {q(1200, 9800)} {ux('per month', 'per year')} for field duty."]}[ty]
    for l in (M, U, X): r.shuffle(l)
    return M, U, X
def mix(ty, d, nm_=2, nu=1, nx=1):
    M, U, X = pool(ty, d); S = M[:nm_] + U[:nu] + X[:nx]; d.r.shuffle(S); return S
def sg(p, x, y, who, role, al="r"):
    p.scribble(x - 240 if al == "r" else x + 10, y + 32, 215, 55, p.r.choice([(30, 40, 120), (25, 25, 30), (20, 80, 60)]), p.r.randint(6, 10)); y = p.t(x, y + 78, who, 27, "b", al); return p.t(x, y, role, 24, "r", al)

# ===== turnover
def tA(p, d):   # side column
    p.d.rectangle((0, 0, 430, H), fill=(236, 233, 224)); y = 150
    y = p.t(50, y, nm(d.p1), 32, "b", maxw=350); y = p.t(50, y, "Tax Practitioner", 25, "i") + 30
    for k, v in [("Office", d.town2), ("Membership", idt(f"TP{d.r.randint(10000, 99999)}")), ("File number", idt(d.ref)), ("Signed on", d.d1), ("Client PAN", idt(d.pan))]: y = p.t(50, y, k, 23, fill=(110, 90, 60)); y = p.t(50, y - 4, v, 27, "b", maxw=350) + 24
    p.spec(50, H - 160, 22, "l"); x, w = 490, W - 490 - 100
    y = p.para(x, 150, w, "Turnover Certificate for Loan Proposal", 42, "b", lead=1.25); y = p.slot(x, y + 5, w)
    y = p.para(x, y + 20, w, f"The sales ledgers of {nm(d.co)}, {d.addr}, were placed before me. The yearly sales found in those ledgers are listed here for the use of {nm(d.bank)}.", 28)
    y = p.table(x, y + 15, [w // 2, w - w // 2], [["Year", "Sales (Rs.)"]] + [[d.fy(i), amt(t)] for i, t in enumerate(d.turn)], "lr", 28, "plain", "h", pad=14) + 40
    for s in mix("turnover_certificate", d, 2, 2, 1): y = p.para(x, y, w, s, 28)
    sg(p, x, y + 30, nm(d.p1), "for and on behalf of the practice", "l")
def tB(p, d):   # application form with ticks
    y = p.t(90, 80, "FORM T-7", 26, "b"); p.spec(W - 90, 80, 22, "r"); y = p.t(W / 2, y + 10, "Declaration of Yearly Sales by Bidder", 40, "b", "c"); y = p.slot(90, y, W - 180); y += 20
    for i, (k, v) in enumerate([("Bidder", nm(d.co)), ("Place of business", d.addr), ("Tax number", idt(d.gst)), ("Bid number", idt(f"BID{d.r.randint(100000, 999999)}")), ("Bid closing date", d.d2), ("Contact", nm(d.p2))]):
        ln = p.newline(); p.t(90, y + 12, f"{'ABCDEF'[i]}  {k}", 27, line=ln); p.rect(560, y, W - 90, y + 56, (120, 120, 120), 2); p.t(580, y + 11, v, 28, "b", line=ln, maxw=W - 700); y += 72
    y = p.t(90, y + 30, "G  Quarter-wise sales in the year " + d.fy(), 28, "b") + 10; Q = [d.turn[0] * f for f in (.21, .27, .24, .28)]
    y = p.table(90, y, [294] * 5, [["Quarter", "Apr to Jun", "Jul to Sep", "Oct to Dec", "Jan to Mar"], ["Sales (Rs.)"] + [amt(round(q), False) for q in Q], ["GST (Rs.)"] + [amt(round(q * .12), False) for q in Q]], "lrrrr", 27, "grey", pad=14)
    y = p.t(90, y + 35, f"H  Total for the year: INR {big(d.turn[0])}", 30, "b") + 20
    for t, on in (("Books of account attached", 1), ("Copy of last tax return attached", 1), ("Affidavit attached", 0)): p.tick(100, y, on); y = p.t(145, y - 3, t, 27) + 6
    y += 25
    for s in mix("turnover_certificate", d, 2, 1, 1): y = p.para(90, y, W - 180, s, 27)
    sg(p, W - 110, y + 20, nm(d.p2), "Owner or authorised person"); p.t(90, y + 100, f"Place {d.town}   Date {d.d1}", 27)
def tC(p, d):   # numbered paragraphs, narrow, double rules
    for q in (0, 9): p.line(200, 190 + q, W - 200, 190 + q)
    p.t(W / 2, 95, nm(f"{d.p2} & Partners"), 44, "b", "c"); p.t(W / 2, 150, f"Accountants, {d.town2}", 25, "r", "c"); y = p.slot(200, 215, W - 400); y = p.t(200, y + 235 - 215, f"Certificate {idt(d.ref)}", 27, "i"); w = W - 400
    y = p.t(W / 2, y + 30, "Certificate on Sales Figures", 38, "r", "c") + 20; b = [f"Our client is {nm(d.co)} with PAN {idt(d.pan)}.", f"The client trades from {d.addr}.", f"Sales for {d.fy(0)} stood at {slash(d.turn[0])} and for {d.fy(1)} at {slash(d.turn[1])}.",
        f"In words, the latest figure is Rupees {words(int(round(d.turn[0])))} only.", f"Sales for {d.fy(2)} were {slash(d.turn[2])} as per the signed accounts dated {d.date(d.y - 2)}."] + mix("turnover_certificate", d, 2, 1, 1)
    for i, s in enumerate(b): p.t(200, y, f"{i + 1}.", 29); y = p.para(260, y, w - 60, s, 29, lead=1.6, gap=.7)
    sg(p, W - 200, y + 20, nm(d.p2), "Senior Partner"); p.t(200, y + 100, d.d1, 28); p.spec(W / 2, H - 130)

# ===== GST
def gA(p, d):   # amendment order
    y = p.spec(W / 2, 70, 24); y = p.t(W / 2, y + 15, "Sample State Tax Office, Ward 9", 32, "b", "c"); y = p.t(W / 2, y, "Order for Amendment of Registration", 36, "r", "c"); p.line(120, y + 10, W - 120, y + 10, (0, 0, 0), 4); y = p.slot(120, y + 25, W - 240)
    p.t(120, y + 30, f"Order number {idt(f'AMD{d.r.randint(10**6, 10**7 - 1)}')}", 28); y = p.t(W - 120, y + 30, f"Date {d.d2}", 28, al="r"); y = p.para(120, y + 25, W - 240, f"With reference to the request made on {d.d1} by {nm(d.p1)} for registration number {idt(d.gst)}, the entries below are changed.", 29)
    y = p.table(120, y + 15, [420, 497, 497], [["Entry", "Earlier record", "Record from now"], ["Name of business", nm(d.co2), nm(d.co)], ["Place of business", d.addr2, d.addr], ["Bank account", idt(str(d.r.randint(8 * 10**10, 9 * 10**10))), idt(d.acc)], ["IFSC", idt(f"ZZXK0{d.r.randint(100000, 999999)}"), idt(d.ifsc)], ["Commencement", d.date(d.y - 4), d.date(d.y - 3)], ["Expected sales (Rs.)", amt(round(d.turn[2]), False), amt(round(d.turn[0]), False)]], "lll", 27, "grey", pad=15) + 40
    for i, s in enumerate(mix("gst_certificate", d, 2, 1, 1)): y = p.para(120, y, W - 240, f"{'iv' if i == 3 else 'i' * (i + 1)}. {s}", 28)
    sg(p, 120, y + 30, nm(d.p3), "Assistant Officer (sample)", "l")
def gB(p, d):   # number band and two fact columns
    c = (120, 40, 70); p.t(W / 2, 130, "Goods and Services Tax", 30, "r", "c"); p.t(W / 2, 180, "REGISTRATION AT A GLANCE", 44, "b", "c", c); y = p.slot(150, 250, W - 300) + 30
    p.d.rectangle((0, y, W, y + 130), fill=(244, 228, 234)); p.t(W / 2, y + 34, idt(d.gst), 54, "b", "c", c); y += 190; w = 640
    L = [("Business name", nm(d.co)), ("Owner or head", nm(d.p1)), ("Address", d.addr), ("PAN", idt(d.pan)), ("Kind of business", "Wholesale and retail")]; R = [("Registered from", d.date(d.y - 3)), ("Certificate issued", d.d1), ("Next review", d.date(d.y + 1)), ("Issued by", nm(d.p2)), ("Circle", d.town2)]
    for x, S in ((130, L), (W - 130 - w, R)):
        yy = y
        for k, v in S: yy = p.t(x, yy, k, 24, "i"); yy = p.t(x, yy - 2, v, 30, "b", maxw=w); p.line(x, yy + 4, x + w, yy + 4, c, 2); yy += 26
    y = yy + 40
    for s in mix("gst_certificate", d, 2, 2, 1): p.d.rectangle((135, y + 10, 149, y + 24), fill=c); y = p.para(175, y, W - 310, s, 28)
    p.spec(W / 2, max(y + 60, H - 220), 28)
def gC(p, d):   # return acknowledgement
    y = p.t(100, 90, "Acknowledgement of Return", 46, "b"); p.t(W - 100, 105, f"No. {idt(f'ACK{d.r.randint(10**7, 10**8)}')}", 27, al="r"); y = p.slot(100, y, W - 200); y += 25; per = d.r.randint(0, 11)
    for k, v in [("Taxpayer", nm(d.co)), ("Registration number", idt(d.gst)), ("Return month", f"[[date|{MON[per]} {d.y}]]"), ("Filed on", d.d1), ("Due date", d.d2), ("Filed by", nm(d.p1)), ("Filing fee", "Nil")]: y = p.row(100, W - 100, y, k, v)
    t = d.money(3e5, 8e6); y = p.t(100, y + 35, "Summary of tax", 32, "b") + 8; rows = [["Head", "Taxable value", "Tax due", "Credit used", "Paid in cash"]]; tot = [0] * 4
    for h, f in (("Central tax", .09), ("State tax", .09), ("Integrated tax", .18)): v = t * d.r.uniform(.3, 1); q = [v, v * f, v * f * .6, v * f * .4]; tot = [a + b for a, b in zip(tot, q)]; rows.append([h] + [amt(z) for z in q])
    y = p.table(100, y, [310, 300, 280, 282, 282], rows + [["Total"] + [amt(z) for z in tot]], "lrrrr", 27, "grey", "h", pad=14, bold_last=True) + 40
    for s in mix("gst_certificate", d, 2, 1, 1): y = p.para(100, y, W - 200, "- " + s, 28)
    p.spec(100, y + 40, al="l")

# ===== bank letter
def bA(p, d):   # loan closure
    y = p.t(W / 2, 90, nm(d.bank.upper()), 46, "b", "c"); y = p.t(W / 2, y, f"Loans Section, {d.addr2}", 25, "r", "c"); p.line(480, y + 10, W - 480, y + 10, w=4); y = p.slot(140, y + 25, W - 280)
    for s in (f"Letter {idt(d.ref)}", d.d2, f"Loan account {idt(d.acc)}"): y = p.t(W - 140, y + 12, s, 27, al="r")
    y = p.t(140, y + 20, nm(d.p1), 29, "b"); y = p.t(140, y, d.addr, 27); y = p.t(140, y + 40, "Sub: Closure of machinery loan", 31, "b") + 15; v = int(round(d.money(2e5, 9e6), -2))
    b = [f"We are pleased to record that the final payment of {slash(v)} (Rupees {words(v)} only) was received from you on {d.d1}.", "The position of the loan after this payment is described in the points that follow."]
    for s in b: y = p.para(140, y, W - 280, s, 30, lead=1.65)
    for s in mix("bank_letter", d, 2, 2, 1): p.t(170, y, "o", 24, "b"); y = p.para(215, y, W - 355, s, 30, lead=1.6)
    y = p.para(140, y + 10, W - 280, f"For any help kindly meet {nm(d.p2)} at our {d.town} office.", 30); sg(p, W - 140, y + 20, nm(d.p3), "Manager, Loans"); p.spec(140, H - 140, al="l")
def bB(p, d):   # interest certificate
    c = (60, 90, 30); p.rect(60, 60, W - 60, 230, c, 5); p.t(95, 90, nm(d.bank), 42, "b", fill=c); p.t(95, 155, f"{d.town} office, IFSC {idt(d.ifsc)}", 26); p.t(W - 95, 105, "Interest Certificate", 36, "i", "r"); y = p.slot(95, 250, W - 190); y = p.spec(W / 2, y + 260 - 250)
    y = p.para(95, y + 30, W - 190, f"This paper is given to {nm(d.co)}, PAN {idt(d.pan)}, for income tax purpose. The interest charged on loan account {idt(d.acc)} in the year {d.fy()} was as below.", 29)
    pr = d.money(8e5, 9e6); rows = [["Quarter ending", "Opening balance", "Interest", "Repaid"]]; T = [0, 0]
    for m in ("30 June", "30 September", "31 December", "31 March"): i, rp = pr * .024, pr * d.r.uniform(.03, .09); rows.append([m, amt(pr), amt(i), amt(rp)]); pr -= rp; T[0] += i; T[1] += rp
    y = p.table(95, y + 15, [404, 360, 340, 360], rows + [["Total", "", amt(T[0]), amt(T[1])]], "lrrr", 28, "grey", pad=16, bold_last=True) + 20; y = p.t(W - 95, y, f"Balance on closing day: Rs. {amt(pr)}", 30, "b", "r") + 25
    for s in mix("bank_letter", d, 2, 1, 1): y = p.para(95, y, W - 190, s, 29)
    p.t(95, y + 60, f"Issued on {d.d3}", 28); sg(p, W - 95, y + 10, nm(d.p1), "Officer in charge")
def bC(p, d):   # opinion letter with summary box right
    p.d.rectangle((0, H - 90, W, H), fill=(50, 60, 75)); y = p.t(130, 110, nm(d.bank), 40, "b"); y = p.t(130, y, "Confidential opinion on customer", 28, "i"); y0 = y + 30; x = 980; p.rect(x, y0, W - 100, y0 + 480, (50, 60, 75), 3, (243, 245, 248)); yy = p.t(x + 25, y0 + 20, "In brief", 30, "b") + 10
    for k, v in [("Customer since", d.date(d.y - 6)), ("Funded limit", f"INR {big(d.money(6e5, 5e7))}"), ("Account", idt(d.acc)), ("Rating", "B plus"), ("Next review", d.d3)]: yy = p.t(x + 25, yy, k, 23); yy = p.t(x + 25, yy - 4, v, 27, "b", maxw=W - 150 - x) + 8
    y = p.slot(130, y0, 800); y = p.t(130, y + 10, d.d1, 28); y = p.t(130, y + 20, f"Our file {idt(d.ref)}", 28) + 20; M = mix("bank_letter", d, 2, 2, 1)
    for s in [f"You asked for our view on {nm(d.co)}, whose works are at {d.addr}.", f"The concern is run by {nm(d.p1)} and {nm(d.p2)}."] + M[:2]: y = p.para(130, y, 800, s, 29, lead=1.6)
    y = max(y, y0 + 520)
    for s in M[2:] + ["This view is private and is given without any promise on our side."]: y = p.para(130, y, W - 230, s, 29, lead=1.6)
    sg(p, 130, y + 20, nm(d.p3), "Relationship Manager", "l"); p.spec(W - 100, y + 120, al="r")

# ===== bank statement
NAR = [("Mobile recharge", 0), ("Transfer to {n}", 0), ("Received from {c}", 1), ("School fees", 0), ("Cheque no. {k} paid", 0), ("Cheque no. {k} collected", 1), ("Fuel station", 0), ("Grocery store", 0), ("Dividend received", 1), ("Refund from {c}", 1), ("Gas cylinder booking", 0), ("Cash paid at counter", 0), ("Locker rent", 0), ("Transfer from {n}", 1)]
def tx(d, n):
    bal = d.money(3e4, 9e5); o = bal; out = []; m = d.m0; days = sorted(d.r.choices(range(1, 29), k=n))
    for q in days:
        s, cr = d.r.choice(NAR); s = s.format(n=d.r.choice(d.people), c=f"{d.r.choice(CO1)} {d.r.choice(CO2)}", k=d.r.randint(100100, 989898)); v = d.money(150, 85000); v = v if cr else round(min(v, bal * .6), 2); bal += v if cr else -v
        s0 = {"d": f"{q:02d}.{m:02d}.{d.y}", "a": f"{q:02d} {MON[m-1][:3]} {d.y}"}.get(d.style, f"{q:02d}/{m:02d}/{d.y}"); out.append((f"[[date|{s0}]]", s, v, cr, bal))
    return o, out
def sA(p, d):   # passbook
    p.rect(80, 70, W - 80, 330, w=3); p.t(105, 90, nm(d.bank), 38, "b"); p.t(105, 145, "Savings Pass Book", 28, "i"); p.t(105, 200, nm(d.p1), 32, "b"); p.t(105, 250, d.addr, 25)
    for i, (k, v) in enumerate([("Account", idt(d.acc)), ("IFSC", idt(d.ifsc)), ("Customer ID", idt(f"CIF{d.r.randint(10**6, 10**7)}")), ("Printed", d.date(m=d.m0 + 1))]): ln = p.newline(); p.t(1010, 95 + i * 52, k, 26, line=ln); p.t(1200, 95 + i * 52, v, 26, "b", line=ln)
    y = p.slot(80, 345, W - 160) + 15; o, T = tx(d, 18); rows = [["No.", "Date", "Details", "Withdrawn", "Deposited", "Balance"], ["", "", "Brought forward", "", "", amt(o)]] + [[str(i + 1), a, s, "" if c else amt(v), amt(v) if c else "", amt(b)] for i, (a, s, v, c, b) in enumerate(T)]
    y = p.table(80, y + 10, [70, 210, 554, 210, 210, 240], rows, "cllrrr", 24, "grey", pad=10) + 30
    for s in mix("bank_statement", d, 2, 1, 1): y = p.para(80, y, W - 160, s, 27)
    p.spec(W / 2, y + 25)
def sB(p, d):   # loan account
    y = p.t(110, 90, "LOAN ACCOUNT STATEMENT", 40, "b"); p.t(W - 110, 98, nm(d.bank), 30, "b", "r"); p.line(110, y + 5, W - 110, y + 5, w=5); y = p.slot(110, y + 20, W - 220) + 15; pr = d.money(9e5, 6e6); e = round(pr * .031)
    for (k, v), (k2, v2) in zip([("Borrower", nm(d.p2)), ("Loan number", idt(d.acc)), ("Purpose", "Purchase of vehicle")], [("Loan amount", f"Rs. {amt(round(pr * 1.3), False)}"), ("Instalment", f"Rs. {amt(e, False)}"), ("First paid on", d.date(d.y - 1))]):
        ln = p.newline(); p.t(110, y, k, 27, line=ln); p.t(330, y, v, 27, "b", line=ln); p.t(900, y, k2, 27, line=ln); y = p.t(W - 110, y, v2, 27, "b", "r", line=ln) + 10
    rows = [["Due on", "Instalment", "Towards interest", "Towards loan", "Left to pay"]]
    for i in range(14): it = pr * .0085; pr -= e - it; q = (d.m0 + i - 1) % 12 + 1; yy = d.y + (d.m0 + i - 1) // 12; rows.append([f"[[date|{5:02d}/{q:02d}/{yy}]]", amt(e), amt(it), amt(e - it), amt(pr)])
    y = p.table(110, y + 25, [274, 270, 290, 290, 310], rows, "lrrrr", 27, "plain", "h", pad=12) + 35
    for s in mix("bank_statement", d, 2, 1, 1): y = p.para(110, y, W - 220, "> " + s, 28)
    p.t(110, y + 20, f"Prepared by {nm(d.p3)} on {d.date(d.y + 1)}", 26, "i"); p.spec(W - 110, y + 80, al="r")
def sC(p, d):   # side summary
    c = (150, 90, 10); o, T = tx(d, 16); p.d.rectangle((0, 0, W, 120), fill=(252, 240, 218)); p.t(80, 35, nm(d.bank), 40, "b", fill=c); p.t(W - 80, 42, f"Statement for [[date|{MON[d.m0 - 1]} {d.y}]]", 29, al="r"); y = p.slot(80, 135, W - 160) + 30 if p.indic else 165; yy = y
    cr, db = sum(t[2] for t in T if t[3]), sum(t[2] for t in T if not t[3])
    for k, v in [("Name", nm(d.p3)), ("Account", idt(d.acc)), ("Branch code", idt(d.ifsc)), ("Opening", "Rs. " + amt(o)), ("Total in", "Rs. " + amt(cr)), ("Total out", "Rs. " + amt(db)), ("Closing", "Rs. " + amt(T[-1][4])), ("Sent on", d.date(m=d.m0 + 1))]: yy = p.t(80, yy, k, 23, fill=c); yy = p.t(80, yy - 4, v, 27, "b", maxw=370) + 22
    y0 = y; y = p.table(500, y, [190, 474, 200, 210], [["Date", "Entry", "Amount", "Balance"]] + [[a, s, f"{amt(v)} {'Cr' if k else 'Dr'}", amt(b)] for a, s, v, k, b in T], "llrr", 24, "grey", "h", pad=12) + 40
    y = max(y, yy); p.line(475, y0, 475, y - 25, c, 2)
    for s in mix("bank_statement", d, 2, 2, 1): y = p.para(80, y, W - 160, s, 27)
    p.spec(W / 2, H - 130)

# ===== invoice
GOODS = ["Milk powder tin", "Solar lamp kit", "School shirt", "Floor cleaner can", "Office chair", "Ruled notebook", "Brake pad set", "Granite slab", "Hybrid maize seed", "Visiting card box", "Ice block", "Dried fish carton", "Window glass sheet", "Wood screw pack", "Battery terminal", "Cotton apron"]
WORK = ["Site survey and drawing", "Repair of cooling unit", "Software support visit", "Annual cleaning contract", "Painting of front wall", "Transport of machines", "Training of two operators", "Electrical safety test"]
def iA(p, d):   # service bill
    p.t(W - 110, 90, "SERVICE BILL", 50, "b", "r"); y = p.t(110, 90, nm(d.co), 36, "b", maxw=850); y = p.t(110, y, d.addr, 25); y = p.t(110, y, f"PAN {idt(d.pan)}  GSTIN {idt(d.gst)}", 25); y = p.spec(110, y + 5, 22, "l"); y = p.slot(110, y, W - 220) + 30
    ln = p.newline()
    for i, (k, v) in enumerate([("Bill", idt(d.bill)), ("Date", d.d1), ("Last date", d.d2)]): p.d.rectangle((110 + i * 484, y, 110 + i * 484 + 466, y + 110), fill=(230, 238, 246)); p.t(130 + i * 484, y + 14, k, 24, line=ln); p.t(130 + i * 484, y + 52, v, 32, "b", line=p.nline)
    y = p.t(110, y + 145, "For " + nm(d.co2), 31, "b"); y = p.t(110, y, d.addr2, 26) + 25; I = []
    for s in d.r.sample(WORK, 4): h = d.r.randint(2, 40); q = d.money(350, 2400); I.append((s, h, q, h * q))
    t = sum(i[3] for i in I); y = p.table(110, y, [674, 160, 280, 320], [["Work done", "Hours", "Rate per hour", "Charge (Rs.)"]] + [[a, str(h), amt(q), amt(v)] for a, h, q, v in I], "lcrr", 28, "grey", pad=17) + 25; x = 900
    p.rect(x, y, W - 110, y + 260, (60, 90, 130), 3); yy = y + 22
    for k, v, s in [("Charges", t, 28), ("GST 18 percent", t * .18, 28), ("Rounding", .5, 28), ("To pay", round(t * 1.18), 36)]: ln = p.newline(); p.t(x + 25, yy, k, s, "b" if s > 30 else "r", line=ln); yy = p.t(W - 135, yy, amt(v), s, "b" if s > 30 else "r", "r", line=ln) + 8
    p.t(110, y + 15, "Pay into", 25, "i"); p.t(110, y + 55, nm(d.bank), 28, "b"); p.t(110, y + 100, idt(d.acc), 28); p.t(110, y + 145, idt(d.ifsc), 28); y += 310
    for s in mix("invoice", d, 2, 2, 1): y = p.para(110, y, W - 220, s, 28)
    sg(p, W - 110, y + 10, nm(d.p1), "Service Head")
def iB(p, d):   # boxes grid header
    x0, x1 = 80, W - 80; p.t(x0, 70, "INVOICE CUM PACKING LIST", 36, "b"); p.spec(x1, 78, 24, "r"); y = p.slot(x0, 125, 900) + 15; cw = (x1 - x0) // 3
    B = [("Seller", nm(d.co)), ("Buyer", nm(d.co2)), ("Invoice", idt(d.bill)), ("Seller GSTIN", idt(d.gst)), ("Buyer GSTIN", idt(d.gst2)), ("Invoice date", d.d1), ("Sent from", d.town), ("Sent to", d.town2), ("Order date", d.date(d.y - 1)), ("Lorry receipt", idt(f"LR{d.r.randint(10000, 99999)}")), ("Driver", nm(d.p3)), ("Reaching on", d.d2)]
    for i, (k, v) in enumerate(B): a, b = x0 + i % 3 * cw, y + i // 3 * 100; p.rect(a, b, a + cw, b + 100, (90, 90, 90), 2); p.t(a + 14, b + 10, k, 22, "i"); p.t(a + 14, b + 46, v, 27, "b", maxw=cw - 28)
    y += 430; I = [(g, d.r.randint(5, 400), d.r.randint(4, 260), d.money(25, 3900)) for g in d.r.sample(GOODS, 7)]; t = sum(q * r for _, q, _, r in I)
    y = p.table(x0, y, [70, 520, 170, 200, 240, 294], [["#", "Goods", "Pieces", "Weight (kg)", "Price (Rs.)", "Value (Rs.)"]] + [[str(i + 1), g, str(q), str(w), amt(r), amt(q * r)] for i, (g, q, w, r) in enumerate(I)] + [["", "Total before tax", "", "", "", amt(t)], ["", "Tax at 5 percent", "", "", "", amt(t * .05)], ["", "Bill value", "", "", "", amt(round(t * 1.05))]], "clrrrr", 26, "grey", pad=12, bold_last=True) + 28
    y = p.para(x0, y, x1 - x0, f"Bill value in words: Rupees {words(int(round(t * 1.05)), 'LAKH', 'CRORE')} only", 27, "i")
    for i, s in enumerate(mix("invoice", d, 2, 1, 1)): y = p.para(x0, y, x1 - x0, f"[{i + 1}] {s}", 27)
    sg(p, x1, y + 5, nm(d.p1), "Dispatch Manager"); p.t(x0, y + 90, f"Bank {nm(d.bank)}, account {idt(d.acc)}", 26)
def iC(p, d):   # cash memo, narrow mono
    p.fam = d.r.choice(["consola", "courier"]); x0, x1 = 330, W - 330; w = x1 - x0; y = p.t(W / 2, 110, nm(d.co.upper()), 34, "b", "c", maxw=w); y = p.t(W / 2, y, d.addr, 23, "r", "c", maxw=w); y = p.t(W / 2, y, f"GSTIN {idt(d.gst)}", 25, "r", "c"); y = p.slot(x0, y, w)
    def dash(y):
        for x in range(x0, x1, 22): p.line(x, y, x + 12, y, w=3)
        return y + 18
    y = dash(y + 12); y = p.t(W / 2, y, "CREDIT MEMO", 32, "b", "c"); ln = p.newline(); p.t(x0, y, f"No {idt(d.bill)}", 26, line=ln); y = p.t(x1, y, d.d1, 26, al="r", line=ln); y = p.t(x0, y, f"Customer {nm(d.p2)}", 26); y = dash(y + 10); t = 0
    for g in d.r.sample(GOODS, 7): q, r = d.r.randint(1, 60), d.money(30, 2900); t += q * r; y = p.t(x0, y, g, 27); ln = p.newline(); p.t(x0 + 40, y, f"{q} x {amt(r)}", 26, line=ln); y = p.t(x1, y, amt(q * r), 27, al="r", line=ln) + 6
    y = dash(y + 8); disc = t * .04
    for k, v, s in [("Sub total", t, 27), ("Less discount", disc, 27), ("Tax", (t - disc) * .12, 27), ("NET", round((t - disc) * 1.12), 38)]: ln = p.newline(); p.t(x0, y, k, s, "b", line=ln); y = p.t(x1, y, amt(v), s, "b", "r", line=ln)
    y = dash(y + 12)
    for s in mix("invoice", d, 2, 1, 1): y = p.para(x0, y, w, s, 26, lead=1.4)
    y = p.t(x0, y + 10, f"Billed by {nm(d.p3)}", 26); y = dash(y + 10); p.spec(W / 2, y + 10)

# ===== salary
def comp(d):
    b = round(d.money(16000, 88000), -2); E = [("Basic", b), ("Dearness allowance", b * .17), ("Rent allowance", b * .3), ("Washing allowance", d.money(300, 900)), ("Shift allowance", d.money(900, 5200))]; K = [("PF contribution", b * .12), ("Staff welfare", d.money(50, 400)), ("Tax at source", b * .06), ("Uniform", d.money(200, 1100))]
    return E, K, sum(v for _, v in E), sum(v for _, v in K)
def aA(p, d):   # single table, month and year
    E, K, g, t = comp(d); y = p.t(130, 100, nm(d.co), 38, "b"); y = p.t(130, y, d.addr, 25); p.spec(W - 130, 110, 22, "r"); y = p.slot(130, y + 5, W - 260); y = p.t(130, y + 30, f"Break-up of pay, [[date|{MON[d.m0 - 1]} {d.y}]]", 36, "b"); y = p.para(130, y + 10, W - 260, f"Staff member: {nm(d.p1)}   Token {idt(f'TK{d.r.randint(1000, 9999)}')}   PAN {idt(d.pan)}   Joined {d.date(d.y - 5)}", 27)
    rows = [["Head", "This month (Rs.)", "Twelve months (Rs.)"]] + [[k, amt(v), amt(v * 12)] for k, v in E] + [["Sum of earnings", amt(g), amt(g * 12)]] + [["Less " + k, amt(v), amt(v * 12)] for k, v in K] + [["In hand", amt(g - t), amt((g - t) * 12)]]
    y = p.table(130, y + 10, [634, 370, 390], rows, "lrr", 28, "grey", pad=15, bold_last=True) + 30; y = p.para(130, y, W - 260, f"Paid by {nm(d.bank)} into account {idt(d.acc)} on {d.d2}.", 28)
    for s in mix("salary_slip", d, 2, 1, 1): y = p.para(130, y, W - 260, s, 28)
    sg(p, 130, y + 20, nm(d.p2), "Pay Clerk", "l")
def aB(p, d):   # stacked cards with attendance
    E, K, g, t = comp(d); c = (0, 85, 120); y = p.t(W / 2, 80, "WAGE SLIP", 46, "b", "c", c); y = p.t(W / 2, y, f"{nm(d.co)}, {d.town}", 28, "r", "c"); y = p.slot(90, y, W - 180) + 20; x0, x1 = 90, W - 90; cw = (x1 - x0) // 3; p.rect(x0, y, x1, y + 210, c, 3)
    for i, S in enumerate([[("Name", nm(d.p2)), ("Work", "Machine operator")], [("Worker no.", idt(f"W-{d.r.randint(10000, 99999)}")), ("Wage month", f"[[date|{MON[d.m0 - 1]} {d.y}]]")], [("Account", idt(d.acc)), ("Date paid", d.d2)]]):
        yy = y + 18
        for k, v in S: yy = p.t(x0 + 22 + i * cw, yy, k, 22, fill=c); yy = p.t(x0 + 22 + i * cw, yy - 3, v, 28, "b", maxw=cw - 40) + 14
    y += 240; dp = d.r.randint(19, 26); y = p.table(x0, y, [cw // 2] * 6, [["Days", "Present", "Leave", "Holiday", "Extra hrs", "Late"], ["30", str(dp), str(30 - dp - 4), "4", str(d.r.randint(0, 30)), str(d.r.randint(0, 4))]], "cccccc", 26, "grey", pad=12) + 35
    for ti, S, tt in (("Additions", E, g), ("Cuts", K, t)):
        y = p.t(x0, y, ti, 30, "b", fill=c) + 4
        for k, v in S: y = p.row(x0 + 20, x1 - 20, y, k, amt(v), 27, vst="r")
        y = p.row(x0 + 20, x1 - 20, y, "Total of " + ti.lower(), amt(tt), 28, "b", rule=False) + 14
    p.d.rectangle((x0, y, x1, y + 84), fill=(222, 238, 244)); ln = p.newline(); p.t(x0 + 20, y + 20, "Amount given", 34, "b", line=ln); p.t(x1 - 20, y + 20, "Rs. " + amt(round(g - t)), 36, "b", "r", line=ln); y += 115
    for s in mix("salary_slip", d, 2, 1, 1): y = p.para(x0, y, W - 180, s, 26)
    p.spec(W / 2, y + 15)
def aC(p, d):   # increment letter
    E, K, g, t = comp(d); y = p.t(W - 150, 110, nm(d.co), 36, "b", "r"); y = p.t(W - 150, y, d.addr, 24, "r", "r"); y = p.slot(150, y + 10, W - 300); y = p.t(150, y + 20, f"{d.d1}", 28); y = p.t(150, y, f"Letter {idt(d.ref)}", 28); y = p.t(150, y + 30, f"Dear {nm(d.p1)},", 30) + 15; up = d.r.uniform(1.06, 1.24)
    y = p.para(150, y, W - 300, f"Your pay has been revised from {d.d2} on the advice of {nm(d.p2)}. The new monthly figures are set out here.", 30, lead=1.6)
    y = p.table(200, y + 10, [500, 370, 370], [["Part of pay", "Before (Rs.)", "After (Rs.)"]] + [[k, amt(round(v), False), amt(round(v * up), False)] for k, v in E] + [["Total", amt(round(g), False), amt(round(g * up), False)]], "lrr", 29, "plain", "h", pad=15, bold_last=True) + 35; v = int(round(g * up * 12))
    y = p.para(150, y, W - 300, f"This makes a yearly figure of {slash(v)} (Rupees {words(v)} only).", 30, lead=1.6)
    for s in mix("salary_slip", d, 2, 1, 1): y = p.para(150, y, W - 300, s, 30, lead=1.6)
    y = p.t(150, y + 15, "With good wishes,", 30); sg(p, 150, y, nm(d.p3), "Director, Personnel", "l"); p.spec(W - 150, y + 110, al="r")

# ===== shared
NAME = {"turnover_certificate": "Sales Record Digest", "gst_certificate": "Tax Registration Digest", "bank_letter": "Branch Reply to Customer", "bank_statement": "Account Digest for the Customer", "invoice": "Supply Bill with Conditions", "salary_slip": "Staff Pay Bulletin"}
PAD = ["Please keep this sheet with your yearly papers.", "Words in the plural also cover the singular.", "A fresh print can be had from the front counter on request.", "Marks made in pencil have no effect.", "The sheet was printed on both office printers for testing.", "Small differences may come from rounding of paise.", "Our staff will never ask for your password.", "Read the overleaf notes before writing to us."]
def two(p, d, ty):
    M, U, X = pool(ty, d); F = PAD[:]; d.r.shuffle(F); y = p.t(100, 90, NAME[ty], 50, "b"); y = p.t(100, y, f"Prepared for {nm(d.co)}, {d.town}, {d.d1}", 27, "i"); y = p.slot(100, y, W - 200); p.line(100, y + 10, W - 100, y + 10, w=6); y += 40; g = 60; cw = (W - 200 - g) // 2; v = d.money(4e4, 9e6)
    A = [("1. Who", [f"{nm(d.p1)} acts for the concern and has signed file {idt(d.ref)}.", f"The registered place is {d.addr}.", F[0]]), ("2. Figures", [U[0], f"The sum of {slash(round(v))} falls due on {d.d2}.", U[1]]), ("3. Remarks", [M[0], F[1]])]
    B = [("4. Identity", [f"PAN {idt(d.pan)} and GSTIN {idt(d.gst)} were seen in original.", F[2]]), ("5. Terms", [M[1], X[0], M[2], F[3]]), ("6. Bank", [f"Use account {idt(d.acc)} at {nm(d.bank)}, code {idt(d.ifsc)}.", X[1], F[4]])]
    for x, S in ((100, A), (100 + cw + g, B)):
        yy = y
        for h, L_ in S:
            p.d.rectangle((x, yy, x + cw, yy + 50), fill=(228, 228, 222)); p.t(x + 12, yy + 6, h, 29, "b"); yy += 66
            for s in L_: yy = p.para(x, yy, cw, s, 27, lead=1.45)
            yy += 14
    p.spec(W / 2, max(yy, 1650) + 60); p.t(100, max(yy, 1650) + 130, f"Checked by {nm(d.p2)} on {d.d3}", 26)
def dens(p, d, ty):
    M, U, X = pool(ty, d); y = p.spec(W / 2, 50, 22); y = p.t(W / 2, y, f"{NAME[ty]}: running list", 34, "b", "c"); y = p.t(W / 2, y, f"{nm(d.co)}, sheet {idt(d.ref)}, made on {d.d1}", 25, "r", "c"); y = p.slot(70, y, W - 140)
    hd = {"turnover_certificate": ("Bill date", "Party", "Sale", "Return"), "gst_certificate": ("Filed on", "Dealer", "Value", "Tax"), "bank_letter": ("Paid on", "Payer", "Loan part", "Interest"), "bank_statement": ("Date", "Party", "Out", "In"), "invoice": ("Sent on", "Shop", "Goods", "Tax"), "salary_slip": ("Date", "Worker", "Wage", "Cut")}[ty]
    rows = [[hd[0], "Slip", hd[1], "Place", hd[2], hd[3], "Net"]]; y += 10
    for _ in range(38):
        a = d.money(2500, 640000); b = a * d.r.uniform(.03, .25); rows.append([f"[[date|{d.r.randint(1, 28):02d}/{d.r.randint(1, 12):02d}/{d.y}]]", idt(f"{d.r.choice('BGMRS')}{d.r.randint(10000, 99999)}"), nm(f"{d.r.choice(FN)} {d.r.choice(LN)}"), d.r.choice(TOWN), amt(a), amt(b), amt(a - b)])
    if not p.force_dark:
        for i in range(1, 39, 2): p.d.rectangle((70, y + int(i * 44.0), W - 70, y + int((i + 1) * 44.0)), fill=(240, 240, 234))
    y = p.table(70, y, [190, 140, 364, 200, 210, 190, 220], rows, "llllrrr", 24, "plain", "none", pad=6, lead=1.3416) + 25
    for s in [M[0], U[0], X[0]]: y = p.para(70, y, W - 140, s, 25)

L = {"turnover_certificate": [tA, tB, tC], "gst_certificate": [gA, gB, gC], "bank_letter": [bA, bB, bC], "bank_statement": [sA, sB, sC], "invoice": [iA, iB, iC], "salary_slip": [aA, aB, aC]}
FONTS = [["verdana", "cambria", "corbel"], ["trebuc", "pala", "arial"], ["constan", "calibri", "tahoma"]]
def draw(ty, tpl, seed, opts):
    r = random.Random(seed); f = FONTS[tpl - 1] if tpl <= 3 else ["segoe", "pala", "tahoma", "cambria"]; p = Page2(seed ^ 991, r.choice(f)); p.force_dark = "dark" in opts; p.indic = "hi" if "hindi" in opts else "gu" if "gujarati" in opts else None; d = D(r)
    if tpl <= 3: L[ty][tpl - 1](p, d)
    else: (two if tpl == 4 else dens)(p, d, ty)
    return p, d
