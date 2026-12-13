"""A small local REST API that serves the student test-score dataset (standard library only).

No public API publishes student test scores, so Task 2 fetches from this one.
Run it on its own to point any client at it:

    python mock_scores_api.py --port 8000
    curl http://127.0.0.1:8000/api/students
"""
from __future__ import annotations

import argparse
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path(__file__).parent / "data" / "students.json"
ROUTE = "/api/students"


def _handler(payload: bytes) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
            if self.path.rstrip("/") != ROUTE:
                self.send_error(404, "Not found")
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args) -> None:  # keep the demo output clean
            pass

    return Handler


def start_server(port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """Serve on 127.0.0.1 in a background thread. Port 0 picks a free port."""
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler(DATA.read_bytes()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}{ROUTE}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Serve data/students.json as a JSON API")
    parser.add_argument("--port", type=int, default=8000)
    srv, url = start_server(parser.parse_args().port)
    print(f"Serving {url} (Ctrl+C to stop)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
