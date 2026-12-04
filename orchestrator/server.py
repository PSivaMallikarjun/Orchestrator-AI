from __future__ import annotations

import argparse
import ipaddress
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .demo_data import api_response
from .simulation import DemoSimulation


PROJECT_ROOT = Path(__file__).resolve().parent.parent
STATIC_ROOT = (PROJECT_ROOT / "static").resolve()
MAX_REQUEST_BYTES = 4096


class DashboardServer(ThreadingHTTPServer):
    def __init__(self, address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler]) -> None:
        super().__init__(address, handler_class)
        self.simulation = DemoSimulation()


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = "OrchestratorAIDemo/0.1"

    def do_GET(self) -> None:
        route = urlsplit(self.path).path
        if route.startswith("/api/"):
            status, payload = api_response(route)
            if route == "/api/overview":
                payload["simulation"] = self.server.simulation.snapshot()
            self._send_json(status, payload)
            return
        self._send_static(route)

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/api/simulation/commands":
            self._send_json(404, {"error": "Not found"})
            return
        content_type = self.headers.get_content_type()
        if content_type != "application/json":
            self._send_json(415, {"error": "Content-Type must be application/json"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid Content-Length"})
            return
        if length <= 0 or length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Request body must be between 1 and 4096 bytes"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            event = self.server.simulation.simulate_request(payload)
        except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
            self._send_json(400, {"error": str(exc)})
            return
        self._send_json(
            200,
            {
                "simulation": event,
                "message": "Simulation only. No command was sent to any device.",
            },
        )

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self._security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, route: str) -> None:
        relative = "index.html" if route == "/" else unquote(route).lstrip("/")
        candidate = (STATIC_ROOT / relative).resolve()
        try:
            candidate.relative_to(STATIC_ROOT)
        except ValueError:
            self._send_json(404, {"error": "Not found"})
            return
        if not candidate.is_file():
            self._send_json(404, {"error": "Not found"})
            return
        try:
            body = candidate.read_bytes()
        except OSError:
            self._send_json(500, {"error": "Could not read dashboard asset"})
            return
        content_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if content_type.startswith("text/") or content_type in {"application/javascript", "application/json"}:
            content_type += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self._security_headers()
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'")
        self.send_header("Cache-Control", "no-store")

    def log_message(self, format: str, *args: object) -> None:
        print("%s - %s" % (self.address_string(), format % args))


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    try:
        loopback = ipaddress.ip_address(host).is_loopback
    except ValueError as exc:
        raise ValueError("Host must be a loopback IP address; remote network binding is disabled.") from exc
    if not loopback:
        raise ValueError("Host must be a loopback IP address; remote network binding is disabled.")

    server = DashboardServer((host, port), DashboardHandler)
    print(f"Orchestrator-AI simulation running at http://{host}:{server.server_port}")
    print("Synthetic data and simulated controls only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard.")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the local read-only hydro operations simulation.")
    parser.add_argument("--host", default="127.0.0.1", help="Loopback IP only (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Local port (default: 8000).")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535.")
    try:
        serve(args.host, args.port)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
