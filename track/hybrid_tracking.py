"""
track/hybrid_tracking.py - Live OpenCV Tracking Node & Telemetry Streamer
=========================================================================
Core Philosophy:
- OpenCV acts as a pure physical sensor.
- The camera observes the Right Half of the circuit (calibrated via 4 ArUco markers).
- Detects car roofs using HSV color segmentation and corrects for camera parallax.
- Snaps coordinates to the dense centerline to compute progress, speed, heading, and laps.
- CRITICAL RULE:
    * When a car IS detected on the camera: sends real-time coordinates & telemetry.
    * When a car IS NOT detected (e.g. driving through the unobserved tunnel):
      OpenCV sends NOTHING for that car.
    * OpenCV does NOT manage tunnel state machines, portals, or fake dead-reckoning.
    * The website dashboard automatically detects missing coordinates and displays
      the car inside the tunnel until it re-emerges and OpenCV resumes sending telemetry.
"""

import cv2
import json
import time
import queue
import argparse
import threading
import sys
import struct
import random
import numpy as np
from pathlib import Path
from websockets.sync.client import connect

# Ensure track directory is in sys.path
_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from hybrid_config import (
    P, CAMERA_INDEX, CAM_W, CAM_H, W, H, PX_PER_M,
    CAR_CONFIGS, COLORS, pixel_to_xy, camera,
    API_ENDPOINT, SEAM_X_PX, load_right_homography,
    ESP_SERIAL_PORT, ESP_BAUDRATE
)
from powerup_manager import PowerUpManager

# ---------------------------------------------------------------------------
# 1. Zero-Lag Background WebSocket Telemetry Client
# ---------------------------------------------------------------------------
class AsyncHttpTelemetryClient:
    """Zero-lag background WebSocket client.
    Connects to 127.0.0.1 directly to prevent Windows IPv6 DNS timeouts.
    Main OpenCV loop hands off packets in < 0.001ms without blocking.
    """
    def __init__(self, endpoint_url="ws://127.0.0.1:8080", max_queue=40):
        url = endpoint_url
        if "localhost" in url:
            url = url.replace("localhost", "127.0.0.1")
        if url.startswith("http://"):
            url = "ws://" + url[7:]
        elif url.startswith("https://"):
            url = "wss://" + url[8:]
        self.endpoint_url = url
        self.queue = queue.Queue(maxsize=max_queue)
        self.running = True
        self.last_status = "INITIALIZING"
        self.packets_sent = 0

        self.worker = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker.start()

    def send(self, payload_dict):
        try:
            self.queue.put_nowait(payload_dict)
        except queue.Full:
            try:
                self.queue.get_nowait()
                self.queue.put_nowait(payload_dict)
            except Exception:
                pass

    def _worker_loop(self):
        print(f"[WebSocket] Background streamer started for: {self.endpoint_url}")
        while self.running:
            try:
                with connect(self.endpoint_url, close_timeout=2, open_timeout=2) as ws:
                    self.last_status = "WS CONNECTED"
                    print(f"[WebSocket] Connected to {self.endpoint_url} (Live Telemetry Streaming Active)")

                    while self.running:
                        try:
                            payload = self.queue.get(timeout=0.1)
                        except queue.Empty:
                            continue

                        data_str = json.dumps(
                            payload,
                            default=lambda o: o.item() if hasattr(o, 'item') else float(o)
                        )
                        ws.send(data_str)
                        self.packets_sent += 1
                        self.last_status = "WS CONNECTED"
                        self.queue.task_done()
            except Exception as e:
                self.last_status = f"WS DISCONNECTED: {e}"
                for _ in range(10):
                    if not self.running:
                        return
                    time.sleep(0.1)

    def stop(self):
        self.running = False


# ---------------------------------------------------------------------------
# 2. Zero-Lag Threaded Camera Reader
# ---------------------------------------------------------------------------
class FreshFrameReader:
    """Consumes DirectShow frames in a background thread to prevent frame buffering lag."""
    def __init__(self, cap):
        self.cap = cap
        self.frame = None
        self.running = True
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()

    def _update(self):
        while self.running:
            ok, frame = self.cap.read()
            if ok:
                with self.lock:
                    self.frame = frame
            else:
                time.sleep(0.005)

    def read(self):
        with self.lock:
            if self.frame is not None:
                return True, self.frame
            return False, None

    def release(self):
        self.running = False
        time.sleep(0.05)
        try:
            self.cap.release()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# 3. Zero-Lag ESP-NOW Serial Broadcaster (Desk ESP32 USB Bridge)
# ---------------------------------------------------------------------------
try:
    import serial
    import serial.tools.list_ports
    HAS_PYSERIAL = True
except ImportError:
    HAS_PYSERIAL = False

class ESPNowSerialBroadcaster:
    """Zero-Lag USB Serial Broadcaster for Desk ESP32 Transmitter.
    Auto-detects USB-UART COM port or takes custom port.
    Sends 9-byte binary packet:
      [0xAA, 0x55, P1_car, P2_car, P3_car, P1_pow, P2_pow, P3_pow, Checksum]
    """
    def __init__(self, port="auto", baudrate=115200):
        self.port_name = port
        self.baudrate = baudrate
        self.ser = None
        self.last_status = "STANDBY"
        self.packets_sent = 0
        self.mgr = PowerUpManager()

        if not HAS_PYSERIAL:
            self.last_status = "NO PYSERIAL"
            print("[ESP-NOW Serial] Notice: 'pyserial' not installed. Run 'pip install pyserial' to enable USB broadcast.")
            return

        if self.port_name and str(self.port_name).lower() != "none":
            self._connect()

    def _connect(self):
        target_port = self.port_name
        if target_port == "auto" or target_port is None:
            target_port = self._auto_detect_port()

        if not target_port:
            self.last_status = "NO PORT FOUND"
            print("[ESP-NOW Serial] No ESP32 / USB-Serial adapter detected on COM ports. (ESP broadcast standby).")
            return

        try:
            self.ser = serial.Serial(target_port, self.baudrate, timeout=0.01, write_timeout=0.01)
            self.last_status = f"CONNECTED ({target_port})"
            self.port_name = target_port
            print(f"[ESP-NOW Serial] Connected to Desk ESP32 on {target_port} @ {self.baudrate} baud")
        except Exception as e:
            self.last_status = f"ERR: {e}"
            print(f"[ESP-NOW Serial] Could not open {target_port}: {e}")
            self.ser = None

    def _auto_detect_port(self):
        """Auto-detects common ESP32 / CH340 / CP210x USB UART adapters."""
        try:
            ports = list(serial.tools.list_ports.comports())
            for p in ports:
                desc = (p.description or "").lower()
                hwid = (p.hwid or "").lower()
                if any(k in desc or k in hwid for k in ["ch340", "cp210", "ftdi", "usb serial", "uart", "esp"]):
                    return p.device
            if ports:
                return ports[0].device
        except Exception:
            pass
        return None

    @property
    def current_powerups(self):
        p1, p2, p3 = self.mgr.last_ranking
        return [self.mgr.get_powerup(p1), self.mgr.get_powerup(p2), self.mgr.get_powerup(p3)]

    @property
    def last_ranking(self):
        return self.mgr.last_ranking

    def randomize_powerups(self):
        """Debug helper to grant a random power-up to all cars."""
        for cid in [1, 2, 3]:
            self.mgr.cars[cid]["powerup"] = random.randint(1, 4)
        print("[Power-Up Hotkey] Assigned new random power-ups to all cars!")

    def get_car_powerup(self, car_name):
        """Returns 0 (empty) or 1..4 (holding) for the car."""
        CAR_IDS = {"Car 1 Red": 1, "Car 2 Blue": 2, "Car 3 Orange": 3, "Car 3 Green": 3}
        cid = CAR_IDS.get(car_name, 1)
        return self.mgr.get_powerup(cid)

    def update_and_send(self, cars_dict):
        """Updates checkpoints at 30% and 70%, checks for used power-ups, and transmits 9-byte packet."""
        CAR_IDS = {"Car 1 Red": 1, "Car 2 Blue": 2, "Car 3 Orange": 3, "Car 3 Green": 3}

        # 1. Update progress for each car (evaluates 30% & 70% checkpoint box rules)
        for name, state in cars_dict.items():
            cid = CAR_IDS.get(name)
            if cid:
                self.mgr.update_progress(cid, state.get("lap", 0), state.get("progress", 0.0))

        # 2. Check for incoming signals from Desk ESP (e.g. car triggered power-up via radio)
        if self.ser:
            self.mgr.process_incoming_serial(self.ser)

        # 3. Sort cars descending by: (lap * 100 + progress)
        sorted_cars = sorted(
            cars_dict.items(),
            key=lambda item: (item[1].get("lap", 0) * 100.0 + item[1].get("progress", 0.0)),
            reverse=True
        )

        p1_car = CAR_IDS.get(sorted_cars[0][0], 1) if len(sorted_cars) > 0 else 1
        p2_car = CAR_IDS.get(sorted_cars[1][0], 2) if len(sorted_cars) > 1 else 2
        p3_car = CAR_IDS.get(sorted_cars[2][0], 3) if len(sorted_cars) > 2 else 3

        # 4. Build 9-byte packet (power-ups are 0 if empty, or 1..4 if holding)
        packet, _ = self.mgr.build_packet(p1_car, p2_car, p3_car)

        # 5. Transmit over USB Serial in < 0.8 ms
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(packet)
                self.packets_sent += 1
            except Exception as e:
                self.last_status = f"WRITE ERR: {e}"
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None

    def close(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass


# ---------------------------------------------------------------------------
# 4. Main Pure-Sensor Tracker
# ---------------------------------------------------------------------------
class PureSensorTracker:
    def __init__(self, endpoint_url=API_ENDPOINT, camera_index=CAMERA_INDEX, serial_port=ESP_SERIAL_PORT):
        self.endpoint_url = endpoint_url
        self.camera_index = camera_index
        self.serial_port = serial_port

        # Load reference image and homography
        self.ref = cv2.imread(str(P / 'track_reference.png'))
        if self.ref is None:
            self.ref = np.zeros((H, W, 3), dtype=np.uint8)

        self.Hlive, self.h_source_name = load_right_homography()
        print(f"[Tracker] Loaded 4-ArUco Homography Matrix from: {self.h_source_name}")

        # Load centerline & cumulative progress
        self.line = None
        self.cum = None
        self.lap_length = 0.0

        centerline_path = P / 'dense_centerline.npy'
        if not centerline_path.exists():
            centerline_path = P / 'centerline_points.npy'

        if centerline_path.exists():
            self.line = np.load(centerline_path)
            print(f"[Tracker] Loaded Centerline: {len(self.line)} points")

        cum_path = P / 'cumulative_distance.npy'
        lap_len_path = P / 'lap_length.npy'
        if cum_path.exists() and lap_len_path.exists():
            self.cum = np.load(cum_path)
            self.lap_length = float(np.load(lap_len_path))
            print(f"[Tracker] Loaded Lap Geometry: length={self.lap_length:.1f} px")

        # Load Track Mask (painted boundary corridor)
        mask_path = P / 'track_mask.png'
        if mask_path.exists():
            self.mask = cv2.imread(str(mask_path), 0)
            print(f"[Tracker] Loaded Track Mask ({np.count_nonzero(self.mask)} active px): {mask_path.name}")
        else:
            self.mask = None
            print("[Tracker] Notice: No track_mask.png found. (Masking optional).")

        # Parallax Configuration (10 cm car roof, 3.65 m camera height)
        self.ROOF_HEIGHT_M = 0.10
        self.CAMERA_HEIGHT_M = 3.65
        self.PARALLAX = 1.0 - (self.ROOF_HEIGHT_M / self.CAMERA_HEIGHT_M)

        # Fast morphology kernels
        self.kernel_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

        # Static radar backdrop
        self._build_static_radar_base()

        # Telemetry client (WebSocket)
        self.api_client = AsyncHttpTelemetryClient(self.endpoint_url)

        # Zero-Lag ESP-NOW USB Serial Broadcaster
        self.esp_sender = ESPNowSerialBroadcaster(port=self.serial_port, baudrate=ESP_BAUDRATE)

        # Car states
        self.car_states = {}
        for name in CAR_CONFIGS:
            self.car_states[name] = {
                "name": name,
                "status": "NOT_DETECTED",
                "x_px": None,
                "y_px": None,
                "x_m": 0.0,
                "y_m": 0.0,
                "vx": 0.0,
                "vy": 0.0,
                "speed": 0.0,
                "theta": 0.0,
                "progress": 0.0,
                "lap": 0,
                "centerline_idx": None,
                "previous_progress": None,
                "last_seen_time": 0.0,
                "last_lap_time": 0.0
            }
        self.last_cam_view = None

    def snap_to_centerline(self, x_px, y_px, prev_idx=None, global_search=False):
        """Maps raw camera pixel to the nearest point on the centerline.
        If global_search is True (e.g. car just re-emerged from the tunnel), searches the
        entire circuit to lock on instantly without temporal window bias.
        """
        if self.line is None or len(self.line) == 0:
            return float(x_px), float(y_px), 0.0, 0, 0.0

        N = len(self.line)
        pt = np.array([x_px, y_px], dtype=np.float32)

        if prev_idx is not None and not global_search:
            # Local window: 100 points backwards, 350 points forwards
            indices = (np.arange(prev_idx - 100, prev_idx + 350)) % N
            sub_pts = self.line[indices]
            dists_sq = np.sum((sub_pts - pt) ** 2, axis=1)
            best_sub = int(np.argmin(dists_sq))
            idx = int(indices[best_sub])
            dist = float(np.sqrt(dists_sq[best_sub]))

            # Fallback to global search if local match is too far (> 60 px)
            if dist > 60.0:
                global_dists_sq = np.sum((self.line - pt) ** 2, axis=1)
                idx = int(np.argmin(global_dists_sq))
        else:
            # Full global search across track (takes < 0.1ms)
            global_dists_sq = np.sum((self.line - pt) ** 2, axis=1)
            idx = int(np.argmin(global_dists_sq))

        cx, cy = float(self.line[idx][0]), float(self.line[idx][1])
        progress = float(self.cum[idx] / self.lap_length * 100.0) if self.cum is not None and self.lap_length > 0 else 0.0

        # Compute heading tangent from neighboring points
        t_next = self.line[(idx + 4) % N]
        t_prev = self.line[(idx - 4) % N]
        theta = float(np.arctan2(t_next[1] - t_prev[1], t_next[0] - t_prev[0]))

        return cx, cy, progress, idx, theta

    def process_frame(self, frame):
        """Processes a live frame: detects cars via HSV and streams telemetry ONLY for visible cars."""
        current_time = time.time()

        # Fast half-scale processing (960x540) for high FPS
        small_frame = cv2.resize(frame, (960, 540))
        hsv_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2HSV)
        detected_this_frame = {}

        # 1. Color Segmentation & Detection
        for name, ranges in CAR_CONFIGS.items():
            binary = np.zeros(hsv_small.shape[:2], np.uint8)
            for lo, hi in ranges:
                binary |= cv2.inRange(hsv_small, lo, hi)
            binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, self.kernel_small)
            binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, self.kernel_small)
            cs, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cs = [c for c in cs if 35 <= cv2.contourArea(c) <= 62500]
            if not cs:
                continue

            best_c = max(cs, key=cv2.contourArea)
            m = cv2.moments(best_c)
            if m['m00'] == 0:
                continue

            u_small = m['m10'] / m['m00']
            v_small = m['m01'] / m['m00']

            # Draw bounding box on small_frame diagnostics
            bx, by, bw, bh = cv2.boundingRect(best_c)
            col = COLORS.get(name, (0, 255, 0))
            cv2.rectangle(small_frame, (bx, by), (bx + bw, by + bh), col, 2)
            cv2.putText(small_frame, f"{name}", (bx, max(18, by - 6)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, col, 2)

            # Scale to full 1080p
            u = u_small * 2.0
            v = v_small * 2.0

            # Apply roof parallax correction
            u = CAM_W / 2 + (u - CAM_W / 2) * self.PARALLAX
            v = CAM_H / 2 + (v - CAM_H / 2) * self.PARALLAX

            # Project through Right-Half homography to full track pixel coords
            pts_in = np.float32([[[u, v]]])
            x_px, y_px = cv2.perspectiveTransform(pts_in, self.Hlive)[0, 0]

            # If track mask is present, reject detections outside the painted drivable surface
            if self.mask is not None:
                ix = int(round(x_px))
                iy = int(round(y_px))
                if 0 <= ix < self.mask.shape[1] and 0 <= iy < self.mask.shape[0]:
                    if self.mask[iy, ix] == 0:
                        # Color blob was outside the drivable track surface (e.g. spectator shoe, floor glare)
                        continue
                else:
                    continue

            detected_this_frame[name] = (x_px, y_px)

        self.last_cam_view = small_frame

        # 2. Update and Stream ONLY Visible Cars
        for name, state in self.car_states.items():
            if name in detected_this_frame:
                x_px, y_px = detected_this_frame[name]
                time_since_seen = current_time - state["last_seen_time"]
                dt = time_since_seen if state["last_seen_time"] > 0 else 0.033
                dt = max(dt, 1e-4)

                # If car wasn't seen in the previous frame (> 0.35s), perform global search
                just_reemerged = (time_since_seen > 0.35)
                snapped_x, snapped_y, progress, idx, track_theta = self.snap_to_centerline(
                    x_px, y_px, prev_idx=state.get("centerline_idx"), global_search=just_reemerged
                )
                state["centerline_idx"] = idx

                # Lap crossing detection (wrap from > 80% to < 20%, debounced by 3.0s)
                prev_prog = state["previous_progress"]
                if prev_prog is not None:
                    if prev_prog >= 80.0 and progress <= 20.0 and (current_time - state["last_lap_time"] >= 3.0):
                        state["lap"] += 1
                        state["last_lap_time"] = current_time
                        print(f"[LAP] >>> {state['name']} COMPLETED LAP {state['lap']}! <<<")
                state["previous_progress"] = progress

                # Metric coordinates
                x_m, y_m = pixel_to_xy(snapped_x, snapped_y)

                # Speed from snapped positions
                if not just_reemerged and state["last_seen_time"] > 0:
                    vx = (x_m - state["x_m"]) / dt
                    vy = (y_m - state["y_m"]) / dt
                else:
                    vx, vy = 0.0, 0.0

                speed = float(np.hypot(vx, vy))

                state["status"] = "VISIBLE"
                state["x_px"] = round(float(snapped_x), 1)
                state["y_px"] = round(float(snapped_y), 1)
                state["x_m"] = round(float(x_m), 4)
                state["y_m"] = round(float(y_m), 4)
                state["vx"] = round(float(vx), 3)
                state["vy"] = round(float(vy), 3)
                state["speed"] = round(float(speed), 3)
                state["theta"] = round(float(track_theta), 3)
                state["progress"] = round(float(progress), 1)
                state["last_seen_time"] = current_time

                # Stream Telemetry Packet (ONLY FOR VISIBLE CARS)
                telemetry_packet = {
                    "car": state["name"],
                    "x_m": state["x_m"],
                    "y_m": state["y_m"],
                    "x_px": state["x_px"],
                    "y_px": state["y_px"],
                    "x_norm": round(float(snapped_x / W), 4),
                    "y_norm": round(float(snapped_y / H), 4),
                    "theta": state["theta"],
                    "theta_deg": round(float(np.degrees(state["theta"])), 1),
                    "vx": state["vx"],
                    "vy": state["vy"],
                    "speed": state["speed"],
                    "omega": 0.0,
                    "status": "VISIBLE",
                    "in_tunnel": False,
                    "progress": state["progress"],
                    "lap": state["lap"],
                    "powerup": self.esp_sender.get_car_powerup(name),
                    "timestamp": round(current_time, 3)
                }
                self.api_client.send(telemetry_packet)

            else:
                # Car was NOT detected in this frame (e.g. inside the unobserved tunnel)
                # DO NOT SEND ANY TELEMETRY PACKET!
                state["status"] = "NOT_DETECTED"
                state["vx"] = 0.0
                state["vy"] = 0.0
                state["speed"] = 0.0

        # Broadcast continuous 1st/2nd/3rd leaderboard & power-ups over ESP-NOW USB Serial
        self.esp_sender.update_and_send(self.car_states)

        return self.car_states

    def _build_static_radar_base(self):
        """Pre-renders static track background, centerline, and seam once."""
        base = self.ref.copy()
        tunnel_overlay = base[:, :SEAM_X_PX].copy()
        cv2.rectangle(tunnel_overlay, (0, 0), (SEAM_X_PX, H), (20, 20, 25), -1)
        cv2.addWeighted(tunnel_overlay, 0.72, base[:, :SEAM_X_PX], 0.28, 0, base[:, :SEAM_X_PX])

        if self.line is not None:
            cv2.polylines(base, [self.line.astype(np.int32)], True, (0, 0, 255), 2)

        cv2.line(base, (SEAM_X_PX, 0), (SEAM_X_PX, H), (0, 220, 255), 2)
        cv2.putText(base, "TUNNEL ZONE (UNOBSERVED)", (60, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.70, (130, 130, 160), 2)
        cv2.putText(base, "LIVE CAMERA ZONE (RIGHT HALF)", (SEAM_X_PX + 40, 42),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.70, (0, 255, 120), 2)
        self.static_radar_base = base

    def render_overlay(self, cars):
        """Draws visual radar preview with detected cars."""
        view = self.static_radar_base.copy()

        for j, (name, c) in enumerate(cars.items()):
            color = COLORS.get(name, (255, 255, 255))
            status = c["status"]

            # Only draw car if it is currently VISIBLE on camera
            if status == "VISIBLE" and c["x_px"] is not None:
                px, py = int(c["x_px"]), int(c["y_px"])
                if 0 <= px < W and 0 <= py < H:
                    cv2.circle(view, (px, py), 10, color, -1)
                    cv2.circle(view, (px, py), 12, (255, 255, 255), 2)

                    # Heading pointer
                    hx = int(px + 20 * np.cos(c["theta"]))
                    hy = int(py + 20 * np.sin(c["theta"]))
                    cv2.line(view, (px, py), (hx, hy), (0, 255, 255), 2)

                    label = f"{name}: {c['speed']:.1f}m/s ({c['progress']:.0f}%)"
                    cv2.putText(view, label, (px + 14, py - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 1)

            # HUD Status lines
            hud_text = f"{name}: {status:<12} Lap:{c['lap']} Prog:{c['progress']:4.0f}% Speed:{c['speed']:4.2f}m/s"
            cv2.putText(view, hud_text, (18, 70 + j * 24),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.46, color, 1)

        # Bottom HUD
        cv2.rectangle(view, (0, H - 56), (W, H), (15, 15, 20), -1)

        # Show event banner if a car recently triggered a power-up
        if time.time() - self.esp_sender.mgr.last_used_time < 4.0:
            alert_msg = self.esp_sender.mgr.last_used_alert
            cv2.putText(view, alert_msg, (16, H - 38),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 255), 2)

        p1_c, p2_c, p3_c = self.esp_sender.last_ranking
        p1_p, p2_p, p3_p = self.esp_sender.current_powerups
        esp_text = (f"ESP-NOW: {self.esp_sender.last_status} | Sent: {self.esp_sender.packets_sent} pkts | "
                    f"P1: Car {p1_c} (Pow #{p1_p}) | P2: Car {p2_c} (Pow #{p2_p}) | P3: Car {p3_c} (Pow #{p3_p})")
        api_text = (f"WebSocket: {self.endpoint_url} | "
                    f"Status: {self.api_client.last_status} | "
                    f"Sent: {self.api_client.packets_sent} pkts")

        esp_color = (0, 255, 0) if "CONNECTED" in self.esp_sender.last_status else (0, 180, 255)
        status_color = (0, 255, 0) if "CONNECTED" in self.api_client.last_status else (0, 180, 255)
        cv2.putText(view, esp_text, (16, H - 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, esp_color, 1)
        cv2.putText(view, api_text, (16, H - 7),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, status_color, 1)

        return view


def main():
    parser = argparse.ArgumentParser(description="SmashKart Pure-Sensor Right-Half Camera Tracker")
    parser.add_argument("--endpoint", type=str, default=API_ENDPOINT,
                        help=f"Website API endpoint URL (default: {API_ENDPOINT})")
    parser.add_argument("--camera", type=int, default=CAMERA_INDEX,
                        help=f"Camera index (default: {CAMERA_INDEX})")
    parser.add_argument("--serial-port", type=str, default=ESP_SERIAL_PORT,
                        help=f"Desk ESP32 USB COM Port (default: {ESP_SERIAL_PORT}, or 'COM3', 'none')")
    args = parser.parse_args()

    print("=" * 80)
    print("SMASHKART PURE-SENSOR CAMERA TRACKER & ESP-NOW BROADCASTER")
    print("=" * 80)
    print(f"Camera Device   : Index {args.camera}")
    print(f"Tracking Zone   : Right Half (X >= {SEAM_X_PX} px)")
    print(f"Rule            : Sends coordinates ONLY when car is visible.")
    print(f"Target Endpoint : {args.endpoint}")
    print(f"ESP-NOW Port    : {args.serial_port}")
    print("Keys            : Press Q to exit | Press P to re-roll random power-ups")
    print("=" * 80)

    tracker = PureSensorTracker(
        endpoint_url=args.endpoint,
        camera_index=args.camera,
        serial_port=args.serial_port
    )

    raw_cap = camera()
    cap = FreshFrameReader(raw_cap)

    # Warmup
    for _ in range(30):
        ok, _ = cap.read()
        if ok:
            break
        time.sleep(0.02)

    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                time.sleep(0.005)
                continue

            cars = tracker.process_frame(frame)
            view = tracker.render_overlay(cars)

            diag_frame = tracker.last_cam_view if tracker.last_cam_view is not None else cv2.resize(frame, (960, 540))
            cv2.imshow("Live Camera Feed (Diagnostics 960x540)", diag_frame)
            cv2.imshow("SmashKart Track Radar (900x500)", cv2.resize(view, (900, 500)))

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('1'):
                tracker.esp_sender.mgr.use_powerup(1)
            elif key == ord('2'):
                tracker.esp_sender.mgr.use_powerup(2)
            elif key == ord('3'):
                tracker.esp_sender.mgr.use_powerup(3)
            elif key == ord('p'):
                tracker.esp_sender.randomize_powerups()
    finally:
        cap.release()
        cv2.destroyAllWindows()
        tracker.api_client.stop()
        tracker.esp_sender.close()
        print("Camera released. Tracking stopped.")

if __name__ == '__main__':
    main()
