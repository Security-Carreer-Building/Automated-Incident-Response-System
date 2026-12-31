import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, payload: dict[str, object]) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"status": "ok"})
        elif self.path == "/error":
            print("ERROR demo API simulated failure", flush=True)
            self._send(500, {"status": "simulated error"})
        else:
            self._send(200, {"service": "air-demo-api"})

    def log_message(self, format: str, *args: object) -> None:
        print(format % args, flush=True)


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
