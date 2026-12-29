"""Third set: nine new document types, 18 own layouts + two shared ones (3 = two-column, 4 = dense). All data is made up."""
import random
import page as PG
from page import W, H
from layouts import commas, rs, w2
F3 = lambda a, b=None, c=None: (a, b or a, c or a)
PG.FAM.update({"malgun": F3("malgun.ttf", "malgunbd.ttf"), "ebrima": F3("ebrima.ttf", "ebrimabd.ttf"), "sylfaen": F3("sylfaen.ttf"), "leela": F3("LeelawUI.ttf", "LeelaUIb.ttf"),
 "lucon": F3("lucon.ttf"), "comic": F3("comic.ttf", "comicbd.ttf", "comici.ttf"), "frank": F3("framd.ttf", None, "framdit.ttf"), "taile": F3("taile.ttf", "taileb.ttf"), "gadugi": F3("gadugi.ttf", "gadugib.ttf"),
 "semi": F3("segoeui.ttf", "seguisb.ttf", "segoeuii.ttf"), "cand": F3("Candara.ttf", "Candarab.ttf", "Candarai.ttf"), "const": F3("constan.ttf", "constanb.ttf", "constani.ttf"), "corb": F3("corbel.ttf", "corbelb.ttf", "corbeli.ttf"), "micro": F3("micross.ttf")})

MON = "January February March April May June July August September October November December".split()
CO1 = "Agnivarta Belmora Cindrela Druvanta Elkanta Farizon Gulmoran Hexavil Inderlok Jharokha Kasturva Lomasha Nirgundi Pushkaran Sagarika Tarangini Vasantika Zephyrka".replace("Cindrela", "Cintrova").split()
CO2 = ["Hydraulics", "Paper Mills", "Bearings", "Foundry", "Roadways", "Handlooms", "Laboratories", "Timber Depot", "Cables", "Refractories", "Tea Estates", "Plastics", "Instruments", "Constructions"]
CO3 = ["Pvt. Ltd.", "Private Limited", "LLP", "and Company", "Brothers", "Syndicate", "Limited"]
FN = "Aarohi Balwant Chitra Dinesh Eklavya Gauri Hemant Indira Jignesh Ketaki Lalit Mrunal Naresh Ojas Prachi Raghav Shalini Tejas Usha Vikrant".split()
LN = "Ambekarin Bhandarvi Chitnisar Desaival Gadkarin Jadhavel Kulkarsi Lokhandik Mahajanik Nimbalkor Phadnisar Rajwadel Salunkhar Tendulvi Upasanik Wagholik".split()
BK = ["Amberfield Bank", "Copperleaf Mercantile Bank", "Deccan Willow Bank", "Harbourstone Bank", "Mango Grove Gramin Bank", "Sandalwood City Bank"]
TOWN = "Ambrapur Bhimkund Chandoli Devgaura Erangal Falsari Jamvadi Kothrapur Morlinga Nandivas Paldigaon Sirsawal".split()
ST = ["Neem Chowk", "Hill Road", "Textile Nagar", "Harbour Lane", "Gandhi Peth", "Cotton Exchange Lane", "Sector 11", "Weavers Colony", "Fort Gate Road"]
SCH = ["Blue Lotus Vidyalaya", "Morning Star Public School", "Tapovan English School", "River Bend Academy", "Akshar Kunj High School"]
AL = "ABCDEFGHJKLMNPQRSTUVWY"

amt = lambda v, dec=True: f"[[amt|{rs(v, dec) if v >= 1000 else (f'{v:.2f}' if dec else int(v))}]]"
nm = lambda s: f"[[name|{s}]]"
idt = lambda s: f"[[id|{s}]]"
un = lambda a, b: f"[[unit|{a}|{b}]]"
def sum_(d, v):      # "12.40 Lakh"
    c = v >= 1e7; w = d.lk[1 if c else 0]; o = d.r.choice([d.lk[0 if c else 1]] * 4 + [d.lk[2]]); return f"[[amt|{v / (1e7 if c else 1e5):.2f}]] {un(w, o)}"
def words(d, n):
    out = []; n = int(n)
    for v, k in ((10**7, 1), (10**5, 0), (1000, 2), (100, 3)):
        if n >= v: u = ["Lakh", "Crore", "Thousand", "Hundred"][k]; out.append(f"{w2(n // v)} " + (un(u, d.r.choice([x for x in ("Lakh", "Crore", "Thousand") if x != u])) if k < 3 else u)); n %= v
    if n: out.append(w2(n))
    return " ".join(out)

class P3(PG.Page):
    def dots(s, x, xr, y, k, v, size=28, st="r", vst="b"):   # label ....... value
        ln = s.newline(); s.t(x, y, k, size, st, line=ln); y2 = s.t(xr, y, v, size, vst, "r", line=ln)
        a = x + s.width(s.parse(k), PG.font(s.fam, st, size)) + 14; b = min([w["box"][0] for w in s.words if w["line"] == ln and w["box"][0] > a - 10] or [xr]) - 14
        for q in range(int(a), int(b), 11): s.d.ellipse((q, y + size, q + 2, y + size + 2), fill=(110, 110, 110))
        return y2 + 8
    def parse(s, txt):
        n = len(s.facts); o = super().parse(txt)
        if "\0" in txt and False: del s.facts[n:]
        return o
    def cell(s, x, y, w, h, k, v, size=27, fill=None):       # small label above value
        s.rect(x, y, x + w, y + h, (90, 90, 90), 2, fill); s.t(x + 10, y + 6, k, 19, fill=(80, 80, 95)); s.t(x + 12, y + h - size * 1.45 - 6, v, size, "b", maxw=w - 22)
    def dash(s, y, x0=60, x1=W - 60):
        for x in range(x0, x1, 28): s.line(x, y, x + 15, y, (90, 90, 90), 2)
    def nums(s, x, y, w, L, size=27, lead=1.45, mark=None):
        for i, q in enumerate(L):
            m = mark(i) if mark else f"{i + 1}."; n0 = s.nline + 1; s.t(x, y, m, size); s.nline = n0 - 1; y = s.para(x + 55, y, w - 55, q, size, lead=lead, gap=.35)
        return y
    def sign(s, x, y, who, role, al="r"):
        s.scribble(x - 230 if al == "r" else x + 10, y + 34, 205, 52, s.r.choice([(25, 45, 130), (25, 25, 30), (60, 30, 110)]), s.r.randint(6, 11)); y = s.t(x, y + 80, who, 27, "b", al); return s.t(x, y, role, 24, "r", al)

class D:
    def __init__(d, r):
        d.r = r; a, b = r.sample(CO1, 2); d.co = f"{a} {r.choice(CO2)} {r.choice(CO3)}"; d.co2 = f"{b} {r.choice(CO2)} {r.choice(CO3)}"; d.people = [f"{f} {l}" for f, l in zip(r.sample(FN, 6), r.sample(LN, 6))]
        d.p1, d.p2, d.p3, d.p4 = d.people[:4]; d.bank = r.choice(BK); d.town, d.town2 = r.sample(TOWN, 2); d.sch = r.choice(SCH); d.style = r.choice("abcde"); d.y = r.choice([2021, 2022, 2023, 2024, 2025, 2026]); d.m = r.randint(1, 8)
        d.lk = r.choice([("Lakh", "Crore", "Thousand"), ("lakh", "crore", "thousand"), ("Lakhs", "Crores", "Thousands"), ("lakhs", "crores", "thousand")])
        ad = lambda t: f"{r.choice(['Gala', 'Survey No.', 'Flat', 'Shed', 'Block'])} {r.randint(2, 390)}, {r.choice(ST)}, {t} 0{r.randint(10000, 99999)}"; d.addr, d.addr2 = ad(d.town), ad(d.town2)
        d.pan, d.pan2 = d.mk(), d.mk(); g = lambda q: f"{r.choice([84, 87, 89, 92, 94])}{q}{r.randint(1, 9)}Z{r.choice(AL + '123456789')}"; d.gst, d.gst2 = g(d.pan), g(d.pan2)
        d.acc = str(r.randint(3, 7)) + "".join(r.choice("0123456789") for _ in range(r.choice([10, 11, 13]))); d.ifsc = f"QQZ{r.choice(AL)}0{r.randint(100000, 999999)}"
        d.d1, d.d2, d.d3, d.d4 = (d.date(m=d.m + k) for k in (0, 1, 2, 4)); d.no = d.num(); d.no2 = d.num(); d.grid = r.choice(["all", "all", "h"]); d.hdr = r.choice(["grey", "plain", "dark", "grey"])
        d.col = r.choice([(28, 62, 98), (96, 36, 30), (24, 84, 66), (70, 50, 100), (60, 60, 64)]); d.tint = tuple(255 - (255 - c) // 9 for c in d.col)
    def mk(d): r = d.r; return "".join(r.choice(AL) for _ in range(3)) + "X" + r.choice(AL) + str(r.randint(1000, 9999)) + r.choice(AL)
    def num(d): r = d.r; return r.choice([f"{r.choice(['KD', 'NV', 'TS', 'WQ', 'LF'])}/{r.randint(100, 9999)}/{d.y}", f"{r.choice(['PR', 'SH', 'VK', 'DM'])}{r.randint(100000, 999999)}", f"{r.randint(10, 99)}-{r.randint(10000, 99999)}-{r.choice(AL)}", f"{r.randint(1000000, 99999999)}"])
    def date(d, y=None, m=None, tag=True):
        r = d.r; q, m, y = r.randint(1, 28), m or r.randint(1, 12), y or d.y
        s = {"a": f"{q:02d}-{m:02d}-{y}", "b": f"{q:02d}/{m:02d}/{y}", "c": f"{q} {MON[m-1]} {y}", "d": f"{q:02d}-{MON[m-1][:3]}-{y}", "e": f"{MON[m-1]} {q}, {y}"}[d.style]; return f"[[date|{s}]]" if tag else s
    def fy(d, k=0): y = d.y - 1 - k; return f"[[date|{y}-{(y + 1) % 100:02d}]]"
    def v(d, a, b): return round(d.r.uniform(a, b), 2)

def pool(ty, d):
    r = d.r; q = r.randint; v = d.v
    def sw(a, b): a, b = r.choice([(a, b), (b, a)]); return f"[[mean|{a}|{b}]]"           # word against its opposite
    def ng(verb="is", w="not"): return f"{verb} [[mean|{w}|]]" if r.random() < .5 else f"[[madd|{verb}|{w}]]"   # with or without "not"
    S = lambda a, b: sum_(d, v(a, b))
    M = {
     "purchase_order": [f"Goods must reach our store {sw('before', 'after')} the due date written above.", f"Freight {ng()} payable by the supplier for this order.", f"Prices are {sw('inclusive', 'exclusive')} of all taxes and loading charges.", f"Part supply {ng()} acceptable to the stores department.", f"Material found defective will be replaced at the cost of the {sw('supplier', 'buyer')}.", f"Inspection at works is {sw('compulsory', 'optional')} for each lot.", f"The buyer {ng('may')} cancel this order without giving a reason."],
     "leave_licence": [f"The deposit {ng()} refundable when the premises are vacated.", f"Pets are {sw('allowed', 'forbidden')} inside the premises.", f"The {sw('licensor', 'licensee')} shall bear the cost of painting the walls.", f"Subletting of any part {ng()} permitted under this deed.", f"Society charges are {sw('included in', 'excluded from')} the monthly amount.".replace("included in", "included").replace("excluded from", "excluded").replace("]] the monthly amount", "]] while fixing the monthly amount"), f"Rent is payable {sw('before', 'after')} the fifth day of each month.", f"The licensee {ng('shall')} keep a cooking gas connection in the shop."],
     "insurance_schedule": [f"Damage by flood {ng()} covered under this schedule.", f"The proposal was {sw('accepted', 'declined')} by the underwriting desk.", f"No claim bonus is {sw('available', 'unavailable')} for the current period.", f"Claims must be lodged {sw('within', 'beyond')} the time given in the policy booklet.", f"The vehicle {ng()} used for hire or reward.", f"Compulsory excess is borne by the {sw('insured', 'insurer')} in every claim.", f"Pre-existing illness is {sw('included', 'excluded')} in the first two years."],
     "fee_receipt": [f"Fees once paid {ng('are')} refundable under any condition.", f"The transport fee is {sw('optional', 'compulsory')} for day scholars.", f"Dues of the last term are {sw('cleared', 'pending')} as per the register.", f"The scholarship request was {sw('granted', 'rejected')} by the committee.", f"Late fee is charged {sw('after', 'before')} the tenth of the month.", f"The pupil {ng()} eligible for the sibling concession.", f"Hostel seats are {sw('available', 'full')} for the coming session."],
     "lorry_receipt": [f"Goods are carried at the risk of the {sw('owner', 'carrier')} in all cases.", f"Transit insurance {ng('has', 'not')} been arranged by the consignor.", f"Freight for this trip is {sw('paid', 'unpaid')} at the booking office.", f"Unloading charges are {sw('extra', 'included')} at the delivery point.", f"The seals were found {sw('intact', 'broken')} at the check post.", f"Door delivery {ng()} included in the freight shown.", f"The vehicle must halt {sw('before', 'after')} the toll gate for weighing."],
     "tax_challan": [f"The return was filed {sw('before', 'after')} the due date.", f"The assessee {ng()} liable to pay interest for this period.", f"The refund claim is {sw('admitted', 'disallowed')} by the assessing desk.", f"Books of account {ng('were')} audited for the year.", f"Tax was deducted at the {sw('higher', 'lower')} rate for want of papers.", f"The person is a {sw('resident', 'non-resident')} for tax purposes.", f"The payment {ng('has')} been matched with the annual statement."],
     "loan_sanction": [f"Prepayment charges {ng('are')} applicable on this facility.", f"The rate of interest is {sw('fixed', 'floating')} for the full tenure.", f"The loan is {sw('secured', 'unsecured')} as per the terms accepted.", f"The first instalment falls due {sw('before', 'after')} the release of funds.", f"The processing fee {ng()} refundable if the offer lapses.", f"Personal guarantee of the partners is {sw('needed', 'waived')} in this case.", f"The property may be sold only {sw('with', 'without')} our written consent."],
     "completion_certificate": [f"The work was finished {sw('before', 'after')} the agreed date.", f"The quality of work was found {sw('satisfactory', 'unsatisfactory')} by our engineer.", f"The contractor {ng('has')} been penalised during the contract.", f"Security money {ng('has')} been released to the agency.", f"All defects listed earlier are {sw('rectified', 'outstanding')} on this date.", f"The agency is {sw('recommended', 'barred')} for similar jobs in future.", f"Extension of time was {sw('granted', 'denied')} by the project office."],
     "pay_certificate": [f"The employee {ng()} under any notice of resignation.", f"The post held is {sw('regular', 'contractual')} in nature.", f"Income tax is deducted {sw('before', 'after')} the net pay is worked out.", f"The person {ng('has')} availed a salary advance this year.", f"The amounts shown are {sw('gross', 'net')} of all deductions.", f"Leave balance is {sw('payable', 'forfeited')} at the time of leaving.", f"This paper may be used {sw('only', 'also')} for a home loan request."]}[ty]
    U = {
     "purchase_order": [f"The yearly rate contract is limited to Rs. {S(6e5, 7e7)} in value.", f"A performance bond of Rs. {S(1.5e5, 9e6)} must be given by {d.date()}.", f"Orders of Rs. {S(8e5, 4e7)} were placed with you in {d.fy()}."],
     "leave_licence": [f"The market value of the premises is taken as Rs. {S(3e6, 6e7)} for stamp duty.", f"Fittings worth Rs. {S(1.1e5, 9e5)} are handed over with the premises.", f"A loan of Rs. {S(1e6, 3e7)} stands against the property since {d.date(d.y - 3)}."],
     "insurance_schedule": [f"Stock in the godown is covered up to Rs. {S(5e5, 8e7)} for fire.", f"Third party cover is limited to Rs. {S(5e5, 2e7)} for one event.", f"Claims of Rs. {S(1.1e5, 9e6)} were settled in {d.fy()}."],
     "fee_receipt": [f"The building fund has collected Rs. {S(8e5, 5e7)} up to {d.date()}.", f"A grant of Rs. {S(2e5, 3e7)} was received for the science block.", f"Scholarships of Rs. {S(1.2e5, 9e6)} were paid in {d.fy()}."],
     "lorry_receipt": [f"Declared value of the goods is Rs. {S(1.5e5, 3e7)} as per the bill.", f"The carrier's liability is limited to Rs. {S(1.1e5, 9e6)} for one trip.", f"Freight business with this party was Rs. {S(3e5, 4e7)} in {d.fy()}."],
     "tax_challan": [f"Gross receipts of Rs. {S(5e5, 9e7)} were shown for {d.fy()}.", f"Carried forward loss is Rs. {S(1.1e5, 3e7)} as on {d.date()}.", f"Investments of Rs. {S(1.1e5, 6e6)} were claimed as deduction."],
     "loan_sanction": [f"The property offered is valued at Rs. {S(2e6, 9e7)} by our valuer.", f"Your own margin in the project is Rs. {S(3e5, 3e7)} in all.", f"Existing loans of Rs. {S(2e5, 2e7)} were seen in the report of {d.date()}."],
     "completion_certificate": [f"Similar works of Rs. {S(8e5, 9e7)} were done by the agency in {d.fy()}.", f"Extra items of Rs. {S(1.1e5, 9e6)} were approved on {d.date()}.", f"The tender was estimated at Rs. {S(9e5, 9e7)} by our office."],
     "pay_certificate": [f"Group cover of Rs. {S(3e5, 3e7)} is given by the employer.", f"The yearly package is Rs. {S(3e5, 4.8e6)} from {d.date()}.", f"Gratuity due so far is Rs. {S(1.1e5, 2.4e6)} as per our working."]}[ty]
    X = {
     "purchase_order": [f"Penalty for delay is {q(1, 5)}% {un('per week', 'per day')} of the pending value.", f"Total weight should not cross {q(12, 90)} {un('tonnes', 'quintals')} in one load."],
     "leave_licence": [f"The carpet area is {q(210, 1900)} {un('sq. ft.', 'sq. m.')} as measured on site.", f"The rent rises by {q(4, 12)}% {un('per year', 'per month')} on renewal."],
     "insurance_schedule": [f"The waiting period is {q(15, 90)} {un('days', 'months')} from the start.", f"Voluntary excess is {q(5, 25)}{un('%', ' lakh')} of the admitted claim."],
     "fee_receipt": [f"The bus covers {q(4, 28)} {un('km', 'miles')} on this route.", f"Late payment attracts Rs. {q(15, 90)} {un('per day', 'per week')} till cleared."],
     "lorry_receipt": [f"The load was weighed at {q(6, 24)}.{q(1, 9)} {un('tonnes', 'quintals')} on our bridge.", f"Detention is Rs. {q(400, 990)} {un('per hour', 'per day')} after free time."],
     "tax_challan": [f"Interest runs at {q(1, 2)}% {un('per month', 'per year')} on the short payment.", f"The reply is due in {q(10, 60)} {un('days', 'weeks')} from this paper."],
     "loan_sanction": [f"The offer stays open for {q(15, 90)} {un('days', 'months')} from its date.", f"The loan runs for {q(24, 180)} {un('months', 'years')} in equal parts."],
     "completion_certificate": [f"The pipe laid measures {q(120, 980)} {un('metres', 'feet')} in total length.", f"The defect period is {q(6, 36)} {un('months', 'weeks')} from handing over."],
     "pay_certificate": [f"Normal duty is {q(40, 48)} hours {un('per week', 'per month')} for this grade.", f"Employer share of the fund is {q(8, 13)}{un('%', ' thousand')} of basic pay."]}[ty]
    for l in (M, U, X): r.shuffle(l)
    return M, U, X
def mix(ty, d, a=3, b=1, c=1): M, U, X = pool(ty, d); S = M[:a] + U[:b] + X[:c]; d.r.shuffle(S); return S
GOODS = ["Brass valve 40 mm", "Copper lug set", "Safety helmet, white", "Hex bolt M16", "Grease drum 20 kg", "Nylon rope coil", "Steel rack 5 shelf", "LED flood lamp", "Rubber gasket sheet", "Cotton gloves", "Air filter cartridge", "Welding rod packet", "PVC conduit 25 mm", "Paint primer grey", "Drill bit box", "Ceiling fan 1200 mm"]
def items(d, n):
    R = []; g = d.r.sample(GOODS, n)
    for x in g: q = d.r.choice([5, 12, 18, 24, 36, 40, 60, 75, 120, 150]); p_ = d.v(45, 4200); R.append((x, q, p_, round(q * p_, 2)))
    return R

# ===== purchase order
def poA(p, d):
    x0, x1 = 80, W - 80; p.rect(x0, 80, x1, H - 90, w=3); p.line(x0, 250, x1, 250); p.line(620, 80, 620, 250); p.line(1130, 80, 1130, 250)
    p.t(100, 100, nm(d.co), 30, "b", maxw=500); p.para(100, 150, 500, d.addr, 22, lead=1.35); p.t(875, 115, "PURCHASE", 44, "b", "c", d.col); p.t(875, 170, "ORDER", 44, "b", "c", d.col)
    p.t(1150, 100, f"No. {idt(d.no)}", 27, "b"); p.t(1150, 145, f"Dated {d.d1}", 26); p.t(1150, 190, f"Due {d.d2}", 26); y = 270
    ya = p.t(100, y, "Supplier", 23, "i"); ya = p.t(100, ya, nm(d.co2), 28, "b", maxw=680); ya = p.para(100, ya, 680, d.addr2, 25); ya = p.t(100, ya, f"GSTIN {idt(d.gst2)}", 25)
    yb = p.t(860, y, "Deliver to", 23, "i"); yb = p.t(860, yb, f"Stores, {d.town} yard", 28, "b"); yb = p.t(860, yb, f"Ask for {nm(d.p1)}", 25); yb = p.t(860, yb, f"Buyer GSTIN {idt(d.gst)}", 25); p.line(840, 250, 840, max(ya, yb) + 10); y = max(ya, yb) + 10
    I = items(d, d.r.randint(5, 8)); T = sum(i[3] for i in I); tx = round(T * .18, 2); y = p.table(x0, y, [80, 640, 170, 280, 324], [["No.", "Material", "Qty", "Rate", "Value (Rs.)"]] + [[i + 1, a, b, amt(c), amt(e)] for i, (a, b, c, e) in enumerate(I)], "clrrr", 26, d.hdr, "all")
    for k, v in (("Material value", T), ("Tax at 18%", tx), ("Order value", T + tx)): y = p.dots(860, x1 - 14, y + 4, k, amt(v), 27)
    y = p.t(100, y + 12, f"Rupees {words(d, T + tx)} only", 25, "i", maxw=1450) + 15; p.line(x0, y, x1, y); y = p.nums(110, y + 18, x1 - x0 - 60, mix("purchase_order", d, 3, 2, 1), 26)
    p.sign(x1 - 30, y, nm(d.p2), "Purchase Manager"); p.spec(110, y + 90, al="l")
def poB(p, d):
    p.d.rectangle((0, 0, 46, H), fill=d.col); y = p.t(130, 110, "Supply order", 60, "r", fill=d.col); p.spec(W - 110, 130, 22, "r"); y = p.t(130, y, f"from {nm(d.co)}", 30, "b"); y = p.t(130, y, d.addr, 24) + 25
    for k, v in (("Order number", idt(d.no)), ("Order date", d.d1), ("Vendor", nm(d.co2)), ("Vendor PAN", idt(d.pan2)), ("Contact person", nm(d.p1)), ("Quotation of", d.d2)): y = p.kv(130, y, k, v, 460, 28, False)
    y = p.para(130, y + 20, W - 260, f"Please send the material listed here to our {d.town2} site. The rates were settled with {nm(d.p2)} and no other charge will be entertained.", 28) + 8
    I = items(d, d.r.randint(4, 6)); T = sum(i[3] for i in I); y = p.table(130, y, [620, 200, 260, 320], [["Item", "Pieces", "Each", "Amount"]] + [[a, b, amt(c), amt(e)] for a, b, c, e in I] + [["Total", "", "", amt(T)]], "lrrr", 27, "plain", "h", pad=13, bold_last=True) + 25
    y = p.t(130, y, "Payment plan", 30, "b", fill=d.col)
    for a, b, k in ((.3, d.d2, "Advance"), (.5, d.d3, "On delivery"), (.2, d.d4, "After trial run")): y = p.t(160, y, f"{k}: Rs. {amt(round(T * a), False)} on {b}", 27)
    for s in mix("purchase_order", d, 3, 1, 1): y = p.para(130, y + 6, W - 260, s, 27, gap=.2)
    p.sign(130, y + 10, nm(d.p3), "for the buyer", "l")
# ===== leave and licence
def rlA(p, d):
    for k in (0, 12): p.rect(60 + k, 60 + k, W - 60 - k, H - 60 - k, (90, 70, 60), 2)
    p.line(230, 72, 230, H - 72, (170, 90, 90), 2); p.line(240, 72, 240, H - 72, (170, 90, 90), 2); y = p.t(930, 130, "DEED OF LEAVE AND LICENCE", 42, "b", "c"); y = p.spec(930, y + 5); rent = d.r.randint(90, 880) * 100; dep = rent * d.r.choice([3, 4, 6, 10]); x, w = 280, W - 400
    y = p.para(x, y + 10, w, f"This deed is made at {d.town} on {d.d1} between {nm(d.p1)}, PAN {idt(d.pan)}, called the licensor, and {nm(d.p2)}, PAN {idt(d.pan2)}, called the licensee.", 29, lead=1.65, indent=80)
    y = p.para(x, y, w, f"The licensor owns the premises at {d.addr} and agrees to give them on licence from {d.d2} to {d.date(d.y + 2)} on the terms below.", 29, lead=1.65, indent=80)
    L_ = [f"The monthly licence fee is Rs. {amt(rent, False)}/- (Rupees {words(d, rent)} only).", f"An interest free deposit of Rs. {amt(dep, False)}/- was given by cheque number {idt(str(d.r.randint(100000, 999999)))} of {nm(d.bank)}."] + mix("leave_licence", d, 4, 1, 2)
    y = p.nums(x, y, w, L_, 28, 1.55, lambda i: f"({'abcdefghijk'[i]})"); y = p.para(x, y + 5, w, "Signed by both sides in the presence of the witnesses named here.", 28); p.sign(x + 10, y, nm(d.p1), "Licensor", "l"); p.sign(W - 130, y, nm(d.p2), "Licensee"); y = p.t(x, y + 210, f"Witness 1: {nm(d.p3)}", 26); p.t(x, y, f"Witness 2: {nm(d.p4)}", 26)
def rlB(p, d):
    rent = d.r.randint(70, 950) * 100; el = d.v(400, 5200); y = 90; no = d.no
    y = p.t(W / 2, y, "RENT RECEIPT", 46, "b", "c"); y = p.t(W / 2, y, "Counterfoil and tenant part", 24, "i", "c"); y = p.spec(W / 2, y) + 10
    y0 = y; y = p.t(130, y + 25, f"Receipt no. {idt(no)}", 29, "b"); p.t(W - 130, y0 + 25, f"Date: {d.d1}", 29, "b", "r")
    y = p.para(130, y + 10, W - 260, f"Received with thanks from {nm(d.p1)} the sum of Rupees {words(d, rent + round(el))} only as rent and electricity for {d.addr}.", 30, lead=1.6)
    y = p.table(130, y, [760, 634], [["Head", "Rupees"], ["Rent for the month", amt(rent)], ["Electricity by sub-meter", amt(el)], ["Total received", amt(rent + el)]], "lr", 29, "none", "all", pad=14) + 18
    p.sign(W - 130, y, nm(d.p2), "Owner of the premises"); y = p.t(130, y + 30, f"Owner PAN: {idt(d.pan2)}", 28); y = p.t(130, y, f"Paid into account {idt(d.acc)}", 28); y += 90; p.rect(100, y0, W - 100, y, w=3); y += 45; p.dash(y); y += 35
    y = p.t(130, y, "Tenancy particulars", 34, "b"); 
    for k, v in (("Tenancy began on", d.date(d.y - 1)), ("Tenancy ends on", d.date(d.y + 1)), ("Deposit held", "Rs. " + amt(rent * 5, False)), ("Agreement number", idt(d.no2)), ("Tenant phone", idt("0" + str(d.r.randint(10**8, 10**9 - 1)))), ("Agent", nm(d.p3))): y = p.dots(150, W - 150, y + 6, k, v, 28)
    y = p.nums(130, y + 25, W - 260, mix("leave_licence", d, 4, 2, 1), 28, 1.5, lambda i: "*")
# ===== insurance
def inA(p, d):
    p.d.rectangle((70, 70, W - 70, 190), fill=d.tint); y = p.t(100, 90, f"{CO1[d.r.randrange(17)]} General Assurance", 38, "b", fill=d.col); p.t(100, y, "Policy schedule for shops and vehicles", 26); p.spec(W - 100, 110, 22, "r"); y = 205; si = d.r.randint(12, 950) * 10000; b = round(si * d.r.uniform(.004, .03), 2); t = round(b * .18, 2); hw = (W - 140) // 2; tw = (W - 140) // 3
    p.cell(70, y, hw, 92, "Policy number", idt(d.no)); p.cell(70 + hw, y, hw, 92, "Customer number", idt(d.acc)); y += 92
    p.cell(70, y, hw, 92, "Name of insured", nm(d.p1)); p.cell(70 + hw, y, hw, 92, "Nominee", nm(d.p2)); y += 92; p.cell(70, y, W - 140, 92, "Address", d.addr); y += 92
    for i, (k, v) in enumerate((("Cover starts", d.d1), ("Cover ends", d.date(d.y + 1)), ("Issued on", d.d2))): p.cell(70 + i * tw, y, tw, 92, k, v)
    y += 92
    for i, (k, v) in enumerate((("Sum insured (Rs.)", amt(si, False)), ("Vehicle number", idt(f"ZZ{d.r.randint(10, 99)}{d.r.choice(AL)}{d.r.choice(AL)}{d.r.randint(1000, 9999)}")), ("Chassis number", idt(f"{d.r.choice(AL)}{d.r.choice(AL)}Z{d.r.randint(10**7, 10**8 - 1)}")))): p.cell(70 + i * tw, y, tw, 92, k, v)
    y += 120; y = p.table(70, y, [900, 307, 307], [["Section", "Sum covered", "Premium"]] + [[k, amt(round(si * f, -3), False), amt(b * g)] for k, f, g in (("Fire and lightning", 1, .45), ("Theft and burglary", .5, .3), ("Glass and fittings", .1, .1), ("Personal accident of owner", .8, .15))] + [["Premium before tax", "", amt(b)], ["Tax", "", amt(t)], ["Premium payable", "", amt(b + t)]], "lrr", 27, d.hdr, d.grid, bold_last=True, pad=12) + 25
    y = p.t(70, y, "Conditions noted on this schedule", 30, "b", fill=d.col); y = p.nums(80, y, W - 160, mix("insurance_schedule", d, 4, 2, 2), 27); p.sign(W - 90, y, nm(d.p3), "Authorised officer"); y = p.t(80, y + 60, f"Agent: {nm(d.p4)}, code {idt(str(d.r.randint(10000, 99999)))}", 26)
def inB(p, d):
    y = p.spec(W / 2, 70, 22); y = p.t(130, y + 20, nm(d.p1), 30, "b"); y = p.para(130, y, 620, d.addr, 27); pr = d.v(4200, 96000); yb = 150
    for k, v in (("Policy", idt(d.no)), ("Expires", d.d3), ("Notice date", d.d1)): yb = p.kv(960, yb, k, v, 1160, 27)
    y = max(y, yb) + 40; p.d.rectangle((130, y, W - 130, y + 90), fill=d.col); p.t(W / 2, y + 20, "RENEWAL NOTICE: HEALTH COVER", 36, "b", "c", (255, 255, 255)); p.notes.append("white text on dark banner"); y += 120
    y = p.para(130, y, W - 260, f"Dear customer, your family cover with {nm(d.co)} ends on {d.d3}. Please pay the premium of Rs. {amt(pr)} on or before {d.d2} so that the cover goes on without a gap.", 30, lead=1.6)
    y = p.table(130, y + 5, [560, 240, 300, 294], [["Member", "Age", "Cover (Rs.)", "Premium"]] + [[nm(x), d.r.randint(6, 72), amt(d.r.choice([2, 3, 5, 7, 10]) * 100000, False), amt(pr * f)] for x, f in zip(d.people[:4], (.4, .3, .2, .1))], "lcrr", 28, "plain", "h", pad=14) + 30
    for s in mix("insurance_schedule", d, 3, 2, 2): y = p.para(130, y, W - 260, s, 29, lead=1.55)
    y = p.para(130, y + 10, W - 260, f"Pay by transfer to {nm(d.bank)}, account {idt(d.acc)}, code {idt(d.ifsc)}, and write the policy number on the slip.", 29, lead=1.55); p.sign(130, y + 20, nm(d.p4), "Renewal desk", "l")
# ===== school fees
FEE = ["Tuition fee", "Library fee", "Computer lab fee", "Sports fee", "Exam fee", "Bus fee", "Smart class fee", "Annual day fee", "Medical room fee"]
def feA(p, d):
    p.d.ellipse((120, 90, 260, 230), outline=d.col, width=6); p.d.polygon([(190, 115), (235, 200), (145, 200)], outline=d.col, width=4); y = p.t(300, 95, nm(d.sch), 46, "b", fill=d.col); y = p.t(300, y, f"{d.r.choice(ST)}, {d.town}", 26); p.t(300, y, f"School code {idt(str(d.r.randint(10**5, 10**6)))}", 26); p.line(100, 260, W - 100, 260, d.col, 5)
    y = p.t(W / 2, 285, "FEE RECEIPT", 38, "b", "c"); y = p.spec(W / 2, y, 22) + 10
    for (a, b), (c, e) in zip((("Receipt no.", idt(d.no)), ("Pupil", nm(d.p1)), ("Parent", nm(d.p2)), ("Class", f"{d.r.randint(1, 12)} {d.r.choice('ABCD')}")), (("Date", d.d1), ("Roll no.", idt(str(d.r.randint(10000, 99999)))), ("Session", d.fy()), ("Paid by", d.r.choice(["Cheque", "Cash", "Card", "Transfer"])))): p.kv(120, y, a, b, 330, 28); y = p.kv(960, y, c, e, 1160, 28) + 6
    F = [(x, d.r.randint(3, 190) * 100) for x in d.r.sample(FEE, d.r.randint(5, 8))]; T = sum(b for _, b in F); c = round(T * d.r.choice([.05, .1]), 2); y = p.table(120, y + 15, [120, 860, 434], [["Sr.", "Head", "Rupees"]] + [[i + 1, a, amt(b)] for i, (a, b) in enumerate(F)], "clr", 29, d.hdr, d.grid, pad=11) + 10
    for k, v in (("Total", T), ("Less concession", c), ("Amount received", T - c)): y = p.dots(800, W - 130, y, k, amt(v), 29)
    y = p.para(120, y + 10, W - 240, f"In words: Rupees {words(d, T - c)} only", 28, "i"); y = p.nums(120, y + 10, W - 240, mix("fee_receipt", d, 4, 2, 1), 27, 1.5, lambda i: "-"); p.sign(W - 130, y, nm(d.p3), "Cashier")
def feB(p, d):
    y = p.t(W - 120, 90, nm(d.sch), 36, "b", "r"); y = p.t(W - 120, y, f"Accounts office, {d.town2}", 26, "r", "r"); p.t(120, 95, f"Circular {idt(d.no)}", 28, "b"); p.t(120, 140, f"{d.d1}", 28); y = p.t(120, y + 50, f"Fee plan for the session {d.fy(-1)}", 44, "b") + 5; y = p.para(120, y, W - 240, f"To all parents. The managing body met on {d.d2} and fixed the fees shown below. {nm(d.p1)} will answer questions at the office.", 29, lead=1.55)
    g = d.v(9000, 21000); R = [["Classes", "First term", "Second term", "Bus", "Year total"]]
    for k in ("Nursery", "1 to 3", "4 to 5", "6 to 8", "9 and 10", "11 and 12"): a, b, c = round(g, -2), round(g * .8, -2), round(g * .35, -2); R.append([k, amt(a, False), amt(b, False), amt(c, False), amt(a + b + c, False)]); g *= 1.17
    y = p.table(120, y + 5, [334, 270, 270, 240, 300], R, "lrrrr", 29, d.hdr, "all", pad=15) + 25; y = p.t(120, y, "Dates to remember", 32, "b")
    for k, v in (("First term fee", d.d2), ("Second term fee", d.d4), ("Exam form", d.d3)): y = p.dots(140, 1050, y + 4, k, v, 28)
    y = p.t(120, y + 20, "Rules", 32, "b"); y = p.nums(120, y, W - 240, mix("fee_receipt", d, 4, 2, 2), 28, 1.5); p.d.rectangle((120, y + 8, W - 120, y + 130), outline=d.col, width=3); p.t(140, y + 22, f"School account: {idt(d.acc)}, {nm(d.bank)}", 27, "b"); p.t(140, y + 70, f"Branch code: {idt(d.ifsc)}", 27); p.sign(W - 130, y + 140, nm(d.p2), "Principal"); p.spec(130, y + 180, al="l")
# ===== transport
def lrA(p, d):
    y = p.t(W / 2, 70, nm(d.co), 44, "b", "c", d.col); y = p.t(W / 2, y, f"Fleet owners and carriers, {d.addr}", 24, "r", "c") + 8; p.rect(80, y, W - 80, y + 95, w=3); hw = (W - 160) // 4
    for i, (k, v) in enumerate((("Consignment note", idt(d.no)), ("Booked on", d.d1), ("Truck", idt(f"ZZ {d.r.randint(10, 99)} {d.r.choice(AL)} {d.r.randint(1000, 9999)}")), ("Driver", nm(d.p1)))): p.cell(80 + i * hw, y, hw, 95, k, v, 25)
    y += 110; h = 230
    for x, k, n, a, g in ((80, "Consignor", d.co2, d.addr2, d.gst2), (W // 2 + 5, "Consignee", f"{d.r.choice(CO1[:9])} {d.r.choice(CO2)}", f"{d.r.choice(ST)}, {d.r.choice(TOWN)}", d.gst)): p.rect(x, y, x + W // 2 - 85, y + h); q = p.t(x + 15, y + 8, k, 23, "i"); q = p.t(x + 15, q, nm(n), 28, "b", maxw=690); q = p.para(x + 15, q, 700, a, 25); p.t(x + 15, q, f"GSTIN {idt(g)}", 25)
    y += h + 15; fr = d.v(6000, 88000); C = [("Freight", fr), ("Loading", fr * .06), ("Cartage", fr * .04), ("Way bill charge", 150.0 + d.r.randint(1, 40)), ("Tax", fr * .05)]; g = d.r.sample(GOODS, 5)
    y1 = p.table(80, y, [130, 480, 200], [["Pkgs", "Goods said to contain", "Weight kg"]] + [[d.r.randint(2, 90), a, amt(d.v(1100, 9400), False)] for a in g], "clr", 26, d.hdr, "all", pad=14); y2 = p.table(910, y, [350, 314], [["Charges", "Rs."]] + [[k, amt(v)] for k, v in C] + [["Grand total", amt(sum(v for _, v in C))]], "lr", 26, d.hdr, "all", bold_last=True, pad=10); y = max(y1, y2) + 25
    y = p.t(80, y, f"Bill no. {idt(d.no2)} of {d.d2}; expected arrival {d.d3} at {d.town2}.", 27, maxw=1490); p.dash(y + 14, 80, W - 80); y = p.nums(80, y + 30, W - 160, mix("lorry_receipt", d, 4, 2, 2), 27); y = p.t(80, y + 10, "Received the above goods in full count.", 26, "i"); p.sign(90, y, nm(d.p2), "Receiver", "l"); p.sign(W - 90, y, nm(d.p3), "Booking clerk"); p.spec(W / 2, y + 110, 22)
def lrB(p, d):   # dot-matrix look
    p.fam = d.r.choice(["consola", "lucon", "courier"]); x, xr = 130, W - 130; rule = lambda y: (p.dash(y, x, xr), y + 18)[1]; y = p.t(x, 90, "TRIP SETTLEMENT MEMO", 36, "b"); y = p.spec(x, y, 24, "l"); y = rule(y + 10); fr = d.v(18000, 140000); ad = round(fr * .4, -2)
    for a, b in (("TRIP NO", idt(d.no)), ("MEMO DATE", d.d2), ("OWNER", nm(d.p1)), ("OWNER PAN", idt(d.pan)), ("BROKER", nm(d.co2)), ("ROUTE", f"{d.town} TO {d.town2}"), ("LOADED ON", d.d1)): y = p.kv(x, y, a, b, 470, 27, True, vst="r")
    y = rule(y + 8); E = [("HIRE CHARGES", fr), ("DIESEL SLIP", fr * .22), ("TOLL PAID", d.v(900, 5200)), ("HALT CHARGES", d.v(500, 3800)), ("SHORTAGE", d.v(200, 2600))]
    for k, v in E: ln = p.newline(); p.t(x, y, k, 27, line=ln); y = p.t(xr - 200, y, amt(v), 27, al="r", line=ln) + 4
    net = E[0][1] - ad - E[1][1] + E[2][1] + E[3][1] - E[4][1]; y = rule(y + 6)
    for k, v in (("ADVANCE GIVEN", ad), ("BALANCE TO OWNER", net)): ln = p.newline(); p.t(x, y, k, 28, "b", line=ln); y = p.t(xr - 200, y, amt(v), 28, "b", "r", line=ln) + 4
    y = rule(y + 8); y = p.para(x, y, xr - x, f"Balance of Rupees {words(d, net)} only sent to account {idt(d.acc)} on {d.d3}.", 27) + 6
    for s in mix("lorry_receipt", d, 4, 2, 1): y = p.para(x, y, xr - x, s, 26, lead=1.5)
    y = rule(y + 10); p.t(x, y + 60, f"MADE BY {nm(d.p3)}", 26); p.sign(xr, y + 10, nm(d.p4), "Fleet office")
# ===== tax
def txA(p, d):
    y = p.t(W / 2, 80, "TAX DEPOSIT CHALLAN", 42, "b", "c"); y = p.t(W / 2, y, "Taxpayer part of the counter receipt", 25, "i", "c"); y = p.spec(W / 2, y, 22) + 15; b = d.v(9000, 640000); L_ = [("Tax", b), ("Surcharge", b * .1), ("Cess", b * .04), ("Interest", d.v(100, 9000)), ("Late fee", float(d.r.randint(2, 50) * 100))]
    R = [["1", "Account number of taxpayer", idt(d.pan)], ["2", "Full name", nm(d.p1)], ["3", "Trade name", nm(d.co)], ["4", "Assessment year", d.fy(-1)], ["5", "Major head", d.r.choice(["0099", "0077", "0066"])], ["6", "Challan serial number", idt(d.no)], ["7", "Tendered on", d.d1], ["8", "Branch code", idt(d.ifsc)], ["9", "Collecting bank", nm(d.bank)]]
    y = p.table(110, y, [90, 620, 724], R, "cll", 28, "none", "all", pad=12) + 22; y = p.table(110, y, [90, 900, 444], [["", "Break-up of payment", "Rs."]] + [["abcde"[i], k, amt(v)] for i, (k, v) in enumerate(L_)] + [["", "Total deposited", amt(sum(v for _, v in L_))]], "clr", 28, d.hdr, "all", pad=12, bold_last=True) + 18
    y = p.para(110, y, W - 220, f"Rupees {words(d, sum(v for _, v in L_))} only", 27, "i"); y = p.nums(110, y + 8, W - 220, mix("tax_challan", d, 4, 2, 2), 27, 1.5, lambda i: ["i.", "ii.", "iii.", "iv.", "v.", "vi.", "vii.", "viii."][i]); p.sign(W - 120, y, nm(d.p2), "Counter officer")
def txB(p, d):
    p.d.rectangle((90, 80, W - 90, 200), fill=(232, 232, 226)); p.t(115, 95, "Statement of Income Filed", 40, "b"); p.t(115, 152, "Receipt for the record of the assessee", 24); p.t(W - 115, 100, d.fy(-1), 38, "b", "r"); p.t(W - 115, 155, "Year of assessment", 22, "r", "r"); y = 225
    for k, v in (("Assessee", nm(d.p1)), ("PAN", idt(d.pan)), ("Residence", d.addr), ("Receipt number", idt(str(d.r.randint(10**14, 10**15 - 1)))), ("Filed on", d.d1), ("Verified on", d.d2)): y = p.kv(110, y, k, v, 480, 28, False, "i")
    g = d.v(3.2e5, 7.8e6); dd = min(g * .2, 250000); t = (g - dd) * .13; pa = t * d.r.uniform(.7, 1.3); R = [("Income from all heads", g), ("Deductions claimed", dd), ("Income after deductions", g - dd), ("Tax worked out", t), ("Relief", t * .02), ("Tax already paid", pa), ("Refund or balance", abs(pa - t * .98))]
    y += 20; p.line(110, y, W - 110, y, w=4); y += 12
    for i, (k, v) in enumerate(R):
        if i % 2: p.d.rectangle((110, y - 2, W - 110, y + 46), fill=(242, 242, 238))
        ln = p.newline(); p.t(125, y, str(i + 1), 28, line=ln); p.t(200, y, k, 28, line=ln); y = p.t(W - 130, y, amt(v), 28, "b", "r", line=ln) + 10
    p.line(110, y, W - 110, y, w=4); y += 25; y = p.para(110, y, W - 220, f"I, {nm(d.p1)}, declare that the figures given are correct. The working was done by {nm(d.p2)}, membership {idt(str(d.r.randint(100000, 999999)))}, on {d.d2}.", 29, lead=1.55); 
    for s in mix("tax_challan", d, 4, 2, 2): y = p.para(110, y, W - 220, s, 28, lead=1.5)
    y = p.t(110, y, f"Refund account: {idt(d.acc)} with {nm(d.bank)}", 28, maxw=1430); p.sign(120, y + 15, nm(d.p1), "Assessee", "l"); p.spec(W - 120, y + 100, al="r")
# ===== loan
def lsA(p, d):
    y = p.t(120, 90, nm(d.bank), 48, "b", fill=d.col); y = p.t(120, y, f"Credit cell, {d.town} main branch", 26); p.line(120, y + 8, 720, y + 8, d.col, 6); y = p.t(120, y + 40, f"Ref: {idt(d.no)}", 28); p.t(W - 120, y - 40, f"{d.d1}", 28, "r", "r"); y = p.t(120, y + 10, nm(d.p1), 28, "b"); y = p.t(120, y, nm(d.co), 28); y = p.para(120, y, 700, d.addr, 27); lo = d.r.randint(6, 900) * 50000; em = round(lo * d.r.uniform(.011, .02))
    y = p.t(120, y + 10, "Subject: Offer of term loan", 31, "b"); y = p.para(120, y + 5, W - 240, f"We are glad to offer you a loan of Rs. {amt(lo, False)}/- (Rupees {words(d, lo)} only) against your request of {d.d2}. The main terms are given in the table.", 28, lead=1.5)
    y = p.table(120, y, [460, 954], [["Term", "Details"], ["Rate of interest", f"[[amt|{d.r.uniform(8, 14):.2f}]] percent a year"], ["Monthly instalment", f"Rs. {amt(em, False)} from {d.d3}"], ["Processing fee", f"Rs. {amt(round(lo * .005), False)} plus tax"], ["Security", f"Shop at {d.addr2}"], ["Guarantor", f"{nm(d.p2)}, PAN {idt(d.pan2)}"], ["Loan account", idt(d.acc)]], "ll", 27, d.hdr, "all", pad=13) + 22
    y = p.nums(120, y, W - 240, mix("loan_sanction", d, 4, 2, 2), 27, 1.5); p.sign(120, y + 5, nm(d.p3), "Credit Head", "l"); p.sign(W - 120, y + 5, nm(d.p1), "Accepted by borrower"); p.spec(W / 2, y + 215)
def lsB(p, d):
    y = p.spec(W - 100, 70, 22, "r"); y = p.t(100, 80, "Instalment chart", 52, "b", fill=d.col); y = p.t(100, y, f"{nm(d.bank)}, loan account {idt(d.acc)}", 27) + 15; lo = d.r.randint(12, 480) * 25000; n = 12; tw = (W - 200 - 40) // 3
    for i, (k, v) in enumerate((("Borrower", nm(d.p1)), ("Loan amount (Rs.)", amt(lo, False)), ("Released on", d.d1))): x = 100 + i * (tw + 20); p.d.rectangle((x, y, x + tw, y + 120), fill=d.tint); p.t(x + 18, y + 14, k, 22); p.t(x + 18, y + 56, v, 32, "b", maxw=tw - 36)
    y += 145; ra = d.r.uniform(.085, .14) / 12; em = lo * ra / (1 - (1 + ra) ** -60); bal = lo; R = [["No.", "Due on", "Instalment", "Interest", "Principal", "Balance"]]; dd = d.r.randint(1, 28)
    for i in range(n): it = bal * ra; bal -= em - it; mm = (d.m + i) % 12; R.append([i + 1, f"[[date|{dd:02d}-{MON[mm][:3]}-{d.y + (d.m + i) // 12}]]", amt(em), amt(it), amt(em - it), amt(bal)])
    y = p.table(100, y, [90, 260, 270, 260, 270, 304], R, "clrrrr", 26, d.hdr, d.grid, pad=11) + 28
    for s in mix("loan_sanction", d, 4, 2, 2): y = p.para(100, y, W - 200, s, 28, lead=1.5)
    y = p.t(100, y + 8, f"Questions? Write to {nm(d.p2)} and quote {idt(d.no)}.", 28); p.sign(W - 110, y + 5, nm(d.p3), "Loans section")
# ===== completion
def ccA(p, d):
    for k, w in ((50, 10), (75, 3), (90, 2)): p.rect(k, k, W - k, H - k, d.col, w)
    y = p.t(W / 2, 170, nm(d.co), 44, "b", "c"); y = p.t(W / 2, y, d.addr, 25, "r", "c"); y = p.t(W / 2, y + 50, "Certificate of Completed Work", 56, "b", "c", d.col) + 15; p.line(500, y, W - 500, y, d.col, 4); y = p.t(W / 2, y + 25, f"No. {idt(d.no)}", 28, "r", "c") + 25; v = d.v(9e5, 6.8e7)
    y = p.para(190, y, W - 380, f"This is to certify that {nm(d.co2)}, PAN {idt(d.pan2)}, has carried out the {d.r.choice(['drainage and road', 'boundary wall', 'warehouse roof', 'electrical fitting', 'water tank'])} work at {d.town2} given under order {idt(d.no2)}.", 32, lead=1.7, al="c")
    y = p.para(190, y, W - 380, f"The work began on {d.date(d.y - 1)} and was over by {d.d1}. The final bill came to Rs. {amt(round(v), False)}/- (Rupees {words(d, round(v))} only).", 32, lead=1.7, al="c")
    for s in mix("completion_certificate", d, 3, 2, 1): y = p.para(190, y, W - 380, s, 31, lead=1.6, al="c", gap=.3)
    y = p.spec(W / 2, y + 15); p.t(190, y + 70, f"Issued on {d.d2}", 28); p.t(190, y + 115, f"Place: {d.town}", 28); p.sign(W - 190, y + 25, nm(d.p1), "Executive Engineer")
def ccB(p, d):
    y = p.t(110, 90, "MEMORANDUM", 26, "b", fill=(110, 110, 110)); y = p.t(110, y, "Final measurement and handing over", 42, "b"); p.line(110, y + 8, W - 110, y + 8, w=3); y += 28; T = 0
    for k, v in (("Agency", nm(d.co2)), ("Client", nm(d.co)), ("Agreement no.", idt(d.no)), ("Agency GSTIN", idt(d.gst2)), ("Start of work", d.date(d.y - 1)), ("End of work", d.d1), ("Site in charge", nm(d.p1))): y = p.kv(110, y, k, v, 480, 29) + 3
    R = [["Item of work", "Qty", "Unit", "Rate", "Amount"]]
    for k, u, a, b in d.r.sample([("Excavation in soil", "cum", 120, 380), ("Brick work", "cum", 4200, 6900), ("Cement plaster", "sqm", 180, 420), ("Steel bars", "kg", 58, 92), ("Floor tiles", "sqm", 640, 1450), ("Wall paint", "sqm", 45, 130), ("Pipe line", "m", 210, 880), ("Wiring point", "no", 450, 1200)], 6): q = d.r.randint(20, 900); r_ = d.v(a, b); T += q * r_; R.append([k, q, u, amt(r_), amt(q * r_)])
    y = p.table(110, y + 15, [520, 150, 130, 270, 364], R + [["Value of work done", "", "", "", amt(T)]], "lrcrr", 27, d.hdr, d.grid, pad=12, bold_last=True) + 20; ret = T * .05; y = p.dots(110, W - 120, y, "Less retention money", amt(ret), 28); y = p.dots(110, W - 120, y, "Payable to agency", amt(T - ret), 28); y = p.t(110, y + 18, "Remarks of the engineer", 31, "b")
    y = p.nums(110, y, W - 220, mix("completion_certificate", d, 4, 2, 2), 28, 1.5, lambda i: f"{'ABCDEFGHI'[i]})"); p.sign(120, y, nm(d.p1), f"Site in charge", "l"); y = p.sign(W - 120, y, nm(d.p2), "Checked by"); p.spec(W / 2, y + 10)
# ===== pay
def pcA(p, d):
    p.d.rectangle((120, 90, 230, 200), fill=d.col); p.t(260, 95, nm(d.co), 40, "b"); p.t(260, 155, d.addr, 25); p.line(120, 225, W - 120, 225, w=2); y = p.t(120, 250, f"{idt(d.no)}", 27); p.t(W - 120, 250, f"{d.d1}", 27, "r", "r"); y = p.t(W / 2, y + 45, "To whom it may concern", 38, "b", "c") + 20; b = d.v(14000, 98000); L_ = [("Basic pay", b), ("House rent", b * .4), ("Dearness", b * .22), ("Conveyance", d.v(900, 4200)), ("Fund", b * .12), ("Tax", b * .07)]; net = sum(v for _, v in L_[:4]) - sum(v for _, v in L_[4:])
    y = p.para(120, y, W - 240, f"We certify that {nm(d.p1)}, employee number {idt(str(d.r.randint(10000, 999999)))}, PAN {idt(d.pan)}, has worked with us since {d.date(d.y - d.r.randint(2, 9))} as {d.r.choice(['Plant Supervisor', 'Store Keeper', 'Design Engineer', 'Senior Accountant', 'Quality Inspector'])} at our {d.town} office. The pay for the last three months was as follows.", 30, lead=1.6); mm = d.r.randint(0, 9); R = [["Particulars"] + [f"{MON[mm + k]}" for k in range(3)]]
    for k, v in L_: R.append([k] + [amt(v * f) for f in (1, 1, 1.03)])
    y = p.table(120, y + 5, [480, 311, 311, 312], R + [["Net pay"] + [amt(net * f) for f in (1, 1, 1.03)]], "lrrr", 28, d.hdr, d.grid, pad=13, bold_last=True) + 25; y = p.para(120, y, W - 240, f"The net pay works out to Rs. {amt(round(net), False)}/- (Rupees {words(d, net)} only) and goes to account {idt(d.acc)} at {nm(d.bank)}.", 29, lead=1.55)
    for s in mix("pay_certificate", d, 3, 2, 2): y = p.para(120, y, W - 240, s, 29, lead=1.5, gap=.3)
    p.sign(W - 130, y + 10, nm(d.p2), "Human Resources"); p.spec(130, y + 90, al="l")
def pcB(p, d):
    y = p.t(W / 2, 80, "FULL AND FINAL SETTLEMENT", 42, "b", "c"); y = p.t(W / 2, y, nm(d.co), 30, "r", "c"); y = p.spec(W / 2, y, 22) + 20; b = d.v(18000, 120000); w = W - 200
    for (a, c), (e, f) in zip((("Name", nm(d.p1)), ("Staff code", idt(str(d.r.randint(10000, 999999)))), ("PAN", idt(d.pan))), (("Joined on", d.date(d.y - 4)), ("Last day", d.d1), ("Paid on", d.d2))): p.rect(100, y, 100 + w, y + 56, w=1); p.kv(115, y + 8, a, c, 330, 27); p.kv(970, y + 8, e, f, 1170, 27); y += 56
    y += 30; A = [("Salary for days worked", b * .7), ("Leave encashment", b * .45), ("Gratuity", b * 2.1), ("Bonus", b * .3), ("Notice pay", b * .9)]; B = [("Provident fund", b * .08), ("Income tax", b * .11), ("Loan balance", b * .25), ("Canteen dues", d.v(200, 1900)), ("Assets not returned", d.v(500, 6000))]; sa, sb = (sum(v for _, v in z) for z in (A, B)); hw = (w - 20) // 2
    p.table(100, y, [hw - 260, 260], [["Payable", "Rs."]] + [[k, amt(v)] for k, v in A] + [["Total", amt(sa)]], "lr", 27, d.hdr, "all", pad=13, bold_last=True); y = p.table(120 + hw, y, [hw - 260, 260], [["Recoverable", "Rs."]] + [[k, amt(v)] for k, v in B] + [["Total", amt(sb)]], "lr", 27, d.hdr, "all", pad=13, bold_last=True) + 30
    p.rect(100, y, 100 + w, y + 90, d.col, 5); ln = p.newline(); p.t(130, y + 24, "Net settlement amount", 32, "b", line=ln); p.t(70 + w, y + 24, f"Rs. {amt(sa - sb)}", 34, "b", "r", line=ln); y += 115; y = p.para(100, y, w, f"Rupees {words(d, sa - sb)} only, by transfer {idt(d.no)} dated {d.d3}.", 28)
    y = p.nums(100, y + 8, w, mix("pay_certificate", d, 4, 2, 2), 28, 1.5); y = p.para(100, y + 8, w, f"I, {nm(d.p1)}, have received the amount and have no other demand.", 28, "i"); p.sign(110, y + 5, nm(d.p1), "Employee", "l"); p.sign(W - 110, y + 5, nm(d.p3), "Payroll")
# ===== shared
TITLE = {"purchase_order": "Buying Terms at a Glance", "leave_licence": "House Rules and Rent Facts", "insurance_schedule": "Know Your Cover", "fee_receipt": "Parents' Fee Handbook Page", "lorry_receipt": "Carriage Terms Sheet", "tax_challan": "Tax File Summary", "loan_sanction": "Loan Fact Sheet", "completion_certificate": "Project Closing Note", "pay_certificate": "Staff Pay Facts"}
FILL = ["Headings are for ease of reading and carry no legal weight.", "Write to us in ink and keep one copy.", "Office hours are ten to five on working days.", "Replies are sent by ordinary post.", "Old forms will be taken till stocks last.", "Bring one photo and one address proof.", "Paise are rounded to the nearest rupee in words.", "Please count the pages before you sign."]
def two(p, d, ty):
    M, U, X = pool(ty, d); F = d.r.sample(FILL, 6); mid = d.r.random() < .5; p.t(W / 2, 80, TITLE[ty], 48, "b", "c", d.col); y = p.t(W / 2, 150, f"{nm(d.co)}, {d.town}", 28, "r", "c"); y = p.t(W / 2, y, f"File {idt(d.no)}, printed on {d.d1}", 26, "i", "c") + 12; p.line(90, y, W - 90, y, d.col, 3); y += 30; g = 70; cw = (W - 180 - g) // 2; v = d.v(6e4, 8e6); top = y
    A = [("People", [f"{nm(d.p1)} is the main contact. In absence, call {nm(d.p2)}.", M[0], F[0]]), ("Money", [f"A sum of Rs. {amt(round(v), False)}/- is due on {d.d2} and Rs. {amt(round(v * .35), False)}/- on {d.d3}.", U[0], M[1]]), ("Address", [f"{d.addr}.", F[1], F[2]])]
    B = [("Numbers", [f"PAN {idt(d.pan)}.", f"GSTIN {idt(d.gst)}.", f"Bank account {idt(d.acc)} at {nm(d.bank)}.", X[0]]), ("Conditions", [M[2], U[1], M[3], F[3]]), ("More", [X[1], M[4], F[4], U[2]])]; end = 0
    for x, S in ((90, A), (90 + cw + g, B)):
        yy = y
        for h, q in S:
            yy = p.t(x, yy, h.upper() if mid else h, 32, "b", fill=d.col) + 4
            for s in q: yy = p.para(x, yy, cw, s, 28, lead=1.48, gap=.45)
            yy += 26
        end = max(end, yy)
    p.line(90 + cw + g // 2, top, 90 + cw + g // 2, end, (150, 150, 150), 2); p.spec(W / 2, end + 30); p.sign(W - 100, end + 70, nm(d.p3), "Records officer")
COLS = {"purchase_order": ("Ordered", "Order", "Supplier", "Goods", "Tax"), "leave_licence": ("Paid on", "Slip", "Tenant", "Rent", "Light"), "insurance_schedule": ("Start", "Policy", "Insured", "Premium", "Tax"), "fee_receipt": ("Paid on", "Receipt", "Pupil", "Fee", "Bus"), "lorry_receipt": ("Booked", "Note", "Party", "Freight", "Toll"), "tax_challan": ("Paid on", "Challan", "Payer", "Tax", "Interest"), "loan_sanction": ("Date", "Loan", "Borrower", "Principal", "Interest"), "completion_certificate": ("Billed", "Bill", "Agency", "Work", "Extra"), "pay_certificate": ("Paid on", "Code", "Employee", "Basic", "Allowance")}
def dens(p, d, ty):
    M, U, X = pool(ty, d); c = COLS[ty]; p.t(70, 60, f"{nm(d.co)}", 34, "b"); p.t(W - 70, 64, f"Register {idt(d.no)}", 26, "r", "r"); y = p.t(70, 112, f"{TITLE[ty]}: entries up to {d.d4}", 27); p.spec(W - 70, 112, 22, "r"); n = d.r.choice([34, 36, 40]); sz = 23 if n == 40 else 24; R = [["#", c[0], c[1], c[2], "Town", c[3], c[4], "Total"]]; S = [0, 0]
    for i in range(n): a = d.v(1200, 480000); b = d.v(90, a * .2 + 100); S[0] += a; S[1] += b; R.append([i + 1, f"[[date|{d.r.randint(1, 28):02d}-{d.r.randint(1, 12):02d}-{d.y}]]", idt(f"{d.r.randint(100000, 999999)}"), nm(f"{d.r.choice(FN)} {d.r.choice(LN)}"), d.r.choice(TOWN), amt(a), amt(b), amt(a + b)])
    y = p.table(70, y + 12, [60, 175, 135, 350, 180, 205, 185, 224], R + [["", "", "", "Column totals", "", amt(S[0]), amt(S[1]), amt(sum(S))]], "rllllrrr", sz, d.hdr, d.r.choice(["all", "h", "none"]), pad=5, bold_last=True, lead=1.4) + 18
    for s in (M[0], U[0], X[0], M[1]): y = p.para(70, y, W - 140, s, 25, lead=1.4, gap=.25)
    p.t(70, y + 6, f"Kept by {nm(d.p1)}, checked by {nm(d.p2)}.", 25)

L = {"purchase_order": [poA, poB], "leave_licence": [rlA, rlB], "insurance_schedule": [inA, inB], "fee_receipt": [feA, feB], "lorry_receipt": [lrA, lrB], "tax_challan": [txA, txB], "loan_sanction": [lsA, lsB], "completion_certificate": [ccA, ccB], "pay_certificate": [pcA, pcB]}
FONTS = "arial times georgia verdana calibri cambria tahoma trebuc segoe pala malgun ebrima sylfaen leela frank taile gadugi semi cand const corb micro comic".split()
def draw(ty, tpl, seed, opts):
    r = random.Random(seed); p = P3(seed ^ 40507, r.choice(FONTS[:-1] if tpl == 4 else FONTS)); p.force_dark = "dark" in opts; d = D(r)
    if p.force_dark: d.hdr = "dark"
    if tpl <= 2: L[ty][tpl - 1](p, d)
    else: (two if tpl == 3 else dens)(p, d, ty)
    p.over = max(w["box"][3] for w in p.words) > H - 35 or max(w["box"][2] for w in p.words) > W - 35
    return p, d
