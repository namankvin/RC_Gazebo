"""
run_web.py - Integrated Web Dashboard, Telemetry Hub & All-Day Leaderboard API Server
=====================================================================================
Launches:
1. HTTP Web Server on port 3000 (serving web/ UI dashboard & REST API)
   - /api/leaderboard (GET: list/search, POST: add race result)
   - /api/stats (GET: total racers, fastest lap/race)
   - /api/clear-leaderboard (POST: reset)
2. Zero-Lag WebSocket Telemetry Broadcaster on port 8080 (ws://localhost:8080)
   - Relays 60 FPS car telemetry to all connected dashboard and projector screens
3. Automatically opens browser to http://localhost:3000
"""

import sys
import os
import time
import json
import asyncio
import threading
import webbrowser
import http.server
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import websockets

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from web.leaderboard_db import db

WEB_DIR = ROOT_DIR / "web"
HTTP_PORT = 3000
WS_PORT = 8080

# Keep track of all connected WebSocket clients
connected_clients = set()
clients_lock = threading.Lock()
packets_relayed = 0

class CustomHTTPHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, format, *args):
        # Suppress routine static asset access logs
        return

    def end_headers(self):
        # Ensure CORS headers for local dev
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/leaderboard':
            qs = parse_qs(parsed.query)
            q = qs.get('q', [None])[0]
            laps = qs.get('laps', [None])[0]
            data = db.get_leaderboard(search_query=q, target_laps=laps)
            payload = json.dumps(data).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if parsed.path == '/api/stats':
            stats = db.get_stats()
            payload = json.dumps(stats).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        if parsed.path == '/api/leaderboard':
            try:
                body = json.loads(post_data.decode('utf-8'))
                entry = db.add_entry(
                    player_name=body.get('player_name', 'Anonymous Driver'),
                    car_name=body.get('car_name', 'Car 1 Red'),
                    car_color=body.get('car_color', '#EF4444'),
                    target_laps=body.get('target_laps', 3),
                    total_time_sec=body.get('total_time_sec', 0.0),
                    best_lap_sec=body.get('best_lap_sec', None)
                )
                print(f"[Leaderboard] Saved record: {entry['player_name']} ({entry['car_name']}) -> {entry['total_time_str']} (Rank #{entry.get('rank', '-')})")
                payload = json.dumps({"status": "success", "entry": entry}).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            except Exception as e:
                err = json.dumps({"status": "error", "message": str(e)}).encode('utf-8')
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return

        if parsed.path == '/api/leaderboard/update':
            try:
                body = json.loads(post_data.decode('utf-8'))
                entry_id = body.get('id')
                if not entry_id:
                    raise ValueError("Missing 'id' parameter for update")
                entry = db.update_entry(
                    entry_id=entry_id,
                    player_name=body.get('player_name', 'Anonymous Driver'),
                    car_name=body.get('car_name', 'Car 1 Red'),
                    car_color=body.get('car_color', '#EF4444'),
                    target_laps=body.get('target_laps', 3),
                    total_time_sec=body.get('total_time_sec', 0.0),
                    best_lap_sec=body.get('best_lap_sec', None)
                )
                print(f"[Leaderboard] Updated record #{entry_id}: {entry['player_name']} -> {entry['total_time_str']}")
                payload = json.dumps({"status": "success", "entry": entry}).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            except Exception as e:
                err = json.dumps({"status": "error", "message": str(e)}).encode('utf-8')
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return

        if parsed.path == '/api/leaderboard/delete':
            try:
                body = json.loads(post_data.decode('utf-8')) if post_data else {}
                entry_id = body.get('id')
                if not entry_id:
                    # Check query string
                    qs = parse_qs(parsed.query)
                    entry_id = qs.get('id', [None])[0]
                if not entry_id:
                    raise ValueError("Missing 'id' parameter for deletion")
                res = db.delete_entry(entry_id)
                print(f"[Leaderboard] Deleted record #{entry_id}")
                payload = json.dumps({"status": "success", "result": res}).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return
            except Exception as e:
                err = json.dumps({"status": "error", "message": str(e)}).encode('utf-8')
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return

        if parsed.path == '/api/clear-leaderboard':
            res = db.clear_all()
            payload = json.dumps(res).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_response(404)
        self.end_headers()

def run_http_server():
    server_address = ('0.0.0.0', HTTP_PORT)
    httpd = http.server.ThreadingHTTPServer(server_address, CustomHTTPHandler)
    print(f"[HTTP Server] Serving web dashboard & API at: http://localhost:{HTTP_PORT}")
    try:
        httpd.serve_forever()
    except Exception:
        pass

async def ws_handler(websocket):
    global packets_relayed
    with clients_lock:
        connected_clients.add(websocket)
        total_now = len(connected_clients)

    client_ip = getattr(websocket, 'remote_address', ('unknown', 0))[0]

    try:
        async for message in websocket:
            packets_relayed += 1
            # Broadcast incoming packet from hybrid_tracking.py or web clients to all other connected clients
            with clients_lock:
                recipients = [ws for ws in connected_clients if ws != websocket]

            if recipients:
                try:
                    websockets.broadcast(recipients, message)
                except Exception:
                    pass
    except websockets.exceptions.ConnectionClosed:
        pass
    except Exception:
        pass
    finally:
        with clients_lock:
            connected_clients.discard(websocket)

async def run_ws_server():
    print(f"[WebSocket Hub] Listening for telemetry on: ws://127.0.0.1:{WS_PORT} and ws://localhost:{WS_PORT}")
    async with websockets.serve(ws_handler, "", WS_PORT):
        await asyncio.Future()  # run forever

def main():
    print("=" * 68)
    print("       SMASHKARTS LIVE RACING RADAR & LEADERBOARD SERVER        ")
    print("=" * 68)
    print(f" Web Dashboard:     http://localhost:{HTTP_PORT}")
    print(f" Event Leaderboard: http://localhost:{HTTP_PORT}/leaderboard.html")
    print(f" Telemetry Stream:  ws://localhost:{WS_PORT}")
    print(f" Target Folder:     {WEB_DIR}")
    print("=" * 68)

    # 1. Start HTTP Server in background thread
    http_thread = threading.Thread(target=run_http_server, daemon=True)
    http_thread.start()

    # 2. Wait a fraction of a second and auto-launch default browser
    def open_browser():
        time.sleep(0.8)
        try:
            webbrowser.open(f"http://localhost:{HTTP_PORT}")
        except Exception:
            pass

    threading.Thread(target=open_browser, daemon=True).start()

    # 3. Run Asyncio WebSocket Server in main thread
    try:
        asyncio.run(run_ws_server())
    except KeyboardInterrupt:
        print("\n[Server] Stopping Web & WebSocket Server. Good race!")

if __name__ == '__main__':
    main()
