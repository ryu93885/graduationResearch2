"""A local HTTP server that imitates the RSNA file server, so the tests run offline."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest


class FileServerHandler(BaseHTTPRequestHandler):
    files: dict[str, bytes] = {}
    honour_range = True
    drop_first_n = 0  # close the connection mid-body for the first N requests
    fail_first_n = 0  # answer HTTP 503 to the first N requests
    requests_seen = 0

    def log_message(self, *args):  # keep the test output quiet
        pass

    def do_GET(self):
        cls = type(self)
        cls.requests_seen += 1
        payload = cls.files.get(self.path)
        if payload is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if cls.requests_seen <= cls.fail_first_n:
            self.send_response(503)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        start = 0
        rng = self.headers.get("Range")
        if rng and cls.honour_range:
            start = int(rng.split("=")[1].split("-")[0])
            if start >= len(payload):
                self.send_response(416)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{len(payload) - 1}/{len(payload)}")
        else:
            self.send_response(200)
        body = payload[start:]
        self.send_header("Content-Length", str(len(body)))
        self.send_header("ETag", '"test"')
        self.end_headers()
        if cls.requests_seen <= cls.fail_first_n + cls.drop_first_n:
            self.wfile.write(body[: len(body) // 3])
            self.wfile.flush()
            self.connection.shutdown(2)
            return
        self.wfile.write(body)


@pytest.fixture
def file_server():
    """Yield ``(base_url, handler_class)``. Put files in ``handler_class.files``."""
    handler = type("H", (FileServerHandler,), {"files": {}, "honour_range": True, "drop_first_n": 0,
                                               "fail_first_n": 0, "requests_seen": 0})
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", handler
    srv.shutdown()
    srv.server_close()
