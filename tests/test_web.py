"""The web page, without a browser."""

import base64
import re
from pathlib import Path
from xml.etree import ElementTree

import pytest
from streamlit.testing.v1 import AppTest

from shield_pdf.report import Finding, Result
from shield_pdf.view import PageView
from shield_pdf.web import drawing

APP = str(Path(__file__).parents[1] / "src/shield_pdf/web/app.py")


def finding(**new) -> Finding:
    base = {
        "page": 1,
        "level": Result.SERIOUS,
        "what": "changed",
        "kind": "amount",
        "on_page": "4.90",
        "stored": "99.00",
        "reason": "",
        "box": (0.4, 0.4, 0.5, 0.42),
    }
    return Finding(**(base | new))


def test_text_from_a_file_cannot_become_html():
    evil = "<script>alert(1)</script>"
    page = PageView(
        number=1, width=100, height=140, jpeg="", words=[(evil, (0.4, 0.4, 0.5, 0.42))]
    )
    html = drawing.pair(page, [finding(stored=evil)], finding(stored=evil))
    images = re.findall(r"base64,([A-Za-z0-9+/=]+)", html)
    inside = " ".join(base64.b64decode(i).decode("latin-1") for i in images)
    assert "<script" not in html
    assert "<script" not in inside
    assert "&lt;script" in html
    assert "&lt;script" in inside


@pytest.mark.parametrize(
    ("button", "result"),
    [
        ("pick-changed-amount", "Serious mismatch"),
        ("pick-honest-scan", "No mismatch found"),
        ("pick-poor-scan", "No mismatch found"),
    ],
)
def test_each_sample_shows_its_result(button, result):
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.button(key=button).click().run()
    assert not app.exception
    shown = " ".join(str(h.proto.body) for h in app.get("html"))
    assert f"<h2>{result}</h2>" in shown


def test_the_public_demo_asks_for_no_private_files(monkeypatch):
    monkeypatch.setenv("SHIELD_DEMO", "1")
    app = AppTest.from_file(APP, default_timeout=60).run()
    shown = " ".join(str(h.proto.body) for h in app.get("html"))
    assert "upload private files" in shown


def test_control_characters_do_not_blank_the_picture():
    page = PageView(
        number=1, width=100, height=100, jpeg="", words=[("4\x01.\x1f9", (0, 0, 1, 1))]
    )
    html = drawing.pair(page, [finding(stored="\x07")])
    pictures = re.findall(r"svg\+xml;base64,([\w+/=]+)", html)
    assert pictures
    for picture in pictures:
        ElementTree.fromstring(base64.b64decode(picture))
