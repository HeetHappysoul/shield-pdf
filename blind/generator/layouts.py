"""Fictional data, wording pools and 18 main layouts + two generic special ones (4 = two-column, 5 = dense table)."""

import random
from page import Page, W, H

MON = "January February March April May June July August September October November December".split()
CO1 = "Zarvani Quellora Bhavrik Nilvera Ostrani Pravanta Tiraksh Ujvalex Virokta Yashorin Kelvaro Dhruvista Manthora Sarvika Revanto Orlindra".split()
CO2 = [
    "Textiles",
    "Agro Foods",
    "Infra Projects",
    "Polymers",
    "Logistics",
    "Engineering Works",
    "Pump Industries",
    "Ceramics",
    "Packaging",
    "Electricals",
    "Spice Mills",
    "Tool Room",
]
CO3 = ["Private Limited", "Pvt Ltd", "LLP", "Limited", "and Sons", "Enterprises"]
FN = "Harshil Meenal Devang Tarini Omkar Ritvika Bhargav Snehal Nirav Kalindi Jatin Pallavi Vihaan Urmila Chirag Madhavi Rajat Ishani Paresh Lavanya".split()
LN = "Solvankar Patrawal Mehrotia Vaghelkar Deshwani Trivenkar Joshipal Kothariya Bhavnagri Raothan Nairvel Iyenkar Chauhanel Sutarwala Gokhanis Thakrani".split()
BK = [
    "Zinnia Grameen Bank",
    "Quillon Merchant Bank",
    "Navsagar Peoples Bank",
    "Ostara Urban Bank",
    "Bluefern Commercial Bank",
    "Trimurli Trade Bank",
]
TOWN = "Navagiri Sonpura Kelvanagar Dharmol Haldipura Vesuvan Tambolipur Rupangarh Mahuldi Channarvel".split()
ST = [
    "Station Road",
    "Ring Road",
    "Market Yard Lane",
    "Old Mill Compound",
    "Industrial Estate Phase 2",
    "Temple Street",
    "Canal Road",
]
AL = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def commas(n):
    s = str(int(n))
    h, t = s[:-3], s[-3:]
    while len(h) > 2:
        t = h[-2:] + "," + t
        h = h[:-2]
    return (h + "," if h else "") + t


def rs(v, dec=True):
    return commas(int(v)) + (f".{round(v * 100) % 100:02d}" if dec else "")


ONES = "Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen".split()
TENS = "_ _ Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def w2(n):
    return ONES[n] if n < 20 else TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else "")


def words(n):
    out = []
    for v, u in (
        (10**7, "[[unit|Crore]]"),
        (10**5, "[[unit|Lakh]]"),
        (1000, "Thousand"),
        (100, "Hundred"),
    ):
        if n >= v:
            out.append(w2(n // v) + " " + u)
            n %= v
    if n:
        out.append(w2(n))
    return " ".join(out)


def amt(v, dec=True):
    return f"[[amt|{rs(v, dec) if v >= 1000 else (f'{v:.2f}' if dec else int(v))}]]"


def big(v, u=None):
    u = u or ("crore" if v >= 1e7 else "lakh")
    return f"[[amt|{v / (1e7 if u.lower().startswith('crore') else 1e5):.2f}]] [[unit|{u}]]"


def nm(s):
    return f"[[name|{s}]]"


def idt(s):
    return f"[[id|{s}]]"


def mean(a, b):
    return f"[[mean|{a}|{b}]]"


class D:
    def __init__(d, r):
        d.r = r
        p = r.sample
        c1, c2 = p(CO1, 2)
        d.co = f"{c1} {r.choice(CO2)} {r.choice(CO3)}"
        d.co2 = f"{c2} {r.choice(CO2)} {r.choice(CO3)}"
        d.people = [f"{a} {b}" for a, b in zip(p(FN, 5), p(LN, 5))]
        d.p1, d.p2, d.p3 = d.people[:3]
        d.bank = r.choice(BK)
        d.town, d.town2 = p(TOWN, 2)
        d.addr = (
            f"{r.randint(2, 98)}, {r.choice(ST)}, {d.town} - 0{r.randint(10000, 99999)}"
        )
        d.addr2 = f"{r.randint(2, 98)}, {r.choice(ST)}, {d.town2} - 0{r.randint(10000, 99999)}"
        d.pan, d.pan2 = d.mkpan(), d.mkpan()
        d.gst = f"{r.choice([24, 27, 29, 33])}{d.pan}{r.randint(1, 9)}Z{r.choice('23456789')}"
        d.gst2 = f"{r.choice([24, 27, 29, 33])}{d.pan2}{r.randint(1, 9)}Z{r.choice('23456789')}"
        d.acc = "9" + "".join(
            r.choice("0123456789") for _ in range(r.choice([10, 11, 13]))
        )
        d.ifsc = f"ZZX{r.choice(AL)}0{r.randint(100000, 999999)}"
        d.y = r.choice([2023, 2024, 2025, 2026])
        d.style = r.choice("sswwd")
        d.d1, d.d2, d.d3 = d.date(), d.date(), d.date()
        d.ref = f"{r.choice(['ZX', 'QR', 'KV', 'TN'])}/{r.randint(100, 999)}/{d.y}"
        d.inv = f"{r.choice(['INV', 'ZB', 'SL', 'TX'])}-{r.randint(1000, 99999)}"
        b = r.choice(
            [r.uniform(2e6, 9e6), r.uniform(1.2e7, 9e7), r.uniform(1.2e7, 2.5e8)]
        )
        d.turn = [b * r.uniform(0.6, 1.5) for _ in range(5)]

    def mkpan(d):
        r = d.r
        return (
            "".join(r.choice(AL) for _ in range(3))
            + "X"
            + r.choice(AL)
            + str(r.randint(1000, 9999))
            + r.choice(AL)
        )

    def date(d, y=None, tag=True):
        r = d.r
        dd, m, y = r.randint(1, 28), r.randint(1, 12), y or d.y
        s = {
            "s": f"{dd:02d}/{m:02d}/{y}",
            "w": f"{dd} {MON[m - 1]} {y}",
            "d": f"{dd:02d}-{m:02d}-{y}",
        }[d.style]
        return f"[[date|{s}]]" if tag else s

    def fy(d, k=0, tag=True):
        y = d.y - 1 - k
        s = f"{y}-{(y + 1) % 100:02d}"
        return f"[[date|{s}]]" if tag else s

    def money(d, lo, hi):
        return round(d.r.uniform(lo, hi), 2)


def pool(ty, d):
    r = d.r
    m = d.money
    mean = lambda a, b: f"[[mean|{b}|{a}]]" if r.random() < 0.4 else f"[[mean|{a}|{b}]]"
    M = {
        "turnover_certificate": [
            f"The figures given above {mean('have not been audited', 'have been audited')} by us.",
            f"The concern {mean('does not satisfy', 'satisfies')} the minimum turnover condition of the tender.",
            f"The concern {mean('incurred a loss', 'earned a profit')} in the last completed year.",
            f"Our report on the accounts is {mean('qualified', 'unqualified')} for the year under review.",
            f"Export sales are {mean('excluded from', 'included in')} the turnover stated here.",
            f"Tax audit for the last year is {mean('still pending', 'fully completed')} as per records shown to us.",
        ],
        "gst_certificate": [
            f"The holder is {mean('not eligible', 'eligible')} to claim input tax credit on capital goods.",
            f"Registration status on the date of issue: {mean('Suspended', 'Active')}",
            f"Monthly returns for the last quarter are {mean('not filed', 'filed')} by the taxpayer.",
            f"The taxpayer has {mean('opted out of', 'opted into')} the composition scheme.",
            f"Physical verification of the premises was {mean('unsuccessful', 'successful')} on the last visit.",
            f"The refund claim for the period stands {mean('rejected', 'sanctioned')} by the officer.",
        ],
        "bank_letter": [
            f"The loan account of the customer is {mean('overdue', 'regular')} as on date.",
            f"The renewal request {mean('has been declined', 'has been approved')} by the branch committee.",
            f"This letter {mean('cannot be treated', 'can be treated')} as a guarantee by the bank.",
            f"The property papers are {mean('not in order', 'in order')} as per our panel advocate.",
            f"The facility is {mean('unsecured', 'secured')} and carries a floating rate.",
            f"Conduct of the account over the past year was {mean('unsatisfactory', 'satisfactory')} in our view.",
        ],
        "bank_statement": [
            f"Account status: {mean('Dormant', 'Operative')}",
            f"Overdraft facility is {mean('not available', 'available')} on this account.",
            f"KYC documents of the holder are {mean('not updated', 'updated')} in our records.",
            f"Nomination is {mean('not registered', 'registered')} for this account.",
            f"One cheque was {mean('returned unpaid', 'cleared and paid')} during the period.",
            f"A lien is {mean('marked', 'not marked')} on the closing balance.",
        ],
        "invoice": [
            f"Payment status: {mean('UNPAID', 'PAID')}",
            f"Goods once sold {mean('can be', 'cannot be')} returned within seven days.",
            f"Transit insurance is {mean('excluded from', 'included in')} the above price.",
            f"Tax under reverse charge is {mean('applicable', 'not applicable')} on this supply.",
            f"The material was {mean('rejected', 'accepted')} at the buyer's gate inspection.",
            f"Early payment discount is {mean('not allowed', 'allowed')} on this bill.",
        ],
        "salary_slip": [
            f"Employment status: {mean('On probation', 'Confirmed')}",
            f"Annual bonus is {mean('not payable', 'payable')} for the current year.",
            f"Leave encashment request is {mean('rejected', 'approved')} by the HR desk.",
            f"The employee is {mean('ineligible', 'eligible')} for the group medical cover.",
            f"Recovery of the staff loan is {mean('still pending', 'fully closed')} this month.",
            f"The employee is {mean('serving', 'not serving')} a notice period.",
        ],
    }[ty]
    a, b, c = m(3e5, 9.5e6), m(2e5, 4e7), m(1.5e5, 9e6)
    U = {
        "turnover_certificate": [
            f"Average annual turnover of the last three years works out to Rs. {big(sum(d.turn[:3]) / 3)} only.",
            f"Net worth of the concern as on {d.date()} was Rs. {big(b)} as per its balance sheet.",
            f"Contract receipts included above amount to Rs. {big(a)} in total.",
        ],
        "gst_certificate": [
            f"Aggregate turnover declared for {d.fy()} is Rs. {big(b)} as per the last annual return.",
            f"Security deposit of Rs. {big(a)} was furnished on {d.date()} by the applicant.",
            f"Estimated supplies for the next twelve months: Rs. {big(b * 1.2)}",
        ],
        "bank_letter": [
            f"The customer enjoys a cash credit limit of Rs. {big(a)} with our branch.",
            f"The sanctioned term loan of Rs. {big(b)} is repayable in {r.randint(24, 84)} monthly instalments.",
            f"The average balance kept during {d.fy()} was Rs. {big(c)} approximately.",
        ],
        "bank_statement": [
            f"Total credits in the period were Rs. {big(a)} across all channels.",
            f"The daily transfer limit is Rs. {big(m(2e5, 2e6))} for this account.",
            f"Fixed deposits linked to this account: Rs. {big(c)}",
        ],
        "invoice": [
            f"Credit limit available to the buyer is Rs. {big(a)} as on date.",
            f"Order value under the rate contract is Rs. {big(b)} for the full year.",
            f"Outstanding from earlier bills: Rs. {big(c)}",
        ],
        "salary_slip": [
            f"Annual cost to company is Rs. {big(m(4e5, 3.2e6), 'lakh')} for this grade.",
            f"Group term insurance cover of Rs. {big(m(1e6, 2e7))} is in force.",
            f"Gratuity accrued so far is Rs. {big(m(1.2e5, 9e5))} as per books.",
        ],
    }[ty]
    r.shuffle(M)
    r.shuffle(U)
    return M, U


def sign(p, x, y, who, role, al="r", scrib=True):
    if scrib:
        p.scribble(x - 250 if al == "r" else x + 20, y + 30, 220, 60)
    y = p.t(x, y + 75, who, 28, "b", al)
    return p.t(x, y, role, 25, "r", al)


# ============ turnover certificate
def turn1(p, d):
    r = d.r
    M, U = pool("turnover_certificate", d)
    p.t(W / 2, 100, nm(f"{d.p1} and Associates"), 46, "b", "c", (25, 45, 100))
    p.t(W / 2, 165, "Accountants and Tax Advisers", 27, "i", "c")
    p.t(W / 2, 205, d.addr2, 25, "r", "c")
    p.line(130, 255, W - 130, 255, (25, 45, 100), 5)
    y = p.spec(W / 2, 275)
    p.t(140, y + 15, f"Ref. No. {idt(d.ref)}", 27)
    p.t(W - 140, y + 15, f"Dated {d.d1}", 27, al="r")
    y = p.t(W / 2, y + 90, "CERTIFICATE OF ANNUAL TURNOVER", 38, "b", "c")
    p.line(W / 2 - 360, y - 6, W / 2 + 360, y - 6)
    y = p.slot(140, y + 25, W - 280)
    y = p.para(
        140,
        y + 10,
        W - 280,
        f"We have examined the books of account of M/s {nm(d.co)}, having its office at {d.addr} and holding PAN {idt(d.pan)}. On the basis of the records produced before us, we certify the turnover for the years shown below.",
        29,
        indent=70,
    )
    rows = [
        ["Sr.", "Financial Year", "Gross Turnover (Rs.)", "Taxable Turnover (Rs.)"]
    ] + [
        [str(i + 1), d.fy(i), amt(round(t), False), amt(round(t * 0.93), False)]
        for i, t in enumerate(d.turn[:4])
    ]
    y = p.table(160, y + 15, [110, 330, 445, 445], rows, "ccrr", 28) + 45
    for s in [U[0], M[0], U[1]]:
        y = p.para(140, y, W - 280, s, 29)
    y = p.para(
        140,
        y,
        W - 280,
        f"Issued at the request of the concern for submission to {d.bank}, {d.town} branch.",
        29,
    )
    p.t(140, y + 110, f"Place: {d.town2}", 27)
    sign(
        p,
        W - 150,
        y + 60,
        nm(d.p1),
        "Proprietor, M. No. 0" + str(r.randint(10000, 99999)),
    )


def turn2(p, d):
    M, U = pool("turnover_certificate", d)
    x0 = 110
    p.rect(80, 80, W - 80, H - 300, w=4)
    p.d.rectangle((84, 84, W - 84, 190), fill=(233, 236, 232))
    p.t(W / 2, 108, "STATEMENT OF TURNOVER FOR TENDER PURPOSE", 38, "b", "c")
    y = p.slot(110, 215, W - 220)
    f = [
        ("Name of the concern", nm(d.co)),
        ("Registered address", d.addr),
        ("PAN", idt(d.pan)),
        ("GSTIN", idt(d.gst)),
        ("Certificate number", idt(d.ref)),
        ("Date of certificate", d.d1),
        ("Name of authorised partner", nm(d.p2)),
    ]
    y = p.table(
        x0,
        y,
        [60, 460, 914],
        [[str(i + 1), a, b] for i, (a, b) in enumerate(f)],
        "cll",
        27,
        "none",
    )
    y = p.t(x0, y + 45, "Turnover during the last five years", 30, "b")
    p.t(W - x0, y - 42, f"(Amounts Rs. in [[unit|lakh]])", 26, "i", "r")
    rows = [["Year ended", "Sales of goods", "Services", "Total"]]
    for i, t in enumerate(d.turn):
        v = t / 1e5
        rows.append(
            [
                f"[[date|31 March {d.y - i}]]",
                f"[[amt|{v * 0.8:.2f}]]",
                f"[[amt|{v * 0.2:.2f}]]",
                f"[[amt|{v:.2f}]]",
            ]
        )
    y = p.table(x0, y + 5, [434, 340, 320, 340], rows, "lrrr", 27, "grey") + 35
    for i, s in enumerate([M[0], U[0], M[1]]):
        y = p.para(x0, y, W - 2 * x0, f"({'abc'[i]}) {s}", 27)
    p.t(x0, H - 470, "Signature of partner", 25)
    p.scribble(x0 + 20, H - 540, 250, 60)
    p.t(W - x0, H - 470, f"Verified by {nm(d.p3)}", 26, al="r")
    p.spec(W / 2, H - 270)


def turn3(p, d):
    M, U = pool("turnover_certificate", d)
    p.d.rectangle((0, 0, 60, H), fill=(120, 60, 40))
    x = 170
    w = W - x - 150
    p.spec(W - 150, 70, al="r")
    y = p.t(x, 130, nm(d.co), 44, "b", fill=(120, 60, 40))
    y = p.t(x, y, d.addr, 25)
    y = p.t(x, y, f"GSTIN {idt(d.gst)}   Email accounts@example.com", 25)
    y = p.t(x, y + 60, d.d1, 28)
    y = p.t(x, y + 40, "TO WHOMSOEVER IT MAY CONCERN", 33, "b")
    y = p.slot(x, y + 10, w)
    y = p.para(
        x,
        y + 20,
        w,
        f"This is to state that {nm(d.co)} is engaged in trading and job work since {d.date(d.y - r_(d, 6, 18))}. Its yearly turnover, taken from the accounts signed by {nm(d.p1)}, was as follows:",
        30,
        lead=1.6,
    )
    for i, t in enumerate(d.turn[:3]):
        p.d.ellipse((x + 20, y + 14, x + 32, y + 26), fill=(120, 60, 40))
        y = p.t(x + 60, y, f"Financial year {d.fy(i)}: Rs. {big(t)}", 30) + 14
    n = int(round(d.turn[0], -3))
    y = p.para(
        x,
        y + 20,
        w,
        f"Turnover of the latest year in words: Rupees {words(n)} only.",
        30,
        "i",
        lead=1.6,
    )
    for s in [M[0] + " " + M[1], U[1]]:
        y = p.para(x, y, w, s, 30, lead=1.6)
    y = p.t(x, y + 50, "Yours faithfully,", 29)
    sign(p, x, y + 20, nm(d.p2), "Finance Manager", "l")


def r_(d, a, b):
    return d.r.randint(a, b)


# ============ GST certificate
def gst1(p, d):
    M, U = pool("gst_certificate", d)
    y = p.t(W / 2, 90, "Specimen Tax Registration Office", 30, "r", "c")
    y = p.t(W / 2, y + 5, "REGISTRATION CERTIFICATE", 42, "b", "c")
    y = p.spec(W / 2, y)
    y = p.t(W / 2, y + 20, f"Registration Number : {idt(d.gst)}", 34, "b", "c")
    y = p.slot(120, y + 5, W - 240)
    f = [
        ("Legal name", nm(d.co)),
        ("Trade name, if any", nm(d.co.split()[0] + " Traders")),
        ("Constitution of business", "Partnership firm"),
        ("Address of principal place of business", d.addr),
        ("Date of liability", d.d2),
        ("Period of validity", f"From {d.d1} to Not applicable"),
        ("Type of registration", "Regular"),
        ("Permanent account number", idt(d.pan)),
        ("Particulars of approving officer", nm(d.p1)),
        ("Date of issue of certificate", d.d3),
    ]
    y = (
        p.table(
            120,
            y + 15,
            [80, 560, 774],
            [[f"{i + 1}.", a, b] for i, (a, b) in enumerate(f)],
            "cll",
            28,
            "none",
            pad=16,
        )
        + 40
    )
    y = p.t(120, y, "Annexure A - Remarks of the office", 29, "b") + 10
    for i, s in enumerate([M[0], U[0], M[1], U[1]]):
        y = p.para(120, y, W - 240, f"{i + 1}. {s}", 27)
    sign(p, W - 130, y + 30, nm(d.p1), "Superintendent (specimen)")


def gst2(p, d):
    M, U = pool("gst_certificate", d)
    g = (40, 95, 70)
    p.rect(70, 70, W - 70, H - 70, g, 8)
    p.rect(92, 92, W - 92, H - 92, g, 2)
    y = p.t(W / 2, 170, "Certificate of Registration", 60, "b", "c", g)
    y = p.t(W / 2, y, "Goods and Services Tax (sample format)", 29, "i", "c")
    y = p.slot(180, y + 15, W - 360)
    y = p.para(
        190,
        y + 60,
        W - 380,
        f"This is to certify that {nm(d.co)}, carrying on business at {d.addr}, has been registered with effect from {d.d1} under registration number",
        32,
        lead=1.7,
        al="c",
    )
    y = p.t(W / 2, y + 10, idt(d.gst), 46, "b", "c")
    y = p.para(
        190,
        y + 30,
        W - 380,
        f"The registration was approved on {d.d2} by {nm(d.p2)} on the basis of application number {idt('AP' + str(r_(d, 1000000, 9999999)))}.",
        32,
        lead=1.7,
        al="c",
    )
    for s in [U[0], M[0], M[1]]:
        y = p.para(190, y, W - 380, s, 30, lead=1.6, al="c")
    y = max(y + 90, 1700)
    p.t(200, y, "Authorised signatory", 26)
    p.t(200, y + 45, nm(d.p2), 29, "b")
    p.scribble(210, y - 50, 260, 60)
    p.t(W - 200, y, "Place and date", 26, al="r")
    p.t(W - 200, y + 45, f"{d.town}, {d.d2}", 28, al="r")
    p.spec(W / 2, H - 190)


def gst3(p, d):
    M, U = pool("gst_certificate", d)
    p.d.rectangle((0, 0, W, 150), fill=(225, 230, 240))
    p.t(90, 45, "Taxpayer Registration Details", 42, "b", fill=(30, 50, 110))
    p.t(W - 90, 58, f"Printed on {d.d3}", 26, al="r")
    p.spec(90, 172, al="l")
    y = p.slot(90, 220, W - 180) + 10

    def card(x, y, w, title, items):
        p.rect(x, y, x + w, y + 330, (150, 160, 185), 3)
        p.t(x + 22, y + 16, title, 28, "b", fill=(30, 50, 110))
        yy = y + 72
        for k, v in items:
            p.t(x + 22, yy, k, 23, fill=(90, 90, 95))
            p.t(x + 22, yy + 30, v, 27, "b", maxw=w - 44)
            yy += 82

    w = (W - 220) // 2
    card(
        90,
        y,
        w,
        "Business",
        [
            ("Legal name", nm(d.co)),
            ("Trade name", nm(d.co.split()[0] + " Stores")),
            ("PAN", idt(d.pan)),
        ],
    )
    card(
        130 + w,
        y,
        w,
        "Registration",
        [
            ("GSTIN", idt(d.gst)),
            ("Effective date", d.d1),
            ("Reference number", idt("ARN" + str(r_(d, 10**8, 10**9)))),
        ],
    )
    y += 370
    card(
        90,
        y,
        w,
        "Contact",
        [
            ("Authorised person", nm(d.p1)),
            ("Address", d.addr),
            ("Email", "tax@example.com"),
        ],
    )
    card(
        130 + w,
        y,
        w,
        "Bank details",
        [("Bank", nm(d.bank)), ("Account number", idt(d.acc)), ("IFSC", idt(d.ifsc))],
    )
    y = p.t(90, y + 380, "Return filing summary", 30, "b", fill=(30, 50, 110))
    rows = [["Period", "Date of filing", "Taxable value (Rs.)", "Tax paid (Rs.)"]]
    for i in range(5):
        v = d.money(2e5, 9e6)
        rows.append([f"{MON[(3 + i) % 12]} {d.y}", d.date(), amt(v), amt(v * 0.18)])
    y = p.table(90, y + 5, [340, 340, 420, 374], rows, "llrr", 26, "grey", "h") + 35
    for s in [M[0], U[0], M[1]]:
        y = p.para(90, y, W - 180, s, 27)


# ============ bank letter
def bank1(p, d):
    M, U = pool("bank_letter", d)
    c = (20, 70, 120)
    p.d.rectangle((0, 0, W, 26), fill=c)
    y = p.t(130, 80, nm(d.bank), 48, "b", fill=c)
    y = p.t(130, y, f"{d.town} Branch, {d.addr2}", 25)
    p.t(130, y, f"IFSC {idt(d.ifsc)}", 25)
    p.line(130, 235, W - 130, 235, c, 3)
    p.t(130, 265, f"Our ref: {idt(d.ref)}", 27)
    p.t(W - 130, 265, f"Date: {d.d1}", 27, al="r")
    y = p.slot(130, 325, W - 260)
    y = p.t(W / 2, y + 30, "SOLVENCY CERTIFICATE", 38, "b", "c")
    y = p.para(
        130,
        y + 25,
        W - 260,
        f"We hereby inform that {nm(d.co)}, {d.addr}, is a customer of this branch and maintains account number {idt(d.acc)} since {d.date(d.y - r_(d, 3, 12))}.",
        30,
        lead=1.6,
    )
    v = int(round(d.money(8e5, 6e7), -4))
    y = p.para(
        130,
        y,
        W - 260,
        f"To the best of our knowledge the customer can be considered good up to Rs. {amt(v, False)} (Rupees {words(v)} only).",
        30,
        lead=1.6,
    )
    for s in [U[0], M[0], M[1]]:
        y = p.para(130, y, W - 260, s, 30, lead=1.6)
    y = p.para(
        130,
        y,
        W - 260,
        "This letter is issued without any risk or responsibility on the part of the bank or its officials.",
        30,
        lead=1.6,
    )
    y = p.t(130, y + 30, f"For {d.bank}", 29)
    sign(p, 130, y, nm(d.p1), "Branch Manager", "l")
    p.spec(W / 2, H - 150)


def bank2(p, d):
    M, U = pool("bank_letter", d)
    p.spec(W / 2, 60)
    y = p.t(W - 130, 130, nm(d.bank), 42, "b", "r")
    y = p.t(W - 130, y, "Credit Processing Centre, " + d.town, 25, "i", "r")
    y = p.slot(130, y + 5, W - 260)
    y = p.t(130, y + 20, "To,", 28)
    y = p.t(130, y, f"{nm(d.p2)}, Partner", 28)
    y = p.t(130, y, nm(d.co), 28)
    y = p.t(130, y, d.addr, 28)
    y = p.t(
        130,
        y + 35,
        f"Subject: Decision on your application {idt('LN' + str(r_(d, 100000, 999999)))} dated {d.d1}",
        29,
        "b",
    )
    y = p.para(
        130,
        y + 20,
        W - 260,
        "Dear Sir or Madam, with reference to the above, the terms of the facility are given in the table below.",
        28,
    )
    lim = d.money(8e5, 5e7)
    rows = [
        ["Particulars", "Terms"],
        ["Nature of facility", "Working capital term loan"],
        ["Limit", f"Rs. {big(round(lim, -4))}"],
        [
            "Rate of interest",
            f"{d.r.uniform(8.5, 13):.2f} percent [[unit|per annum|per month]]",
        ],
        ["Monthly instalment", f"Rs. {amt(round(lim / 50), False)}"],
        ["Processing charges", f"Rs. {amt(round(lim * 0.005), False)}"],
        ["First instalment due on", d.d2],
        ["Account to be debited", idt(d.acc)],
        ["Guarantor", nm(d.p3)],
        ["Offer valid till", d.d3],
    ]
    y = p.table(130, y + 10, [560, 834], rows, "ll", 28, "grey", pad=13) + 40
    for i, s in enumerate([M[0], U[0], M[1]]):
        y = p.para(130, y, W - 260, f"{i + 1}) {s}", 28)
    y = max(y, 1750)
    p.t(130, y + 80, f"Accepted by borrower", 26)
    p.scribble(140, y + 40, 230, 60)
    sign(p, W - 130, y, nm(d.p1), "Chief Manager, Credit")


def bank3(p, d):
    M, U = pool("bank_letter", d)
    p.fam = "courier"
    y = p.t(150, 120, nm(d.bank.upper()), 38, "b")
    y = p.t(150, y, f"BRANCH: {d.town.upper()}   IFSC: {idt(d.ifsc)}", 26)
    p.line(150, y + 10, W - 150, y + 10)
    p.line(150, y + 18, W - 150, y + 18)
    y = p.slot(150, y + 35, W - 300)
    y = p.t(150, y + 20, "BALANCE CONFIRMATION LETTER", 34, "b")
    y = p.t(150, y + 15, f"DATE: {d.d1}", 27)
    y = p.para(
        150,
        y + 30,
        W - 300,
        f"We confirm the balances of {nm(d.co)} (PAN {idt(d.pan)}) at the close of business on {d.d2} as under:",
        27,
    )
    for k in ["Current account", "Cash credit account", "Fixed deposit"]:
        ln = p.newline()
        y0 = y + 12
        p.t(170, y0, k, 27, line=ln)
        p.t(750, y0, idt(str(r_(d, 10**10, 10**11))), 27, line=ln)
        y = p.t(W - 170, y0, "Rs. " + amt(d.money(4e4, 9e6)), 27, "b", "r", line=ln)
    p.line(150, y + 15, W - 150, y + 15)
    y += 50
    for s in [U[0], M[0], U[1], M[1]]:
        y = p.para(150, y, W - 300, s, 27)
    y = p.t(150, y + 60, "FOR THE BANK", 27, "b")
    sign(p, 150, y, nm(d.p3), "Authorised Officer", "l")
    y = p.t(W - 150, y + 75, "Checked by " + nm(d.p1), 25, "r", "r")
    p.spec(W / 2, y + 200)


# ============ bank statement
NAR = [
    "UPI transfer to {n}",
    "NEFT from {c}",
    "ATM cash withdrawal",
    "Cheque deposit",
    "Rent paid to {n}",
    "Electricity bill",
    "Card purchase at {c}",
    "Interest credit",
    "IMPS to {n}",
    "Salary from {c}",
    "Insurance premium",
    "Cash deposit at branch",
    "Loan instalment",
    "Service charges",
]


def txns(d, n):
    bal = d.money(4e4, 6e5)
    out = []
    mth = r_(d, 1, 12)
    days = sorted(d.r.choices(range(1, 29), k=n))
    for i in range(n):
        nar = d.r.choice(NAR).format(
            n=d.r.choice(d.people), c=" ".join((d.r.choice(CO1), d.r.choice(CO2)))
        )
        cr = any(k in nar for k in ("from", "deposit", "credit"))
        v = d.money(300, 60000)
        v = min(v, bal * 0.7) if not cr else v
        bal += v if cr else -v
        dt = f"{days[i]:02d}/{mth:02d}/{d.y}"
        out.append((dt, nar, v, cr, bal))
    return out


def st1(p, d):
    M, U = pool("bank_statement", d)
    y = p.t(100, 80, nm(d.bank), 44, "b", fill=(110, 25, 45))
    p.t(W - 100, 95, "Statement of Account", 34, "b", "r")
    p.line(100, y + 5, W - 100, y + 5, (110, 25, 45), 4)
    y = p.slot(100, y + 25, W - 200) + 15
    y1 = y
    for k, v in [
        ("Account holder", nm(d.p1)),
        ("Address", d.addr),
        ("PAN", idt(d.pan)),
    ]:
        y1 = p.kv(100, y1, k, v, 330, 25, w=560)
    for k, v in [
        ("Account number", idt(d.acc)),
        ("IFSC", idt(d.ifsc)),
        ("Statement date", d.d1),
    ]:
        y = p.kv(930, y, k, v, 1180, 25)
    T = txns(d, 17)
    rows = [["Date", "Particulars", "Debit (Rs.)", "Credit (Rs.)", "Balance (Rs.)"]] + [
        [f"[[date|{a}]]", b, "" if cr else amt(v), amt(v) if cr else "", amt(bal)]
        for a, b, v, cr, bal in T
    ]
    y = (
        p.table(
            100,
            max(y, y1) + 25,
            [210, 554, 220, 220, 250],
            rows,
            "llrrr",
            24,
            "grey",
            pad=9,
        )
        + 30
    )
    for s in [M[0], U[0], M[1]]:
        y = p.para(100, y, W - 200, s, 26)
    p.t(
        100,
        y + 15,
        "This is a computer printed statement and needs no signature.",
        23,
        "i",
    )
    p.spec(W / 2, H - 120)


def st2(p, d):
    M, U = pool("bank_statement", d)
    p.fam = "courier"
    p.spec(W / 2, 70)
    y = p.t(W / 2, 120, nm(d.bank.upper()), 36, "b", "c")
    y = p.t(W / 2, y, "ACCOUNT LEDGER EXTRACT", 28, "r", "c")
    y = p.slot(110, y + 5, W - 220) + 15
    for k, v in [
        ("CUSTOMER", nm(d.co)),
        ("A/C NO", idt(d.acc)),
        ("BRANCH", d.town),
        ("PERIOD", f"{d.d1} to {d.d2}"),
    ]:
        y = p.kv(110, y, k, v, 400, 26)
    p.line(110, y + 12, W - 110, y + 12)
    T = txns(d, 20)
    rows = [["DATE", "NARRATION", "AMOUNT", "", "BALANCE"]] + [
        [f"[[date|{a}]]", b, amt(v), "CR" if cr else "DR", amt(bal)]
        for a, b, v, cr, bal in T
    ]
    y = p.table(
        110, y + 18, [220, 644, 240, 70, 260], rows, "llrlr", 23, "none", "none", pad=6
    )
    p.line(110, y + 10, W - 110, y + 10)
    y = p.t(W - 110, y + 20, f"CLOSING BALANCE Rs. {amt(T[-1][4])}", 27, "b", "r") + 25
    for s in [U[0], M[0], M[1]]:
        y = p.para(110, y, W - 220, "* " + s, 25)


def st3(p, d):
    M, U = pool("bank_statement", d)
    c = (15, 110, 110)
    T = txns(d, 14)
    p.d.rectangle((0, 0, W, 18), fill=c)
    p.t(90, 60, nm(d.p2), 38, "b")
    p.t(90, 118, d.addr, 25)
    p.t(W - 90, 60, nm(d.bank), 34, "b", "r", c)
    p.t(W - 90, 118, f"Account {idt(d.acc)}", 27, al="r")
    y = p.slot(90, 175, W - 180) + 10
    w = (W - 180 - 60) // 3
    cr = sum(t[2] for t in T if t[3])
    db = sum(t[2] for t in T if not t[3])
    for i, (k, v) in enumerate(
        [("Money in", cr), ("Money out", db), ("Closing balance", T[-1][4])]
    ):
        x = 90 + i * (w + 30)
        p.d.rectangle((x, y, x + w, y + 140), fill=(226, 240, 239))
        p.t(x + 25, y + 20, k, 25)
        p.t(x + 25, y + 66, "Rs. " + amt(v), 32, "b")
    y = p.t(90, y + 180, f"Transactions, statement issued on {d.d3}", 29, "b", fill=c)
    y = (
        p.table(
            90,
            y + 10,
            [250, 760, 230, 234],
            [["Date", "Details", "Amount", "Balance"]]
            + [
                [f"[[date|{a}]]", b, ("+ " if c_ else "- ") + amt(v), amt(bal)]
                for a, b, v, c_, bal in T
            ],
            "llrr",
            25,
            "plain",
            "h",
            pad=12,
        )
        + 35
    )
    p.rect(90, y, W - 90, y + 250, c, 2)
    yy = y + 22
    for s in [M[0], U[0], M[1]]:
        yy = p.para(115, yy, W - 230, s, 26)
    p.spec(W - 90, y + 275, al="r")


# ============ invoice
IT = [
    "Cotton yarn cone",
    "Steel bracket",
    "PVC pipe 40 mm",
    "Turmeric powder bag",
    "Copper wire roll",
    "Ceramic floor tile",
    "Bearing set",
    "Corrugated box",
    "LED panel light",
    "Submersible pump",
    "Hex bolt packet",
    "Machine oil can",
    "Installation charges",
    "Rubber gasket",
]


def items(d, n):
    out = []
    for nme in d.r.sample(IT, n):
        q = r_(d, 2, 120)
        rt = d.money(40, 4800)
        out.append((nme, str(r_(d, 1000, 9999)), q, rt, q * rt))
    return out


def inv1(p, d):
    M, U = pool("invoice", d)
    y = p.spec(W / 2, 50)
    y = p.t(W / 2, y + 5, "TAX INVOICE", 38, "b", "c")
    y = p.slot(100, y, W - 200)
    x0, x1 = 100, W - 100
    y0 = y + 10
    mid = 880
    yy = p.t(x0 + 15, y0 + 15, nm(d.co), 32, "b", maxw=mid - x0 - 30)
    yy = p.t(x0 + 15, yy, d.addr, 24, maxw=mid - x0 - 30)
    yy = p.t(x0 + 15, yy, f"GSTIN: {idt(d.gst)}", 25)
    p.t(x0 + 15, yy, f"PAN: {idt(d.pan)}", 25)
    yy = y0 + 15
    for k, v in [
        ("Invoice No.", idt(d.inv)),
        ("Invoice date", d.d1),
        ("Due date", d.d2),
        ("Order ref.", idt(d.ref)),
    ]:
        yy = p.kv(mid + 20, yy, k, v, mid + 240, 26)
    p.rect(x0, y0, x1, y0 + 215)
    p.line(mid, y0, mid, y0 + 215)
    y = y0 + 215
    p.rect(x0, y, x1, y + 165)
    yy = p.t(x0 + 15, y + 12, "Buyer", 23, "i")
    yy = p.t(x0 + 15, yy, nm(d.co2), 29, "b")
    yy = p.t(x0 + 15, yy, f"{d.addr2}   GSTIN: {idt(d.gst2)}", 24, maxw=x1 - x0 - 30)
    y += 165
    I = items(d, 6)
    sub = sum(i[4] for i in I)
    rows = [
        ["No.", "Description of goods", "HSN", "Qty", "Rate (Rs.)", "Amount (Rs.)"]
    ] + [
        [str(k + 1), a, h, str(q), amt(rt), amt(v)]
        for k, (a, h, q, rt, v) in enumerate(I)
    ]
    rows += [
        ["", "Taxable value", "", "", "", amt(sub)],
        ["", "CGST 9 percent", "", "", "", amt(sub * 0.09)],
        ["", "SGST 9 percent", "", "", "", amt(sub * 0.09)],
        ["", "Grand total", "", "", "", amt(round(sub * 1.18))],
    ]
    y = (
        p.table(
            x0,
            y,
            [80, 574, 140, 120, 250, 290],
            rows,
            "clccrr",
            26,
            "grey",
            pad=11,
            bold_last=True,
        )
        + 25
    )
    y = p.para(
        x0,
        y,
        x1 - x0,
        f"Amount in words: Rupees {words(int(round(sub * 1.18)))} only.",
        26,
        "i",
    )
    for s in [M[0], U[0], M[1]]:
        y = p.para(x0, y, x1 - x0, s, 26)
    y = p.t(
        x0, y + 20, f"Bank: {nm(d.bank)}   A/c: {idt(d.acc)}   IFSC: {idt(d.ifsc)}", 25
    )
    sign(p, x1, y + 20, "For " + nm(d.co), "Authorised signatory")


def inv2(p, d):
    M, U = pool("invoice", d)
    c = (170, 70, 20)
    p.t(110, 90, "INVOICE", 80, "b", fill=c)
    p.t(W - 110, 105, nm(d.co), 34, "b", "r")
    p.t(W - 110, 155, d.addr, 24, al="r")
    p.t(W - 110, 190, f"GSTIN {idt(d.gst)}", 24, al="r")
    y = p.slot(110, 250, W - 220) + 20
    p.t(110, y, "Billed to", 24, fill=c)
    yy = p.t(110, y + 36, nm(d.co2), 31, "b", maxw=760)
    yy = p.t(110, yy, d.addr2, 25, maxw=760)
    p.t(110, yy, f"Attention: {nm(d.p2)}", 25)
    for k, v in [("Number", idt(d.inv)), ("Issued", d.d1), ("Pay by", d.d2)]:
        y = p.kv(1000, y, k, v, 1200, 28, colon=False)
    I = items(d, 5)
    sub = sum(i[4] for i in I)
    fr = d.money(500, 9000)
    y = (
        p.table(
            110,
            y + 90,
            [654, 180, 280, 320],
            [["Item", "Units", "Price", "Total"]]
            + [[a, str(q), amt(rt), amt(v)] for a, h, q, rt, v in I],
            "lrrr",
            29,
            "plain",
            "h",
            pad=18,
        )
        + 30
    )
    for k, v, s in [
        ("Subtotal", sub, 29),
        ("Freight", fr, 29),
        ("Tax at 12 percent", sub * 0.12, 29),
        ("Amount due", round(sub * 1.12 + fr), 38),
    ]:
        ln = p.newline()
        p.t(900, y, k, s, "b" if s > 30 else "r", line=ln, fill=c if s > 30 else None)
        y = (
            p.t(W - 120, y, "Rs. " + amt(v), s, "b" if s > 30 else "r", "r", line=ln)
            + 10
        )
    y += 50
    y = p.t(110, y, "Notes", 28, "b", fill=c)
    for s in [M[0], M[1], U[0]]:
        y = p.para(110, y, W - 220, s, 28)
    y = p.t(
        110, y + 15, f"Pay to account {idt(d.acc)}, IFSC {idt(d.ifsc)}, {d.bank}.", 27
    )
    p.spec(110, H - 130, al="l")


def inv3(p, d):
    M, U = pool("invoice", d)
    p.rect(70, 60, W - 70, H - 420, w=5)
    p.t(100, 85, "BILL CUM DELIVERY NOTE", 32, "b")
    p.t(W - 100, 88, "Original for buyer", 25, "i", "r")
    p.line(70, 145, W - 70, 145)
    y = p.t(W / 2, 165, nm(d.co.upper()), 42, "b", "c")
    y = p.t(W / 2, y, d.addr, 25, "r", "c")
    y = p.slot(100, y, W - 200)
    p.line(70, y + 10, W - 70, y + 10)
    y += 25
    ln = p.newline()
    p.t(100, y, f"Bill No. {idt(d.inv)}", 28, "b", line=ln)
    p.t(W / 2, y, f"Date {d.d1}", 28, "b", "c", line=ln)
    y = p.t(
        W - 100,
        y,
        f"Vehicle {idt('ZZ' + str(r_(d, 10, 99)) + ' ' + str(r_(d, 1000, 9999)))}",
        28,
        "b",
        "r",
        line=ln,
    )
    y = p.t(100, y + 10, f"Sold to: {nm(d.co2)}, {d.town2}", 28)
    y = p.t(100, y, f"Buyer GSTIN: {idt(d.gst2)}    Challan date: {d.d3}", 28) + 15
    I = items(d, 8)
    sub = sum(i[4] for i in I)
    y = p.table(
        72,
        y,
        [100, 170, 680, 160, 398],
        [["Sr", "Code", "Goods", "Nos.", "Value in Rs."]]
        + [
            [str(k + 1), h, a, str(q), amt(round(v), False)]
            for k, (a, h, q, rt, v) in enumerate(I)
        ],
        "cclcr",
        28,
        "grey",
        pad=10,
    )
    ln = p.newline()
    p.t(100, y + 20, "Net value of bill", 32, "b", line=ln)
    y = p.t(W - 85, y + 20, amt(round(sub), False), 32, "b", "r", line=ln)
    y = p.para(100, y + 15, W - 200, f"Rupees {words(int(round(sub)))} only", 27, "i")
    p.line(70, y, W - 70, y)
    y += 20
    for i, s in enumerate([U[0], M[0], M[1]]):
        y = p.para(100, y, W - 200, f"{'ABC'[i]}. {s}", 27)
    p.t(100, H - 390, f"Received by {nm(d.p1)}", 27)
    p.scribble(120, H - 480, 230, 55)
    p.t(W - 100, H - 390, f"Checked by {nm(d.p2)}", 27, al="r")
    p.spec(W / 2, H - 330)


# ============ salary slip
def sal(d):
    b = round(d.money(18000, 95000), -1)
    e = [
        ("Basic pay", b),
        ("House rent allowance", b * 0.4),
        ("Conveyance", 1600),
        ("Special allowance", b * 0.23),
        ("Overtime", d.money(500, 6000)),
    ]
    de = [
        ("Provident fund", b * 0.12),
        ("Professional tax", 200),
        ("Income tax", b * 0.07),
        ("Canteen", d.money(200, 1500)),
        ("Loan recovery", d.money(1000, 5000)),
    ]
    g, t = sum(v for _, v in e), sum(v for _, v in de)
    return e, de, g, t, g - t


def sal1(p, d):
    M, U = pool("salary_slip", d)
    e, de, g, t, n = sal(d)
    p.rect(90, 80, W - 90, 1960, w=3)
    y = p.t(W / 2, 105, nm(d.co), 40, "b", "c")
    y = p.t(W / 2, y, d.addr, 25, "r", "c")
    y = p.t(
        W / 2,
        y + 10,
        f"Pay slip for the month of [[date|{d.r.choice(MON)} {d.y}]]",
        31,
        "b",
        "c",
    )
    y = p.slot(110, y, W - 220) + 10
    p.line(90, y, W - 90, y)
    y += 20
    y1 = y
    for k, v in [
        ("Employee name", nm(d.p1)),
        ("Employee code", idt("E" + str(r_(d, 10000, 99999)))),
        ("Designation", "Production Supervisor"),
        ("Date of joining", d.date(d.y - 3)),
    ]:
        y1 = p.kv(115, y1, k, v, 370, 26, w=470)
    for k, v in [
        ("PAN", idt(d.pan)),
        ("Bank account", idt(d.acc)),
        ("Bank", nm(d.bank)),
        ("Paid on", d.d1),
    ]:
        y = p.kv(880, y, k, v, 1090, 26, w=460)
    rows = (
        [["Earnings", "Rs.", "Deductions", "Rs."]]
        + [[a, amt(v), b, amt(w)] for (a, v), (b, w) in zip(e, de)]
        + [["Gross earnings", amt(g), "Total deductions", amt(t)]]
    )
    y = p.table(
        90,
        max(y, y1) + 20,
        [457, 280, 457, 280],
        rows,
        "lrlr",
        27,
        "grey",
        pad=14,
        bold_last=True,
    )
    y = p.t(115, y + 30, f"Net pay: Rs. {amt(round(n))}", 34, "b")
    y = p.para(115, y, W - 230, f"Rupees {words(int(round(n)))} only", 26, "i") + 10
    for s in [M[0], U[0], M[1]]:
        y = p.para(115, y, W - 230, s, 26)
    p.spec(W / 2, 1985)


def sal2(p, d):
    M, U = pool("salary_slip", d)
    e, de, g, t, n = sal(d)
    c = (75, 45, 120)
    p.t(110, 90, "Salary Statement", 54, "b", fill=c)
    p.t(W - 110, 95, nm(d.co), 30, "b", "r")
    p.t(W - 110, 140, d.town, 25, al="r")
    p.spec(110, 175, al="l")
    y = p.slot(110, 225, W - 220) + 15
    p.d.rectangle((110, y, W - 110, y + 170), fill=(238, 234, 245))
    p.t(140, y + 22, nm(d.p2), 36, "b")
    p.t(
        140,
        y + 75,
        f"Staff No. {idt('KT' + str(r_(d, 1000, 9999)))}   Department: Accounts",
        26,
    )
    p.t(140, y + 115, f"Account {idt(d.acc)}, {d.bank}", 26)
    p.t(W - 140, y + 22, "Net amount", 25, al="r")
    p.t(W - 140, y + 58, f"Rs. {amt(n)}", 40, "b", "r", c)
    p.t(W - 140, y + 118, f"credited on {d.d1}", 25, al="r")
    y += 220
    w = 680
    for x, ti, L, tot in (
        (110, "What you earned", e, g),
        (W - 110 - w, "What was deducted", de, t),
    ):
        yy = p.t(x, y, ti, 30, "b", fill=c)
        p.line(x, yy + 5, x + w, yy + 5, c, 3)
        yy += 22
        for a, v in L + [("Total", tot)]:
            ln = p.newline()
            s = "b" if a == "Total" else "r"
            p.t(x, yy, a, 28, s, line=ln)
            yy = p.t(x + w, yy, amt(v), 28, s, "r", line=ln) + 16
    y = p.t(110, yy + 45, "Leave and other details", 30, "b", fill=c) + 10
    y = (
        p.table(
            110,
            y,
            [480, 320, 320, 314],
            [
                ["Leave type", "Opening", "Taken", "Balance"],
                ["Casual leave", "8", "2", "6"],
                ["Earned leave", "21", "3", "18"],
            ],
            "lccc",
            27,
            "plain",
            "h",
            pad=12,
        )
        + 35
    )
    for s in [U[0], M[0], M[1], f"Last increment was given on {d.d2} by {nm(d.p3)}."]:
        y = p.para(110, y, W - 220, s, 28)


def sal3(p, d):
    M, U = pool("salary_slip", d)
    e, de, g, t, n = sal(d)
    y = p.t(150, 110, nm(d.co.upper()), 38, "b")
    y = p.t(150, y, d.addr, 25)
    p.line(150, y + 8, W - 150, y + 8, w=3)
    p.t(150, y + 30, f"No. {idt(d.ref)}", 27)
    y = p.t(W - 150, y + 30, d.d1, 27, al="r")
    y = p.slot(150, y + 10, W - 300)
    y = p.t(W / 2, y + 40, "SALARY CERTIFICATE", 38, "b", "c")
    y = p.para(
        150,
        y + 20,
        W - 300,
        f"Certified that {nm(d.p1)}, PAN {idt(d.pan)}, is working with us as Senior Clerk from {d.date(d.y - 4)}. The monthly salary for [[date|{d.r.choice(MON)} {d.y}]] is made up as follows.",
        30,
        indent=80,
        lead=1.6,
    )
    for a, v in e[:4] + [
        ("Gross salary", g),
        ("Less: total deductions", t),
        ("Take home salary", n),
    ]:
        ln = p.newline()
        x = p.width(p.parse(a), __import__("page").font(p.fam, "r", 30)) + 230
        p.t(210, y, a, 30, line=ln)
        for xx in range(int(x), W - 520, 16):
            p.d.ellipse((xx, y + 28, xx + 3, y + 31), fill=(90, 90, 90))
        y = (
            p.t(
                W - 230,
                y,
                "Rs. " + amt(v),
                30,
                "b" if "salary" in a else "r",
                "r",
                line=ln,
            )
            + 10
        )
    y += 25
    for s in [
        f"The yearly gross salary for {d.fy()} comes to Rs. {big(g * 12, 'lakh')} before tax.",
        M[0],
        U[0],
        M[1],
    ]:
        y = p.para(150, y, W - 300, s, 30, lead=1.6)
    sign(p, W - 150, y + 20, nm(d.p3), "Head, Human Resources")
    p.spec(W / 2, H - 140)


# ============ generic specials
TITLE = {
    "turnover_certificate": "Turnover Certificate and Notes",
    "gst_certificate": "GST Registration Note",
    "bank_letter": "Letter on Banking Arrangements",
    "bank_statement": "Account Summary and Notes",
    "invoice": "Invoice with Terms of Supply",
    "salary_slip": "Salary Advice and Policy Notes",
}
FILL = [
    "The reader should compare this copy with the signed original kept in the office file.",
    "Any correction must carry the initials of the person who made it.",
    "Copies are kept for eight years in the record room.",
    "Queries may be sent in writing within fifteen days of receipt.",
    "Figures have been rounded to the nearest rupee where needed.",
    "The office works from ten in the morning to six in the evening on all working days.",
]


def twocol(p, d, ty):
    M, U = pool(ty, d)
    y = p.t(W / 2, 100, TITLE[ty], 44, "b", "c")
    y = p.spec(W / 2, y)
    y = p.slot(110, y, W - 220)
    p.line(110, y + 15, W - 110, y + 15, w=3)
    y += 45
    cw = 680
    F = FILL[:]
    d.r.shuffle(F)
    f0 = [
        f"Issued to {nm(d.co)} of {d.addr} on {d.d1}.",
        f"Reference number {idt(d.ref)} and PAN {idt(d.pan)} should be quoted in all letters.",
    ]
    f1 = [
        f"The person in charge is {nm(d.p1)}, who can be met at the {d.town} office.",
        f"Amount under this document: Rs. {amt(round(d.money(2e4, 9e6)), False)} payable by {d.d2}.",
        f"Bank account {idt(d.acc)} with {nm(d.bank)}, IFSC {idt(d.ifsc)}.",
    ]
    A = [
        ("Parties", f0 + [F[0]]),
        ("Main facts", [M[0], U[0], F[1]]),
        ("Money", [U[1], f1[1], F[2]]),
    ]
    B = [
        ("Contact", [f1[0], F[3]]),
        ("Conditions", [M[1], M[2], F[4]]),
        ("Payment", [f1[2], U[2], F[5]]),
    ]
    for x, S in ((110, A), (W - 110 - cw, B)):
        yy = y
        for h, ss in S:
            yy = p.t(x, yy, h, 32, "b") + 8
            for s in ss:
                yy = p.para(x, yy, cw, s, 28)
            yy += 22
    p.line(W / 2, y, W / 2, yy, (150, 150, 150))
    p.t(110, max(yy, 1700) + 80, f"Prepared by {nm(d.p2)}", 27)


def dense(p, d, ty):
    M, U = pool(ty, d)
    y = p.t(80, 70, nm(d.co), 34, "b")
    p.spec(W - 80, 80, 22, "r")
    y = p.t(
        80,
        y,
        f"{TITLE[ty].split(' and ')[0].split(' with ')[0]}, detailed annexure dated {d.d1}, ref {idt(d.ref)}",
        25,
    )
    y = p.slot(80, y, W - 160)
    hd = {
        "turnover_certificate": [
            "Month",
            "Branch",
            "Local sales",
            "Interstate",
            "Total",
        ],
        "gst_certificate": ["Return date", "Branch", "Taxable", "Tax", "Total"],
        "bank_letter": ["Due date", "Branch", "Principal", "Interest", "Balance"],
        "bank_statement": ["Date", "Branch", "Debit", "Credit", "Balance"],
        "invoice": ["Challan date", "Site", "Value", "Tax", "Total"],
        "salary_slip": ["Paid on", "Employee", "Gross", "Deduction", "Net"],
    }[ty]
    rows = [["Sr"] + hd[:2] + ["Code"] + hd[2:]]
    for i in range(34):
        a = d.money(9000, 900000)
        b = a * d.r.uniform(0.05, 0.3)
        who = (
            nm(f"{d.r.choice(FN)} {d.r.choice(LN)}")
            if ty == "salary_slip"
            else d.r.choice(TOWN)
        )
        rows.append(
            [
                str(i + 1),
                f"[[date|{r_(d, 1, 28):02d}/{r_(d, 1, 12):02d}/{d.y}]]",
                who,
                idt(f"{d.r.choice(['KD', 'TR', 'VN'])}{r_(d, 1000, 9999)}"),
                amt(a),
                amt(b),
                amt(a - b if ty in ("bank_letter", "salary_slip") else a + b),
            ]
        )
    y = (
        p.table(
            80,
            y + 10,
            [70, 200, 344, 170, 240, 220, 250],
            rows,
            "cllcrrr",
            24,
            "grey",
            pad=7,
            lead=1.25,
        )
        + 25
    )
    for s in [M[0], U[0]]:
        y = p.para(80, y, W - 160, s, 25)


L = {
    "turnover_certificate": [turn1, turn2, turn3],
    "gst_certificate": [gst1, gst2, gst3],
    "bank_letter": [bank1, bank2, bank3],
    "bank_statement": [st1, st2, st3],
    "invoice": [inv1, inv2, inv3],
    "salary_slip": [sal1, sal2, sal3],
}
FONTS = [
    ["arial", "times", "calibri"],
    ["tahoma", "cambria", "arial"],
    ["georgia", "segoe", "trebuc"],
]


def draw(ty, tpl, seed, opts):
    r = random.Random(seed)
    fams = FONTS[tpl - 1] if tpl <= 3 else ["times", "arial", "cambria", "calibri"]
    p = Page(seed ^ 77, r.choice(fams))
    p.force_dark = "dark" in opts
    p.indic = "hi" if "hindi" in opts else "gu" if "gujarati" in opts else None
    d = D(r)
    if tpl <= 3:
        L[ty][tpl - 1](p, d)
    elif tpl == 4:
        twocol(p, d, ty)
    else:
        dense(p, d, ty)
    return p, d
