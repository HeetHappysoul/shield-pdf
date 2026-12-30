"""The small server behind the web page. It hands out the page and checks one upload at
a time per slot. It never opens a PDF itself: the worker process does that."""

import asyncio
import os
import tempfile
from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from shield_pdf import opening
from shield_pdf.worker import scan_safely

HERE = Path(__file__).parent
SAMPLES = ("changed-amount", "honest-scan", "poor-scan")
AT_ONCE = 2  # each check uses several cores
UPLOADS_AT_ONCE = 20  # so at most 600 MB wait on the disk
UPLOAD_SECONDS = 120  # 30 MB at 2 Mbit a second
HEADERS = {
    # The page may load its own files and nothing else, so text from a PDF can't run.
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; "
    "style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' blob:; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-cache",
}


class SafeHeaders:
    """Puts HEADERS on every answer."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def with_headers(message):
            if message["type"] == "http.response.start":
                extra = [(k.lower().encode(), v.encode()) for k, v in HEADERS.items()]
                message["headers"] = [*message["headers"], *extra]
            await send(message)

        await self.app(scope, receive, with_headers)


async def home(request: Request) -> Response:
    page = (HERE / "index.html").read_text(encoding="utf-8")
    where = "server" if request.app.state.demo else "computer"
    return HTMLResponse(page.replace("{{where}}", where))


async def sample(request: Request) -> Response:
    name = request.path_params["name"]
    if name not in SAMPLES:
        return JSONResponse({"error": "There is no such example."}, 404)
    file = HERE / "samples" / f"{name}.json.gz"
    return FileResponse(
        file, media_type="application/json", headers={"Content-Encoding": "gzip"}
    )


async def check(request: Request) -> Response:
    # Another website can't send this header without asking, and nobody answers it.
    if request.headers.get("x-shield") != "1":
        return JSONResponse({"error": "Use the page to check a file."}, 403)
    slots, uploads = request.app.state.slots, request.app.state.uploads
    if slots.locked() or uploads.locked():
        return _busy()
    # The upload is deleted as soon as the check ends.
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "upload.pdf"
        # A slow upload takes no place from the checks.
        async with uploads:
            if problem := await _receive(request, path):
                return problem
        if slots.locked():
            return _busy()
        async with slots:
            result = await asyncio.to_thread(scan_safely, path)
    return Response(result.model_dump_json(), media_type="application/json")


async def _receive(request: Request, path: Path) -> Response | None:
    """Saves the upload. Returns an answer only if something is wrong with it."""
    size = 0
    try:
        async with asyncio.timeout(UPLOAD_SECONDS):
            with path.open("wb") as file:
                async for part in request.stream():
                    size += len(part)
                    if size > opening.MAX_BYTES:
                        text = "This file is larger than 30 MB. Shield can't check it."
                        return JSONResponse({"error": text}, 413)
                    file.write(part)
    except TimeoutError:
        text = "The upload took too long, so Shield stopped it. Please try again."
        return JSONResponse({"error": text}, 408)
    return None


def _busy() -> Response:
    text = "Shield is busy with other files. Try again in a minute."
    return JSONResponse({"error": text}, 429)


def make_app(demo: bool) -> Starlette:
    """The app. `demo` is the public copy, which runs on a server."""
    ours = ["*"] if demo else ["127.0.0.1", "localhost"]
    app = Starlette(
        routes=[
            Route("/", home),
            Route("/samples/{name}", sample),
            Route("/check", check, methods=["POST"]),
            Mount("/static", StaticFiles(directory=HERE / "static")),
        ],
        middleware=[
            Middleware(SafeHeaders),
            Middleware(TrustedHostMiddleware, allowed_hosts=ours),
        ],
    )
    app.state.demo = demo
    app.state.slots = asyncio.Semaphore(AT_ONCE)
    app.state.uploads = asyncio.Semaphore(UPLOADS_AT_ONCE)
    return app


app = make_app(demo=os.environ.get("SHIELD_DEMO") == "1")
