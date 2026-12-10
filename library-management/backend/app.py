"""Athenaeum Library Management Backend Entrypoint & HTTP Server."""

import argparse
import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from controllers.library_controller import LibraryController
from services.library_service import create_seeded_service


def serve_library(port: int = 8080):
    """Starts a local HTTP server serving frontend/ and RESTful /api endpoints."""
    controller = LibraryController(create_seeded_service())
    frontend_dir = BACKEND_ROOT.parent / "frontend"

    class LibraryHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(frontend_dir), **kwargs)

        def _send_json(self, status: int, data: Any):
            raw = json.dumps(data).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path.startswith("/api/"):
                status, data = controller.handle_request("GET", self.path)
                self._send_json(status, data)
                return
            super().do_GET()

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            status, data = controller.handle_request("POST", self.path, body)
            self._send_json(status, data)

    server = ThreadingHTTPServer(("127.0.0.1", port), LibraryHandler)
    print(f"Athenaeum LMS running at http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Athenaeum Library Management Backend")
    parser.add_argument("--serve", action="store_true", help="Run REST API & static HTTP server")
    parser.add_argument("--port", type=int, default=8080, help="HTTP server port")
    args = parser.parse_args()
    if args.serve:
        serve_library(args.port)
