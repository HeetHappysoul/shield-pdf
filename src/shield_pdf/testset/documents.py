"""The six kinds of document, each with five templates.

A template is one wording plus one layout. Templates 0 to 2 are for training, 3 is for
validation and 4 is for testing, so the test wording and layout are never trained on.
"""

import datetime as dt
import random
from dataclasses import dataclass, field

from shield_pdf.testset import facts
from shield_pdf.testset.page import HEIGHT, SPECIMEN, WIDTH, Page

KINDS_OF_DOCUMENT = (
    "gst_certificate",
    "turnover_certificate",
    "invoice",
    "bank_letter",
    "bank_statement",
    "salary_slip",
)
TEMPLATES = 5


@dataclass
class Content:
    title: str
    issuer: str
    fields: list[tuple[str, str]]
    paragraphs: list[str]
    warning: str
    table: list[list[str]] = field(default_factory=list)  # the first row is the header
    signed: str = "Authorised signatory"


def make_page(kind: str, template: int, rng: random.Random) -> Page:
    content = globals()[f"_{kind}"](rng, template)
    fonts = [
        ("sans", "source"),
        ("serif", "roboto"),
        ("source", "sans"),
        ("source-serif", "roboto"),
        ("roboto", "serif"),
    ][template]
    page = Page(font=rng.choice(fonts), size=rng.choice([25, 27, 29]))
    _LAYOUTS[template](page, content)
    page.text(WIDTH / 2, 40, SPECIMEN, size=26, color="#777777", align="center")
    page.text(
        WIDTH / 2,
        HEIGHT - 75,
        f"{SPECIMEN} - fictional, made for testing",
        size=22,
        color="#777777",
        align="center",
    )
    return page


def _pick(template: int, *options: str) -> str:
    return options[template % len(options)]


def _money(rng: random.Random, low: float, high: float) -> str:
    """An amount in short form, such as 4.90 with its unit."""
    unit = rng.choice(["Cr", "Crore", "Lakh", "Lakhs"])
    value = rng.uniform(low, high) if unit.startswith("Cr") else rng.uniform(12, 98)
    return f"{{amount:{value:.2f}}} {{unit:{unit}}}"


def _rupees(value: int) -> str:
    return f"{{amount:{facts.indian(value)}.00}}"


def _day(rng: random.Random, template: int, first=2023, last=2026) -> str:
    return f"{{date:{facts.written(facts.date(rng, first, last), template)}}}"


# --- What each document says ---


def _gst_certificate(rng, t):
    pan = facts.pan(rng)
    name = facts.company(rng)
    active = _pick(t, "active", "valid", "in force", "active", "valid")
    return Content(
        title=_pick(
            t,
            "Registration Certificate (Goods and Services Tax)",
            "GST Registration Extract",
            "Certificate of Tax Registration",
            "Tax Registration Record",
            "Statement of GST Registration",
        ),
        issuer="Specimen Tax Office",
        fields=[
            (
                _pick(t, "Registration number", "GSTIN", "GST No.", "Tax ID", "GSTIN"),
                f"{{id:{facts.gstin(rng, pan)}}}",
            ),
            (
                _pick(t, "Legal name", "Business name", "Name", "Holder", "Trade name"),
                f"{{name:{name}}}",
            ),
            (_pick(t, "PAN", "PAN of holder", "Income tax PAN"), f"{{id:{pan}}}"),
            (
                _pick(t, "Date of liability", "Registered on", "Start date"),
                _day(rng, t, 2017, 2022),
            ),
            (
                _pick(t, "Valid until", "Expires on", "Valid up to"),
                _day(rng, t, 2024, 2028),
            ),
            (
                _pick(t, "Declared turnover", "Turnover band", "Annual turnover"),
                f"Rs. {_money(rng, 1.2, 48)}",
            ),
            ("Place of business", f"{rng.choice(facts.CITIES)}, {rng.randint(11, 99)}"),
        ],
        paragraphs=[
            _pick(
                t,
                f"This registration is {active} and is {{meaning:not suspended}} on "
                "the date of issue. The holder must show this certificate at the "
                "main place of business.",
                "The holder named above is {meaning:not exempt} from filing monthly "
                "returns. Changes to the business must be reported within 15 days.",
                "According to our records the holder is {meaning:not eligible} for "
                "the composition scheme during the current year.",
                "The record shows that returns for the last quarter are "
                "{meaning:not filed}. The holder has been told in writing.",
                "The registration was checked and is {meaning:not cancelled}. Any "
                "later change will appear in a new statement.",
            ),
        ],
        warning=_pick(
            t,
            "Provisional record. It must not be used as proof of address.",
            "Late filing penalty of Rs. {amount:12,500} is still unpaid.",
            "This extract is not valid after a change of ownership.",
            "Warning: a show cause notice is pending against this registration.",
            "Notice: physical verification of the premises has failed once.",
        ),
    )


def _turnover_certificate(rng, t):
    year = rng.randint(2021, 2025)
    name = facts.company(rng)
    values = [_money(rng, 1.5, 60) for _ in range(3)]
    words = _pick(t, "Turnover", "Gross turnover", "Revenue", "Sales", "Annual sales")
    return Content(
        title=_pick(
            t,
            "Turnover Certificate",
            "Certificate of Annual Turnover",
            "Accountant's Turnover Statement",
            "Certified Revenue Statement",
            "To Whom It May Concern: Sales Figures",
        ),
        issuer="Specimen & Associates, Accountants",
        fields=[
            (_pick(t, "Client", "Name of entity", "Company"), f"{{name:{name}}}"),
            (_pick(t, "PAN", "Permanent account no."), f"{{id:{facts.pan(rng)}}}"),
            (
                _pick(t, "Certificate no.", "Reference", "Document no."),
                f"{{id:{facts.number(rng, 'TC', 9)}}}",
            ),
            (_pick(t, "Date", "Issued on", "Dated"), _day(rng, t, 2025, 2026)),
        ],
        paragraphs=[
            _pick(
                t,
                "We have checked the books of account of the client named above. "
                "The figures below agree with the audited statements.",
                "On the basis of the records shown to us, we certify the figures "
                "given in the table below for the years stated.",
                "The entity asked us to state its yearly revenue. We compared the "
                "ledgers with the tax returns before preparing this statement.",
                "The amounts here come from signed financial statements. Rounding "
                "differences of a few rupees are possible.",
                "The company has requested this letter for a lender. We have read "
                "its accounts and give the sales figures below.",
            ),
            _pick(
                t,
                "The client is {meaning:not eligible} for the small business relief "
                "in the latest year.",
                "In our view the accounts are {meaning:not overdue} for audit.",
                "The entity has {meaning:not defaulted} on any statutory payment.",
                "The latest accounts are {meaning:unaudited} at the time of writing.",
                "The figures for the latest year are {meaning:not final} yet.",
            ),
        ],
        table=[["Financial year", f"{words} (Rs.)"]]
        + [
            [f"{{date:{y}-{(y + 1) % 100:02d}}}", v]
            for y, v in zip(range(year, year - 3, -1), values, strict=True)
        ],
        warning=_pick(
            t,
            "This certificate must not be used for tenders after {date:31/03/2027}.",
            "We found one error that the client has not corrected.",
            "The latest year is provisional and may change after audit.",
            "Caution: a tax demand of Rs. {amount:8,40,000} is under dispute.",
            "Inventory records for two months were not available to us.",
        ),
        signed="Accountant, membership no. {id:SP" + facts.number(rng, "", 6) + "}",
    )


def _invoice(rng, t):
    goods = "Cotton rolls,Steel brackets,Copper wire,Paper reels,Ceramic tiles,"
    goods += "Pump sets,Office chairs,Packing film,Paint drums,Cable drums"
    rows, total = [], 0
    for item in rng.sample(goods.split(","), rng.randint(3, 5)):
        count, price = rng.randint(2, 90), rng.randint(120, 9000)
        total += count * price
        rows.append([item, str(count), facts.indian(price), _rupees(count * price)])
    tax = round(total * 0.18)
    return Content(
        title=_pick(t, "Tax Invoice", "Invoice", "Bill of Supply", "Sales Invoice"),
        issuer=f"{{name:{facts.company(rng)}}}",
        fields=[
            (
                _pick(t, "Invoice no.", "Bill number", "Inv. No.", "Invoice number"),
                f"{{id:{facts.number(rng, rng.choice(['INV', 'SI', 'B']), 7)}}}",
            ),
            (_pick(t, "Invoice date", "Dated", "Date"), _day(rng, t, 2024, 2026)),
            (_pick(t, "Due date", "Pay by", "Payment due"), _day(rng, t, 2025, 2027)),
            (
                _pick(t, "Bill to", "Buyer", "Customer", "Sold to"),
                f"{{name:{facts.company(rng)}}}",
            ),
            (
                _pick(t, "Seller GSTIN", "GSTIN", "Our GSTIN"),
                f"{{id:{facts.gstin(rng, facts.pan(rng))}}}",
            ),
        ],
        table=[
            [
                _pick(t, "Item", "Description", "Goods"),
                _pick(t, "Qty", "Units", "Nos."),
                _pick(t, "Rate", "Price", "Unit price"),
                "Amount",
            ],
            *rows,
            ["GST at 18%", "", "", _rupees(tax)],
            [
                _pick(t, "Total payable", "Grand total", "Amount due", "Net total"),
                "",
                "",
                _rupees(total + tax),
            ],
        ],
        paragraphs=[
            f"In short: Rs. {{amount:{(total + tax) / 1e5:.2f}}} "
            f"{{unit:{'Lakh' if t % 2 else 'Lakhs'}}}.",
            _pick(
                t,
                "Goods once sold are {meaning:not returnable} without written "
                "approval.",
                "Transport insurance is {meaning:not included} in the price above.",
                "The earlier bill for this buyer is {meaning:unpaid} as of today.",
                "This supply is {meaning:not exempt} from tax.",
                "The advance is {meaning:not refundable} after dispatch.",
            ),
        ],
        warning=_pick(
            t,
            "Our bank account has changed. Confirm by phone before you pay.",
            "Interest of 18% a year applies after the due date.",
            "Two items were short at delivery and must be deducted.",
            "Do not pay in cash. Cash payments will not be accepted.",
            "The buyer has disputed this bill and payment is on hold.",
        ),
    )


def _bank_letter(rng, t):
    name = facts.company(rng)
    return Content(
        title=_pick(
            t,
            "Sanction Letter",
            "Bank Solvency Certificate",
            "Credit Facility Letter",
            "Letter of Comfort",
            "Bank Guarantee Advice",
        ),
        issuer=rng.choice(facts.BANKS),
        fields=[
            (
                _pick(t, "Our reference", "Letter no.", "Ref.", "Reference no."),
                f"{{id:{facts.number(rng, 'SB/', 8)}}}",
            ),
            (_pick(t, "Date", "Dated", "Letter date"), _day(rng, t, 2025, 2026)),
            (
                _pick(t, "Account holder", "Borrower", "Customer name", "Applicant"),
                f"{{name:{name}}}",
            ),
            (
                _pick(t, "Account number", "A/c no.", "Loan account"),
                f"{{id:{facts.number(rng, '9900', 9)}}}",
            ),
            (
                _pick(t, "Sanctioned limit", "Amount", "Facility", "Guarantee amount"),
                f"Rs. {_money(rng, 1.1, 40)}",
            ),
            (_pick(t, "Valid until", "Expiry", "Expires on"), _day(rng, t, 2026, 2028)),
        ],
        paragraphs=[
            _pick(
                t,
                f"We are pleased to confirm that {{name:{name}}} holds an account "
                "with this branch and that the limit above has been approved.",
                f"At the request of {{name:{name}}} we state that the customer has "
                "kept an account with us in the normal course of business.",
                "The facility is for working capital only. Interest is charged each "
                "month on the amount in use.",
                "The bank issues this letter at the request of the customer and "
                "without any liability for its officers.",
                "The guarantee is given for the contract described by the applicant. "
                "Claims must reach the branch before the expiry date.",
            ),
            _pick(
                t,
                "The outstanding balance today is Rs. " + _money(rng, 0.4, 9) + ".",
                "The average balance over one year was Rs. " + _money(rng, 1, 9) + ".",
                "The amount in use today is Rs. " + _money(rng, 0.5, 9) + ".",
                "The security held by us is worth Rs. " + _money(rng, 2, 30) + ".",
                "The margin deposited with us is Rs. " + _money(rng, 0.3, 5) + ".",
            ),
            _pick(
                t,
                "The account is {meaning:not overdue} at the date of this letter.",
                "The customer is {meaning:not listed} as a defaulter with us.",
                "The facility is {meaning:not secured} by any property.",
                "This letter is {meaning:not transferable} to another party.",
                "The guarantee is {meaning:not renewed} automatically.",
            ),
        ],
        warning=_pick(
            t,
            "One cheque of Rs. {amount:3,75,000} was returned unpaid last month.",
            "The limit may be withdrawn at any time without notice.",
            "The account was classed as irregular for 45 days this year.",
            "This letter does not guarantee any future payment.",
            "The bank has recorded a legal claim against this applicant.",
        ),
        signed="Branch manager",
    )


def _bank_statement(rng, t):
    start = facts.date(rng, 2024, 2026)
    balance = rng.randint(80_000, 900_000)
    opening = balance
    names = "Supplier payment,Salary transfer,Card settlement,Rent,Cash deposit,"
    names += "Loan instalment,Customer receipt,Electricity bill,Tax payment,Refund"
    rows = []
    day = start
    for _ in range(rng.randint(8, 12)):
        day += dt.timedelta(days=rng.randint(1, 4))
        value = rng.randint(900, 95_000)
        incoming = rng.random() < 0.5 or balance < value + 10_000
        balance += value if incoming else -value
        rows.append(
            [
                f"{{date:{facts.written(day, t if t % 5 != 2 else 0)}}}",
                rng.choice(names.split(",")),
                "" if incoming else _rupees(value),
                _rupees(value) if incoming else "",
                _rupees(balance),
            ]
        )
    return Content(
        title=_pick(
            t,
            "Statement of Account",
            "Account Statement",
            "Current Account Summary",
            "Bank Statement",
            "Passbook Copy",
        ),
        issuer=rng.choice(facts.BANKS),
        fields=[
            (
                _pick(t, "Account name", "Customer", "Name", "In the name of"),
                f"{{name:{facts.company(rng)}}}",
            ),
            (
                _pick(t, "Account no.", "Account number", "A/c no."),
                f"{{id:{facts.number(rng, '9900', 9)}}}",
            ),
            ("IFSC", f"{{id:ZZXB0{facts.number(rng, '', 6)}}}"),
            (_pick(t, "Opening balance", "Balance b/f"), f"Rs. {_rupees(opening)}"),
            (
                _pick(t, "Closing balance", "Balance c/f"),
                f"Rs. {_rupees(balance)} (Rs. {{amount:{balance / 1e5:.2f}}} "
                f"{{unit:{'Lakh' if t % 2 else 'Lakhs'}}})",
            ),
        ],
        table=[
            [
                "Date",
                _pick(t, "Details", "Particulars", "Narration"),
                _pick(t, "Debit", "Withdrawn", "Paid out"),
                _pick(t, "Credit", "Deposited", "Paid in"),
                "Balance",
            ],
            *rows,
        ],
        paragraphs=[
            _pick(
                t,
                "Overdraft is {meaning:not allowed} on this account.",
                "The account is {meaning:not dormant} at the end of this period.",
                "Interest is {meaning:not payable} on this type of account.",
                "The nominee details are {meaning:incomplete} in our records.",
                "Minimum balance charges are {meaning:not waived} this year.",
            )
        ],
        warning=_pick(
            t,
            "Report any error in this statement to the bank within 14 days.",
            "A hold of Rs. {amount:25,000} is placed on this account.",
            "Two payments were returned because of low funds.",
            "This account is under review by the bank.",
            "The closing balance includes cheques that have not cleared.",
        ),
        signed="Computer generated, no signature needed",
    )


def _salary_slip(rng, t):
    basic = rng.randint(18, 90) * 1000
    parts = [
        (_pick(t, "Basic pay", "Basic salary", "Basic"), basic),
        (_pick(t, "House rent allowance", "HRA", "House allowance"), basic * 2 // 5),
        (_pick(t, "Travel allowance", "Conveyance"), rng.randint(16, 60) * 100),
        (_pick(t, "Provident fund", "PF deduction"), -(basic * 12 // 100)),
        ("Income tax", -rng.randint(10, 90) * 100),
    ]
    net = sum(value for _, value in parts)
    month = facts.date(rng, 2024, 2026)
    return Content(
        title=_pick(
            t,
            "Salary Slip",
            "Pay Slip",
            "Monthly Pay Statement",
            "Payslip",
            "Statement of Earnings",
        ),
        issuer=f"{{name:{facts.company(rng)}}}",
        fields=[
            (
                _pick(t, "Employee", "Employee name", "Name", "Staff member"),
                f"{{name:{facts.person(rng)}}}",
            ),
            (
                _pick(t, "Employee ID", "Staff no.", "Emp. code"),
                f"{{id:{facts.number(rng, 'EMP', 6)}}}",
            ),
            ("PAN", f"{{id:{facts.pan(rng)}}}"),
            (_pick(t, "Pay month", "For the month of"), f"{{date:{month:%B %Y}}}"),
            (_pick(t, "Date of joining", "Joined on"), _day(rng, t, 2015, 2023)),
            (_pick(t, "Paid on", "Credited on"), _day(rng, t, 2024, 2026)),
        ],
        table=[
            [_pick(t, "Component", "Particulars", "Head"), "Amount (Rs.)"],
            *[
                [label, ("- " if value < 0 else "") + _rupees(abs(value))]
                for label, value in parts
            ],
            [_pick(t, "Net pay", "Take-home pay", "Net salary"), _rupees(net)],
        ],
        paragraphs=[
            f"Yearly pay before tax: Rs. {{amount:{basic * 17 / 1e5:.2f}}} "
            "{unit:Lakh}.",
            _pick(
                t,
                "The employee is {meaning:not confirmed} in service yet.",
                "The employee is {meaning:not eligible} for overtime.",
                "Leave of 4 days was {meaning:unpaid} this month.",
                "The bonus for this year is {meaning:not included} above.",
                "The employee is {meaning:not covered} by the group insurance plan.",
            ),
        ],
        warning=_pick(
            t,
            "The employee is serving notice and leaves next month.",
            "A salary advance of Rs. {amount:40,000} is still to be repaid.",
            "Salary for the previous month has not been paid.",
            "This slip is provisional until payroll is closed.",
            "Part of this salary is withheld because of a court order.",
        ),
        signed="Payroll office",
    )


# --- Five layouts ---


def _letter(page: Page, c: Content) -> None:
    middle, s = WIDTH / 2, page.size
    page.text(middle, 130, c.issuer, size=s + 12, bold=True, align="center")
    page.draw.line([(130, 200), (WIDTH - 130, 200)], fill="#444444", width=3)
    page.text(middle, 240, c.title, size=s + 8, bold=True, align="center")
    y = 340
    for label, value in c.fields:
        page.text(140, y, f"{label}: {value}")
        y += s * 1.75
    y += 25
    for text in c.paragraphs:
        y = page.paragraph(140, y, text, WIDTH - 280) + 18
    y = _table(page, c.table, 140, y + 10, WIDTH - 280, lines="all")
    page.text(140, y + 20, c.warning, warning=True, bold=True)
    page.text(140, y + 210, c.signed)


def _form(page: Page, c: Content) -> None:
    s = page.size
    page.draw.rectangle([90, 120, WIDTH - 90, 230], fill="#24405f")
    page.text(WIDTH / 2, 150, c.title, size=s + 10, bold=True, color="white",
              align="center")  # fmt: skip
    page.text(110, 260, c.issuer, bold=True)
    y, middle = 330, 620
    for label, value in c.fields:
        page.draw.rectangle(
            [90, y, WIDTH - 90, y + s * 2.1], outline="#555555", width=2
        )
        page.draw.line([(middle, y), (middle, y + s * 2.1)], fill="#555555", width=2)
        page.text(110, y + s * 0.45, label)
        page.text(middle + 20, y + s * 0.45, value)
        y += s * 2.1
    y = _table(page, c.table, 90, y + 40, WIDTH - 180, lines="all", dark=True)
    y += 25
    for text in c.paragraphs:
        y = page.paragraph(110, y, text, WIDTH - 220) + 14
    page.draw.rectangle([90, y + 10, WIDTH - 90, y + 80], outline="#8a2a2a", width=3)
    page.text(110, y + 26, c.warning, warning=True)
    page.text(WIDTH - 130, y + 250, c.signed, align="right")


def _columns(page: Page, c: Content) -> None:
    s = page.size
    page.text(130, 130, c.title, size=s + 14, bold=True)
    page.text(130, 200, c.issuer, size=s)
    page.draw.line([(130, 260), (WIDTH - 130, 260)], fill="#999999", width=2)
    y = 300
    for at, (label, value) in enumerate(c.fields):
        x = 130 if at % 2 == 0 else WIDTH / 2 + 30
        page.text(x, y, label, size=s - 5, color="#666666")
        page.text(x, y + s * 1.2, value)
        if at % 2 or at == len(c.fields) - 1:
            y += s * 3.2
    page.text(130, y, c.warning, warning=True, color="#8a2a2a")
    y += s * 2.4
    for text in c.paragraphs:
        y = page.paragraph(130, y, text, WIDTH - 260) + 14
    y = _table(page, c.table, 130, y + 20, WIDTH - 260, lines="rows")
    page.text(130, y + 200, c.signed)


def _boxed(page: Page, c: Content) -> None:
    s = page.size
    page.draw.rectangle([70, 100, WIDTH - 70, HEIGHT - 110], outline="#333333", width=4)
    page.text(WIDTH - 130, 140, c.issuer, bold=True, align="right")
    page.text(130, 220, c.title.upper(), size=s + 6, bold=True)
    y = 310
    for text in c.paragraphs[:1]:
        y = page.paragraph(130, y, text, WIDTH - 260) + 25
    for label, value in c.fields:
        page.text(130, y, label)
        page.text(WIDTH - 130, y, value, align="right")
        page.draw.line([(130, y + s * 1.6), (WIDTH - 130, y + s * 1.6)], fill="#bbbbbb")
        y += s * 2.0
    y = _table(page, c.table, 130, y + 30, WIDTH - 260, lines="rows", dark=True)
    y += 20
    for text in c.paragraphs[1:]:
        y = page.paragraph(130, y, text, WIDTH - 260) + 14
    page.text(130, y + 10, c.warning, warning=True, bold=True)
    page.text(130, y + 200, c.signed)


def _numbered(page: Page, c: Content) -> None:
    s = page.size
    page.text(WIDTH / 2, 130, c.title, size=s + 10, bold=True, align="center")
    page.text(WIDTH / 2, 200, c.issuer, align="center")
    y = 300
    for at, (label, value) in enumerate(c.fields, start=1):
        end = page.text(160, y, f"{at}. {label}")
        start = 760
        for x in range(int(end) + 15, start - 15, 14):
            page.draw.ellipse(
                [x, y + s * 0.95, x + 3, y + s * 0.95 + 3], fill="#666666"
            )
        page.text(start, y, value)
        y += s * 1.9
    y = _table(page, c.table, 160, y + 25, WIDTH - 320, lines="none")
    y += 25
    for text in c.paragraphs:
        y = page.paragraph(160, y, text, WIDTH - 320) + 14
    page.draw.line([(160, y + 10), (WIDTH - 160, y + 10)], fill="#444444", width=2)
    page.text(160, y + 35, c.warning, warning=True)
    page.text(WIDTH - 160, y + 230, c.signed, align="right")


_LAYOUTS = [_letter, _form, _columns, _boxed, _numbered]


def _table(page, rows, x, y, width, *, lines: str, dark=False) -> float:
    if not rows:
        return y
    s, columns = page.size, len(rows[0])
    tall = s * 1.95
    edges = [x + width * at / columns for at in range(columns + 1)]
    for number, row in enumerate(rows):
        head = number == 0
        if head and dark:
            page.draw.rectangle([x, y, x + width, y + tall], fill="#3a3a3a")
        for at, cell in enumerate(row):
            if not cell:
                continue
            style = {"bold": head, "size": s - 2}
            style["color"] = "white" if head and dark else "#1a1a1a"
            last = at == columns - 1 or (columns > 3 and at >= 2)
            place = edges[at + 1] - 14 if last else edges[at] + 14
            page.text(
                place, y + s * 0.4, cell, align="right" if last else "left", **style
            )
        if lines == "all":
            for left, right in zip(edges, edges[1:], strict=False):
                page.draw.rectangle([left, y, right, y + tall], outline="#555555")
        elif lines == "rows":
            page.draw.line([(x, y + tall), (x + width, y + tall)], fill="#999999")
        y += tall
    return y
