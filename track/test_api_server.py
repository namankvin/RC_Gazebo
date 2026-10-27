"""
track/test_api_server.py - Standalone Mock API Server for Testing & Verification
================================================================================
Runs a lightweight HTTP server on port 3000 (default) with standard library http.server (no pip packages needed).
Matches Next.js app/api/telemetry/route.ts endpoint:
- POST /api/telemetry : Receives car coordinates, velocities, tunnel states, and lap progress.
- GET  /api/telemetry : Returns the current state of all cars as JSON.
- GET  /              : Simple health check and active car table.
"""

import sys
import json
import time
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler

car_store = {}
last_logged_status = {}

class TelemetryHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress default noisy access logs
        return

    def _send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        if self.path.startswith('/api/telemetry'):
            self._send_json(car_store)
        elif self.path == '/health' or self.path == '/':
            self._send_json({
                "status": "online",
                "service": "SmashKart Test API Server",
                "cars_tracked": len(car_store),
                "cars": car_store
            })
        else:
            self._send_json({"error": "Not Found", "path": self.path}, 404)

    def do_POST(self):
        if not self.path.startswith('/api/telemetry'):
            self._send_json({"error": "Unknown endpoint"}, 404)
            return

        content_length = int(self.headers.get('Content-Length', 0))
        post_body = self.rfile.read(content_length)

        try:
            data = json.loads(post_body.decode('utf-8'))
        except json.JSONDecodeError as e:
            self._send_json({"error": f"Invalid JSON: {e}"}, 400)
            return

        # Support single car dict or list of cars
        items = data if isinstance(data, list) else [data]

        for item in items:
            car_name = item.get("car")
            if not car_name:
                continue

            status = item.get("status", "UNKNOWN")
            x_px = item.get("x_px")
            y_px = item.get("y_px")
            x_m = item.get("x_m")
            y_m = item.get("y_m")
            speed = item.get("speed", 0.0)
            progress = item.get("progress", 0.0)
            lap = item.get("lap", 0)
            in_tunnel = item.get("in_tunnel", False)
            tunnel_event = item.get("tunnel_event", "none")

            # Store in state
            car_store[car_name] = item

            # Log state transitions cleanly to console
            prev_status = last_logged_status.get(car_name)
            if prev_status != status:
                last_logged_status[car_name] = status
                tag = "[VISIBLE]" if status == "VISIBLE" else "[ENTERING]" if status == "ENTERING_TUNNEL" else "[IN_TUNNEL]" if status == "IN_TUNNEL" else "[EXITING]"
                print(f"[{time.strftime('%H:%M:%S')}] {tag:<11} {car_name:<11} Status: {status:<15} "
                      f"Tunnel: {str(in_tunnel):<5} Event: {tunnel_event:<6} Lap: {lap} Prog: {progress:5.1f}%")
            elif status == "VISIBLE" and (time.time() % 2 < 0.1):  # periodic position log
                print(f"[{time.strftime('%H:%M:%S')}] [POS]       {car_name:<11} Pos: ({x_px}, {y_px})px / ({x_m}, {y_m})m Speed: {speed:.2f}m/s")

        self._send_json({"status": "ok", "received": len(items)})


def run(port=3000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, TelemetryHandler)
    print("=" * 70)
    print(f"SmashKart Test API Server listening at http://localhost:{port}/api/telemetry")
    print(f"Matches Next.js API route specification.")
    print("Press Ctrl+C to terminate server.")
    print("=" * 70)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
        httpd.server_close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Run SmashKart Test Telemetry API Server")
    parser.add_argument("--port", type=int, default=3000, help="Server port (default: 3000)")
    args = parser.parse_args()
    run(args.port)
