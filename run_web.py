"""
run_web.py - Integrated Web Dashboard & Telemetry Broadcast Server
====================================================================
Launches:
1. HTTP Static Web Server on port 3000 (serving web/ UI dashboard)
2. Zero-Lag WebSocket Telemetry Broadcaster on port 8080 (ws://localhost:8080)
   - Receives live telemetry from track/hybrid_tracking.py
   - Instantly broadcasts to all connected web clients in < 0.1ms
3. Automatically opens browser to http://localhost:3000
"""

import sys
import os
import time
import asyncio
import threading
import webbrowser
import http.server
from pathlib import Path
import websockets

ROOT_DIR = Path(__file__).resolve().parent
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

def run_http_server():
    server_address = ('0.0.0.0', HTTP_PORT)
    httpd = http.server.ThreadingHTTPServer(server_address, CustomHTTPHandler)
    print(f"[HTTP Server] Serving web dashboard at: http://localhost:{HTTP_PORT}")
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
    print(f"[WebSocket Hub] Client connected: {client_ip} (Total Active: {total_now})")

    try:
        async for message in websocket:
            packets_relayed += 1
            # Broadcast incoming packet from hybrid_tracking.py to all web browser clients
            with clients_lock:
                recipients = [ws for ws in connected_clients if ws != websocket]

            if recipients:
                try:
                    websockets.broadcast(recipients, message)
                    if packets_relayed % 60 == 0:
                        print(f"[WebSocket Hub] Relayed {packets_relayed} packets -> {len(recipients)} dashboard client(s)")
                except Exception:
                    pass
    except websockets.exceptions.ConnectionClosed:
        pass
    except Exception:
        pass
    finally:
        with clients_lock:
            connected_clients.discard(websocket)
            remaining = len(connected_clients)
        print(f"[WebSocket Hub] Client disconnected (Remaining: {remaining})")

async def run_ws_server():
    print(f"[WebSocket Hub] Listening for telemetry on: ws://127.0.0.1:{WS_PORT} and ws://localhost:{WS_PORT}")
    async with websockets.serve(ws_handler, "", WS_PORT):
        await asyncio.Future()  # run forever

def main():
    print("=" * 68)
    print("       SMASHKARTS LIVE RACING RADAR & LEADERBOARD SERVER        ")
    print("=" * 68)
    print(f" Web Dashboard:     http://localhost:{HTTP_PORT}")
    print(f" Telemetry Stream:  ws://localhost:{WS_PORT}")
    print(f" Target Folder:     {WEB_DIR}")
    print("=" * 68)

    # 1. Start HTTP Server in background thread
    http_thread = threading.Thread(target=run_http_server, daemon=True)
    http_thread.start()

    time.sleep(0.5)

    # 2. Open default browser
    if "--no-browser" not in sys.argv:
        print("[Launcher] Opening dashboard in browser...")
        try:
            webbrowser.open(f"http://localhost:{HTTP_PORT}")
        except Exception:
            pass

    # 3. Start WebSocket Server in main event loop
    try:
        asyncio.run(run_ws_server())
    except KeyboardInterrupt:
        print("\n[Server] Shutting down cleanly. Goodbye!")

if __name__ == "__main__":
    main()
