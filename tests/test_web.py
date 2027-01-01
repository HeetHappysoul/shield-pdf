"""The web page and its small server."""

import asyncio
import re
import socket
import threading
import time
from pathlib import Path

import httpx2 as httpx
import pytest
import uvicorn
from starlette.testclient import TestClient

from shield_pdf import opening
from shield_pdf.view import Bundle
from shield_pdf.web import server

WEB = Path(server.__file__).parent
EXAMPLES = Path(__file__).parents[1] / "examples"
OURS = {"X-Shield": "1"}


def client(demo: bool = False) -> TestClient:
    return TestClient(server.make_app(demo), base_url="http://127.0.0.1")


@pytest.mark.parametrize(
    ("name", "result"),
    [
        ("changed-amount", "Serious mismatch"),
        ("honest-scan", "No mismatch found"),
        ("poor-scan", "No mismatch found"),
    ],
)
def test_each_example_has_its_result(name, result):
    answer = client().get(f"/samples/{name}")
    assert Bundle.model_validate_json(answer.content).report.result.value == result


def test_an_upload_is_checked():
    file = (EXAMPLES / "changed-amount.pdf").read_bytes()
    answer = client().post("/check", content=file, headers=OURS)
    found = Bundle.model_validate_json(answer.content).report.findings[0]
    assert (found.on_page, found.stored) == ("4.90", "99.00")


def test_a_file_over_the_limit_is_refused(monkeypatch):
    monkeypatch.setattr(opening, "MAX_BYTES", 10)
    answer = client().post("/check", content=b"%PDF-1.7 far too long", headers=OURS)
    assert answer.status_code == 413
    assert "larger" in answer.json()["error"]


def test_another_website_cannot_send_files_or_read_answers():
    assert client().post("/check", content=b"%PDF-").status_code == 403
    assert client().get("/", headers={"host": "evil.example"}).status_code == 400


def test_a_busy_server_says_so():
    app = server.make_app(demo=False)
    app.state.slots = asyncio.Semaphore(0)
    browser = TestClient(app, base_url="http://127.0.0.1")
    answer = browser.post("/check", content=b"%PDF-", headers=OURS)
    assert answer.status_code == 429
    assert "busy" in answer.json()["error"]


def test_text_from_a_file_cannot_become_html():
    rules = client().get("/").headers["content-security-policy"]
    assert "default-src 'none'" in rules
    assert "unsafe" not in rules
    script = (WEB / "static/app.js").read_text(encoding="utf-8")
    for risky in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert risky not in script
    assert "eval(" not in script


def test_the_page_loads_nothing_from_outside():
    for name in ("index.html", "static/style.css", "static/app.js"):
        text = (WEB / name).read_text(encoding="utf-8")
        outside = set(re.findall(r"https?://[^\s\"')]+", text))
        assert outside <= {"http://www.w3.org/2000/svg"}
    assert client().get("/static/fonts/archivo.woff2").status_code == 200


def test_the_public_copy_warns_about_private_files():
    assert 'data-where="server"' in client(demo=True).get("/").text
    assert 'data-where="computer"' in client().get("/").text
    script = (WEB / "static/app.js").read_text(encoding="utf-8")
    assert "Please don't upload private files" in script


@pytest.fixture
def address():
    """A real server, because the test browser always sends whole files."""
    settings = uvicorn.Config(server.make_app(False), port=0, log_level="error")
    running = uvicorn.Server(settings)
    thread = threading.Thread(target=running.run, daemon=True)
    thread.start()
    while not running.started:
        time.sleep(0.02)
    yield running.servers[0].sockets[0].getsockname()
    running.should_exit = running.force_exit = True  # some uploads never end
    thread.join(timeout=5)


def unfinished(address) -> socket.socket:
    """An upload that promises 1000 bytes, sends five and then waits."""
    line = socket.create_connection(address, timeout=20)
    line.sendall(
        b"POST /check HTTP/1.1\r\nHost: 127.0.0.1\r\nX-Shield: 1\r\n"
        b"Content-Length: 1000\r\n\r\n%PDF-"
    )
    return line


def test_unfinished_uploads_do_not_block_others(address):
    waiting = [unfinished(address) for _ in range(server.AT_ONCE + 1)]
    time.sleep(0.3)
    url = f"http://127.0.0.1:{address[1]}/check"
    answer = httpx.post(url, content=b"not a pdf", headers=OURS, timeout=60)
    assert answer.status_code == 200
    for line in waiting:
        line.close()


def test_an_upload_that_never_ends_is_stopped(address, monkeypatch):
    monkeypatch.setattr(server, "UPLOAD_SECONDS", 0.5, raising=False)
    with unfinished(address) as line:
        line.settimeout(5)
        answer = line.recv(4096)
    assert b" 408 " in answer
