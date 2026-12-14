"""Text Check - a cyberbullying text checker that runs on Python.

Start it with:  python3 app.py
Then open:      http://localhost:3000

The page is built on the server with Python. There is no JavaScript build
step, no account and no API key. The text you paste is used for the check
and is not saved.
"""

from __future__ import annotations

import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from textcheck.analyze import analyse_text
from textcheck.render import render_page

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
MAX_BODY_BYTES = 2_000_000


class Handler(BaseHTTPRequestHandler):
    server_version = "TextCheck/1.0"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_html(self, status: int, html: str) -> None:
        self._send(status, html.encode("utf-8"), "text/html; charset=utf-8")

    def _serve_static(self, name: str) -> None:
        # Only files that sit directly in the static folder are served.
        target = (STATIC_DIR / name).resolve()
        if target.parent != STATIC_DIR or not target.is_file():
            self._send_html(HTTPStatus.NOT_FOUND, render_page(error="Page not found."))
            return
        content_type = {
            ".css": "text/css; charset=utf-8",
        }.get(target.suffix.lower(), "application/octet-stream")
        self._send(HTTPStatus.OK, target.read_bytes(), content_type)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send_html(HTTPStatus.OK, render_page())
            return
        if path.startswith("/static/"):
            self._serve_static(path[len("/static/"):])
            return
        self._send_html(HTTPStatus.NOT_FOUND, render_page(error="Page not found."))

    def do_HEAD(self) -> None:
        self.do_GET()

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path != "/":
            self._send_html(HTTPStatus.NOT_FOUND, render_page(error="Page not found."))
            return

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_html(HTTPStatus.BAD_REQUEST, render_page(error="Send a message to check."))
            return

        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        fields = parse_qs(raw, keep_blank_values=True)
        text = (fields.get("message") or [""])[0]

        if not text.strip():
            self._send_html(
                HTTPStatus.OK,
                render_page(text="", error="Type or paste a message first."),
            )
            return

        analysis = analyse_text(text)
        self._send_html(HTTPStatus.OK, render_page(text=text, analysis=analysis))

    def log_message(self, format: str, *args: object) -> None:
        # Keep the console quiet about every request.
        return


def main() -> int:
    port = int(os.environ.get("PORT", "3000"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Text Check is running at http://localhost:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
